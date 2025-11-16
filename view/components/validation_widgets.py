"""
Validation UI Components for Cashbook Application
Provides form widgets with integrated validation and user-friendly error display
"""
import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from ttkbootstrap.tooltip import ToolTip
from typing import Any, Dict, List, Optional, Callable
from utils.validation_framework import (
    ValidationResult, FieldValidator, FormValidator, 
    ValidationSeverity, InputFormatter
)


class ValidatedEntry(ttk.Frame):
    """Entry widget with integrated validation"""
    
    def __init__(self, parent, field_validator: FieldValidator = None, 
                 formatter: Callable[[str], str] = None, **kwargs):
        super().__init__(parent)
        
        self.field_validator = field_validator
        self.formatter = formatter
        self.validation_enabled = True
        self.show_validation_on_change = True
        
        # Extract entry-specific kwargs
        entry_kwargs = {k: v for k, v in kwargs.items() 
                       if k in ['width', 'font', 'justify', 'show', 'state']}
        
        self.setup_ui(entry_kwargs)
        self.setup_validation()
    
    def setup_ui(self, entry_kwargs):
        """Setup the UI components"""
        # Main entry widget
        self.entry_var = tk.StringVar()
        self.entry = ttk.Entry(self, textvariable=self.entry_var, **entry_kwargs)
        self.entry.pack(fill="x")
        
        # Error label (initially hidden)
        self.error_var = tk.StringVar()
        self.error_label = ttk.Label(
            self,
            textvariable=self.error_var,
            font=("Segoe UI", 8),
            foreground="red",
            wraplength=300
        )
        # Don't pack initially
        
        # Success indicator (initially hidden)
        self.success_label = ttk.Label(
            self,
            text="✓",
            font=("Segoe UI", 10),
            foreground="green"
        )
        # Don't pack initially
    
    def setup_validation(self):
        """Setup validation event handlers"""
        # Validate on focus out
        self.entry.bind("<FocusOut>", self.validate_field)
        
        # Optional: validate on key release (with delay)
        if self.show_validation_on_change:
            self.entry.bind("<KeyRelease>", self.schedule_validation)
            self._validation_job = None
    
    def schedule_validation(self, event=None):
        """Schedule validation with a delay to avoid excessive validation"""
        if self._validation_job:
            self.after_cancel(self._validation_job)
        self._validation_job = self.after(500, self.validate_field)
    
    def validate_field(self, event=None) -> bool:
        """Validate the field and show results"""
        if not self.validation_enabled or not self.field_validator:
            return True
        
        value = self.get_value()
        
        # Apply formatter if provided
        if self.formatter:
            formatted_value = self.formatter(value)
            if formatted_value != value:
                self.set_value(formatted_value)
                value = formatted_value
        
        # Perform validation
        results = self.field_validator.validate(value)
        
        # Show validation results
        self.show_validation_results(results)
        
        # Return True if all validations pass
        return all(result.is_valid for result in results)
    
    def show_validation_results(self, results: List[ValidationResult]):
        """Show validation results in the UI"""
        # Hide all indicators first
        self.error_label.pack_forget()
        self.success_label.pack_forget()
        
        # Find the first error or warning
        error_result = None
        for result in results:
            if not result.is_valid:
                error_result = result
                break
        
        if error_result:
            # Show error
            self.error_var.set(error_result.message)
            self.error_label.pack(fill="x", pady=(2, 0))
            
            # Change entry style based on severity
            if error_result.severity == ValidationSeverity.ERROR:
                self.entry.configure(bootstyle="danger")
            elif error_result.severity == ValidationSeverity.WARNING:
                self.entry.configure(bootstyle="warning")
        else:
            # Show success if there were validations
            if results:
                self.success_label.pack(anchor="e", pady=(2, 0))
            
            # Reset entry style
            self.entry.configure(bootstyle="default")
    
    def get_value(self) -> str:
        """Get the current value"""
        return self.entry_var.get()
    
    def set_value(self, value: str):
        """Set the value"""
        self.entry_var.set(value)
    
    def clear_validation(self):
        """Clear validation display"""
        self.error_label.pack_forget()
        self.success_label.pack_forget()
        self.entry.configure(bootstyle="default")
    
    def set_validation_enabled(self, enabled: bool):
        """Enable or disable validation"""
        self.validation_enabled = enabled
        if not enabled:
            self.clear_validation()


