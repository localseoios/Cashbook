"""
Service Manager for managing global services like auto-categorization.
Provides a centralized way to access services across the application.
"""

from model.auto_categorization_service import AutoCategorizationService
from view.categorization_suggestion_dialog import CategorizationSuggestionDialog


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
        
        try:
            # Show the categorization suggestion dialog
            dialog = CategorizationSuggestionDialog(
                parent=self._main_window,
                suggestion_data=suggestion_data,
                auto_categorization_service=self.get_auto_categorization_service()
            )
            
            result = dialog.show()
            
            if result and result.get('action') == 'applied':
                # Notify about successful categorization
                self._notify_categorization_applied(result)
                
        except Exception as e:
            print(f"Error showing categorization suggestion: {str(e)}")
    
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
