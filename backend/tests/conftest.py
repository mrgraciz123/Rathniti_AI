"""Isolate all synthetic test records from both dev and production databases."""

import os
import json

# Set before test modules import backend.main/database (both create global objects).
os.environ["RATHNITI_ENV"] = "testing"
os.environ["RATHNITI_DB_CONNECTION_URI"] = "sqlite://"
os.environ["RATHNITI_PROVIDER_STATE_DB"] = ":memory:"
os.environ["RATHNITI_PROVIDER_ADMIN_KEY"] = "test-only-registry-admin"
os.environ["TEST_GPS_API_KEY"] = "test-only-gps-api-key"
os.environ["TEST_LCTSL_API_KEY"] = "test-only-lctsl-api-key"
os.environ["TEST_UNKNOWN_API_KEY"] = "test-only-unknown-api-key"
os.environ["TEST_CHALO_WEBHOOK_SECRET"] = "test-only-chalo-webhook-secret"

_test_coverage = {"min_lat": -90, "max_lat": 90, "min_lon": -180, "max_lon": 180}
os.environ["RATHNITI_PROVIDERS"] = json.dumps([
    {"provider_id": "test-provider-gps", "provider_name": "Isolated GPS Test Fixture", "provider_type": "test", "supported_data_types": ["gps"], "geographic_coverage": _test_coverage, "authentication_method": "API_KEY", "state": "AUTHORIZED", "credential_env": "TEST_GPS_API_KEY"},
    {"provider_id": "test-lctsl-provider", "provider_name": "Isolated LCTSL Test Fixture", "provider_type": "test", "supported_data_types": ["gps"], "geographic_coverage": _test_coverage, "authentication_method": "API_KEY", "state": "AUTHORIZED", "credential_env": "TEST_LCTSL_API_KEY"},
    {"provider_id": "test-provider", "provider_name": "Isolated Provenance Test Fixture", "provider_type": "test", "supported_data_types": ["gps"], "geographic_coverage": _test_coverage, "authentication_method": "API_KEY", "state": "AUTHORIZED", "credential_env": "TEST_GPS_API_KEY"},
    {"provider_id": "test-unknown-provider", "provider_name": "Isolated Security Test Fixture", "provider_type": "test", "supported_data_types": ["gps"], "geographic_coverage": _test_coverage, "authentication_method": "API_KEY", "state": "AUTHORIZED", "credential_env": "TEST_UNKNOWN_API_KEY"},
    {"provider_id": "test-chalo-provider", "provider_name": "Isolated Signed Webhook Fixture", "provider_type": "test", "supported_data_types": ["gps"], "geographic_coverage": _test_coverage, "authentication_method": "SIGNED_WEBHOOK", "state": "AUTHORIZED", "credential_env": "TEST_CHALO_WEBHOOK_SECRET"},
    {"provider_id": "test-mtls-provider", "provider_name": "Isolated mTLS Test Fixture", "provider_type": "test", "supported_data_types": ["gps"], "geographic_coverage": _test_coverage, "authentication_method": "MTLS", "state": "AUTHORIZED"},
])
