"""
Activity Logger for Cashbook Application

This module provides centralized activity logging for the admin dashboard
and integrates with the existing audit trail system.
"""

import logging
import os
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from model.audit_trail import AuditTrail

_logger = logging.getLogger(__name__)

class ActivityLogger:
    """Centralized activity logging for the Cashbook application."""
    
    def __init__(self, db_path: str = None):
        """
        Initialize activity logger.
        
        Args:
            db_path: Path to the database file. If None, uses default paths.
        """
        self.db_path = db_path
        self.audit_trail = None
        
        # Initialize audit trail if db_path is provided
        if db_path:
            self.audit_trail = AuditTrail(db_path)
    
    def log_user_activity(self, user_id: str, activity_type: str, description: str,
                         details: Dict = None, db_path: str = None):
        """
        Log user activity to the audit trail.

        Args:
            user_id: ID of the user performing the activity
            activity_type: Type of activity (LOGIN, LOGOUT, CREATE, UPDATE, DELETE, etc.)
            description: Human-readable description of the activity
            details: Additional details about the activity
            db_path: Database path (if different from default)
        """
        try:
            # Check if audit logging is enabled
            from model.application_settings import SettingsManager
            if not SettingsManager().is_audit_log_enabled():
                return
            # Use provided db_path or default
            target_db = db_path or self.db_path
            if not target_db:
                _logger.warning("Warning: No database path provided for activity logging")
                return
            
            # Initialize audit trail for this database
            audit_trail = AuditTrail(target_db)
            
            # Log the activity
            audit_trail.log_action(
                table_name="user_activities",
                record_id=0,  # Use 0 for general activities
                action=activity_type,
                new_values=details,
                user_id=user_id,
                description=description
            )
            
        except Exception as e:
            _logger.error(f"Error logging user activity: {e}")
    
    def log_system_activity(self, activity_type: str, description: str, 
                           details: Dict = None, db_path: str = None):
        """
        Log system activity to the audit trail.
        
        Args:
            activity_type: Type of system activity
            description: Human-readable description
            details: Additional details
            db_path: Database path
        """
        self.log_user_activity(
            user_id="SYSTEM",
            activity_type=activity_type,
            description=description,
            details=details,
            db_path=db_path
        )
    
    def log_company_activity(self, user_id: str, company_name: str, activity_type: str, 
                           description: str, details: Dict = None, db_path: str = None):
        """
        Log company-related activity.
        
        Args:
            user_id: ID of the user
            company_name: Name of the company
            activity_type: Type of activity
            description: Description of the activity
            details: Additional details
            db_path: Database path
        """
        enhanced_details = details or {}
        enhanced_details.update({"company_name": company_name})
        
        self.log_user_activity(
            user_id=user_id,
            activity_type=activity_type,
            description=f"[{company_name}] {description}",
            details=enhanced_details,
            db_path=db_path
        )
    
    def get_recent_activities(self, limit: int = 20, db_path: str = None) -> List[Dict]:
        """
        Get recent activities from the audit trail.
        
        Args:
            limit: Maximum number of activities to return
            db_path: Database path
            
        Returns:
            List of recent activities with formatted display information
        """
        try:
            target_db = db_path or self.db_path
            if not target_db:
                return []
            
            # Get recent audit trail entries
            audit_trail = AuditTrail(target_db)
            raw_activities = audit_trail.get_audit_trail(limit=limit)
            
            # Format activities for display
            formatted_activities = []
            for activity in raw_activities:
                formatted_activity = self._format_activity_for_display(activity)
                if formatted_activity:
                    formatted_activities.append(formatted_activity)
            
            return formatted_activities
            
        except Exception as e:
            _logger.error(f"Error getting recent activities: {e}")
            return []
    
    def _format_activity_for_display(self, activity: Dict) -> Dict:
        """
        Format raw audit trail activity for display in the admin panel.
        
        Args:
            activity: Raw activity from audit trail
            
        Returns:
            Formatted activity for display
        """
        try:
            # Parse timestamp
            timestamp = datetime.fromisoformat(activity.get('timestamp', ''))
            time_str = timestamp.strftime('%H:%M')
            
            # Get activity details
            action = activity.get('action', 'UNKNOWN')
            user_id = activity.get('user_id', 'Unknown')
            description = activity.get('description', '')
            table_name = activity.get('table_name', '')
            
            # Create display icon based on action type
            icon = self._get_activity_icon(action, table_name)
            
            # Create formatted description
            if description:
                formatted_desc = description
            else:
                formatted_desc = self._create_description_from_action(action, table_name, user_id)
            
            return {
                'time': time_str,
                'icon': icon,
                'description': formatted_desc,
                'user_id': user_id,
                'action': action,
                'timestamp': activity.get('timestamp')
            }
            
        except Exception as e:
            _logger.error(f"Error formatting activity: {e}")
            return None
    
    def _get_activity_icon(self, action: str, table_name: str) -> str:
        """Get appropriate icon for activity type using text symbols."""
        # Activity icon mapping using Unicode symbols
        icon_map = {
            # System activities
            'LOGIN': '\u2192',        # Arrow right (login)
            'LOGOUT': '\u2190',       # Arrow left (logout)
            'SYSTEM_START': '\u25cf', # Filled circle (online)
            'SYSTEM_STOP': '\u25cb',  # Empty circle (offline)

            # Data activities
            'INSERT': '+',
            'CREATE': '+',
            'UPDATE': '\u270e',       # Pencil
            'DELETE': '\u2715',       # X mark

            # File activities
            'IMPORT': '\u2199',       # Arrow down-left
            'EXPORT': '\u2197',       # Arrow up-right
            'BACKUP': '\u2713',       # Check mark

            # Report activities
            'REPORT_GENERATED': '\u2630',  # Trigram

            # Default
            'DEFAULT': '\u2022',      # Bullet point
        }

        # Check for specific table context
        if action in ('INSERT', 'CREATE', 'UPDATE'):
            if table_name == 'users':
                return '\u263a'       # Smiley (user)
            elif table_name == 'companies':
                return '\u2302'       # House (company)

        return icon_map.get(action, icon_map['DEFAULT'])
    
    def _create_description_from_action(self, action: str, table_name: str, user_id: str) -> str:
        """Create human-readable description from action and table name."""
        if action == 'LOGIN':
            return f"User '{user_id}' logged in"
        elif action == 'LOGOUT':
            return f"User '{user_id}' logged out"
        elif action == 'INSERT' or action == 'CREATE':
            return f"User '{user_id}' created new {table_name.rstrip('s')}"
        elif action == 'UPDATE':
            return f"User '{user_id}' updated {table_name.rstrip('s')}"
        elif action == 'DELETE':
            return f"User '{user_id}' deleted {table_name.rstrip('s')}"
        else:
            return f"User '{user_id}' performed {action.lower()} on {table_name}"
    
    def log_login(self, user_id: str, db_path: str = None):
        """Log user login activity."""
        self.log_user_activity(
            user_id=user_id,
            activity_type="LOGIN",
            description=f"User '{user_id}' logged in successfully",
            db_path=db_path
        )
    
    def log_logout(self, user_id: str, db_path: str = None):
        """Log user logout activity."""
        self.log_user_activity(
            user_id=user_id,
            activity_type="LOGOUT",
            description=f"User '{user_id}' logged out",
            db_path=db_path
        )
    
    def log_company_selection(self, user_id: str, company_name: str, db_path: str = None):
        """Log company selection activity."""
        self.log_company_activity(
            user_id=user_id,
            company_name=company_name,
            activity_type="COMPANY_SELECTED",
            description=f"Selected company for operations",
            db_path=db_path
        )
    
    def log_transaction_activity(self, user_id: str, company_name: str, 
                               activity_type: str, description: str, 
                               transaction_details: Dict = None, db_path: str = None):
        """Log transaction-related activity."""
        self.log_company_activity(
            user_id=user_id,
            company_name=company_name,
            activity_type=activity_type,
            description=description,
            details=transaction_details,
            db_path=db_path
        )
    
    def log_report_generation(self, user_id: str, company_name: str, 
                            report_type: str, db_path: str = None):
        """Log report generation activity."""
        self.log_company_activity(
            user_id=user_id,
            company_name=company_name,
            activity_type="REPORT_GENERATED",
            description=f"Generated {report_type} report",
            details={"report_type": report_type},
            db_path=db_path
        )
    
    def log_backup_activity(self, user_id: str, backup_type: str, 
                          status: str, db_path: str = None):
        """Log backup activity."""
        self.log_user_activity(
            user_id=user_id,
            activity_type="BACKUP",
            description=f"Backup ({backup_type}) {status}",
            details={"backup_type": backup_type, "status": status},
            db_path=db_path
        )
    
    def log_system_startup(self, db_path: str = None):
        """Log system startup."""
        self.log_system_activity(
            activity_type="SYSTEM_START",
            description="Cashbook system started successfully",
            db_path=db_path
        )
    
    def log_user_management(self, admin_user: str, action: str, 
                          target_user: str, db_path: str = None):
        """Log user management activities."""
        self.log_user_activity(
            user_id=admin_user,
            activity_type=f"USER_{action.upper()}",
            description=f"Admin '{admin_user}' {action.lower()} user '{target_user}'",
            details={"target_user": target_user, "admin_action": action},
            db_path=db_path
        )

# Global activity logger instance
_activity_logger = ActivityLogger()

def get_activity_logger() -> ActivityLogger:
    """Get the global activity logger instance."""
    return _activity_logger

# Convenience functions
def log_user_login(user_id: str, db_path: str = None):
    """Log user login."""
    get_activity_logger().log_login(user_id, db_path)

def log_user_logout(user_id: str, db_path: str = None):
    """Log user logout."""
    get_activity_logger().log_logout(user_id, db_path)

def log_company_selection(user_id: str, company_name: str, db_path: str = None):
    """Log company selection."""
    get_activity_logger().log_company_selection(user_id, company_name, db_path)

def log_transaction_created(user_id: str, company_name: str, 
                          transaction_details: Dict = None, db_path: str = None):
    """Log transaction creation."""
    get_activity_logger().log_transaction_activity(
        user_id, company_name, "TRANSACTION_CREATED", 
        "Created new transaction", transaction_details, db_path
    )

def log_system_startup(db_path: str = None):
    """Log system startup."""
    get_activity_logger().log_system_startup(db_path)

def get_recent_activities(limit: int = 20, db_path: str = None) -> List[Dict]:
    """Get recent activities for display."""
    return get_activity_logger().get_recent_activities(limit, db_path)