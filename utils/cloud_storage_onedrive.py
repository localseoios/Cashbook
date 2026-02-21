"""
Cloud Storage - OneDrive Provider Implementation
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Callable

from utils.cloud_storage_base import CloudStorageProvider

# Import OneDrive libraries with fallback handling
try:
    import msal
    import requests as http_requests
    ONEDRIVE_AVAILABLE = True
except ImportError:
    ONEDRIVE_AVAILABLE = False

# Setup logging
logger = logging.getLogger(__name__)


class OneDriveProvider(CloudStorageProvider):
    """Microsoft OneDrive cloud storage provider"""

    GRAPH_API_ENDPOINT = 'https://graph.microsoft.com/v1.0'

    def __init__(self):
        self.access_token = None
        self._connected = False
        self.client_id = None
        self.client_secret = None

    def connect(self, credentials: Dict[str, Any]) -> bool:
        """Connect to OneDrive using OAuth"""
        if not ONEDRIVE_AVAILABLE:
            logger.error("OneDrive libraries not available. Install with: pip install msal requests")
            return False

        try:
            self.client_id = credentials.get('client_id', '')
            self.client_secret = credentials.get('client_secret', '')
            tenant_id = credentials.get('tenant_id', 'common')

            if not self.client_id:
                logger.error("OneDrive client ID not provided")
                return False

            # Create MSAL application
            authority = f"https://login.microsoftonline.com/{tenant_id}"
            app = msal.ConfidentialClientApplication(
                self.client_id,
                authority=authority,
                client_credential=self.client_secret
            )

            # Get token
            scopes = ['https://graph.microsoft.com/.default']
            result = app.acquire_token_for_client(scopes=scopes)

            if 'access_token' in result:
                self.access_token = result['access_token']
                self._connected = True
                logger.info("Connected to OneDrive")
                return True
            else:
                logger.error(f"OneDrive auth error: {result.get('error_description', 'Unknown error')}")
                return False

        except Exception as e:
            logger.error(f"OneDrive connection error: {e}")
            return False

    def _get_headers(self) -> Dict[str, str]:
        """Get authorization headers"""
        return {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }

    def upload_file(self, local_path: str, remote_path: str, **kwargs) -> Dict[str, Any]:
        """Upload file to OneDrive"""
        if not self.is_connected():
            return {'success': False, 'error': 'Not connected to OneDrive'}

        try:
            file_size = os.path.getsize(local_path)
            progress_callback = kwargs.get('progress_callback')

            # For small files (< 4MB), use simple upload
            if file_size < 4 * 1024 * 1024:
                with open(local_path, 'rb') as f:
                    content = f.read()

                url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root:{remote_path}:/content"
                headers = {'Authorization': f'Bearer {self.access_token}'}

                response = http_requests.put(url, headers=headers, data=content)

                if response.status_code in [200, 201]:
                    result = response.json()
                    if progress_callback:
                        progress_callback(file_size, file_size)

                    return {
                        'success': True,
                        'remote_path': remote_path,
                        'file_size': file_size,
                        'upload_date': datetime.now().isoformat(),
                        'provider': 'onedrive',
                        'file_id': result.get('id'),
                        'web_url': result.get('webUrl', '')
                    }
                else:
                    return {'success': False, 'error': response.text}

            else:
                # Large file upload session
                return self._upload_large_file(local_path, remote_path, file_size, progress_callback)

        except Exception as e:
            logger.error(f"OneDrive upload error: {e}")
            return {'success': False, 'error': str(e)}

    def _upload_large_file(self, local_path: str, remote_path: str,
                          file_size: int, progress_callback: Callable = None) -> Dict[str, Any]:
        """Upload large file using upload session"""
        try:
            # Create upload session
            url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root:{remote_path}:/createUploadSession"
            response = http_requests.post(url, headers=self._get_headers(), json={})

            if response.status_code != 200:
                return {'success': False, 'error': 'Failed to create upload session'}

            upload_url = response.json()['uploadUrl']

            # Upload in chunks
            chunk_size = 10 * 1024 * 1024  # 10MB chunks
            with open(local_path, 'rb') as f:
                uploaded = 0
                while uploaded < file_size:
                    chunk = f.read(chunk_size)
                    chunk_end = min(uploaded + len(chunk), file_size)

                    headers = {
                        'Content-Length': str(len(chunk)),
                        'Content-Range': f'bytes {uploaded}-{chunk_end - 1}/{file_size}'
                    }

                    response = http_requests.put(upload_url, headers=headers, data=chunk)
                    uploaded = chunk_end

                    if progress_callback:
                        progress_callback(uploaded, file_size)

                    if response.status_code in [200, 201]:
                        result = response.json()
                        return {
                            'success': True,
                            'remote_path': remote_path,
                            'file_size': file_size,
                            'upload_date': datetime.now().isoformat(),
                            'provider': 'onedrive',
                            'file_id': result.get('id'),
                            'web_url': result.get('webUrl', '')
                        }

            return {'success': False, 'error': 'Upload incomplete'}

        except Exception as e:
            logger.error(f"OneDrive large file upload error: {e}")
            return {'success': False, 'error': str(e)}

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """Download file from OneDrive"""
        if not self.is_connected():
            return False

        try:
            url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root:{remote_path}:/content"
            response = http_requests.get(url, headers=self._get_headers(), stream=True)

            if response.status_code == 200:
                with open(local_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                logger.info(f"Downloaded from OneDrive to {local_path}")
                return True

            return False

        except Exception as e:
            logger.error(f"OneDrive download error: {e}")
            return False

    def create_share_link(self, remote_path: str, expires_in_days: int = 30) -> str:
        """Create shareable link for OneDrive file"""
        if not self.is_connected():
            return ""

        try:
            url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root:{remote_path}:/createLink"
            body = {
                'type': 'view',
                'scope': 'anonymous'
            }

            if expires_in_days:
                expiry = (datetime.now() + timedelta(days=expires_in_days)).isoformat() + 'Z'
                body['expirationDateTime'] = expiry

            response = http_requests.post(url, headers=self._get_headers(), json=body)

            if response.status_code in [200, 201]:
                result = response.json()
                return result.get('link', {}).get('webUrl', '')

            return ""

        except Exception as e:
            logger.error(f"OneDrive share link error: {e}")
            return ""

    def list_files(self, folder_path: str = "/") -> List[Dict[str, Any]]:
        """List files in OneDrive folder"""
        if not self.is_connected():
            return []

        try:
            if folder_path == "/" or not folder_path:
                url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root/children"
            else:
                url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root:{folder_path}:/children"

            response = http_requests.get(url, headers=self._get_headers())

            if response.status_code == 200:
                files = []
                for item in response.json().get('value', []):
                    files.append({
                        'name': item['name'],
                        'path': f"{folder_path}/{item['name']}".replace('//', '/'),
                        'size': item.get('size', 0),
                        'modified': item.get('lastModifiedDateTime'),
                        'type': 'folder' if 'folder' in item else 'file',
                        'id': item['id']
                    })
                return files

            return []

        except Exception as e:
            logger.error(f"OneDrive list files error: {e}")
            return []

    def delete_file(self, remote_path: str) -> bool:
        """Delete file from OneDrive"""
        if not self.is_connected():
            return False

        try:
            url = f"{self.GRAPH_API_ENDPOINT}/me/drive/root:{remote_path}"
            response = http_requests.delete(url, headers=self._get_headers())
            return response.status_code == 204

        except Exception as e:
            logger.error(f"OneDrive delete error: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if connected to OneDrive"""
        return self._connected and self.access_token is not None
