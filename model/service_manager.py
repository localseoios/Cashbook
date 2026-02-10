"""
Service Manager for managing global services like auto-categorization.
Provides a centralized way to access services across the application.
"""

from model.auto_categorization_service import AutoCategorizationService
# NOTE: CategorizationSuggestionDialog is lazy-imported to avoid PyInstaller issues


class ServiceManager:
    """
    Singleton service manager for managing application-wide services.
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
            self._suggestion_queue = []  # Queue for pending suggestions
    
    def initialize(self, db_path, main_window=None):
        """Initialize the service manager with database path and main window"""
        self._db_path = db_path
        self._main_window = main_window
        
        # Initialize auto-categorization service
        if 'auto_categorization' not in self._services:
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

        # CRITICAL: If dialog is already open, queue this suggestion for later
        if self._dialog_open:
            print(f"Dialog already open, queueing suggestion (queue size: {len(self._suggestion_queue)})")
            self._suggestion_queue.append(suggestion_data)
            return

        # Mark dialog as being prepared
        self._dialog_open = True

        # PERFORMANCE OPTIMIZATION: Show progress dialog first, then prepare data
        # This gives user immediate feedback instead of frozen UI
        try:
            from view.processing_dialog import ProcessingDialog

            # Show lightweight progress dialog
            progress_dialog = ProcessingDialog(
                self._main_window,
                title="Smart Categorization",
                message="Finding similar transactions..."
            )

            # Schedule dialog creation after a short delay to let UI update
            self._main_window.after(50, lambda: self._create_categorization_dialog_async(
                suggestion_data, progress_dialog
            ))

        except Exception as e:
            print(f"ERROR showing processing dialog: {e}")
            # Fallback to synchronous dialog
            self._create_categorization_dialog_sync(suggestion_data)

    def _create_categorization_dialog_async(self, suggestion_data, progress_dialog):
        """Create categorization dialog asynchronously after progress dialog shown"""
        import time  # For performance profiling
        start_time = time.time()
        progress_closed = False  # Track if progress dialog is closed

        try:
            progress_dialog.update_status("Preparing categorization dialog...")

            # Lazy import to avoid PyInstaller issues
            from view.categorization_suggestion_dialog import CategorizationSuggestionDialog

            print(f"DEBUG: Creating dialog for suggestion...")
            dialog_start = time.time()

            # Close progress dialog BEFORE creating heavy dialog
            progress_dialog.close()
            progress_closed = True  # Mark as closed

            # Show the categorization suggestion dialog
            dialog = CategorizationSuggestionDialog(
                parent=self._main_window,
                suggestion_data=suggestion_data,
                auto_categorization_service=self.get_auto_categorization_service()
            )

            dialog_created = time.time()
            print(f"PERFORMANCE: Dialog creation took {(dialog_created - dialog_start):.3f} seconds")

            # If dialog is None, it means singleton blocked it (shouldn't happen with our flag check)
            if dialog is None:
                print("WARNING: Dialog creation returned None despite flag check")
                self._dialog_open = False
                return

            print("DEBUG: Showing dialog (will block until closed)...")
            result = dialog.show()
            print(f"DEBUG: Dialog closed with result: {result}")

            if result and result.get('action') == 'applied':
                # Notify about successful categorization
                self._notify_categorization_applied(result)

        except Exception as e:
            print(f"ERROR showing categorization suggestion: {str(e)}")
            import traceback
            traceback.print_exc()
            # Close progress dialog ONLY if not already closed
            if not progress_closed:
                try:
                    progress_dialog.close()
                    progress_closed = True
                except Exception as close_error:
                    print(f"Note: Could not close progress dialog: {close_error}")
        finally:
            # Always reset flag, even if error occurs
            self._dialog_open = False

            # Process next suggestion in queue if any
            self._process_next_suggestion()

    def _create_categorization_dialog_sync(self, suggestion_data):
        """Fallback: Create dialog synchronously (old behavior)"""
        try:
            # Lazy import to avoid PyInstaller issues
            from view.categorization_suggestion_dialog import CategorizationSuggestionDialog

            print(f"DEBUG: Creating dialog for suggestion (sync mode)...")

            # Show the categorization suggestion dialog
            dialog = CategorizationSuggestionDialog(
                parent=self._main_window,
                suggestion_data=suggestion_data,
                auto_categorization_service=self.get_auto_categorization_service()
            )

            if dialog is None:
                print("WARNING: Dialog creation returned None")
                return

            result = dialog.show()
            print(f"DEBUG: Dialog closed with result: {result}")

            if result and result.get('action') == 'applied':
                self._notify_categorization_applied(result)

        except Exception as e:
            print(f"ERROR in sync dialog: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            self._dialog_open = False
            self._process_next_suggestion()
    
    def _process_next_suggestion(self):
        """Process the next suggestion in queue"""
        if self._suggestion_queue:
            print(f"DEBUG: Processing next suggestion from queue (remaining: {len(self._suggestion_queue)})")
            # Get next suggestion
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
            print(f"Error notifying categorization: {str(e)}")
    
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
