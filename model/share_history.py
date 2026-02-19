#!/usr/bin/env python3
"""
Share History Model - Tracks all company data sharing activities
Provides audit trail for cloud uploads, exports, and shared links
"""

import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from model.base_model import BaseModel


class ShareHistory(BaseModel):
    """
    Model for tracking share history with comprehensive audit trail

    Features:
    - Track cloud uploads with share links
    - Track direct exports
    - Track cloud backups
    - Manage link expiration and revocation
    - Audit trail for compliance
    """

    # Share method types
    METHOD_CLOUD_UPLOAD = 'cloud_upload'
    METHOD_DIRECT_EXPORT = 'direct_export'
    METHOD_CLOUD_BACKUP = 'cloud_backup'
    METHOD_EMAIL_SHARE = 'email_share'

    # Share status
    STATUS_ACTIVE = 'active'
    STATUS_EXPIRED = 'expired'
    STATUS_REVOKED = 'revoked'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'

    # Cloud providers
    PROVIDER_DROPBOX = 'dropbox'
    PROVIDER_GDRIVE = 'gdrive'
    PROVIDER_ONEDRIVE = 'onedrive'
    PROVIDER_S3 = 's3'
    PROVIDER_LOCAL = 'local'

    def __init__(self, db_path: str):
        super().__init__(db_path)
        self._table_name = "share_history"
        self._create_tables()

    def table_name(self):
        return self._table_name

    def fields(self):
        return [
            'id', 'company_name', 'share_method', 'provider', 'status',
            'file_name', 'file_size', 'file_path', 'remote_path',
            'share_link', 'password_protected', 'expires_at',
            'recipient_email', 'recipient_name', 'notes',
            'records_count', 'tables_count', 'data_hash',
            'created_by', 'created_at', 'revoked_by', 'revoked_at',
            'download_count', 'last_accessed_at'
        ]

    def primary_key(self):
        return 'id'

    def _create_tables(self):
        """Create share history and related tables"""
        # Main share history table
        share_history_query = '''
        CREATE TABLE IF NOT EXISTS share_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            share_method TEXT NOT NULL,
            provider TEXT DEFAULT 'local',
            status TEXT NOT NULL DEFAULT 'active',
            file_name TEXT,
            file_size INTEGER DEFAULT 0,
            file_path TEXT,
            remote_path TEXT,
            share_link TEXT,
            password_protected BOOLEAN DEFAULT 0,
            password_hash TEXT,
            expires_at TIMESTAMP,
            recipient_email TEXT,
            recipient_name TEXT,
            notes TEXT,
            records_count INTEGER DEFAULT 0,
            tables_count INTEGER DEFAULT 0,
            data_hash TEXT,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            revoked_by TEXT,
            revoked_at TIMESTAMP,
            download_count INTEGER DEFAULT 0,
            last_accessed_at TIMESTAMP
        )
        '''
        self.execute_query(share_history_query)

        # Share access log for tracking downloads/views
        access_log_query = '''
        CREATE TABLE IF NOT EXISTS share_access_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            share_id INTEGER NOT NULL,
            access_type TEXT NOT NULL,
            ip_address TEXT,
            user_agent TEXT,
            accessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            success BOOLEAN DEFAULT 1,
            FOREIGN KEY (share_id) REFERENCES share_history (id) ON DELETE CASCADE
        )
        '''
        self.execute_query(access_log_query)

        # Cloud backup schedule table
        backup_schedule_query = '''
        CREATE TABLE IF NOT EXISTS cloud_backup_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            provider TEXT NOT NULL,
            frequency TEXT NOT NULL DEFAULT 'daily',
            enabled BOOLEAN DEFAULT 1,
            last_backup_at TIMESTAMP,
            next_backup_at TIMESTAMP,
            retention_days INTEGER DEFAULT 30,
            created_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (company_name, provider)
        )
        '''
        self.execute_query(backup_schedule_query)

        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_share_history_company ON share_history (company_name)",
            "CREATE INDEX IF NOT EXISTS idx_share_history_status ON share_history (status)",
            "CREATE INDEX IF NOT EXISTS idx_share_history_created ON share_history (created_at)",
            "CREATE INDEX IF NOT EXISTS idx_share_access_log_share ON share_access_log (share_id)",
            "CREATE INDEX IF NOT EXISTS idx_backup_schedule_company ON cloud_backup_schedule (company_name)"
        ]
        for idx in indexes:
            try:
                self.execute_query(idx)
            except Exception:
                pass

    def create_share_record(self, company_name: str, share_method: str,
                           provider: str = 'local', file_name: str = None,
                           file_size: int = 0, file_path: str = None,
                           remote_path: str = None, share_link: str = None,
                           password_protected: bool = False, password_hash: str = None,
                           expires_in_days: int = None, recipient_email: str = None,
                           recipient_name: str = None, notes: str = None,
                           records_count: int = 0, tables_count: int = 0,
                           data_hash: str = None, created_by: str = None) -> int:
        """
        Create a new share history record

        Returns:
            int: The ID of the created record
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Calculate expiration date
            expires_at = None
            if expires_in_days:
                expires_at = (datetime.now() + timedelta(days=expires_in_days)).isoformat()

            cursor.execute('''
                INSERT INTO share_history (
                    company_name, share_method, provider, status,
                    file_name, file_size, file_path, remote_path,
                    share_link, password_protected, password_hash, expires_at,
                    recipient_email, recipient_name, notes,
                    records_count, tables_count, data_hash,
                    created_by, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                company_name, share_method, provider, self.STATUS_ACTIVE,
                file_name, file_size, file_path, remote_path,
                share_link, password_protected, password_hash, expires_at,
                recipient_email, recipient_name, notes,
                records_count, tables_count, data_hash,
                created_by, datetime.now().isoformat()
            ))

            share_id = cursor.lastrowid
            conn.commit()

            return share_id

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error creating share record: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_share_history(self, company_name: str = None,
                         limit: int = 100, offset: int = 0,
                         status: str = None, method: str = None) -> List[Dict[str, Any]]:
        """
        Get share history with optional filtering

        Args:
            company_name: Filter by company name
            limit: Maximum records to return
            offset: Number of records to skip
            status: Filter by status
            method: Filter by share method

        Returns:
            List of share history records
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            query = '''
                SELECT id, company_name, share_method, provider, status,
                       file_name, file_size, file_path, remote_path,
                       share_link, password_protected, expires_at,
                       recipient_email, recipient_name, notes,
                       records_count, tables_count, data_hash,
                       created_by, created_at, revoked_by, revoked_at,
                       download_count, last_accessed_at
                FROM share_history
                WHERE 1=1
            '''
            params = []

            if company_name:
                query += " AND company_name = ?"
                params.append(company_name)

            if status:
                query += " AND status = ?"
                params.append(status)

            if method:
                query += " AND share_method = ?"
                params.append(method)

            query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)

            records = []
            for row in cursor.fetchall():
                # Check if expired
                current_status = row[4]
                expires_at = row[11]

                if current_status == self.STATUS_ACTIVE and expires_at:
                    try:
                        expiry_date = datetime.fromisoformat(expires_at)
                        if datetime.now() > expiry_date:
                            current_status = self.STATUS_EXPIRED
                            # Update status in database
                            self._update_status(row[0], self.STATUS_EXPIRED)
                    except Exception:
                        pass

                records.append({
                    'id': row[0],
                    'company_name': row[1],
                    'share_method': row[2],
                    'provider': row[3],
                    'status': current_status,
                    'file_name': row[5],
                    'file_size': row[6],
                    'file_path': row[7],
                    'remote_path': row[8],
                    'share_link': row[9],
                    'password_protected': bool(row[10]),
                    'expires_at': row[11],
                    'recipient_email': row[12],
                    'recipient_name': row[13],
                    'notes': row[14],
                    'records_count': row[15],
                    'tables_count': row[16],
                    'data_hash': row[17],
                    'created_by': row[18],
                    'created_at': row[19],
                    'revoked_by': row[20],
                    'revoked_at': row[21],
                    'download_count': row[22],
                    'last_accessed_at': row[23]
                })

            return records

        except sqlite3.Error as e:
            raise Exception(f"Error getting share history: {str(e)}")
        finally:
            if conn:
                conn.close()

    def _update_status(self, share_id: int, status: str):
        """Update share status (internal method)"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE share_history SET status = ? WHERE id = ?",
                (status, share_id)
            )
            conn.commit()
        except Exception:
            pass
        finally:
            if conn:
                conn.close()

    def revoke_share(self, share_id: int, revoked_by: str = None) -> bool:
        """
        Revoke access to a shared file

        Args:
            share_id: ID of the share to revoke
            revoked_by: User who revoked the share

        Returns:
            bool: True if successful
        """
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                UPDATE share_history
                SET status = ?, revoked_by = ?, revoked_at = ?
                WHERE id = ? AND status = ?
            ''', (self.STATUS_REVOKED, revoked_by, datetime.now().isoformat(),
                  share_id, self.STATUS_ACTIVE))

            success = cursor.rowcount > 0
            conn.commit()

            return success

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error revoking share: {str(e)}")
        finally:
            if conn:
                conn.close()

    def log_access(self, share_id: int, access_type: str = 'view',
                   ip_address: str = None, user_agent: str = None,
                   success: bool = True) -> int:
        """Log an access attempt to a shared file"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                INSERT INTO share_access_log (share_id, access_type, ip_address,
                                             user_agent, accessed_at, success)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (share_id, access_type, ip_address, user_agent,
                  datetime.now().isoformat(), success))

            log_id = cursor.lastrowid

            # Update download count and last accessed
            if success and access_type == 'download':
                cursor.execute('''
                    UPDATE share_history
                    SET download_count = download_count + 1,
                        last_accessed_at = ?
                    WHERE id = ?
                ''', (datetime.now().isoformat(), share_id))

            conn.commit()
            return log_id

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error logging access: {str(e)}")
        finally:
            if conn:
                conn.close()

    def get_access_log(self, share_id: int) -> List[Dict[str, Any]]:
        """Get access log for a specific share"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT id, share_id, access_type, ip_address,
                       user_agent, accessed_at, success
                FROM share_access_log
                WHERE share_id = ?
                ORDER BY accessed_at DESC
            ''', (share_id,))

            logs = []
            for row in cursor.fetchall():
                logs.append({
                    'id': row[0],
                    'share_id': row[1],
                    'access_type': row[2],
                    'ip_address': row[3],
                    'user_agent': row[4],
                    'accessed_at': row[5],
                    'success': bool(row[6])
                })

            return logs

        except sqlite3.Error as e:
            raise Exception(f"Error getting access log: {str(e)}")
        finally:
            if conn:
                conn.close()

    # Backup Schedule Methods

    def get_backup_schedule(self, company_name: str, provider: str = None) -> Optional[Dict[str, Any]]:
        """Get backup schedule for a company"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            if provider:
                cursor.execute('''
                    SELECT id, company_name, provider, frequency, enabled,
                           last_backup_at, next_backup_at, retention_days,
                           created_by, created_at, updated_at
                    FROM cloud_backup_schedule
                    WHERE company_name = ? AND provider = ?
                ''', (company_name, provider))
            else:
                cursor.execute('''
                    SELECT id, company_name, provider, frequency, enabled,
                           last_backup_at, next_backup_at, retention_days,
                           created_by, created_at, updated_at
                    FROM cloud_backup_schedule
                    WHERE company_name = ? AND enabled = 1
                    ORDER BY created_at DESC
                    LIMIT 1
                ''', (company_name,))

            row = cursor.fetchone()
            if row:
                return {
                    'id': row[0],
                    'company_name': row[1],
                    'provider': row[2],
                    'frequency': row[3],
                    'enabled': bool(row[4]),
                    'last_backup_at': row[5],
                    'next_backup_at': row[6],
                    'retention_days': row[7],
                    'created_by': row[8],
                    'created_at': row[9],
                    'updated_at': row[10]
                }
            return None

        except sqlite3.Error as e:
            raise Exception(f"Error getting backup schedule: {str(e)}")
        finally:
            if conn:
                conn.close()

    def set_backup_schedule(self, company_name: str, provider: str,
                           frequency: str = 'daily', enabled: bool = True,
                           retention_days: int = 30, created_by: str = None) -> int:
        """Set or update backup schedule"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Calculate next backup time
            next_backup = self._calculate_next_backup(frequency)

            cursor.execute('''
                INSERT INTO cloud_backup_schedule (
                    company_name, provider, frequency, enabled,
                    next_backup_at, retention_days, created_by,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (company_name, provider) DO UPDATE SET
                    frequency = excluded.frequency,
                    enabled = excluded.enabled,
                    next_backup_at = excluded.next_backup_at,
                    retention_days = excluded.retention_days,
                    updated_at = excluded.updated_at
            ''', (
                company_name, provider, frequency, enabled,
                next_backup, retention_days, created_by,
                datetime.now().isoformat(), datetime.now().isoformat()
            ))

            schedule_id = cursor.lastrowid
            conn.commit()

            return schedule_id

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error setting backup schedule: {str(e)}")
        finally:
            if conn:
                conn.close()

    def update_backup_completed(self, company_name: str, provider: str):
        """Mark backup as completed and set next backup time"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            # Get current frequency
            cursor.execute('''
                SELECT frequency FROM cloud_backup_schedule
                WHERE company_name = ? AND provider = ?
            ''', (company_name, provider))

            row = cursor.fetchone()
            if row:
                frequency = row[0]
                next_backup = self._calculate_next_backup(frequency)

                cursor.execute('''
                    UPDATE cloud_backup_schedule
                    SET last_backup_at = ?, next_backup_at = ?, updated_at = ?
                    WHERE company_name = ? AND provider = ?
                ''', (datetime.now().isoformat(), next_backup,
                      datetime.now().isoformat(), company_name, provider))

                conn.commit()

        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise Exception(f"Error updating backup: {str(e)}")
        finally:
            if conn:
                conn.close()

    def _calculate_next_backup(self, frequency: str) -> str:
        """Calculate next backup time based on frequency"""
        now = datetime.now()

        if frequency == 'daily':
            next_time = now + timedelta(days=1)
        elif frequency == 'weekly':
            next_time = now + timedelta(weeks=1)
        elif frequency == 'monthly':
            next_time = now + timedelta(days=30)
        else:
            next_time = now + timedelta(days=1)

        # Set to early morning
        next_time = next_time.replace(hour=2, minute=0, second=0, microsecond=0)

        return next_time.isoformat()

    def get_share_statistics(self, company_name: str = None) -> Dict[str, Any]:
        """Get sharing statistics"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()

            where_clause = ""
            params = []
            if company_name:
                where_clause = "WHERE company_name = ?"
                params = [company_name]

            # Total shares
            cursor.execute(f"SELECT COUNT(*) FROM share_history {where_clause}", params)
            total_shares = cursor.fetchone()[0]

            # Active shares
            cursor.execute(f'''
                SELECT COUNT(*) FROM share_history
                {where_clause + ' AND ' if where_clause else 'WHERE '}
                status = 'active'
            ''', params)
            active_shares = cursor.fetchone()[0]

            # By method
            cursor.execute(f'''
                SELECT share_method, COUNT(*) as count
                FROM share_history {where_clause}
                GROUP BY share_method
            ''', params)
            by_method = {row[0]: row[1] for row in cursor.fetchall()}

            # By provider
            cursor.execute(f'''
                SELECT provider, COUNT(*) as count
                FROM share_history {where_clause}
                GROUP BY provider
            ''', params)
            by_provider = {row[0]: row[1] for row in cursor.fetchall()}

            # Total downloads
            cursor.execute(f'''
                SELECT COALESCE(SUM(download_count), 0)
                FROM share_history {where_clause}
            ''', params)
            total_downloads = cursor.fetchone()[0]

            # Total data shared (bytes)
            cursor.execute(f'''
                SELECT COALESCE(SUM(file_size), 0)
                FROM share_history {where_clause}
            ''', params)
            total_bytes = cursor.fetchone()[0]

            return {
                'total_shares': total_shares,
                'active_shares': active_shares,
                'by_method': by_method,
                'by_provider': by_provider,
                'total_downloads': total_downloads,
                'total_bytes_shared': total_bytes,
                'total_mb_shared': round(total_bytes / (1024 * 1024), 2)
            }

        except sqlite3.Error as e:
            raise Exception(f"Error getting statistics: {str(e)}")
        finally:
            if conn:
                conn.close()
