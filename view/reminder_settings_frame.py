import logging
logger = logging.getLogger(__name__)
import tkinter as tk
from tkinter import filedialog, messagebox
from datetime import datetime

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from model.bill_reminder import BillReminder
from utils.currency_utils import get_currency_symbol


class ReminderSettingsFrame(ttk.Frame):
    """Frame for configuring bill reminder settings"""

    def __init__(self, parent, company_name, db_path, close_callback):
        super().__init__(parent)
        self.parent = parent
        self.company_name = company_name
        self.db_path = db_path
        self.close_callback = close_callback
        self.currency_symbol = get_currency_symbol(db_path)

        # Initialize models
        self.reminder_model = BillReminder(db_path)
        
        # Create UI
        self.create_widgets()
        
        # Load settings
        self.load_settings()
    
    def create_widgets(self):
        # Main frame
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Header with title and close button
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 20))
        
        title_label = ttk.Label(header_frame, text="Reminder Settings", font=("TkDefaultFont", 16, "bold"))
        title_label.pack(side="left")
        
        close_button = ttk.Button(header_frame, text="Close", command=self.close_callback, bootstyle=DANGER)
        close_button.pack(side="right")
        
        # Settings frame
        settings_frame = ttk.Labelframe(main_frame, text="Reminder Configuration", padding=10)
        settings_frame.pack(fill="x", pady=(0, 20))
        
        # Enable reminders
        enable_frame = ttk.Frame(settings_frame)
        enable_frame.pack(fill="x", pady=5)
        
        self.enabled_var = tk.BooleanVar(value=True)
        enable_check = ttk.Checkbutton(enable_frame, text="Enable bill reminders", variable=self.enabled_var)
        enable_check.pack(anchor="w")
        
        # Days before
        days_frame = ttk.Frame(settings_frame)
        days_frame.pack(fill="x", pady=5)
        
        ttk.Label(days_frame, text="Remind me", width=10).pack(side="left")
        
        self.days_var = tk.IntVar(value=3)
        days_spinbox = ttk.Spinbox(days_frame, from_=1, to=30, textvariable=self.days_var, width=5)
        days_spinbox.pack(side="left", padx=5)
        
        ttk.Label(days_frame, text="days before bill due date").pack(side="left")
        
        # Reminder time
        time_frame = ttk.Frame(settings_frame)
        time_frame.pack(fill="x", pady=5)
        
        ttk.Label(time_frame, text="Reminder time:", width=15).pack(side="left")
        
        self.hour_var = tk.StringVar(value="09")
        hour_spinbox = ttk.Spinbox(time_frame, from_=0, to=23, format="%02.0f", textvariable=self.hour_var, width=5)
        hour_spinbox.pack(side="left", padx=(0, 5))
        
        ttk.Label(time_frame, text=":").pack(side="left", padx=(0, 5))
        
        self.minute_var = tk.StringVar(value="00")
        minute_spinbox = ttk.Spinbox(time_frame, from_=0, to=59, format="%02.0f", textvariable=self.minute_var, width=5)
        minute_spinbox.pack(side="left")
        
        # Notification type
        notification_frame = ttk.Frame(settings_frame)
        notification_frame.pack(fill="x", pady=5)
        
        ttk.Label(notification_frame, text="Notification type:", width=15).pack(side="left")
        
        notification_options = ["popup", "email", "both"]
        self.notification_var = tk.StringVar(value="popup")
        
        notification_dropdown = ttk.Combobox(notification_frame, textvariable=self.notification_var, 
                                            values=notification_options, state="readonly")
        notification_dropdown.pack(side="left", fill="x", expand=True)
        
        # Export to calendar
        export_frame = ttk.Labelframe(main_frame, text="Calendar Export", padding=10)
        export_frame.pack(fill="x", pady=(0, 20))
        
        export_info = ttk.Label(export_frame, text="Export your upcoming bills to a calendar file (.ics) that can be imported into Google Calendar, Outlook, or other calendar applications.")
        export_info.pack(fill="x", pady=5)
        
        export_button = ttk.Button(export_frame, text="Export to Calendar", command=self.export_to_calendar, bootstyle=INFO)
        export_button.pack(anchor="w", pady=5)
        
        # Active reminders
        reminders_frame = ttk.Labelframe(main_frame, text="Active Reminders", padding=10)
        reminders_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        # Create scrollable frame for reminders
        self.reminders_container = ttk.Frame(reminders_frame)
        self.reminders_container.pack(fill="both", expand=True)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill="x", pady=10)
        
        save_button = ttk.Button(button_frame, text="Save Settings", command=self.save_settings, bootstyle=SUCCESS)
        save_button.pack(side="left", padx=(0, 10))
        
        check_button = ttk.Button(button_frame, text="Check for Due Bills", command=self.check_due_bills)
        check_button.pack(side="left")
    
    def load_settings(self):
        """Load reminder settings"""
        try:
            settings = self.reminder_model.get_settings()
            
            # Set form values
            self.enabled_var.set(settings.get("enabled", 1) == 1)
            self.days_var.set(settings.get("days_before", 3))
            
            # Parse reminder time
            reminder_time = settings.get("reminder_time", "09:00")
            if ":" in reminder_time:
                hour, minute = reminder_time.split(":")
                self.hour_var.set(hour)
                self.minute_var.set(minute)
            
            self.notification_var.set(settings.get("notification_type", "popup"))
            
            # Load active reminders
            self.load_active_reminders()
            
        except Exception as e:
            logger.exception("Failed to load reminder settings")

            messagebox.showerror("Error", "Could not load data. Please try again.")
    
    def save_settings(self):
        """Save reminder settings"""
        try:
            # Get form values
            enabled = 1 if self.enabled_var.get() else 0
            days_before = self.days_var.get()
            reminder_time = f"{self.hour_var.get()}:{self.minute_var.get()}"
            notification_type = self.notification_var.get()
            
            # Create settings dictionary
            settings = {
                "enabled": enabled,
                "days_before": days_before,
                "reminder_time": reminder_time,
                "notification_type": notification_type
            }
            
            # Save settings
            if self.reminder_model.update_settings(settings):
                messagebox.showinfo("Success", "Reminder settings saved successfully")
            else:
                messagebox.showerror("Error", "Failed to save reminder settings")
            
        except Exception as e:
            logger.exception("Failed to save reminder settings")

            messagebox.showerror("Error", "Could not save reminder settings. Please try again.")
    
    def load_active_reminders(self):
        """Load active reminders"""
        try:
            # Clear existing reminders
            for widget in self.reminders_container.winfo_children():
                widget.destroy()
            
            # Get active reminders
            reminders = self.reminder_model.get_active_reminders()
            
            if not reminders:
                ttk.Label(self.reminders_container, text="No active reminders", 
                         font=("TkDefaultFont", 12), foreground="gray").pack(pady=20)
                return
            
            # Create header
            header_frame = ttk.Frame(self.reminders_container)
            header_frame.pack(fill="x", padx=10, pady=(10, 5))
            
            ttk.Label(header_frame, text="Payee", width=20, font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 10))
            ttk.Label(header_frame, text="Amount", width=10, font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 10))
            ttk.Label(header_frame, text="Due Date", width=12, font=("TkDefaultFont", 10, "bold")).pack(side="left", padx=(0, 10))
            ttk.Label(header_frame, text="Actions", width=10, font=("TkDefaultFont", 10, "bold")).pack(side="left")
            
            # Add separator
            ttk.Separator(self.reminders_container, orient="horizontal").pack(fill="x", padx=10, pady=5)
            
            # Display reminders
            for reminder in reminders:
                self.create_reminder_row(reminder)
            
        except Exception as e:
            logger.exception("Failed to load active reminders")

            messagebox.showerror("Error", "Could not load active reminders. Please try again.")
    
    def create_reminder_row(self, reminder):
        """Create a row for a reminder"""
        # Create row frame
        row_frame = ttk.Frame(self.reminders_container)
        row_frame.pack(fill="x", padx=10, pady=2)
        
        # Payee
        payee_label = ttk.Label(row_frame, text=reminder.get("payee", ""), width=20)
        payee_label.pack(side="left", padx=(0, 10))
        
        # Amount
        amount = reminder.get("amount", 0.0)
        amount_label = ttk.Label(row_frame, text=f"{self.currency_symbol}{amount:.2f}", width=10)
        amount_label.pack(side="left", padx=(0, 10))
        
        # Due date
        due_date = reminder.get("due_date", "")
        try:
            due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
            formatted_date = due_date_obj.strftime("%b %d, %Y")
            
            # Check if overdue
            today = datetime.now().date()
            if due_date_obj < today:
                date_label = ttk.Label(row_frame, text=formatted_date, width=12, foreground="red")
            else:
                date_label = ttk.Label(row_frame, text=formatted_date, width=12)
        except ValueError:
            date_label = ttk.Label(row_frame, text=due_date, width=12)
        
        date_label.pack(side="left", padx=(0, 10))
        
        # Dismiss button
        dismiss_button = ttk.Button(row_frame, text="Dismiss", 
                                   command=lambda r=reminder: self.dismiss_reminder(r.get("id")),
                                   bootstyle=DANGER, width=10)
        dismiss_button.pack(side="left")
        
        # Add separator
        ttk.Separator(self.reminders_container, orient="horizontal").pack(fill="x", padx=10, pady=5)
    
    def dismiss_reminder(self, reminder_id):
        """Dismiss a reminder"""
        try:
            if self.reminder_model.dismiss_reminder(reminder_id):
                self.load_active_reminders()
            else:
                messagebox.showerror("Error", "Failed to dismiss reminder")
            
        except Exception as e:
            logger.exception("Failed to dismiss reminder")

            messagebox.showerror("Error", "Could not dismiss reminder. Please try again.")
    
    def check_due_bills(self):
        """Check for bills that are due soon"""
        try:
            due_bills = self.reminder_model.check_due_bills()
            
            if not due_bills:
                messagebox.showinfo("No Due Bills", "No bills are due in the next few days.")
            else:
                messagebox.showinfo("Due Bills", f"Found {len(due_bills)} bills that are due soon.")
            
            # Reload active reminders
            self.load_active_reminders()
            
        except Exception as e:
            logger.exception("Failed to check due bills")

            messagebox.showerror("Error", "Could not check due bills. Please try again.")
    
    def export_to_calendar(self):
        """Export upcoming bills to calendar"""
        try:
            # Ask for file location
            file_path = filedialog.asksaveasfilename(
                defaultextension=".ics",
                filetypes=[("iCalendar Files", "*.ics"), ("All Files", "*.*")],
                title="Export Bills to Calendar"
            )
            
            if not file_path:
                return
            
            # Export to calendar
            if self.reminder_model.export_to_calendar(file_path):
                messagebox.showinfo("Success", f"Bills exported to calendar file: {file_path}")
            else:
                messagebox.showerror("Error", "Failed to export bills to calendar")
            
        except Exception as e:
            logger.exception("Failed to export to calendar")

            messagebox.showerror("Error", "Could not export to calendar. Please try again.")
