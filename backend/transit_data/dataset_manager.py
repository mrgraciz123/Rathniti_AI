"""
Dataset Registry & Provenance Isolation Manager.
Strictly separates PRODUCTION datasets from DEMO and UNVERIFIED data.
Prevents any synthetic demo data (e.g. RTH-101 to RTH-105) from entering production queries.
"""

from typing import List, Dict, Any, Optional
from backend.database import SessionLocal
from backend.transit_data.constants import DataProvenance
from backend.transit_data.models import (
    TransitDatasetDB,
    TransitAgencyDB,
    TransitRouteDB,
    TransitStopDB,
    TransitTripDB,
    TransitStopTimeDB,
    DatasetImportLogDB,
)


class TransitDatasetManager:
    """
    Manages transit dataset lifecycle and enforces strict production/demo isolation.
    """

    # Permitted provenance categories for production routing
    PRODUCTION_ALLOWED_PROVENANCE = {
        DataProvenance.OFFICIAL_STATIC.value,
        DataProvenance.AUTHORIZED_LIVE.value,
        DataProvenance.MANUAL_VERIFIED.value,
    }

    # Forbidden provenance categories for production routing
    FORBIDDEN_PRODUCTION_PROVENANCE = {
        DataProvenance.SIMULATED.value,
        "UNVERIFIED",
    }

    @classmethod
    def is_production_eligible(cls, dataset: TransitDatasetDB) -> bool:
        """
        Determines whether a dataset meets the strict non-negotiable criteria for production.
        """
        if dataset.is_simulated:
            return False
        if dataset.verification_status != "VERIFIED":
            return False
        if dataset.source_type in cls.FORBIDDEN_PRODUCTION_PROVENANCE:
            return False
        if dataset.source_type not in cls.PRODUCTION_ALLOWED_PROVENANCE:
            return False
        return True

    def get_eligible_dataset_ids(self, mode: str = "PRODUCTION") -> List[str]:
        """
        Returns list of dataset IDs eligible for the requested environment mode.
        If mode == 'PRODUCTION', strictly filters out any simulated or unverified datasets.
        """
        db = SessionLocal()
        try:
            datasets = db.query(TransitDatasetDB).all()
            if mode.upper() == "PRODUCTION":
                return [d.dataset_id for d in datasets if self.is_production_eligible(d)]
            else:
                # In DEMO mode, all datasets or simulated datasets are accessible
                return [d.dataset_id for d in datasets]
        finally:
            db.close()

    def get_dataset_summary(self) -> Dict[str, Any]:
        """Returns comprehensive breakdown of datasets categorized by provenance and environment."""
        db = SessionLocal()
        try:
            datasets = db.query(TransitDatasetDB).all()
            production_datasets = []
            demo_datasets = []

            for d in datasets:
                info = {
                    "dataset_id": d.dataset_id,
                    "agency_id": d.agency_id,
                    "dataset_name": d.dataset_name,
                    "source_name": d.source_name,
                    "source_type": d.source_type,
                    "verification_status": d.verification_status,
                    "is_simulated": d.is_simulated,
                    "version": d.version,
                    "imported_at": d.imported_at,
                    "total_routes": d.total_routes,
                    "total_stops": d.total_stops,
                    "total_trips": d.total_trips,
                    "production_eligible": self.is_production_eligible(d),
                }
                if self.is_production_eligible(d):
                    production_datasets.append(info)
                else:
                    demo_datasets.append(info)

            return {
                "total_datasets": len(datasets),
                "production_count": len(production_datasets),
                "demo_count": len(demo_datasets),
                "production_datasets": production_datasets,
                "demo_datasets": demo_datasets,
            }
        finally:
            db.close()

    def get_routes(self, mode: str = "PRODUCTION") -> List[TransitRouteDB]:
        """Returns routes strictly filtered by mode eligibility."""
        eligible_ids = self.get_eligible_dataset_ids(mode=mode)
        if not eligible_ids:
            return []
        db = SessionLocal()
        try:
            return db.query(TransitRouteDB).filter(TransitRouteDB.dataset_id.in_(eligible_ids)).all()
        finally:
            db.close()

    def get_stops(self, mode: str = "PRODUCTION") -> List[TransitStopDB]:
        """Returns stops strictly filtered by mode eligibility."""
        eligible_ids = self.get_eligible_dataset_ids(mode=mode)
        if not eligible_ids:
            return []
        db = SessionLocal()
        try:
            return db.query(TransitStopDB).filter(TransitStopDB.dataset_id.in_(eligible_ids)).all()
        finally:
            db.close()

    def get_latest_import_logs(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Returns recent dataset import logs for audit inspection."""
        db = SessionLocal()
        try:
            logs = db.query(DatasetImportLogDB).order_by(DatasetImportLogDB.started_at.desc()).limit(limit).all()
            return [
                {
                    "import_id": log.import_id,
                    "dataset_id": log.dataset_id,
                    "status": log.status,
                    "started_at": log.started_at,
                    "completed_at": log.completed_at,
                    "records_imported": log.records_imported,
                    "records_rejected": log.records_rejected,
                    "summary": log.summary_json,
                }
                for log in logs
            ]
        finally:
            db.close()


dataset_manager = TransitDatasetManager()
