#!/usr/bin/env python3
"""
Cloud Storage Integration - Production Implementation
Provides unified interface for multiple cloud storage providers with real API implementations
"""

import os
import json
import hashlib
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Callable
from abc import ABC, abstractmethod

# Import cloud provider libraries with fallback handling
try:
    import dropbox
    from dropbox.exceptions import AuthError, ApiError
    DROPBOX_AVAILABLE = True
except ImportError:
    DROPBOX_AVAILABLE = False

try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
    from googleapiclient.errors import HttpError
    GOOGLE_DRIVE_AVAILABLE = True
except ImportError:
    GOOGLE_DRIVE_AVAILABLE = False

try:
    import msal
    import requests as http_requests
    ONEDRIVE_AVAILABLE = True
except ImportError:
    ONEDRIVE_AVAILABLE = False

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
    from botocore.config import Config as BotoConfig
    AWS_S3_AVAILABLE = True
except ImportError:
    AWS_S3_AVAILABLE = False

# Setup logging
logging.basicConfig(level=logging.INFO)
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


class DropboxProvider(CloudStorageProvider):
    """Dropbox cloud storage provider with real API implementation"""

    def __init__(self):
        self.client = None
        self.access_token = None
        self._connected = False
        self.app_key = None
        self.app_secret = None
        self.account_info = None

    def connect(self, credentials: Dict[str, Any]) -> bool:
        """Connect to Dropbox using access token"""
        if not DROPBOX_AVAILABLE:
            logger.error("Dropbox library not available. Install with: pip install dropbox")
            return False

        try:
            self.access_token = credentials.get('access_token')
            self.app_key = credentials.get('app_key')
            self.app_secret = credentials.get('app_secret')

            if not self.access_token:
                logger.error("Dropbox access token not provided")
                return False

            # Create Dropbox client
            self.client = dropbox.Dropbox(self.access_token)

            # Test connection by getting account info
            self.account_info = self.client.users_get_current_account()
            logger.info(f"Connected to Dropbox account: {self.account_info.email}")

            self._connected = True
            return True

        except AuthError as e:
            logger.error(f"Dropbox authentication error: {e}")
            return False
        except Exception as e:
            logger.error(f"Dropbox connection error: {e}")
            return False

    def upload_file(self, local_path: str, remote_path: str, **kwargs) -> Dict[str, Any]:
        """Upload file to Dropbox with chunked upload for large files"""
        if not self.is_connected():
            return {'success': False, 'error': 'Not connected to Dropbox'}

        try:
            file_size = os.path.getsize(local_path)
            progress_callback = kwargs.get('progress_callback')

            # For large files (>150MB), use upload session
            CHUNK_SIZE = 4 * 1024 * 1024  # 4MB chunks

            if file_size <= 150 * 1024 * 1024:  # 150MB
                # Simple upload for smaller files
                with open(local_path, 'rb') as f:
                    file_data = f.read()

                if progress_callback:
                    progress_callback(0, file_size)

                result = self.client.files_upload(
                    file_data,
                    remote_path,
                    mode=dropbox.files.WriteMode.overwrite,
                    autorename=True
                )

                if progress_callback:
                    progress_callback(file_size, file_size)

            else:
                # Upload session for large files
                with open(local_path, 'rb') as f:
                    session_start_result = self.client.files_upload_session_start(
                        f.read(CHUNK_SIZE)
                    )
                    cursor = dropbox.files.UploadSessionCursor(
                        session_id=session_start_result.session_id,
                        offset=f.tell()
                    )

                    if progress_callback:
                        progress_callback(cursor.offset, file_size)

                    while f.tell() < file_size:
                        if (file_size - f.tell()) <= CHUNK_SIZE:
                            commit = dropbox.files.CommitInfo(
                                path=remote_path,
                                mode=dropbox.files.WriteMode.overwrite,
                                autorename=True
                            )
                            result = self.client.files_upload_session_finish(
                                f.read(CHUNK_SIZE), cursor, commit
                            )
                        else:
                            self.client.files_upload_session_append_v2(
                                f.read(CHUNK_SIZE), cursor
                            )
                            cursor.offset = f.tell()

                        if progress_callback:
                            progress_callback(cursor.offset, file_size)

            logger.info(f"Successfully uploaded {local_path} to Dropbox: {remote_path}")

            return {
                'success': True,
                'remote_path': remote_path,
                'file_size': file_size,
                'upload_date': datetime.now().isoformat(),
                'provider': 'dropbox',
                'file_id': result.id if hasattr(result, 'id') else None
            }

        except ApiError as e:
            logger.error(f"Dropbox API error: {e}")
            return {'success': False, 'error': f'Dropbox API error: {str(e)}'}
        except Exception as e:
            logger.error(f"Dropbox upload error: {e}")
            return {'success': False, 'error': str(e)}

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """Download file from Dropbox"""
        if not self.is_connected():
            return False

        try:
            self.client.files_download_to_file(local_path, remote_path)
            logger.info(f"Successfully downloaded {remote_path} to {local_path}")
            return True

        except ApiError as e:
            logger.error(f"Dropbox download API error: {e}")
            return False
        except Exception as e:
            logger.error(f"Dropbox download error: {e}")
            return False

    def create_share_link(self, remote_path: str, expires_in_days: int = 30) -> str:
        """Create shareable link for Dropbox file"""
        if not self.is_connected():
            return ""

        try:
            expiry_date = datetime.now() + timedelta(days=expires_in_days)

            settings = dropbox.sharing.SharedLinkSettings(
                requested_visibility=dropbox.sharing.RequestedVisibility.public,
                expires=expiry_date
            )

            shared_link = self.client.sharing_create_shared_link_with_settings(
                remote_path, settings
            )

            logger.info(f"Created share link for {remote_path}, expires: {expiry_date}")
            return shared_link.url

        except ApiError as e:
            if e.error.is_shared_link_already_exists():
                try:
                    links = self.client.sharing_list_shared_links(path=remote_path)
                    if links.links:
                        return links.links[0].url
                except Exception:
                    pass
            logger.error(f"Dropbox share link error: {e}")
            return ""
        except Exception as e:
            logger.error(f"Dropbox share link error: {e}")
            return ""

    def list_files(self, folder_path: str = "/") -> List[Dict[str, Any]]:
        """List files in Dropbox folder"""
        if not self.is_connected():
            return []

        try:
            if folder_path == "/":
                folder_path = ""

            result = self.client.files_list_folder(folder_path)
            files = []

            for entry in result.entries:
                if isinstance(entry, dropbox.files.FileMetadata):
                    files.append({
                        'name': entry.name,
                        'path': entry.path_lower,
                        'size': entry.size,
                        'modified': entry.client_modified.isoformat() if entry.client_modified else None,
                        'type': 'file',
                        'id': entry.id
                    })
                elif isinstance(entry, dropbox.files.FolderMetadata):
                    files.append({
                        'name': entry.name,
                        'path': entry.path_lower,
                        'type': 'folder',
                        'id': entry.id
                    })

            return files

        except ApiError as e:
            logger.error(f"Dropbox list files error: {e}")
            return []
        except Exception as e:
            logger.error(f"Dropbox list files error: {e}")
            return []

    def delete_file(self, remote_path: str) -> bool:
        """Delete file from Dropbox"""
        if not self.is_connected():
            return False

        try:
            self.client.files_delete_v2(remote_path)
            logger.info(f"Successfully deleted {remote_path} from Dropbox")
            return True

        except ApiError as e:
            logger.error(f"Dropbox delete API error: {e}")
            return False
        except Exception as e:
            logger.error(f"Dropbox delete error: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if connected to Dropbox"""
        return self._connected and self.client is not None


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


class AWSS3Provider(CloudStorageProvider):
    """AWS S3 cloud storage provider"""

    def __init__(self):
        self.client = None
        self.bucket_name = None
        self._connected = False
        self.region = 'us-east-1'

    def connect(self, credentials: Dict[str, Any]) -> bool:
        """Connect to AWS S3"""
        if not AWS_S3_AVAILABLE:
            logger.error("AWS S3 libraries not available. Install with: pip install boto3")
            return False

        try:
            access_key = credentials.get('access_key', '')
            secret_key = credentials.get('secret_key', '')
            self.bucket_name = credentials.get('bucket', '')
            self.region = credentials.get('region', 'us-east-1')

            if not all([access_key, secret_key, self.bucket_name]):
                logger.error("AWS S3 credentials incomplete")
                return False

            # Create S3 client
            config = BotoConfig(
                region_name=self.region,
                signature_version='s3v4',
                retries={'max_attempts': 3, 'mode': 'standard'}
            )

            self.client = boto3.client(
                's3',
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                config=config
            )

            # Test connection by listing bucket
            self.client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Connected to AWS S3 bucket: {self.bucket_name}")

            self._connected = True
            return True

        except ClientError as e:
            logger.error(f"AWS S3 connection error: {e}")
            return False
        except Exception as e:
            logger.error(f"AWS S3 connection error: {e}")
            return False

    def upload_file(self, local_path: str, remote_path: str, **kwargs) -> Dict[str, Any]:
        """Upload file to AWS S3"""
        if not self.is_connected():
            return {'success': False, 'error': 'Not connected to AWS S3'}

        try:
            file_size = os.path.getsize(local_path)
            progress_callback = kwargs.get('progress_callback')

            # Remove leading slash from remote path
            s3_key = remote_path.lstrip('/')

            # Upload with progress callback
            if progress_callback:
                class ProgressCallback:
                    def __init__(self, callback, total):
                        self.callback = callback
                        self.total = total
                        self.uploaded = 0

                    def __call__(self, bytes_amount):
                        self.uploaded += bytes_amount
                        self.callback(self.uploaded, self.total)

                callback = ProgressCallback(progress_callback, file_size)
                self.client.upload_file(
                    local_path,
                    self.bucket_name,
                    s3_key,
                    Callback=callback
                )
            else:
                self.client.upload_file(local_path, self.bucket_name, s3_key)

            logger.info(f"Successfully uploaded to S3: {s3_key}")

            return {
                'success': True,
                'remote_path': s3_key,
                'file_size': file_size,
                'upload_date': datetime.now().isoformat(),
                'provider': 's3',
                'bucket': self.bucket_name,
                's3_uri': f"s3://{self.bucket_name}/{s3_key}"
            }

        except ClientError as e:
            logger.error(f"AWS S3 upload error: {e}")
            return {'success': False, 'error': str(e)}
        except Exception as e:
            logger.error(f"AWS S3 upload error: {e}")
            return {'success': False, 'error': str(e)}

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """Download file from AWS S3"""
        if not self.is_connected():
            return False

        try:
            s3_key = remote_path.lstrip('/')
            self.client.download_file(self.bucket_name, s3_key, local_path)
            logger.info(f"Downloaded from S3 to {local_path}")
            return True

        except Exception as e:
            logger.error(f"AWS S3 download error: {e}")
            return False

    def create_share_link(self, remote_path: str, expires_in_days: int = 30) -> str:
        """Create presigned URL for S3 file"""
        if not self.is_connected():
            return ""

        try:
            s3_key = remote_path.lstrip('/')
            url = self.client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': s3_key},
                ExpiresIn=expires_in_days * 24 * 60 * 60  # Convert to seconds
            )
            logger.info(f"Created presigned URL for {s3_key}")
            return url

        except Exception as e:
            logger.error(f"AWS S3 presigned URL error: {e}")
            return ""

    def list_files(self, folder_path: str = "/") -> List[Dict[str, Any]]:
        """List files in S3 bucket/folder"""
        if not self.is_connected():
            return []

        try:
            prefix = folder_path.strip('/') + '/' if folder_path and folder_path != '/' else ''

            response = self.client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )

            files = []
            for item in response.get('Contents', []):
                files.append({
                    'name': os.path.basename(item['Key']),
                    'path': '/' + item['Key'],
                    'size': item['Size'],
                    'modified': item['LastModified'].isoformat(),
                    'type': 'file',
                    'etag': item.get('ETag', '').strip('"')
                })

            return files

        except Exception as e:
            logger.error(f"AWS S3 list files error: {e}")
            return []

    def delete_file(self, remote_path: str) -> bool:
        """Delete file from AWS S3"""
        if not self.is_connected():
            return False

        try:
            s3_key = remote_path.lstrip('/')
            self.client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            logger.info(f"Deleted from S3: {s3_key}")
            return True

        except Exception as e:
            logger.error(f"AWS S3 delete error: {e}")
            return False

    def is_connected(self) -> bool:
        """Check if connected to AWS S3"""
        return self._connected and self.client is not None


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
