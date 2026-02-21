"""
Cloud Storage - Google Drive Provider Implementation
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

from utils.cloud_storage_base import CloudStorageProvider

# Import Google Drive libraries with fallback handling
try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
    from googleapiclient.errors import HttpError
    GOOGLE_DRIVE_AVAILABLE = True
except ImportError:
    GOOGLE_DRIVE_AVAILABLE = False

# Setup logging
logger = logging.getLogger(__name__)


class GoogleDriveProvider(CloudStorageProvider):
    """Google Drive cloud storage provider with real API implementation"""

    SCOPES = ['https://www.googleapis.com/auth/drive.file']

    def __init__(self):
        self.service = None
        self.credentials = None
        self._connected = False
        self.root_folder_id = None

    def connect(self, credentials: Dict[str, Any]) -> bool:
        """Connect to Google Drive using credentials"""
        if not GOOGLE_DRIVE_AVAILABLE:
            logger.error("Google Drive libraries not available. Install with: pip install google-auth google-auth-oauthlib google-api-python-client")
            return False

        try:
            creds = None
            credentials_file = credentials.get('credentials_file', '')
            token_file = credentials.get('token_file', 'gdrive_token.json')

            # Try to load existing token from secure storage first, then file
            from utils.credential_manager import get_credential, store_credential
            stored_token = get_credential("gdrive", "oauth_token")
            if stored_token:
                import json as _json
                creds = Credentials.from_authorized_user_info(_json.loads(stored_token), self.SCOPES)
            elif os.path.exists(token_file):
                creds = Credentials.from_authorized_user_file(token_file, self.SCOPES)

            # If no valid credentials, try to authenticate
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                elif credentials_file and os.path.exists(credentials_file):
                    from google_auth_oauthlib.flow import InstalledAppFlow
                    flow = InstalledAppFlow.from_client_secrets_file(
                        credentials_file, self.SCOPES
                    )
                    creds = flow.run_local_server(port=0)

                # Save the credentials securely
                if creds:
                    store_credential("gdrive", "oauth_token", creds.to_json())
                    # Remove plaintext token file if it exists
                    if os.path.exists(token_file):
                        try:
                            os.remove(token_file)
                        except Exception:
                            pass
                else:
                    logger.error("No valid credentials for Google Drive")
                    return False

            # Build the service
            self.service = build('drive', 'v3', credentials=creds)
            self.credentials = creds

            # Test connection
            about = self.service.about().get(fields="user").execute()
            logger.info(f"Connected to Google Drive: {about['user']['emailAddress']}")

            self._connected = True
            return True

        except Exception as e:
            logger.error(f"Google Drive connection error: {e}")
            return False

    def upload_file(self, local_path: str, remote_path: str, **kwargs) -> Dict[str, Any]:
        """Upload file to Google Drive"""
        if not self.is_connected():
            return {'success': False, 'error': 'Not connected to Google Drive'}

        try:
            file_name = os.path.basename(remote_path)
            file_size = os.path.getsize(local_path)
            progress_callback = kwargs.get('progress_callback')

            # Create folder structure if needed
            folder_id = self._get_or_create_folder(os.path.dirname(remote_path))

            # Prepare file metadata
            file_metadata = {'name': file_name}
            if folder_id:
                file_metadata['parents'] = [folder_id]

            # Upload file
            media = MediaFileUpload(local_path, resumable=True)
            request = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, size, webViewLink'
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status and progress_callback:
                    progress_callback(int(status.progress() * file_size), file_size)

            logger.info(f"Successfully uploaded to Google Drive: {response['name']}")

            return {
                'success': True,
                'remote_path': remote_path,
                'file_size': file_size,
                'upload_date': datetime.now().isoformat(),
                'provider': 'gdrive',
                'file_id': response['id'],
                'web_link': response.get('webViewLink', '')
            }

        except HttpError as e:
            logger.error(f"Google Drive API error: {e}")
            return {'success': False, 'error': f'Google Drive API error: {str(e)}'}
        except Exception as e:
            logger.error(f"Google Drive upload error: {e}")
            return {'success': False, 'error': str(e)}

    def _get_or_create_folder(self, folder_path: str) -> Optional[str]:
        """Get or create a folder hierarchy in Google Drive"""
        if not folder_path or folder_path == '/':
            return None

        parts = folder_path.strip('/').split('/')
        parent_id = None

        for part in parts:
            if not part:
                continue

            # Search for existing folder
            query = f"name='{part}' and mimeType='application/vnd.google-apps.folder'"
            if parent_id:
                query += f" and '{parent_id}' in parents"
            query += " and trashed=false"

            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name)'
            ).execute()

            files = results.get('files', [])

            if files:
                parent_id = files[0]['id']
            else:
                # Create folder
                file_metadata = {
                    'name': part,
                    'mimeType': 'application/vnd.google-apps.folder'
                }
                if parent_id:
                    file_metadata['parents'] = [parent_id]

                folder = self.service.files().create(
                    body=file_metadata,
                    fields='id'
                ).execute()
                parent_id = folder['id']

        return parent_id

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """Download file from Google Drive"""
        if not self.is_connected():
            return False

        try:
            import io

            # Find file by path
            file_id = self._find_file_by_path(remote_path)
            if not file_id:
                logger.error(f"File not found: {remote_path}")
                return False

            request = self.service.files().get_media(fileId=file_id)
            fh = io.BytesIO()
            downloader = MediaIoBaseDownload(fh, request)

            done = False
            while done is False:
                status, done = downloader.next_chunk()

            with open(local_path, 'wb') as f:
                f.write(fh.getvalue())

            logger.info(f"Successfully downloaded from Google Drive to {local_path}")
            return True

        except Exception as e:
            logger.error(f"Google Drive download error: {e}")
            return False

    def _find_file_by_path(self, file_path: str) -> Optional[str]:
        """Find a file by its path"""
        parts = file_path.strip('/').split('/')
        parent_id = None

        for i, part in enumerate(parts):
            is_file = (i == len(parts) - 1)

            query = f"name='{part}'"
            if parent_id:
                query += f" and '{parent_id}' in parents"
            query += " and trashed=false"

            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name, mimeType)'
            ).execute()

            files = results.get('files', [])
            if not files:
                return None

            if is_file:
                return files[0]['id']
            else:
                parent_id = files[0]['id']

        return parent_id

    def create_share_link(self, remote_path: str, expires_in_days: int = 30) -> str:
        """Create shareable link for Google Drive file"""
        if not self.is_connected():
            return ""

        try:
            file_id = self._find_file_by_path(remote_path)
            if not file_id:
                logger.error(f"File not found for sharing: {remote_path}")
                return ""

            # Create permission for anyone with the link
            permission = {
                'type': 'anyone',
                'role': 'reader'
            }

            self.service.permissions().create(
                fileId=file_id,
                body=permission
            ).execute()

            # Get the web view link
            file = self.service.files().get(
                fileId=file_id,
                fields='webViewLink'
            ).execute()

            share_link = file.get('webViewLink', '')
            logger.info(f"Created share link for {remote_path}")
            return share_link

        except Exception as e:
            logger.error(f"Google Drive share link error: {e}")
            return ""

    def list_files(self, folder_path: str = "/") -> List[Dict[str, Any]]:
        """List files in Google Drive folder"""
        if not self.is_connected():
            return []

        try:
            folder_id = None
            if folder_path and folder_path != '/':
                folder_id = self._find_file_by_path(folder_path)

            query = "trashed=false"
            if folder_id:
                query = f"'{folder_id}' in parents and " + query

            results = self.service.files().list(
                q=query,
                spaces='drive',
                fields='files(id, name, size, modifiedTime, mimeType)'
            ).execute()

            files = []
            for item in results.get('files', []):
                file_type = 'folder' if item['mimeType'] == 'application/vnd.google-apps.folder' else 'file'
                files.append({
                    'name': item['name'],
                    'path': f"{folder_path}/{item['name']}".replace('//', '/'),
                    'size': int(item.get('size', 0)),
                    'modified': item.get('modifiedTime'),
                    'type': file_type,
                    'id': item['id']
                })

            return files

        except Exception as e:
            logger.error(f"Google Drive list files error: {e}")
            return []

    def delete_file(self, remote_path: str) -> bool:
        """Delete file from Google Drive"""
        if not self.is_connected():
            return False

        try:
            file_id = self._find_file_by_path(remote_path)
            if not file_id:
                logger.error(f"File not found for deletion: {remote_path}")
                return False

            self.service.files().delete(fileId=file_id).execute()
            logger.info(f"Successfully deleted from Google Drive: {remote_path}")
            return True

        except Exception as e:
            logger.error(f"Google Drive delete error: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if connected to Google Drive"""
        return self._connected and self.service is not None
