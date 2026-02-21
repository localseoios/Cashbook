"""
Cloud Storage Base - Abstract base class for cloud storage providers
"""

import logging
from typing import Dict, Any, List
from abc import ABC, abstractmethod

# Setup logging
logger = logging.getLogger(__name__)


class CloudStorageProvider(ABC):
    """Abstract base class for cloud storage providers"""

    @abstractmethod
    def connect(self, credentials: Dict[str, Any]) -> bool:
        """Connect to the cloud storage provider"""
        pass

    @abstractmethod
    def upload_file(self, local_path: str, remote_path: str, **kwargs) -> Dict[str, Any]:
        """Upload a file to cloud storage"""
        pass

    @abstractmethod
    def download_file(self, remote_path: str, local_path: str) -> bool:
        """Download a file from cloud storage"""
        pass

    @abstractmethod
    def create_share_link(self, remote_path: str, expires_in_days: int = 30) -> str:
        """Create a shareable link for a file"""
        pass

    @abstractmethod
    def list_files(self, folder_path: str = "/") -> List[Dict[str, Any]]:
        """List files in a folder"""
        pass

    @abstractmethod
    def delete_file(self, remote_path: str) -> bool:
        """Delete a file from cloud storage"""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Check if connected to the provider"""
        pass

    def get_provider_name(self) -> str:
        """Get the provider name"""
        return self.__class__.__name__.replace('Provider', '').lower()