class ValidatedCombobox(ttk.Frame):
    """Combobox widget with integrated validation"""
    
    def __init__(self, parent, field_validator: FieldValidator = None, 
                 values: List[str] = None, **kwargs):
        super().__init__(parent)
        
        self.field_validator = field_validator
        self.validation_enabled = True
        
        # Extract combobox-specific kwargs
        combo_kwargs = {k: v for k, v in kwargs.items() 
                       if k in ['width', 'font', 'state', 'values']}
        
        if values:
            combo_kwargs['values'] = values
        
        self.setup_ui(combo_kwargs)
        self.setup_validation()
    
    def setup_ui(self, combo_kwargs):
        """Setup the UI components"""
        # Main combobox widget
        self.combo_var = tk.StringVar()
        self.combobox = ttk.Combobox(self, textvariable=self.combo_var, **combo_kwargs)
        self.combobox.pack(fill="x")
        
        # Error label (initially hidden)
        self.error_var = tk.StringVar()
        self.error_label = ttk.Label(
            self,
            textvariable=self.error_var,
            font=("Segoe UI", 8),
            foreground="red",
            wraplength=300
        )
    
    def setup_validation(self):
        """Setup validation event handlers"""
        self.combobox.bind("<<ComboboxSelected>>", self.validate_field)
        self.combobox.bind("<FocusOut>", self.validate_field)
    
    def validate_field(self, event=None) -> bool:
        """Validate the field and show results"""
        if not self.validation_enabled or not self.field_validator:
            return True
        
        value = self.get_value()
        results = self.field_validator.validate(value)
        
        # Show validation results
        self.show_validation_results(results)
        
        return all(result.is_valid for result in results)
    
    def show_validation_results(self, results: List[ValidationResult]):
        """Show validation results in the UI"""
        self.error_label.pack_forget()
        
        # Find the first error
        error_result = None
        for result in results:
            if not result.is_valid:
                error_result = result
                break
        
        if error_result:
            self.error_var.set(error_result.message)
            self.error_label.pack(fill="x", pady=(2, 0))
            self.combobox.configure(bootstyle="danger")
        else:
            self.combobox.configure(bootstyle="default")
    
    def get_value(self) -> str:
        """Get the current value"""
        return self.combo_var.get()
    
    def set_value(self, value: str):
        """Set the value"""
        self.combo_var.set(value)
    
    def set_values(self, values: List[str]):
        """Set the available values"""
        self.combobox['values'] = values


