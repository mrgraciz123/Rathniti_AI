"""
Base Transit Adapter Interface for the Lucknow Transport Data Exchange (LTDE).
Standardizes data ingestion, validation, normalization, provenance, and logging.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from backend.transit_data.constants import DataProvenance
from backend.transit_data.models import TransitDatasetSchema, DatasetImportLogSchema


class BaseTransitAdapter(ABC):
    """
    Abstract base adapter for transport operators and data feeds.
    Provides uniform metadata, validation, ingestion, and provenance tagging.
    """

    def __init__(
        self,
        agency_id: str,
        agency_name: str,
        source_name: str,
        source_type: DataProvenance = DataProvenance.OFFICIAL_STATIC,
        is_simulated: bool = False,
    ):
        self.agency_id = agency_id
        self.agency_name = agency_name
        self.source_name = source_name
        self.source_type = source_type
        self.is_simulated = is_simulated

    @abstractmethod
    def get_dataset_metadata(self) -> Dict[str, Any]:
        """Returns standard dataset metadata, versioning, and provenance."""
        pass

    @abstractmethod
    def validate_source_data(self, raw_data: Any) -> Dict[str, Any]:
        """Validates raw source data before normalization."""
        pass

    @abstractmethod
    def normalize_to_gtfs(self, raw_data: Any) -> Dict[str, List[Dict[str, str]]]:
        """Converts raw operator data into canonical GTFS table dictionaries."""
        pass

    @abstractmethod
    def import_dataset(self, raw_data: Any) -> Dict[str, Any]:
        """Executes full validation, normalization, and transactional DB staging."""
        pass
