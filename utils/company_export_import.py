#!/usr/bin/env python3
"""
Company Export/Import System
Enables complete company data transfer between users for collaboration
"""

import logging
import os
import json
import sqlite3
import zipfile
import hashlib
import tempfile
from datetime import datetime
from typing import Dict, List, Any, Optional
from version_info import VersionInfo

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


def _safe_extractall(zipf: zipfile.ZipFile, dest_dir: str):
    """Extract a ZIP file, rejecting any member whose path would resolve
    outside dest_dir (Zip Slip / path traversal). The import file comes
    from another user, so it's untrusted input."""
    dest_root = os.path.realpath(dest_dir)
    for member in zipf.namelist():
        member_path = os.path.realpath(os.path.join(dest_dir, member))
        if member_path != dest_root and not member_path.startswith(dest_root + os.sep):
            raise ValueError(f"Unsafe path in import archive: {member}")
    zipf.extractall(dest_dir)


class CompanyExportImport:
    """
    Handles complete company data export and import for collaboration
    """
    
    # All company database tables that need to be exported
    COMPANY_TABLES = [
        # Core business data
        'accounts', 'categories', 'transactions', 'metadata',
        
        # Advanced transaction features
        'split_transactions', 'split_transaction_lines',
        'journal_entries', 'journal_entry_lines',
        
        # Banking & import features
        'bank_format_templates', 'bank_import_sessions',
        'bank_statement_imports', 'bank_statement_transactions',
        'bank_reconciliation_sessions',
        
        # Bills & invoicing
        'bills', 'bill_reminders', 'invoices', 'invoice_items',
        'invoice_payments', 'invoice_templates', 'clients',
        
        # Reporting & analysis
        'custom_reports', 'report_templates',
        'budget_categories', 'budget_periods',
        
        # Reconciliation
        'reconciliation_matches',

        # Invoice settings
        'invoice_settings',

        # Multi-currency support
        'currencies', 'exchange_rates'
    ]
    
    def __init__(self, db_path: str):
        """Initialize with company database path"""
        self.db_path = db_path
        self.company_name = self._extract_company_name(db_path)
    
    def _extract_company_name(self, db_path: str) -> str:
        """Extract company name from database path"""
        filename = os.path.basename(db_path)
        return filename.replace('.db', '').replace('_', ' ').title()
    
    def export_company(self, export_path: str) -> Dict[str, Any]:
        """
        Export complete company data to a ZIP file
        
        Args:
            export_path: Path where to save the export file
            
        Returns:
            Dict with export results and metadata
        """
        try:
            # Create export metadata using centralized version info
            export_metadata = VersionInfo.get_export_metadata()
            export_metadata.update({
                'company_name': self.company_name,
                'total_tables': 0,
                'total_records': 0,
                'data_integrity_hash': '',
                'table_info': {}
            })
            
            # Create temporary directory for export data
            with tempfile.TemporaryDirectory() as temp_dir:
                # Export all table data
                all_data = {}
                total_records = 0

                with get_db_connection(self.db_path, row_factory=True) as (conn, _cursor):
                    for table_name in self.COMPANY_TABLES:
                        table_data = self._export_table(conn, table_name)
                        if table_data is not None:
                            all_data[table_name] = table_data
                            record_count = len(table_data)
                            total_records += record_count

                            export_metadata['table_info'][table_name] = {
                                'record_count': record_count,
                                'exported': True
                            }
                        else:
                            export_metadata['table_info'][table_name] = {
                                'record_count': 0,
                                'exported': False,
                                'reason': 'Table does not exist'
                            }
                
                # Update metadata
                export_metadata['total_tables'] = len([t for t in export_metadata['table_info'].values() if t['exported']])
                export_metadata['total_records'] = total_records
                
                # Calculate data integrity hash
                data_json = json.dumps(all_data, sort_keys=True, default=str)
                export_metadata['data_integrity_hash'] = hashlib.sha256(data_json.encode()).hexdigest()
                
                # Save data to JSON file
                data_file = os.path.join(temp_dir, 'company_data.json')
                with open(data_file, 'w', encoding='utf-8') as f:
                    json.dump(all_data, f, indent=2, default=str, ensure_ascii=False)
                
                # Save metadata
                metadata_file = os.path.join(temp_dir, 'export_metadata.json')
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(export_metadata, f, indent=2, default=str, ensure_ascii=False)
                
                # Create ZIP file
                with zipfile.ZipFile(export_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    zipf.write(data_file, 'company_data.json')
                    zipf.write(metadata_file, 'export_metadata.json')
                    
                    # Add README with instructions
                    readme_content = self._generate_export_readme(export_metadata)
                    zipf.writestr('README.txt', readme_content)
            
            return {
                'success': True,
                'export_path': export_path,
                'metadata': export_metadata,
                'message': f'Successfully exported {self.company_name} with {total_records} records'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'Failed to export {self.company_name}: {str(e)}'
            }
    
    def _export_table(self, conn: sqlite3.Connection, table_name: str) -> Optional[List[Dict]]:
        """Export data from a single table"""
        try:
            cursor = conn.cursor()
            
            # Check if table exists
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name=?
            """, (table_name,))
            
            if not cursor.fetchone():
                return None
            
            # Get all data from table
            cursor.execute(f"SELECT * FROM {table_name}")
            rows = cursor.fetchall()
            
            # Convert to list of dictionaries
            return [dict(row) for row in rows]
            
        except sqlite3.Error as e:
            logger.error(f"Error exporting table {table_name}: {e}")
            return None
    
    def _generate_export_readme(self, metadata: Dict) -> str:
        """Generate README content for export file"""
        app_info = VersionInfo.get_app_info()
        return f"""{app_info['title'].upper()} COMPANY EXPORT FILE
============================

Company: {metadata['company_name']}
Export Date: {metadata['export_date']}
Export Version: {metadata['format_version']}
Application Version: {metadata['version']}

EXPORT SUMMARY:
- Total Tables: {metadata['total_tables']}
- Total Records: {metadata['total_records']}
- Data Integrity Hash: {metadata['data_integrity_hash']}

CONTENTS:
- company_data.json: Complete company database in JSON format
- export_metadata.json: Export metadata and table information
- README.txt: This file

IMPORT INSTRUCTIONS:
1. Open Cashbook application
2. Go to Import/Export section
3. Select "Import Company"
4. Choose this ZIP file
5. Follow the import wizard

IMPORTANT NOTES:
- This file contains complete company data including all transactions, accounts, categories, bills, invoices, and settings
- Import will create a new company with all data preserved
- No data loss should occur during import process
- Verify data integrity after import using the provided hash

For support, contact your system administrator.
"""

    def import_company(self, import_file_path: str, new_company_name: str = None) -> Dict[str, Any]:
        """
        Import complete company data from export file

        Args:
            import_file_path: Path to the export ZIP file
            new_company_name: Optional new name for the imported company

        Returns:
            Dict with import results and metadata
        """
        try:
            # Validate import file
            if not os.path.exists(import_file_path):
                return {
                    'success': False,
                    'error': 'Import file not found',
                    'message': f'File {import_file_path} does not exist'
                }

            # Extract and validate ZIP file
            with tempfile.TemporaryDirectory() as temp_dir:
                with zipfile.ZipFile(import_file_path, 'r') as zipf:
                    _safe_extractall(zipf, temp_dir)

                # Load metadata
                metadata_file = os.path.join(temp_dir, 'export_metadata.json')
                if not os.path.exists(metadata_file):
                    return {
                        'success': False,
                        'error': 'Invalid export file',
                        'message': 'Export metadata not found in file'
                    }

                with open(metadata_file, 'r', encoding='utf-8') as f:
                    export_metadata = json.load(f)

                # Load company data
                data_file = os.path.join(temp_dir, 'company_data.json')
                if not os.path.exists(data_file):
                    return {
                        'success': False,
                        'error': 'Invalid export file',
                        'message': 'Company data not found in file'
                    }

                with open(data_file, 'r', encoding='utf-8') as f:
                    company_data = json.load(f)

                # Verify data integrity
                data_json = json.dumps(company_data, sort_keys=True, default=str)
                calculated_hash = hashlib.sha256(data_json.encode()).hexdigest()

                if calculated_hash != export_metadata.get('data_integrity_hash'):
                    return {
                        'success': False,
                        'error': 'Data integrity check failed',
                        'message': 'Import file may be corrupted or tampered with'
                    }

                # Determine company name
                import_company_name = new_company_name or export_metadata['company_name']

                # Create new company database
                new_db_path = self._create_company_database(import_company_name)

                # Import all data
                import_results = self._import_all_data(new_db_path, company_data, export_metadata)

                return {
                    'success': True,
                    'company_name': import_company_name,
                    'db_path': new_db_path,
                    'import_results': import_results,
                    'original_metadata': export_metadata,
                    'message': f'Successfully imported {import_company_name} with {import_results["total_imported"]} records'
                }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f'Failed to import company: {str(e)}'
            }

    def _create_company_database(self, company_name: str) -> str:
        """Create a new company database with proper structure"""
        from model.database import Database

        # Initialize database with all tables
        db = Database()
        db_path = db.init_company_db(company_name)

        return db_path

    def _import_all_data(self, db_path: str, company_data: Dict, metadata: Dict) -> Dict[str, Any]:
        """Import all company data into the new database"""
        import_results = {
            'total_imported': 0,
            'tables_imported': 0,
            'tables_skipped': 0,
            'errors': [],
            'table_results': {}
        }

        try:
            with get_db_connection(db_path) as (conn, cursor):
                conn.execute("PRAGMA foreign_keys = OFF")  # Disable during import

                # Import data in dependency order to handle foreign keys
                import_order = self._get_import_order()

                for table_name in import_order:
                    if table_name in company_data and company_data[table_name]:
                        result = self._import_table_data(conn, table_name, company_data[table_name])
                        import_results['table_results'][table_name] = result

                        if result['success']:
                            import_results['total_imported'] += result['records_imported']
                            import_results['tables_imported'] += 1
                        else:
                            import_results['tables_skipped'] += 1
                            import_results['errors'].append(f"{table_name}: {result['error']}")
                    else:
                        import_results['table_results'][table_name] = {
                            'success': True,
                            'records_imported': 0,
                            'message': 'No data to import'
                        }

                conn.execute("PRAGMA foreign_keys = ON")  # Re-enable foreign keys
                conn.commit()

        except Exception as e:
            import_results['errors'].append(f"Import failed: {str(e)}")

        return import_results

    def _get_import_order(self) -> List[str]:
        """Get table import order to handle foreign key dependencies"""
        # Import in dependency order: parent tables first, then child tables
        return [
            # Core tables (no dependencies)
            'metadata', 'currencies', 'categories', 'accounts',

            # Tables with basic dependencies
            'clients', 'bank_format_templates', 'invoice_templates',
            'budget_categories', 'budget_periods',

            # Transaction-related tables
            'transactions', 'split_transactions', 'split_transaction_lines',
            'journal_entries', 'journal_entry_lines',

            # Banking and import tables
            'bank_import_sessions', 'bank_statement_imports',
            'bank_statement_transactions', 'bank_reconciliation_sessions',
            'reconciliation_matches',

            # Bills and invoicing
            'bills', 'bill_reminders', 'invoices', 'invoice_items',
            'invoice_payments', 'invoice_settings',

            # Reporting tables
            'custom_reports', 'report_templates', 'exchange_rates'
        ]

    def _import_table_data(self, conn: sqlite3.Connection, table_name: str, table_data: List[Dict]) -> Dict[str, Any]:
        """Import data for a single table"""
        try:
            cursor = conn.cursor()

            # Check if table exists
            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name=?
            """, (table_name,))

            if not cursor.fetchone():
                return {
                    'success': False,
                    'records_imported': 0,
                    'error': f'Table {table_name} does not exist in target database'
                }

            if not table_data:
                return {
                    'success': True,
                    'records_imported': 0,
                    'message': 'No data to import'
                }

            # Get table columns
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns_info = cursor.fetchall()
            available_columns = [col[1] for col in columns_info]

            # Prepare data for import
            records_imported = 0
            for record in table_data:
                # Filter record to only include available columns
                filtered_record = {k: v for k, v in record.items() if k in available_columns}

                if filtered_record:
                    # Build INSERT statement
                    columns = list(filtered_record.keys())
                    placeholders = ['?' for _ in columns]
                    values = list(filtered_record.values())

                    insert_sql = f"""
                        INSERT OR REPLACE INTO {table_name}
                        ({', '.join(columns)})
                        VALUES ({', '.join(placeholders)})
                    """

                    cursor.execute(insert_sql, values)
                    records_imported += 1

            return {
                'success': True,
                'records_imported': records_imported,
                'message': f'Successfully imported {records_imported} records'
            }

        except sqlite3.Error as e:
            return {
                'success': False,
                'records_imported': 0,
                'error': f'Database error: {str(e)}'
            }
        except Exception as e:
            return {
                'success': False,
                'records_imported': 0,
                'error': f'Unexpected error: {str(e)}'
            }

    def validate_export_file(self, file_path: str) -> Dict[str, Any]:
        """Validate an export file without importing it"""
        try:
            if not os.path.exists(file_path):
                return {
                    'valid': False,
                    'error': 'File not found'
                }

            with zipfile.ZipFile(file_path, 'r') as zipf:
                file_list = zipf.namelist()

                # Check required files
                required_files = ['company_data.json', 'export_metadata.json']
                missing_files = [f for f in required_files if f not in file_list]

                if missing_files:
                    return {
                        'valid': False,
                        'error': f'Missing required files: {", ".join(missing_files)}'
                    }

                # Load and validate metadata
                with zipf.open('export_metadata.json') as f:
                    metadata = json.load(f)

                # Load and validate data integrity
                with zipf.open('company_data.json') as f:
                    company_data = json.load(f)

                # Verify data integrity hash
                data_json = json.dumps(company_data, sort_keys=True, default=str)
                calculated_hash = hashlib.sha256(data_json.encode()).hexdigest()

                if calculated_hash != metadata.get('data_integrity_hash'):
                    return {
                        'valid': False,
                        'error': 'Data integrity check failed'
                    }

                return {
                    'valid': True,
                    'metadata': metadata,
                    'message': f'Valid export file for {metadata["company_name"]}'
                }

        except Exception as e:
            return {
                'valid': False,
                'error': f'Validation error: {str(e)}'
            }
