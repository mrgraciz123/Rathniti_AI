"""Fail-closed provider identity, authentication, authorization, and replay controls.

Provider definitions are non-secret JSON configuration; credentials are read only from
the named process environment variable. There is intentionally no default provider.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
import hashlib
import hmac
import json
import math
import os
import re
import sqlite3
import threading
from pathlib import Path
from typing import Protocol
from contextlib import contextmanager
from fastapi import HTTPException

_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,199}$")


def _validate_provider(provider: "Provider") -> None:
    if not _ID_PATTERN.fullmatch(provider.provider_id) or not provider.provider_name.strip():
        raise ValueError("Provider identity is invalid.")
    if not provider.supported_data_types or any(not isinstance(item, str) or not item.strip() for item in provider.supported_data_types):
        raise ValueError("Provider must declare supported data types.")
    if provider.authentication_method not in {m.value for m in AuthenticationMethod}:
        raise ValueError("Provider authentication method is unsupported.")
    coverage = provider.geographic_coverage
    try:
        bounds = [coverage[k] for k in ("min_lat", "max_lat", "min_lon", "max_lon")]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in bounds):
            raise ValueError
        if not (-90 <= bounds[0] <= bounds[1] <= 90 and -180 <= bounds[2] <= bounds[3] <= 180):
            raise ValueError
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Provider geographic coverage bounds are invalid.") from exc


class ProviderState(StrEnum):
    REGISTERED = "REGISTERED"
    PENDING_AUTHORIZATION = "PENDING_AUTHORIZATION"
    AUTHORIZED = "AUTHORIZED"
    SUSPENDED = "SUSPENDED"
    DISABLED = "DISABLED"
    REVOKED = "REVOKED"


class AuthenticationMethod(StrEnum):
    SIGNED_WEBHOOK = "SIGNED_WEBHOOK"
    API_KEY = "API_KEY"
    MTLS = "MTLS"


@dataclass
class Provider:
    provider_id: str
    provider_name: str
    provider_type: str
    supported_data_types: list[str]
    geographic_coverage: dict
    authentication_method: str
    state: ProviderState
    credential_env: str
    credential_expires_at: str | None = None
    last_successful_ingestion: str | None = None
    last_failed_ingestion: str | None = None
    health_status: str = "UNKNOWN"

    def public_dict(self) -> dict:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "provider_type": self.provider_type,
            "supported_data_types": list(self.supported_data_types),
            "geographic_coverage": self.geographic_coverage,
            "authentication_method": self.authentication_method,
            "registration_status": "REGISTERED" if self.state != ProviderState.PENDING_AUTHORIZATION else "PENDING_AUTHORIZATION",
            "authorization_status": self.state.value,
            "state": self.state.value,
            "last_successful_ingestion": self.last_successful_ingestion,
            "last_failed_ingestion": self.last_failed_ingestion,
            "health_status": self.health_status,
            "credential_expires_at": self.credential_expires_at,
        }


class Authenticator(Protocol):
    def authenticate(self, provider: Provider, credential: str | None, body: bytes, mtls_peer: bool) -> bool: ...


class EnvironmentSecretAuthenticator:
    """Authentication methods backed by an environment-only credential."""

    def authenticate(self, provider: Provider, credential: str | None, body: bytes, mtls_peer: bool) -> bool:
        if provider.credential_expires_at and _expired(provider.credential_expires_at):
            return False
        if provider.authentication_method == AuthenticationMethod.MTLS:
            return mtls_peer
        secret = os.getenv(provider.credential_env)
        if not secret:
            return False
        if provider.authentication_method == AuthenticationMethod.SIGNED_WEBHOOK:
            if not credential:
                return False
            supplied = credential.removeprefix("sha256=")
            expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
            return hmac.compare_digest(supplied, expected)
        if provider.authentication_method == AuthenticationMethod.API_KEY:
            return bool(credential) and hmac.compare_digest(credential, secret)
        return False


def _expired(value: str) -> bool:
    try:
        expiry = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return expiry.tzinfo is None or expiry <= datetime.now(timezone.utc)
    except ValueError:
        return True


class ProviderRegistry:
    EVENT_CLAIM_TTL_SECONDS = 900

    def __init__(self, providers: list[Provider] | None = None, authenticator: Authenticator | None = None,
                 state_store: str = ":memory:"):
        self._providers = {p.provider_id: p for p in providers or []}
        for provider in self._providers.values():
            _validate_provider(provider)
        self._authenticator = authenticator or EnvironmentSecretAuthenticator()
        self._lock = threading.RLock()
        self._state_db = sqlite3.connect(state_store, check_same_thread=False)
        self._state_db.execute("CREATE TABLE IF NOT EXISTS provider_state (provider_id TEXT PRIMARY KEY, state TEXT NOT NULL)")
        self._state_db.execute("CREATE TABLE IF NOT EXISTS provider_events (provider_id TEXT NOT NULL, event_id TEXT NOT NULL, accepted_at TEXT NOT NULL, PRIMARY KEY(provider_id,event_id))")
        self._state_db.execute("CREATE TABLE IF NOT EXISTS provider_activity (provider_id TEXT PRIMARY KEY, last_success TEXT, last_failure TEXT, health TEXT NOT NULL DEFAULT 'UNKNOWN')")
        self._state_db.execute("CREATE TABLE IF NOT EXISTS provider_event_history (id INTEGER PRIMARY KEY AUTOINCREMENT, occurred_at TEXT NOT NULL, provider_id TEXT NOT NULL, event_type TEXT NOT NULL, event_id TEXT, outcome TEXT NOT NULL, reason_code TEXT)")
        self._state_db.execute("CREATE INDEX IF NOT EXISTS ix_provider_event_history_provider_time ON provider_event_history(provider_id, occurred_at)")
        self._state_db.commit()
        for row in self._state_db.execute("SELECT provider_id,state FROM provider_state"):
            if row[0] in self._providers:
                self._providers[row[0]].state = ProviderState(row[1])

    @classmethod
    def from_environment(cls) -> "ProviderRegistry":
        raw = os.getenv("RATHNITI_PROVIDERS", "[]")
        try:
            entries = json.loads(raw)
            if not isinstance(entries, list):
                raise ValueError
            providers = [Provider(
                provider_id=item["provider_id"], provider_name=item["provider_name"],
                provider_type=item["provider_type"], supported_data_types=item["supported_data_types"],
                geographic_coverage=item["geographic_coverage"],
                authentication_method=item["authentication_method"], state=ProviderState(item["state"]),
                credential_env=item.get("credential_env", ""), credential_expires_at=item.get("credential_expires_at"),
            ) for item in entries]
            for provider in providers:
                _validate_provider(provider)
            if len({p.provider_id for p in providers}) != len(providers):
                raise ValueError
            replay_db = os.getenv("RATHNITI_PROVIDER_STATE_DB")
            if not replay_db:
                runtime = os.getenv("RATHNITI_ENV", "production").lower()
                replay_db = ":memory:" if runtime == "testing" else str(Path(__file__).resolve().parent / f"provider-state-{runtime}.sqlite")
            return cls(providers, state_store=replay_db)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise RuntimeError("RATHNITI_PROVIDERS is invalid; refusing ambiguous provider configuration.") from exc

    def list_public(self) -> list[dict]:
        with self._lock:
            activity = {r[0]: r[1:] for r in self._state_db.execute("SELECT provider_id,last_success,last_failure,health FROM provider_activity")}
            for provider in self._providers.values():
                if provider.provider_id in activity:
                    provider.last_successful_ingestion, provider.last_failed_ingestion, provider.health_status = activity[provider.provider_id]
            return [provider.public_dict() for provider in self._providers.values()]

    def get(self, provider_id: str) -> Provider | None:
        with self._lock:
            provider = self._providers.get(provider_id)
            self._refresh_state(provider)
            return provider

    def _refresh_state(self, provider: Provider | None) -> None:
        """Observe persisted lifecycle changes made by another app process."""
        if provider is None:
            return
        row = self._state_db.execute(
            "SELECT state FROM provider_state WHERE provider_id=?", (provider.provider_id,)
        ).fetchone()
        if row:
            provider.state = ProviderState(row[0])

    @contextmanager
    def ingestion_guard(self, provider_id: str):
        """Serialize this process's authorization changes against the DB commit."""
        with self._lock:
            provider = self._providers.get(provider_id)
            self._refresh_state(provider)
            if provider is None or provider.state != ProviderState.AUTHORIZED:
                raise ProviderAuthError("Provider authorization changed before ingestion.", status_code=403)
            yield provider

    def authenticate(self, provider_id: str | None, *, credential: str | None, body: bytes, mtls_peer: bool = False, data_type: str) -> Provider:
        with self._lock:
            provider = self._providers.get(provider_id or "")
            self._refresh_state(provider)
            if provider is None:
                self._audit((provider_id or "UNKNOWN")[:200], "AUTHENTICATION_FAILURE", None, "REJECTED", "UNKNOWN_PROVIDER")
                raise ProviderAuthError("Unknown or unregistered provider.", status_code=401)
            if not self._authenticator.authenticate(provider, credential, body, mtls_peer):
                self.record_failure(provider.provider_id, reason_code="AUTHENTICATION_FAILED")
                provider.health_status = "AUTHENTICATION_FAILED"
                self._state_db.execute("UPDATE provider_activity SET health=? WHERE provider_id=?", (provider.health_status, provider.provider_id))
                self._state_db.commit()
                raise ProviderAuthError("Provider authentication failed or credential expired.", status_code=401)
            if provider.state != ProviderState.AUTHORIZED:
                self.record_failure(provider.provider_id, reason_code="PROVIDER_NOT_AUTHORIZED")
                raise ProviderAuthError(f"Provider is not authorized ({provider.state.value}).", status_code=403)
            if data_type not in provider.supported_data_types:
                self.record_failure(provider.provider_id, reason_code="UNSUPPORTED_DATA_TYPE")
                raise ProviderAuthError("Provider is not authorized for this data type.", status_code=403)
            return provider

    def check_coverage(self, provider: Provider, latitude: float, longitude: float) -> None:
        coverage = provider.geographic_coverage
        try:
            inside = coverage["min_lat"] <= latitude <= coverage["max_lat"] and coverage["min_lon"] <= longitude <= coverage["max_lon"]
        except (KeyError, TypeError):
            inside = False
        if not inside:
            self.record_failure(provider.provider_id, reason_code="GEOGRAPHIC_COVERAGE_VIOLATION")
            raise ProviderAuthError("Record is outside provider geographic coverage.", status_code=422)

    def accept_event(self, provider_id: str, record_identifier: str) -> None:
        with self._lock:
            provider = self._providers[provider_id]
            provider.last_successful_ingestion = datetime.now(timezone.utc).isoformat()
            provider.health_status = "INGESTION_OK"
            self._state_db.execute("UPDATE provider_events SET accepted_at=? WHERE provider_id=? AND event_id=?",
                (provider.last_successful_ingestion, provider_id, record_identifier))
            self._state_db.execute("INSERT INTO provider_activity(provider_id,last_success,last_failure,health) VALUES(?,?,?,?) ON CONFLICT(provider_id) DO UPDATE SET last_success=excluded.last_success,health=excluded.health",
                (provider_id, provider.last_successful_ingestion, provider.last_failed_ingestion, provider.health_status))
            self._state_db.commit()
            self._audit(provider_id, "INGESTION_ACCEPTED", record_identifier, "ACCEPTED", None)

    def ensure_new_event(self, provider_id: str, record_identifier: str) -> None:
        if not isinstance(record_identifier, str) or not _ID_PATTERN.fullmatch(record_identifier):
            raise ProviderAuthError("Provider record_identifier is invalid.", status_code=422)
        with self._lock:
            try:
                # Atomic unique insert closes the concurrent replay race across workers.
                self._state_db.execute("INSERT INTO provider_events(provider_id,event_id,accepted_at) VALUES(?,?,?)",
                    (provider_id, record_identifier, f"CLAIMED|{datetime.now(timezone.utc).isoformat()}"))
                self._state_db.commit()
            except sqlite3.IntegrityError:
                row = self._state_db.execute("SELECT accepted_at FROM provider_events WHERE provider_id=? AND event_id=?",
                    (provider_id, record_identifier)).fetchone()
                if row and (row[0] == "CLAIMED" or row[0].startswith("CLAIMED|")):
                    try:
                        if row[0] == "CLAIMED":
                            expired = True
                        else:
                            claim_time = datetime.fromisoformat(row[0].split("|", 1)[1])
                            expired = (datetime.now(timezone.utc) - claim_time).total_seconds() > self.EVENT_CLAIM_TTL_SECONDS
                    except ValueError:
                        expired = True
                    if expired:
                        self._state_db.execute("DELETE FROM provider_events WHERE provider_id=? AND event_id=?", (provider_id, record_identifier))
                        self._state_db.commit()
                        self._audit(provider_id, "STALE_CLAIM_RECOVERED", record_identifier, "RECOVERED", None)
                        return self.ensure_new_event(provider_id, record_identifier)
                self.record_failure(provider_id, reason_code="REPLAY_DETECTED", event_id=record_identifier)
                raise ProviderAuthError("Replayed provider event rejected.", status_code=409)

    def release_event_claim(self, provider_id: str, record_identifier: str) -> None:
        """Release a pending claim after an operational storage failure so a retry can proceed."""
        with self._lock:
            self._state_db.execute(
                "DELETE FROM provider_events WHERE provider_id=? AND event_id=? AND accepted_at LIKE 'CLAIMED%'",
                (provider_id, record_identifier),
            )
            self._state_db.commit()

    def set_state(self, provider_id: str, state: ProviderState) -> dict:
        with self._lock:
            if provider_id not in self._providers:
                raise ProviderAuthError("Unknown provider.", status_code=404)
            self._providers[provider_id].state = state
            if state in (ProviderState.SUSPENDED, ProviderState.DISABLED, ProviderState.REVOKED):
                self._providers[provider_id].health_status = state.value
            self._state_db.execute("INSERT INTO provider_activity(provider_id,last_success,last_failure,health) VALUES(?,?,?,?) ON CONFLICT(provider_id) DO UPDATE SET health=excluded.health",
                (provider_id, self._providers[provider_id].last_successful_ingestion,
                 self._providers[provider_id].last_failed_ingestion, self._providers[provider_id].health_status))
            self._state_db.execute("INSERT INTO provider_state(provider_id,state) VALUES(?,?) ON CONFLICT(provider_id) DO UPDATE SET state=excluded.state", (provider_id, state.value))
            self._state_db.commit()
            self._audit(provider_id, "PROVIDER_STATE_CHANGED", None, state.value, None)
            return self._providers[provider_id].public_dict()

    def record_failure(self, provider_id: str, *, reason_code: str = "INGESTION_FAILURE", event_id: str | None = None) -> None:
        with self._lock:
            provider = self._providers.get(provider_id)
            if provider:
                provider.last_failed_ingestion = datetime.now(timezone.utc).isoformat()
                provider.health_status = "INGESTION_FAILED"
                self._state_db.execute("INSERT INTO provider_activity(provider_id,last_success,last_failure,health) VALUES(?,?,?,?) ON CONFLICT(provider_id) DO UPDATE SET last_failure=excluded.last_failure,health=excluded.health",
                    (provider_id, provider.last_successful_ingestion, provider.last_failed_ingestion, provider.health_status))
                self._state_db.commit()
                event_type = "AUTHENTICATION_FAILURE" if reason_code == "AUTHENTICATION_FAILED" else "REPLAY_DETECTED" if reason_code == "REPLAY_DETECTED" else "INGESTION_REJECTED"
                self._audit(provider_id, event_type, event_id, "REJECTED", reason_code)

    def _audit(self, provider_id: str, event_type: str, event_id: str | None, outcome: str, reason_code: str | None) -> None:
        self._state_db.execute(
            "INSERT INTO provider_event_history(occurred_at,provider_id,event_type,event_id,outcome,reason_code) VALUES(?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), provider_id[:200], event_type, event_id, outcome, reason_code),
        )
        self._state_db.commit()

    def event_history(self, provider_id: str, limit: int = 100) -> list[dict]:
        with self._lock:
            rows = self._state_db.execute(
                "SELECT occurred_at,provider_id,event_type,event_id,outcome,reason_code FROM provider_event_history WHERE provider_id=? ORDER BY id DESC LIMIT ?",
                (provider_id, limit),
            ).fetchall()
            keys = ("occurred_at", "provider_id", "event_type", "event_id", "outcome", "reason_code")
            return [dict(zip(keys, row)) for row in rows]


class ProviderAuthError(Exception):
    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


provider_registry = ProviderRegistry.from_environment()


def verify_provider_admin_key(candidate: str | None) -> bool:
    configured = os.getenv("RATHNITI_PROVIDER_ADMIN_KEY")
    if not configured or not candidate or not hmac.compare_digest(candidate, configured):
        raise HTTPException(status_code=401, detail="Provider administration authentication failed.")
    return True
