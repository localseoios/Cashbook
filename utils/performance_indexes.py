"""
Performance Indexes for Import and Categorization Operations
Adds critical indexes to improve query performance
"""

from utils.db_utils import get_db_connection
from utils.performance_logger import logger


def add_performance_indexes(db_path):
    """
    Add performance-critical indexes to the database
    These indexes dramatically improve duplicate detection and similarity matching
    """
    indexes_added = []
    indexes_failed = []

    try:
        with get_db_connection(db_path) as (conn, cursor):
            # Index definitions with explanations
            indexes = [
                {
                    'name': 'idx_transactions_import_hash_account',
                    'table': 'transactions',
                    'columns': '(import_hash, account_id)',
                    'reason': 'Exact duplicate detection - speeds up hash lookups by 100x'
                },
                {
                    'name': 'idx_transactions_date_account',
                    'table': 'transactions',
                    'columns': '(date, account_id)',
                    'reason': 'Fuzzy duplicate detection - speeds up date range queries'
                },
                {
                    'name': 'idx_transactions_amount_account',
                    'table': 'transactions',
                    'columns': '(amount, account_id)',
                    'reason': 'Fuzzy duplicate detection - speeds up amount range queries'
                },
                {
                    'name': 'idx_transactions_category',
                    'table': 'transactions',
                    'columns': '(category_id)',
                    'reason': 'Categorization queries - speeds up category lookups'
                },
                {
                    'name': 'idx_transactions_description',
                    'table': 'transactions',
                    'columns': '(description)',
                    'reason': 'Similarity matching - partial text search optimization'
                },
                {
                    'name': 'idx_transactions_type',
                    'table': 'transactions',
                    'columns': '(type)',
                    'reason': 'Transaction type filtering'
                },
                {
                    'name': 'idx_transactions_date_category',
                    'table': 'transactions',
                    'columns': '(date, category_id)',
                    'reason': 'Report generation and category-based queries'
                },
                {
                    'name': 'idx_transactions_date_type_account',
                    'table': 'transactions',
                    'columns': '(date, type, account_id)',
                    'reason': 'Composite date, transaction type, and account filtering for financial reports'
                },
                {
                    'name': 'idx_categories_id_type_gst',
                    'table': 'categories',
                    'columns': '(id, type, gst_percentage)',
                    'reason': 'Composite category lookup with type and GST rate'
                }
            ]

            for index_def in indexes:
                try:
                    cursor.execute(f"""
                        SELECT name FROM sqlite_master
                        WHERE type='index' AND name='{index_def['name']}'
                    """)

                    if cursor.fetchone():
                        logger.db_logger.debug(f"Index already exists: {index_def['name']}")
                        continue

                    create_sql = f"""
                        CREATE INDEX IF NOT EXISTS {index_def['name']}
                        ON {index_def['table']} {index_def['columns']}
                    """

                    logger.db_logger.info(f"Creating index: {index_def['name']} - {index_def['reason']}")
                    cursor.execute(create_sql)

                    indexes_added.append({
                        'name': index_def['name'],
                        'reason': index_def['reason']
                    })

                except Exception as e:
                    logger.error_logger.error(f"Failed to create index {index_def['name']}: {e}")
                    indexes_failed.append({
                        'name': index_def['name'],
                        'error': str(e)
                    })

            conn.commit()

            logger.performance_logger.info(
                f"Index creation complete: {len(indexes_added)} added, "
                f"{len(indexes_failed)} failed"
            )

        return {
            'success': len(indexes_failed) == 0,
            'added': indexes_added,
            'failed': indexes_failed
        }

    except Exception as e:
        logger.log_error(e, context="add_performance_indexes", db_path=db_path)
        return {
            'success': False,
            'error': str(e),
            'added': indexes_added,
            'failed': indexes_failed
        }


def analyze_database_performance(db_path):
    """
    Analyze database and provide performance statistics
    """
    try:
        with get_db_connection(db_path) as (conn, cursor):
            stats = {
                'table_row_counts': {},
                'indexes': [],
                'database_size': 0
            }

            tables = ['transactions', 'accounts', 'categories']
            for table in tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    stats['table_row_counts'][table] = count
                except Exception:
                    stats['table_row_counts'][table] = 'N/A'

            cursor.execute("""
                SELECT name, tbl_name, sql
                FROM sqlite_master
                WHERE type='index'
            """)

            for row in cursor.fetchall():
                stats['indexes'].append({
                    'name': row[0],
                    'table': row[1],
                    'sql': row[2]
                })

            cursor.execute("PRAGMA page_count")
            page_count = cursor.fetchone()[0]

            cursor.execute("PRAGMA page_size")
            page_size = cursor.fetchone()[0]

            stats['database_size'] = page_count * page_size

            logger.performance_logger.info(
                f"Database stats: {stats['table_row_counts']['transactions']} transactions, "
                f"{len(stats['indexes'])} indexes, "
                f"{stats['database_size'] / (1024*1024):.2f} MB"
            )

        return stats

    except Exception as e:
        logger.log_error(e, context="analyze_database_performance", db_path=db_path)
        return {'error': str(e)}


def optimize_database(db_path):
    """
    Run VACUUM and ANALYZE to optimize database performance
    """
    try:
        with get_db_connection(db_path) as (conn, cursor):
            logger.db_logger.info("Running database optimization...")

            cursor.execute("ANALYZE")
            logger.db_logger.info("ANALYZE complete")

            cursor.execute("VACUUM")
            logger.db_logger.info("VACUUM complete")

            conn.commit()

            logger.performance_logger.info("Database optimization complete")
        return {'success': True}

    except Exception as e:
        logger.log_error(e, context="optimize_database", db_path=db_path)
        return {'success': False, 'error': str(e)}
