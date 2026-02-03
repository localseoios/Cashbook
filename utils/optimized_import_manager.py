"""
Optimized Import Manager
Coordinates all performance optimizations for transaction imports
"""

import os
import time
from tkinter import messagebox

from utils.performance_logger import logger, log_import_start, log_import_stage, log_import_complete
from utils.performance_indexes import add_performance_indexes
from utils.background_processor import background_processor, ProgressTracker
from utils.duplicate_detector import DuplicateDetector


class OptimizedImportManager:
    """
    Manages optimized import process with:
    - Performance logging
    - Background threading
    - Batch operations
    - Progress tracking
    """

    def __init__(self, db_path):
        self.db_path = db_path
        self.duplicate_detector = DuplicateDetector(db_path)
        self._indexes_initialized = False

    def ensure_performance_indexes(self):
        """Ensure performance indexes are created (run once)"""
        if self._indexes_initialized:
            return

        try:
            logger.import_logger.info("Checking performance indexes...")
            result = add_performance_indexes(self.db_path)

            if result['success']:
                logger.import_logger.info(
                    f"Performance indexes ready: {len(result['added'])} added"
                )
            else:
                logger.error_logger.warning(
                    f"Some indexes failed: {len(result['failed'])}"
                )

            self._indexes_initialized = True

        except Exception as e:
            logger.log_error(e, context="ensure_performance_indexes")
            # Don't fail import if index creation fails
            pass

    def check_duplicates_optimized(self, transactions, account_id, progress_callback=None):
        """
        Optimized duplicate detection with progress tracking

        Args:
            transactions: List of transaction dicts to check
            account_id: Account ID for scope
            progress_callback: Function to call with (current, total, stage)

        Returns:
            (clean_transactions, duplicate_report)
        """
        filename = f"import_{int(time.time())}"
        file_size = len(transactions) * 100  # Estimate
        row_count = len(transactions)

        # Log import start
        log_import_start(filename, file_size, row_count)

        try:
            # Ensure indexes exist
            self.ensure_performance_indexes()

            log_import_stage("duplicate_detection", "started", count=len(transactions))

            # Use optimized batch duplicate check
            clean_transactions, duplicate_report = \
                self.duplicate_detector.check_bulk_import_duplicates_optimized(
                    transactions,
                    account_id,
                    progress_callback=progress_callback
                )

            log_import_stage(
                "duplicate_detection",
                "completed",
                total=len(transactions),
                clean=len(clean_transactions),
                exact_dups=len(duplicate_report.get('exact_duplicates', [])),
                session_dups=len(duplicate_report.get('session_duplicates', []))
            )

            return clean_transactions, duplicate_report

        except Exception as e:
            logger.log_error(
                e,
                context="check_duplicates_optimized",
                transaction_count=len(transactions),
                account_id=account_id
            )
            raise

    def import_transactions_batch(self, transactions, account_id, transaction_manager,
                                  progress_callback=None):
        """
        Import transactions in optimized batches

        Args:
            transactions: List of transaction dicts
            account_id: Account ID
            transaction_manager: TransactionManager instance
            progress_callback: Progress function (current, total, stage)

        Returns:
            (imported_count, error_count)
        """
        log_import_stage("transaction_import", "started", count=len(transactions))

        imported_count = 0
        error_count = 0
        batch_size = 100

        try:
            import sqlite3

            # Process in batches for better performance
            for batch_start in range(0, len(transactions), batch_size):
                batch_end = min(batch_start + batch_size, len(transactions))
                batch = transactions[batch_start:batch_end]

                logger.import_logger.info(
                    f"Processing import batch {batch_start//batch_size + 1}: "
                    f"transactions {batch_start}-{batch_end}"
                )

                # Import batch
                for i, transaction in enumerate(batch):
                    try:
                        global_idx = batch_start + i

                        # Extract transaction data
                        normalized_date = transaction['date']
                        amount = transaction['amount']
                        description = transaction['description']
                        original_amount = transaction.get('original_amount', amount)

                        # Determine type
                        actual_type = "income" if original_amount > 0 else "expense"

                        # Generate import hash
                        import_hash = self.duplicate_detector.generate_transaction_hash(
                            normalized_date,
                            amount,
                            description,
                            account_id
                        )

                        # Add transaction
                        transaction_id = transaction_manager.add_transaction(
                            date=normalized_date,
                            amount=amount,
                            account_id=account_id,
                            description=description,
                            category_id=None,
                            type_name=actual_type,
                            import_hash=import_hash
                        )

                        if transaction_id:
                            imported_count += 1
                        else:
                            error_count += 1
                            logger.error_logger.error(
                                f"Failed to import transaction {global_idx}: No ID returned"
                            )

                        # Progress callback
                        if progress_callback and (global_idx + 1) % 10 == 0:
                            progress_callback(global_idx + 1, len(transactions), "importing")

                    except Exception as e:
                        error_count += 1
                        logger.log_error(
                            e,
                            context=f"import_transaction_{global_idx}",
                            transaction=transaction
                        )

                # Brief pause between batches to keep UI responsive
                time.sleep(0.01)

            log_import_stage(
                "transaction_import",
                "completed",
                imported=imported_count,
                errors=error_count
            )

            return imported_count, error_count

        except Exception as e:
            logger.log_error(
                e,
                context="import_transactions_batch",
                transaction_count=len(transactions)
            )
            return imported_count, error_count

    def run_import_with_progress(self, transactions, account_id, transaction_manager,
                                ui_progress_callback=None, on_complete=None):
        """
        Run complete import process with progress tracking

        Args:
            transactions: Transactions to import (after duplicate check)
            account_id: Account ID
            transaction_manager: TransactionManager
            ui_progress_callback: UI progress function
            on_complete: Callback when complete (imported_count, error_count, duration)
        """
        start_time = time.time()

        try:
            imported_count, error_count = self.import_transactions_batch(
                transactions,
                account_id,
                transaction_manager,
                progress_callback=ui_progress_callback
            )

            duration = time.time() - start_time

            log_import_complete(imported_count, len(transactions) - imported_count, duration)

            if on_complete:
                on_complete(imported_count, error_count, duration)

            return imported_count, error_count

        except Exception as e:
            duration = time.time() - start_time
            logger.log_error(
                e,
                context="run_import_with_progress",
                duration=duration
            )

            if on_complete:
                on_complete(0, len(transactions), duration)

            raise

    def get_log_file_path(self):
        """Get path to current import log file"""
        log_dir = "logs"
        if os.path.exists(log_dir):
            import_log = os.path.join(log_dir, "import_process.log")
            if os.path.exists(import_log):
                return os.path.abspath(import_log)
        return None


def get_import_manager(db_path):
    """Factory function to get import manager instance"""
    return OptimizedImportManager(db_path)
