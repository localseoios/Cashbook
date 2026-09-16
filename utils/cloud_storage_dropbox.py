"""
Cloud Storage - Dropbox Provider Implementation
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List

from utils.cloud_storage_base import CloudStorageProvider

# Import Dropbox library with fallback handling
try:
    import dropbox
    from dropbox.exceptions import AuthError, ApiError
    DROPBOX_AVAILABLE = True
except ImportError:
    DROPBOX_AVAILABLE = False

# Setup logging
logger = logging.getLogger(__name__)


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

            # No requested_visibility: let Dropbox apply the account/team's
            # own default link-sharing policy instead of forcing the link
            # public, which would expose company data to anyone who gets
            # the URL regardless of the account's own sharing settings.
            settings = dropbox.sharing.SharedLinkSettings(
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
