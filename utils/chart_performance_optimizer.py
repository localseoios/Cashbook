"""
Chart and Report Performance Optimizer
Adds missing indexes and provides optimized chart generation
"""

import time
from utils.db_utils import get_db_connection
from utils.performance_logger import logger


class ChartPerformanceOptimizer:
    """Optimizes chart and report performance with indexes and caching"""

    def __init__(self, db_path):
        self.db_path = db_path
        self._indexes_initialized = False

    def ensure_chart_indexes(self):
        """
        Add critical indexes for chart and report performance
        These indexes dramatically improve query speed for date/category/type filtering
        """
        if self._indexes_initialized:
            return

        indexes_to_create = [
            {
                'name': 'idx_transactions_date',
                'table': 'transactions',
                'columns': '(date)',
                'reason': 'Date filtering in all charts (10-100x faster)'
            },
            {
                'name': 'idx_transactions_category_id',
                'table': 'transactions',
                'columns': '(category_id)',
                'reason': 'Category grouping and filtering'
            },
            {
                'name': 'idx_transactions_account_id',
                'table': 'transactions',
                'columns': '(account_id)',
                'reason': 'Account filtering in balance/cashflow charts'
            },
            {
                'name': 'idx_transactions_type',
                'table': 'transactions',
                'columns': '(type)',
                'reason': 'Income/Expense type filtering'
            },
            {
                'name': 'idx_transactions_date_type',
                'table': 'transactions',
                'columns': '(date, type)',
                'reason': 'Composite index for monthly trends (date + type)'
            },
            {
                'name': 'idx_transactions_date_category_type',
                'table': 'transactions',
                'columns': '(date, category_id, type)',
                'reason': 'Composite index for category reports (date + category + type)'
            },
            {
                'name': 'idx_categories_gst_percentage',
                'table': 'categories',
                'columns': '(gst_percentage)',
                'reason': 'GST summary chart filtering'
            }
        ]

        created_count = 0
        failed_count = 0

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                for index_def in indexes_to_create:
                    try:
                        cursor.execute(f"""
                            SELECT name FROM sqlite_master
                            WHERE type='index' AND name='{index_def['name']}'
                        """)

                        if cursor.fetchone():
                            logger.db_logger.debug(f"Chart index already exists: {index_def['name']}")
                            continue

                        create_sql = f"""
                            CREATE INDEX IF NOT EXISTS {index_def['name']}
                            ON {index_def['table']} {index_def['columns']}
                        """

                        logger.db_logger.info(f"Creating chart index: {index_def['name']} - {index_def['reason']}")
                        start_time = time.time()

                        cursor.execute(create_sql)

                        duration = time.time() - start_time
                        logger.performance_logger.info(
                            f"Index {index_def['name']} created in {duration:.2f}s"
                        )

                        created_count += 1

                    except Exception as e:
                        logger.error_logger.error(f"Failed to create index {index_def['name']}: {e}")
                        failed_count += 1

                conn.commit()

                logger.db_logger.info("Running ANALYZE to update query planner statistics...")
                cursor.execute("ANALYZE")
                conn.commit()

                logger.performance_logger.info(
                    f"Chart indexes complete: {created_count} created, {failed_count} failed"
                )

                self._indexes_initialized = True

            return {
                'success': failed_count == 0,
                'created': created_count,
                'failed': failed_count
            }

        except Exception as e:
            logger.log_error(e, context="ensure_chart_indexes", db_path=self.db_path)
            return {
                'success': False,
                'error': str(e),
                'created': created_count,
                'failed': failed_count
            }

    def optimize_chart_query(self, query, params):
        """
        Log and optimize chart queries

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            (query, params) - potentially optimized
        """
        start_time = time.time()

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                logger.db_logger.debug(f"Chart query: {query[:100]}...")

                cursor.execute(query, params)
                results = cursor.fetchall()

                duration = time.time() - start_time

                logger.performance_logger.info(
                    f"Chart query executed: {duration:.3f}s | {len(results)} rows"
                )

                if duration > 1.0:
                    logger.performance_logger.warning(
                        f"Slow chart query detected: {duration:.2f}s | "
                        f"Query: {query[:100]}..."
                    )

                return results

        except Exception as e:
            duration = time.time() - start_time
            logger.log_error(
                e,
                context="optimize_chart_query",
                query=query[:200],
                duration=duration
            )
            raise

    def get_transaction_count_estimate(self):
        """Get quick estimate of transaction count"""
        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                cursor.execute("SELECT COUNT(*) FROM transactions")
                return cursor.fetchone()[0]
        except Exception as e:
            logger.log_error(e, context="get_transaction_count_estimate")
            return 0

    def suggest_query_optimization(self, query):
        """
        Analyze query and suggest optimizations

        Returns:
            List of optimization suggestions
        """
        suggestions = []

        # Check for missing WHERE clause
        if 'WHERE' not in query.upper():
            suggestions.append("Add WHERE clause to filter results")

        # Check for missing LIMIT
        if 'LIMIT' not in query.upper() and 'GROUP BY' not in query.upper():
            suggestions.append("Consider adding LIMIT clause for large result sets")

        # Check for SELECT *
        if 'SELECT *' in query.upper():
            suggestions.append("SELECT specific columns instead of * for better performance")

        # Check for ORDER BY without index
        if 'ORDER BY' in query.upper() and 'date' in query.lower():
            if not self._indexes_initialized:
                suggestions.append("Create index on date column for ORDER BY optimization")

        return suggestions


def get_chart_optimizer(db_path):
    """Factory function to get optimizer instance"""
    return ChartPerformanceOptimizer(db_path)
