"""
Service Manager for managing global services like auto-categorization.
Provides a centralized way to access services across the application.
"""

import logging
import threading

logger = logging.getLogger(__name__)

from model.auto_categorization_service import AutoCategorizationService

# Use existing performance logger
from utils.performance_logger import logger as perf_logger


class ServiceManager:
    """
    Singleton service manager for managing application-wide services.

    Dialog factories are registered by the view layer via
    ``register_dialog_factory()`` so the model layer never imports
    view modules directly.
    """

    _instance = None
    _services = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ServiceManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self._services = {}
            self._db_path = None
            self._main_window = None
            self._dialog_open = False  # Prevent multiple dialogs
            self._dialog_lock = threading.Lock()
            self._suggestion_queue = []  # Queue for pending suggestions
            self._dialog_factories = {}  # View-registered dialog factories

    def register_dialog_factory(self, name, factory):
        """Register a dialog factory from the view layer.

        Parameters
        ----------
        name : str
            Key such as ``"processing"`` or ``"categorization_suggestion"``.
        factory : callable
            A callable that creates and returns a dialog instance.
        """
        self._dialog_factories[name] = factory

    def initialize(self, db_path, main_window=None):
        """Initialize the service manager with database path and main window"""
        old_db_path = self._db_path
        self._db_path = db_path
        self._main_window = main_window

        # Recreate service if db_path changed (company switch) or first init
        if 'auto_categorization' not in self._services or old_db_path != db_path:
            # Cleanup old service if exists
            old_service = self._services.get('auto_categorization')
            if old_service:
                old_service.suggestion_callbacks.clear()

            auto_service = AutoCategorizationService(db_path)
            auto_service.register_suggestion_callback(self._handle_categorization_suggestion)
            self._services['auto_categorization'] = auto_service
    
    def get_auto_categorization_service(self):
        """Get the auto-categorization service"""
        return self._services.get('auto_categorization')
    
    def set_main_window(self, main_window):
        """Set the main window reference for dialogs"""
        self._main_window = main_window
    
    def _handle_categorization_suggestion(self, suggestion_data):
        """Handle categorization suggestion callback"""
        if not self._main_window:
            return

        with self._dialog_lock:
            # CRITICAL: If dialog is already open, queue this suggestion for later
            if self._dialog_open:
                self._suggestion_queue.append(suggestion_data)
                return

            # Mark dialog as being prepared
            self._dialog_open = True

        # PERFORMANCE OPTIMIZATION: Show progress dialog first, then prepare data
        # This gives user immediate feedback instead of frozen UI
        processing_factory = self._dialog_factories.get("processing")
        if processing_factory:
            try:
                # Show lightweight progress dialog via registered factory
                progress_dialog = processing_factory(
                    self._main_window,
                    title="Smart Categorization",
                    message="Finding similar transactions..."
                )

                # Schedule dialog creation after a short delay to let UI update
                self._main_window.after(50, lambda: self._create_categorization_dialog_async(
                    suggestion_data, progress_dialog
                ))

            except Exception as e:
                perf_logger.log_error(e, context="ServiceManager._handle_categorization_suggestion")
                # Fallback to synchronous dialog
                self._create_categorization_dialog_sync(suggestion_data)
        else:
            # No processing dialog factory registered — use sync fallback
            self._create_categorization_dialog_sync(suggestion_data)

    def _create_categorization_dialog_async(self, suggestion_data, progress_dialog):
        """Create categorization dialog asynchronously after progress dialog shown"""
        progress_closed = False  # Track if progress dialog is closed

        try:
            progress_dialog.update_status("Preparing categorization dialog...")

            suggestion_factory = self._dialog_factories.get("categorization_suggestion")
            if not suggestion_factory:
                logger.warning("No categorization_suggestion dialog factory registered")
                return

            # Close progress dialog BEFORE creating heavy dialog
            progress_dialog.close()
            progress_closed = True  # Mark as closed

            # Show the categorization suggestion dialog via registered factory
            dialog = suggestion_factory(
                parent=self._main_window,
                suggestion_data=suggestion_data,
                auto_categorization_service=self.get_auto_categorization_service()
            )

            # If dialog is None, it means singleton blocked it
            if dialog is None:
                self._dialog_open = False
                return

            result = dialog.show()

            if result and result.get('action') == 'applied':
                # Notify about successful categorization
                self._notify_categorization_applied(result)

        except Exception as e:
            perf_logger.log_error(e, context="ServiceManager._create_categorization_dialog_async")
            # Close progress dialog ONLY if not already closed
            if not progress_closed:
                try:
                    progress_dialog.close()
                    progress_closed = True
                except Exception:
                    pass
        finally:
            # Always reset flag, even if error occurs
            with self._dialog_lock:
                self._dialog_open = False

            # Process next suggestion in queue if any
            self._process_next_suggestion()

    def _create_categorization_dialog_sync(self, suggestion_data):
        """Fallback: Create dialog synchronously (old behavior)"""
        try:
            suggestion_factory = self._dialog_factories.get("categorization_suggestion")
            if not suggestion_factory:
                logger.warning("No categorization_suggestion dialog factory registered")
                return

            logger.debug("Creating dialog for suggestion (sync mode)...")

            # Show the categorization suggestion dialog via registered factory
            dialog = suggestion_factory(
                parent=self._main_window,
                suggestion_data=suggestion_data,
                auto_categorization_service=self.get_auto_categorization_service()
            )

            if dialog is None:
                logger.warning("Dialog creation returned None")
                return

            result = dialog.show()
            logger.debug(f"Dialog closed with result: {result}")

            if result and result.get('action') == 'applied':
                self._notify_categorization_applied(result)

        except Exception as e:
            logger.exception(f"Error in sync dialog: {str(e)}")
        finally:
            with self._dialog_lock:
                self._dialog_open = False
            self._process_next_suggestion()
    
    def _process_next_suggestion(self):
        """Process the next suggestion in queue"""
        with self._dialog_lock:
            if not self._suggestion_queue:
                return
            # Cap queue to prevent dialog cascade after large imports
            if len(self._suggestion_queue) > 10:
                logger.warning(f"Suggestion queue too large ({len(self._suggestion_queue)}), trimming to 10")
                self._suggestion_queue = self._suggestion_queue[:10]
            logger.debug(f"Processing next suggestion from queue (remaining: {len(self._suggestion_queue)})")
            next_suggestion = self._suggestion_queue.pop(0)
        # Schedule it to run after a short delay to allow UI to update
        if self._main_window:
            self._main_window.after(100, lambda: self._handle_categorization_suggestion(next_suggestion))

    def _notify_categorization_applied(self, result):
        """Notify about successful categorization"""
        try:
            if hasattr(self._main_window, 'status_var'):
                count = result.get('selected_count', 0)
                category = result.get('category_name', 'Unknown')
                rule_created = result.get('rule_created', False)

                status_msg = f"Categorized {count} transaction{'s' if count != 1 else ''} as '{category}'"
                if rule_created:
                    status_msg += " and created automatic rule"

                self._main_window.status_var.set(status_msg)

            # Refresh transaction list if available
            if hasattr(self._main_window, 'load_transactions'):
                self._main_window.load_transactions()

            # Update summary if available
            if hasattr(self._main_window, 'update_summary'):
                self._main_window.update_summary()

        except Exception as e:
            logger.error(f"Error notifying categorization: {str(e)}")
    
    def enable_auto_categorization(self, enabled=True):
        """Enable or disable auto-categorization"""
        auto_service = self.get_auto_categorization_service()
        if auto_service:
            auto_service.enable_service(enabled)
    
    def is_auto_categorization_enabled(self):
        """Check if auto-categorization is enabled"""
        auto_service = self.get_auto_categorization_service()
        return auto_service.is_enabled if auto_service else False
    
    def get_auto_categorization_stats(self):
        """Get auto-categorization statistics"""
        auto_service = self.get_auto_categorization_service()
        return auto_service.get_statistics() if auto_service else {}
    
    def process_imported_transactions(self, transaction_ids, progress_callback=None):
        """Process imported transactions for batch auto-categorization"""
        auto_service = self.get_auto_categorization_service()
        if auto_service:
            auto_service.process_imported_transactions(transaction_ids, progress_callback)
    
    def setup_transaction_manager(self, transaction_manager):
        """Setup transaction manager with auto-categorization service"""
        auto_service = self.get_auto_categorization_service()
        if auto_service and transaction_manager:
            transaction_manager.set_auto_categorization_service(auto_service)


# Global service manager instance
service_manager = ServiceManager()


def get_service_manager():
    """Get the global service manager instance"""
    return service_manager


def initialize_services(db_path, main_window=None):
    """Initialize services with database path and main window"""
    service_manager.initialize(db_path, main_window)
    return service_manager


def setup_auto_categorization(transaction_manager, main_window=None):
    """Setup auto-categorization for a transaction manager"""
    if main_window:
        service_manager.set_main_window(main_window)
    service_manager.setup_transaction_manager(transaction_manager)
