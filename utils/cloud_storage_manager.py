"""
Cloud Storage Manager - Orchestrator for cloud storage operations
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, Callable

from utils.cloud_storage_base import CloudStorageProvider
from utils.cloud_storage_dropbox import DropboxProvider, DROPBOX_AVAILABLE
from utils.cloud_storage_gdrive import GoogleDriveProvider, GOOGLE_DRIVE_AVAILABLE
from utils.cloud_storage_onedrive import OneDriveProvider, ONEDRIVE_AVAILABLE
from utils.cloud_storage_s3 import AWSS3Provider, AWS_S3_AVAILABLE

# Setup logging
logger = logging.getLogger(__name__)


class CloudStorageManager:
    """Manager class for cloud storage operations"""

    def __init__(self):
        self.providers = {
            'dropbox': DropboxProvider(),
            'gdrive': GoogleDriveProvider(),
            'onedrive': OneDriveProvider(),
            's3': AWSS3Provider()
        }
        self.active_provider = None
        self.settings_file = "cloud_settings.json"

    def get_provider(self, provider_name: str) -> Optional[CloudStorageProvider]:
        """Get a cloud storage provider by name"""
        return self.providers.get(provider_name)

    def connect_provider(self, provider_name: str, credentials: Dict[str, Any]) -> bool:
        """Connect to a specific provider"""
        provider = self.get_provider(provider_name)
        if provider and provider.connect(credentials):
            self.active_provider = provider_name
            return True
        return False

    def get_active_provider(self) -> Optional[CloudStorageProvider]:
        """Get the currently active provider"""
        if self.active_provider:
            return self.providers.get(self.active_provider)
        return None

    def upload_company_export(self, local_file_path: str, company_name: str,
                             expires_in_days: int = 30,
                             progress_callback: Callable = None) -> Dict[str, Any]:
        """Upload a company export file to cloud storage"""
        provider = self.get_active_provider()
        if not provider:
            return {'success': False, 'error': 'No active cloud provider'}

        try:
            # Generate remote path
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.basename(local_file_path)
            remote_path = f"/cashbook_exports/{company_name}/{timestamp}_{filename}"

            # Upload file
            upload_result = provider.upload_file(
                local_file_path,
                remote_path,
                progress_callback=progress_callback
            )

            if upload_result['success']:
                # Create share link
                share_link = provider.create_share_link(remote_path, expires_in_days)

                upload_result.update({
                    'share_link': share_link,
                    'expires_in_days': expires_in_days,
                    'company_name': company_name
                })

            return upload_result

        except Exception as e:
            return {'success': False, 'error': str(e)}

    def save_settings(self):
        """Save cloud storage settings"""
        try:
            settings = {
                'active_provider': self.active_provider,
                'last_updated': datetime.now().isoformat()
            }

            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=2)

        except Exception as e:
            logger.error(f"Error saving cloud settings: {e}")

    def load_settings(self):
        """Load cloud storage settings from JSON file or settings.db"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    settings = json.load(f)
                    self.active_provider = settings.get('active_provider')
            else:
                # Fall back to settings.db (admin panel saves here)
                try:
                    from model.application_settings import SettingsManager
                    provider = SettingsManager().get('cloud_provider', 'none')
                    if provider and provider != 'none':
                        self.active_provider = provider
                except Exception:
                    pass

        except Exception as e:
            logger.error(f"Error loading cloud settings: {e}")

    def get_connection_status(self) -> Dict[str, Any]:
        """Get connection status for all providers"""
        status = {}
        for name, provider in self.providers.items():
            status[name] = {
                'connected': provider.is_connected(),
                'active': name == self.active_provider
            }
        return status

    def test_dropbox_connection(self, app_key: str, app_secret: str, access_token: str) -> bool:
        """Test Dropbox connection with credentials"""
        try:
            credentials = {
                'app_key': app_key,
                'app_secret': app_secret,
                'access_token': access_token
            }
            provider = DropboxProvider()
            return provider.connect(credentials)
        except Exception:
            return False

    def test_google_drive_connection(self, client_id: str, client_secret: str,
                                     credentials_file: str) -> bool:
        """Test Google Drive connection with credentials"""
        try:
            credentials = {
                'client_id': client_id,
                'client_secret': client_secret,
                'credentials_file': credentials_file
            }
            provider = GoogleDriveProvider()
            return provider.connect(credentials)
        except Exception:
            return False

    def test_onedrive_connection(self, client_id: str, client_secret: str,
                                 tenant_id: str = 'common') -> bool:
        """Test OneDrive connection with credentials"""
        try:
            credentials = {
                'client_id': client_id,
                'client_secret': client_secret,
                'tenant_id': tenant_id
            }
            provider = OneDriveProvider()
            return provider.connect(credentials)
        except Exception:
            return False

    def test_s3_connection(self, access_key: str, secret_key: str,
                          bucket: str, region: str = 'us-east-1') -> bool:
        """Test AWS S3 connection with credentials"""
        try:
            credentials = {
                'access_key': access_key,
                'secret_key': secret_key,
                'bucket': bucket,
                'region': region
            }
            provider = AWSS3Provider()
            return provider.connect(credentials)
        except Exception:
            return False

    def get_available_providers(self) -> Dict[str, bool]:
        """Get available providers based on installed libraries"""
        return {
            'dropbox': DROPBOX_AVAILABLE,
            'gdrive': GOOGLE_DRIVE_AVAILABLE,
            'onedrive': ONEDRIVE_AVAILABLE,
            's3': AWS_S3_AVAILABLE
        }