class ValidatedForm(ttk.Frame):
    """Form widget with integrated validation for all fields"""
    
    def __init__(self, parent, form_validator: FormValidator = None):
        super().__init__(parent)
        
        self.form_validator = form_validator
        self.field_widgets: Dict[str, Any] = {}
        self.validation_enabled = True
        
        # Form-level error display
        self.form_errors_frame = ttk.Labelframe(self, text="Form Errors", padding=5)
        self.form_errors_text = tk.Text(
            self.form_errors_frame,
            height=3,
            wrap="word",
            font=("Segoe UI", 9),
            state="disabled"
        )
        self.form_errors_text.pack(fill="both", expand=True)
        
        # Initially hidden
        # self.form_errors_frame.pack(fill="x", pady=(0, 10))
    
    def add_field(self, field_name: str, widget: Any, row: int = None, column: int = 0, 
                  label: str = None, **grid_kwargs):
        """Add a field widget to the form"""
        self.field_widgets[field_name] = widget
        
        # Create label if provided
        if label:
            label_widget = ttk.Label(self, text=label)
            if row is not None:
                label_widget.grid(row=row, column=column, sticky="w", padx=(0, 10), pady=5)
            else:
                label_widget.pack(anchor="w", pady=(5, 0))
        
        # Add the widget
        if row is not None:
            widget.grid(row=row, column=column + 1, sticky="ew", pady=5, **grid_kwargs)
        else:
            widget.pack(fill="x", pady=5)
    
    def validate_form(self, show_errors: bool = True) -> bool:
        """Validate the entire form"""
        if not self.validation_enabled or not self.form_validator:
            return True
        
        # Collect form data
        form_data = {}
        for field_name, widget in self.field_widgets.items():
            if hasattr(widget, 'get_value'):
                form_data[field_name] = widget.get_value()
            elif hasattr(widget, 'get'):
                form_data[field_name] = widget.get()
        
        # Validate form
        validation_results = self.form_validator.validate(form_data)
        
        # Show results
        if show_errors:
            self.show_form_validation_results(validation_results)
        
        # Check if form is valid
        is_valid = True
        for field_results in validation_results.values():
            for result in field_results:
                if not result.is_valid:
                    is_valid = False
                    break
            if not is_valid:
                break
        
        return is_valid
    
    def show_form_validation_results(self, results: Dict[str, List[ValidationResult]]):
        """Show form-level validation results"""
        errors = []
        
        # Collect all errors
        for field_name, field_results in results.items():
            for result in field_results:
                if not result.is_valid:
                    if field_name.startswith("_"):
                        # Cross-field error
                        errors.append(result.message)
                    else:
                        errors.append(f"{field_name}: {result.message}")
        
        # Show or hide error frame
        if errors:
            error_text = "\n".join(errors)
            self.form_errors_text.config(state="normal")
            self.form_errors_text.delete(1.0, tk.END)
            self.form_errors_text.insert(1.0, error_text)
            self.form_errors_text.config(state="disabled")
            self.form_errors_frame.pack(fill="x", pady=(0, 10))
        else:
            self.form_errors_frame.pack_forget()
    
    def get_form_data(self) -> Dict[str, Any]:
        """Get all form data"""
        form_data = {}
        for field_name, widget in self.field_widgets.items():
            if hasattr(widget, 'get_value'):
                form_data[field_name] = widget.get_value()
            elif hasattr(widget, 'get'):
                form_data[field_name] = widget.get()
        return form_data
    
    def set_form_data(self, data: Dict[str, Any]):
        """Set form data"""
        for field_name, value in data.items():
            if field_name in self.field_widgets:
                widget = self.field_widgets[field_name]
                if hasattr(widget, 'set_value'):
                    widget.set_value(str(value))
                elif hasattr(widget, 'set'):
                    widget.set(str(value))
    
    def clear_form(self):
        """Clear all form fields"""
        for widget in self.field_widgets.values():
            if hasattr(widget, 'set_value'):
                widget.set_value("")
            elif hasattr(widget, 'set'):
                widget.set("")
        
        # Clear form errors
        self.form_errors_frame.pack_forget()
    
    def set_validation_enabled(self, enabled: bool):
        """Enable or disable validation for the entire form"""
        self.validation_enabled = enabled
        
        # Enable/disable validation for individual widgets
        for widget in self.field_widgets.values():
            if hasattr(widget, 'set_validation_enabled'):
                widget.set_validation_enabled(enabled)


class ValidationSummaryWidget(ttk.Frame):
    """Widget to show a summary of validation results"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the UI"""
        # Header
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", pady=(0, 10))
        
        self.status_var = tk.StringVar(value="Form Status: Ready")
        status_label = ttk.Label(
            header_frame,
            textvariable=self.status_var,
            font=("Segoe UI", 10, "bold")
        )
        status_label.pack(side="left")
        
        # Status icon
        self.status_icon_var = tk.StringVar(value="⚪")
        status_icon = ttk.Label(
            header_frame,
            textvariable=self.status_icon_var,
            font=("Segoe UI", 12)
        )
        status_icon.pack(side="right")
        
        # Details frame
        self.details_frame = ttk.Labelframe(self, text="Validation Details", padding=5)
        self.details_text = tk.Text(
            self.details_frame,
            height=5,
            wrap="word",
            font=("Segoe UI", 9),
            state="disabled"
        )
        self.details_text.pack(fill="both", expand=True)
    
    def update_status(self, is_valid: bool, error_count: int = 0, warning_count: int = 0):
        """Update the validation status"""
        if is_valid:
            self.status_var.set("Form Status: Valid ✓")
            self.status_icon_var.set("✅")
        else:
            self.status_var.set(f"Form Status: {error_count} Error(s)")
            self.status_icon_var.set("❌")
        
        # Show/hide details frame
        if error_count > 0 or warning_count > 0:
            self.details_frame.pack(fill="both", expand=True, pady=(10, 0))
        else:
            self.details_frame.pack_forget()
    
    def update_details(self, validation_results: Dict[str, List[ValidationResult]]):
        """Update the validation details"""
        details = []
        
        for field_name, results in validation_results.items():
            for result in results:
                if not result.is_valid:
                    severity_icon = "❌" if result.severity == ValidationSeverity.ERROR else "⚠️"
                    details.append(f"{severity_icon} {field_name}: {result.message}")
        
        details_text = "\n".join(details) if details else "No validation issues"
        
        self.details_text.config(state="normal")
        self.details_text.delete(1.0, tk.END)
        self.details_text.insert(1.0, details_text)
        self.details_text.config(state="disabled")
