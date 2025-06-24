"""
Comprehensive Data Validation Framework for Cashbook Application
Provides centralized validation with user-friendly error messages and input formatting
"""
import re
import decimal
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Union, Callable, Tuple
from enum import Enum


class ValidationSeverity(Enum):
    """Validation message severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ValidationResult:
    """Result of a validation operation"""
    
    def __init__(self, is_valid: bool = True, message: str = "", 
                 severity: ValidationSeverity = ValidationSeverity.INFO,
                 field_name: str = "", suggested_value: Any = None):
        self.is_valid = is_valid
        self.message = message
        self.severity = severity
        self.field_name = field_name
        self.suggested_value = suggested_value
    
    def __bool__(self):
        return self.is_valid
    
    def __str__(self):
        return self.message


class ValidationRule:
    """Base class for validation rules"""
    
    def __init__(self, name: str, message: str = "", severity: ValidationSeverity = ValidationSeverity.ERROR):
        self.name = name
        self.message = message
        self.severity = severity
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        """Override this method in subclasses"""
        return ValidationResult(True)


class RequiredRule(ValidationRule):
    """Validates that a value is not empty/None"""
    
    def __init__(self, message: str = "This field is required"):
        super().__init__("required", message)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        if value is None or (isinstance(value, str) and not value.strip()):
            return ValidationResult(False, self.message, self.severity)
        return ValidationResult(True)


class LengthRule(ValidationRule):
    """Validates string length"""
    
    def __init__(self, min_length: int = None, max_length: int = None, 
                 message: str = None):
        self.min_length = min_length
        self.max_length = max_length
        
        if message is None:
            if min_length and max_length:
                message = f"Must be between {min_length} and {max_length} characters"
            elif min_length:
                message = f"Must be at least {min_length} characters"
            elif max_length:
                message = f"Must be no more than {max_length} characters"
            else:
                message = "Invalid length"
        
        super().__init__("length", message)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        if value is None:
            return ValidationResult(True)  # Let RequiredRule handle None values
        
        str_value = str(value)
        length = len(str_value)
        
        if self.min_length and length < self.min_length:
            return ValidationResult(False, self.message, self.severity)
        
        if self.max_length and length > self.max_length:
            return ValidationResult(False, self.message, self.severity)
        
        return ValidationResult(True)


class NumericRule(ValidationRule):
    """Validates numeric values"""
    
    def __init__(self, min_value: Union[int, float] = None, 
                 max_value: Union[int, float] = None,
                 allow_negative: bool = True,
                 decimal_places: int = None,
                 message: str = None):
        self.min_value = min_value
        self.max_value = max_value
        self.allow_negative = allow_negative
        self.decimal_places = decimal_places
        
        if message is None:
            parts = []
            if min_value is not None and max_value is not None:
                parts.append(f"between {min_value} and {max_value}")
            elif min_value is not None:
                parts.append(f"at least {min_value}")
            elif max_value is not None:
                parts.append(f"no more than {max_value}")
            
            if not allow_negative:
                parts.append("positive")
            
            if decimal_places is not None:
                parts.append(f"with {decimal_places} decimal places")
            
            message = f"Must be a number {' and '.join(parts)}" if parts else "Must be a valid number"
        
        super().__init__("numeric", message)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        if value is None or value == "":
            return ValidationResult(True)  # Let RequiredRule handle empty values
        
        try:
            if isinstance(value, str):
                # Remove common formatting
                clean_value = value.replace(",", "").replace("$", "").strip()
                numeric_value = float(clean_value)
            else:
                numeric_value = float(value)
        except (ValueError, TypeError):
            return ValidationResult(False, "Must be a valid number", self.severity)
        
        # Check negative values
        if not self.allow_negative and numeric_value < 0:
            return ValidationResult(False, "Must be a positive number", self.severity)
        
        # Check range
        if self.min_value is not None and numeric_value < self.min_value:
            return ValidationResult(False, self.message, self.severity)
        
        if self.max_value is not None and numeric_value > self.max_value:
            return ValidationResult(False, self.message, self.severity)
        
        # Check decimal places
        if self.decimal_places is not None:
            decimal_value = decimal.Decimal(str(numeric_value))
            if decimal_value.as_tuple().exponent < -self.decimal_places:
                return ValidationResult(
                    False, 
                    f"Must have no more than {self.decimal_places} decimal places",
                    self.severity
                )
        
        return ValidationResult(True)


class EmailRule(ValidationRule):
    """Validates email addresses"""
    
    def __init__(self, message: str = "Must be a valid email address"):
        super().__init__("email", message)
        self.email_pattern = re.compile(
            r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        )
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        if value is None or value == "":
            return ValidationResult(True)  # Let RequiredRule handle empty values
        
        str_value = str(value).strip()
        if not self.email_pattern.match(str_value):
            return ValidationResult(False, self.message, self.severity)
        
        return ValidationResult(True)


class DateRule(ValidationRule):
    """Validates dates"""
    
    def __init__(self, min_date: date = None, max_date: date = None,
                 date_format: str = "%Y-%m-%d", message: str = None):
        self.min_date = min_date
        self.max_date = max_date
        self.date_format = date_format
        
        if message is None:
            message = f"Must be a valid date in format {date_format}"
        
        super().__init__("date", message)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        if value is None or value == "":
            return ValidationResult(True)  # Let RequiredRule handle empty values
        
        # Handle different input types
        if isinstance(value, date):
            date_value = value
        elif isinstance(value, datetime):
            date_value = value.date()
        elif isinstance(value, str):
            try:
                date_value = datetime.strptime(value.strip(), self.date_format).date()
            except ValueError:
                return ValidationResult(False, self.message, self.severity)
        else:
            return ValidationResult(False, self.message, self.severity)
        
        # Check date range
        if self.min_date and date_value < self.min_date:
            return ValidationResult(
                False, 
                f"Date must be on or after {self.min_date}",
                self.severity
            )
        
        if self.max_date and date_value > self.max_date:
            return ValidationResult(
                False, 
                f"Date must be on or before {self.max_date}",
                self.severity
            )
        
        return ValidationResult(True)


class RegexRule(ValidationRule):
    """Validates using regular expressions"""
    
    def __init__(self, pattern: str, message: str = "Invalid format", flags: int = 0):
        super().__init__("regex", message)
        self.pattern = re.compile(pattern, flags)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        if value is None or value == "":
            return ValidationResult(True)  # Let RequiredRule handle empty values
        
        str_value = str(value)
        if not self.pattern.match(str_value):
            return ValidationResult(False, self.message, self.severity)
        
        return ValidationResult(True)


class CustomRule(ValidationRule):
    """Custom validation using a function"""
    
    def __init__(self, validator_func: Callable[[Any, Dict[str, Any]], ValidationResult],
                 name: str = "custom", message: str = "Validation failed"):
        super().__init__(name, message)
        self.validator_func = validator_func
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        return self.validator_func(value, context or {})


class FieldValidator:
    """Validator for a single field with multiple rules"""
    
    def __init__(self, field_name: str, rules: List[ValidationRule] = None):
        self.field_name = field_name
        self.rules = rules or []
    
    def add_rule(self, rule: ValidationRule):
        """Add a validation rule"""
        self.rules.append(rule)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> List[ValidationResult]:
        """Validate value against all rules"""
        results = []
        
        for rule in self.rules:
            result = rule.validate(value, context)
            result.field_name = self.field_name
            results.append(result)
            
            # Stop on first error for required fields
            if not result.is_valid and isinstance(rule, RequiredRule):
                break
        
        return results


class FormValidator:
    """Validator for entire forms with multiple fields"""
    
    def __init__(self):
        self.field_validators: Dict[str, FieldValidator] = {}
        self.cross_field_rules: List[Callable] = []
    
    def add_field(self, field_name: str, rules: List[ValidationRule] = None) -> FieldValidator:
        """Add a field validator"""
        validator = FieldValidator(field_name, rules)
        self.field_validators[field_name] = validator
        return validator
    
    def add_cross_field_rule(self, rule_func: Callable[[Dict[str, Any]], List[ValidationResult]]):
        """Add a cross-field validation rule"""
        self.cross_field_rules.append(rule_func)
    
    def validate(self, data: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, List[ValidationResult]]:
        """Validate all fields and cross-field rules"""
        all_results = {}
        
        # Validate individual fields
        for field_name, validator in self.field_validators.items():
            value = data.get(field_name)
            results = validator.validate(value, context)
            all_results[field_name] = results
        
        # Validate cross-field rules
        for rule_func in self.cross_field_rules:
            cross_results = rule_func(data)
            for result in cross_results:
                field_name = result.field_name or "_cross_field"
                if field_name not in all_results:
                    all_results[field_name] = []
                all_results[field_name].append(result)
        
        return all_results
    
    def is_valid(self, data: Dict[str, Any], context: Dict[str, Any] = None) -> bool:
        """Check if all validations pass"""
        results = self.validate(data, context)
        
        for field_results in results.values():
            for result in field_results:
                if not result.is_valid:
                    return False
        
        return True
    
    def get_errors(self, data: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, List[str]]:
        """Get all error messages"""
        results = self.validate(data, context)
        errors = {}
        
        for field_name, field_results in results.items():
            field_errors = []
            for result in field_results:
                if not result.is_valid:
                    field_errors.append(result.message)
            
            if field_errors:
                errors[field_name] = field_errors
        
        return errors


class InputFormatter:
    """Utility class for formatting user input"""
    
    @staticmethod
    def format_currency(value: str, currency_symbol: str = "$") -> str:
        """Format currency input"""
        if not value:
            return ""
        
        # Remove existing formatting
        clean_value = re.sub(r'[^\d.-]', '', value)
        
        try:
            numeric_value = float(clean_value)
            return f"{currency_symbol}{numeric_value:,.2f}"
        except ValueError:
            return value
    
    @staticmethod
    def format_phone(value: str) -> str:
        """Format phone number input"""
        if not value:
            return ""
        
        # Remove non-digits
        digits = re.sub(r'\D', '', value)
        
        # Format based on length
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits[0] == '1':
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        else:
            return value
    
    @staticmethod
    def format_date(value: str, input_format: str = "%Y-%m-%d", 
                   output_format: str = "%m/%d/%Y") -> str:
        """Format date input"""
        if not value:
            return ""
        
        try:
            date_obj = datetime.strptime(value, input_format)
            return date_obj.strftime(output_format)
        except ValueError:
            return value
    
    @staticmethod
    def clean_numeric(value: str) -> str:
        """Clean numeric input"""
        if not value:
            return ""
        
        # Remove common formatting characters
        return re.sub(r'[^\d.-]', '', value)


# Predefined validator factories for common use cases
class ValidatorFactory:
    """Factory for creating common validators"""
    
    @staticmethod
    def create_transaction_validator() -> FormValidator:
        """Create validator for transaction forms"""
        validator = FormValidator()
        
        # Amount field
        amount_field = validator.add_field("amount", [
            RequiredRule("Amount is required"),
            NumericRule(min_value=0.01, decimal_places=2, 
                       message="Amount must be a positive number with up to 2 decimal places")
        ])
        
        # Description field
        validator.add_field("description", [
            RequiredRule("Description is required"),
            LengthRule(min_length=1, max_length=255)
        ])
        
        # Date field
        validator.add_field("date", [
            RequiredRule("Date is required"),
            DateRule()
        ])
        
        # Category field
        validator.add_field("category_id", [
            RequiredRule("Category is required")
        ])
        
        # Account field
        validator.add_field("account_id", [
            RequiredRule("Account is required")
        ])
        
        return validator
    
    @staticmethod
    def create_client_validator() -> FormValidator:
        """Create validator for client forms"""
        validator = FormValidator()
        
        # Name field
        validator.add_field("name", [
            RequiredRule("Client name is required"),
            LengthRule(min_length=2, max_length=100)
        ])
        
        # Email field
        validator.add_field("email", [
            EmailRule()
        ])
        
        # Phone field
        validator.add_field("phone", [
            RegexRule(r'^\+?[\d\s\-\(\)]+$', "Invalid phone number format")
        ])
        
        return validator
    
    @staticmethod
    def create_account_validator() -> FormValidator:
        """Create validator for account forms"""
        validator = FormValidator()
        
        # Account name
        validator.add_field("name", [
            RequiredRule("Account name is required"),
            LengthRule(min_length=2, max_length=100)
        ])
        
        # Account type
        validator.add_field("type", [
            RequiredRule("Account type is required")
        ])
        
        # Opening balance
        validator.add_field("opening_balance", [
            NumericRule(decimal_places=2, message="Opening balance must be a valid amount")
        ])
        
        return validator
