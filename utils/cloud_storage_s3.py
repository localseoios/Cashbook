"""
Cloud Storage - AWS S3 Provider Implementation
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, List

from utils.cloud_storage_base import CloudStorageProvider

# Import AWS S3 libraries with fallback handling
try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
    from botocore.config import Config as BotoConfig
    AWS_S3_AVAILABLE = True
except ImportError:
    AWS_S3_AVAILABLE = False

# Setup logging
logger = logging.getLogger(__name__)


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
