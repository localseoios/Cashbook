"""
Advanced Report Templates for Cashbook Application
Provides pre-built report templates with calculated fields, formulas, and sharing capabilities
"""
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from model.custom_report import CustomReport


class ReportTemplate:
    """Represents a report template with metadata"""
    
    def __init__(self, name: str, description: str, category: str, 
                 config: Dict[str, Any], author: str = "System"):
        self.name = name
        self.description = description
        self.category = category
        self.config = config
        self.author = author
        self.created_date = datetime.now().isoformat()
        self.version = "1.0"
        self.tags = []
        self.is_public = True
    
    def to_dict(self):
        """Convert template to dictionary"""
        return {
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'config': self.config,
            'author': self.author,
            'created_date': self.created_date,
            'version': self.version,
            'tags': self.tags,
            'is_public': self.is_public
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """Create template from dictionary"""
        template = cls(
            data['name'],
            data['description'],
            data['category'],
            data['config'],
            data.get('author', 'System')
        )
        template.created_date = data.get('created_date', datetime.now().isoformat())
        template.version = data.get('version', '1.0')
        template.tags = data.get('tags', [])
        template.is_public = data.get('is_public', True)
        return template


class ReportTemplateManager:
    """Manages report templates including built-in and user-defined templates"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.templates_dir = os.path.join(os.path.dirname(db_path), "report_templates")
        self.builtin_templates_dir = os.path.join(self.templates_dir, "builtin")
        self.user_templates_dir = os.path.join(self.templates_dir, "user")
        
        # Create directories
        os.makedirs(self.builtin_templates_dir, exist_ok=True)
        os.makedirs(self.user_templates_dir, exist_ok=True)
        
        # Initialize built-in templates
        self._initialize_builtin_templates()
    
    def _initialize_builtin_templates(self):
        """Initialize built-in report templates"""
        builtin_templates = [
            self._create_financial_summary_template(),
            self._create_cash_flow_analysis_template(),
            self._create_expense_breakdown_template(),
            self._create_client_analysis_template(),
            self._create_monthly_comparison_template(),
            self._create_tax_summary_template(),
            self._create_profitability_analysis_template(),
            self._create_budget_variance_template(),
            self._create_aging_report_template(),
            self._create_kpi_dashboard_template()
        ]
        
        # Save built-in templates
        for template in builtin_templates:
            self._save_builtin_template(template)
    
    def _create_financial_summary_template(self) -> ReportTemplate:
        """Create financial summary template"""
        config = {
            'selected_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'},
                {'name': 't.amount', 'display_name': 'Total Amount', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 't.id', 'display_name': 'Transaction Count', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'COUNT'}
            ],
            'criteria': [],
            'grouping_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'}
            ],
            'sorting_fields': [
                {'field': 'Total Amount', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Average Transaction',
                    'formula': 'SUM([t.amount]) / COUNT([t.id])',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Financial Summary by Category",
            "Summary of income and expenses grouped by category with totals and averages",
            "Financial",
            config
        )
    
    def _create_cash_flow_analysis_template(self) -> ReportTemplate:
        """Create cash flow analysis template"""
        config = {
            'selected_fields': [
                {'name': "strftime('%Y-%m', t.date)", 'display_name': 'Month', 'field_type': 'text', 'table': 'transactions'},
                {'name': 't.amount', 'display_name': 'Income', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 't.amount', 'display_name': 'Expenses', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'}
            ],
            'criteria': [
                {'field': {'name': 't.date', 'display_name': 'Date', 'field_type': 'date'}, 'operator': '>=', 'value': '2024-01-01'}
            ],
            'grouping_fields': [
                {'name': "strftime('%Y-%m', t.date)", 'display_name': 'Month', 'field_type': 'text', 'table': 'transactions'}
            ],
            'sorting_fields': [
                {'field': 'Month', 'direction': 'ASC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Net Cash Flow',
                    'formula': '[Income] - [Expenses]',
                    'type': 'calculated'
                },
                {
                    'name': 'Cash Flow Trend',
                    'formula': '([Net Cash Flow] / [Income]) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Monthly Cash Flow Analysis",
            "Monthly cash flow analysis with income, expenses, and net flow calculations",
            "Cash Flow",
            config
        )
    
    def _create_expense_breakdown_template(self) -> ReportTemplate:
        """Create expense breakdown template"""
        config = {
            'selected_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'},
                {'name': 'a.name', 'display_name': 'Account', 'field_type': 'text', 'table': 'accounts'},
                {'name': 't.amount', 'display_name': 'Amount', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 't.id', 'display_name': 'Count', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'COUNT'}
            ],
            'criteria': [
                {'field': {'name': 't.type', 'display_name': 'Type', 'field_type': 'text'}, 'operator': '=', 'value': 'Expense'}
            ],
            'grouping_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'},
                {'name': 'a.name', 'display_name': 'Account', 'field_type': 'text', 'table': 'accounts'}
            ],
            'sorting_fields': [
                {'field': 'Amount', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Average Expense',
                    'formula': 'SUM([t.amount]) / COUNT([t.id])',
                    'type': 'calculated'
                },
                {
                    'name': 'Percentage of Total',
                    'formula': '([Amount] / SUM([Amount])) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': True
        }
        
        return ReportTemplate(
            "Expense Breakdown Analysis",
            "Detailed breakdown of expenses by category and account with percentages",
            "Expenses",
            config
        )
    
    def _create_client_analysis_template(self) -> ReportTemplate:
        """Create client analysis template"""
        config = {
            'selected_fields': [
                {'name': 'cl.name', 'display_name': 'Client Name', 'field_type': 'text', 'table': 'clients'},
                {'name': 'i.amount', 'display_name': 'Total Invoiced', 'field_type': 'number', 'table': 'invoices', 'aggregation': 'SUM'},
                {'name': 'i.id', 'display_name': 'Invoice Count', 'field_type': 'number', 'table': 'invoices', 'aggregation': 'COUNT'},
                {'name': 'i.status', 'display_name': 'Status', 'field_type': 'text', 'table': 'invoices'}
            ],
            'criteria': [],
            'grouping_fields': [
                {'name': 'cl.name', 'display_name': 'Client Name', 'field_type': 'text', 'table': 'clients'}
            ],
            'sorting_fields': [
                {'field': 'Total Invoiced', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Average Invoice',
                    'formula': 'SUM([i.amount]) / COUNT([i.id])',
                    'type': 'calculated'
                },
                {
                    'name': 'Revenue Percentage',
                    'formula': '([Total Invoiced] / SUM([Total Invoiced])) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Client Revenue Analysis",
            "Analysis of revenue by client with invoice counts and averages",
            "Clients",
            config
        )
    
    def _create_monthly_comparison_template(self) -> ReportTemplate:
        """Create monthly comparison template"""
        config = {
            'selected_fields': [
                {'name': "strftime('%Y', t.date)", 'display_name': 'Year', 'field_type': 'text', 'table': 'transactions'},
                {'name': "strftime('%m', t.date)", 'display_name': 'Month', 'field_type': 'text', 'table': 'transactions'},
                {'name': 't.amount', 'display_name': 'Income', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 't.amount', 'display_name': 'Expenses', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'}
            ],
            'criteria': [],
            'grouping_fields': [
                {'name': "strftime('%Y', t.date)", 'display_name': 'Year', 'field_type': 'text', 'table': 'transactions'},
                {'name': "strftime('%m', t.date)", 'display_name': 'Month', 'field_type': 'text', 'table': 'transactions'}
            ],
            'sorting_fields': [
                {'field': 'Year', 'direction': 'DESC'},
                {'field': 'Month', 'direction': 'ASC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Net Income',
                    'formula': '[Income] - [Expenses]',
                    'type': 'calculated'
                },
                {
                    'name': 'Growth Rate',
                    'formula': '(([Net Income] - LAG([Net Income])) / LAG([Net Income])) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': True
        }
        
        return ReportTemplate(
            "Monthly Financial Comparison",
            "Month-over-month comparison of income, expenses, and growth rates",
            "Comparison",
            config
        )
    
    def _create_tax_summary_template(self) -> ReportTemplate:
        """Create tax summary template"""
        config = {
            'selected_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'},
                {'name': 't.amount', 'display_name': 'Amount', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 't.date', 'display_name': 'Date Range', 'field_type': 'date', 'table': 'transactions'}
            ],
            'criteria': [
                {'field': {'name': 'c.type', 'display_name': 'Category Type', 'field_type': 'text'}, 'operator': 'IN', 'value': 'Tax Deductible,Business Expense'}
            ],
            'grouping_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'}
            ],
            'sorting_fields': [
                {'field': 'Amount', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Tax Savings (30%)',
                    'formula': '[Amount] * 0.30',
                    'type': 'calculated'
                },
                {
                    'name': 'Percentage of Total',
                    'formula': '([Amount] / SUM([Amount])) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Tax Deductible Expenses Summary",
            "Summary of tax-deductible expenses with potential tax savings calculations",
            "Tax",
            config
        )
    
    def _create_profitability_analysis_template(self) -> ReportTemplate:
        """Create profitability analysis template"""
        config = {
            'selected_fields': [
                {'name': 'cl.name', 'display_name': 'Client', 'field_type': 'text', 'table': 'clients'},
                {'name': 'i.amount', 'display_name': 'Revenue', 'field_type': 'number', 'table': 'invoices', 'aggregation': 'SUM'},
                {'name': 't.amount', 'display_name': 'Costs', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'}
            ],
            'criteria': [],
            'grouping_fields': [
                {'name': 'cl.name', 'display_name': 'Client', 'field_type': 'text', 'table': 'clients'}
            ],
            'sorting_fields': [
                {'field': 'Profit', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Profit',
                    'formula': '[Revenue] - [Costs]',
                    'type': 'calculated'
                },
                {
                    'name': 'Profit Margin %',
                    'formula': '([Profit] / [Revenue]) * 100',
                    'type': 'calculated'
                },
                {
                    'name': 'ROI %',
                    'formula': '([Profit] / [Costs]) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Client Profitability Analysis",
            "Analysis of profit margins and ROI by client",
            "Profitability",
            config
        )
    
    def _create_budget_variance_template(self) -> ReportTemplate:
        """Create budget variance template"""
        config = {
            'selected_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'},
                {'name': 't.amount', 'display_name': 'Actual', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'}
            ],
            'criteria': [],
            'grouping_fields': [
                {'name': 'c.name', 'display_name': 'Category', 'field_type': 'text', 'table': 'categories'}
            ],
            'sorting_fields': [
                {'field': 'Variance %', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Budget',
                    'formula': '1000',  # This would be replaced with actual budget data
                    'type': 'calculated'
                },
                {
                    'name': 'Variance',
                    'formula': '[Actual] - [Budget]',
                    'type': 'calculated'
                },
                {
                    'name': 'Variance %',
                    'formula': '([Variance] / [Budget]) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Budget vs Actual Variance",
            "Comparison of actual expenses against budget with variance analysis",
            "Budget",
            config
        )
    
    def _create_aging_report_template(self) -> ReportTemplate:
        """Create aging report template"""
        config = {
            'selected_fields': [
                {'name': 'cl.name', 'display_name': 'Client', 'field_type': 'text', 'table': 'clients'},
                {'name': 'i.invoice_number', 'display_name': 'Invoice #', 'field_type': 'text', 'table': 'invoices'},
                {'name': 'i.amount', 'display_name': 'Amount', 'field_type': 'number', 'table': 'invoices'},
                {'name': 'i.due_date', 'display_name': 'Due Date', 'field_type': 'date', 'table': 'invoices'}
            ],
            'criteria': [
                {'field': {'name': 'i.status', 'display_name': 'Status', 'field_type': 'text'}, 'operator': '=', 'value': 'Outstanding'}
            ],
            'grouping_fields': [],
            'sorting_fields': [
                {'field': 'Days Overdue', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Days Overdue',
                    'formula': "julianday('now') - julianday([i.due_date])",
                    'type': 'calculated'
                },
                {
                    'name': 'Aging Category',
                    'formula': "CASE WHEN [Days Overdue] <= 0 THEN 'Current' WHEN [Days Overdue] <= 30 THEN '1-30 Days' WHEN [Days Overdue] <= 60 THEN '31-60 Days' ELSE '60+ Days' END",
                    'type': 'calculated'
                }
            ],
            'show_totals': True,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Accounts Receivable Aging",
            "Aging report for outstanding invoices with overdue analysis",
            "Aging",
            config
        )
    
    def _create_kpi_dashboard_template(self) -> ReportTemplate:
        """Create KPI dashboard template"""
        config = {
            'selected_fields': [
                {'name': "strftime('%Y-%m', t.date)", 'display_name': 'Month', 'field_type': 'text', 'table': 'transactions'},
                {'name': 't.amount', 'display_name': 'Revenue', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 't.amount', 'display_name': 'Expenses', 'field_type': 'number', 'table': 'transactions', 'aggregation': 'SUM'},
                {'name': 'i.id', 'display_name': 'Invoices', 'field_type': 'number', 'table': 'invoices', 'aggregation': 'COUNT'}
            ],
            'criteria': [],
            'grouping_fields': [
                {'name': "strftime('%Y-%m', t.date)", 'display_name': 'Month', 'field_type': 'text', 'table': 'transactions'}
            ],
            'sorting_fields': [
                {'field': 'Month', 'direction': 'DESC'}
            ],
            'calculated_fields': [
                {
                    'name': 'Net Profit',
                    'formula': '[Revenue] - [Expenses]',
                    'type': 'calculated'
                },
                {
                    'name': 'Profit Margin %',
                    'formula': '([Net Profit] / [Revenue]) * 100',
                    'type': 'calculated'
                },
                {
                    'name': 'Avg Invoice Value',
                    'formula': '[Revenue] / [Invoices]',
                    'type': 'calculated'
                },
                {
                    'name': 'Expense Ratio %',
                    'formula': '([Expenses] / [Revenue]) * 100',
                    'type': 'calculated'
                }
            ],
            'show_totals': False,
            'show_subtotals': False
        }
        
        return ReportTemplate(
            "Key Performance Indicators Dashboard",
            "Monthly KPI dashboard with profit margins, ratios, and performance metrics",
            "KPI",
            config
        )

    def _save_builtin_template(self, template: ReportTemplate):
        """Save a built-in template to file"""
        filename = f"{template.name.lower().replace(' ', '_')}.json"
        filepath = os.path.join(self.builtin_templates_dir, filename)

        try:
            with open(filepath, 'w') as f:
                json.dump(template.to_dict(), f, indent=2)
        except Exception as e:
            print(f"Error saving built-in template {template.name}: {e}")

    def get_all_templates(self) -> List[ReportTemplate]:
        """Get all available templates (built-in and user-defined)"""
        templates = []

        # Load built-in templates
        templates.extend(self._load_templates_from_directory(self.builtin_templates_dir))

        # Load user templates
        templates.extend(self._load_templates_from_directory(self.user_templates_dir))

        return templates

    def get_templates_by_category(self, category: str) -> List[ReportTemplate]:
        """Get templates filtered by category"""
        all_templates = self.get_all_templates()
        return [t for t in all_templates if t.category.lower() == category.lower()]

    def get_template_categories(self) -> List[str]:
        """Get list of all template categories"""
        all_templates = self.get_all_templates()
        categories = list(set(t.category for t in all_templates))
        return sorted(categories)

    def get_template_by_name(self, name: str) -> Optional[ReportTemplate]:
        """Get a specific template by name"""
        all_templates = self.get_all_templates()
        return next((t for t in all_templates if t.name == name), None)

    def save_user_template(self, template: ReportTemplate) -> bool:
        """Save a user-defined template"""
        try:
            filename = f"{template.name.lower().replace(' ', '_')}.json"
            filepath = os.path.join(self.user_templates_dir, filename)

            with open(filepath, 'w') as f:
                json.dump(template.to_dict(), f, indent=2)

            return True
        except Exception as e:
            print(f"Error saving user template {template.name}: {e}")
            return False

    def delete_user_template(self, template_name: str) -> bool:
        """Delete a user-defined template"""
        try:
            filename = f"{template_name.lower().replace(' ', '_')}.json"
            filepath = os.path.join(self.user_templates_dir, filename)

            if os.path.exists(filepath):
                os.remove(filepath)
                return True

            return False
        except Exception as e:
            print(f"Error deleting user template {template_name}: {e}")
            return False

    def _load_templates_from_directory(self, directory: str) -> List[ReportTemplate]:
        """Load templates from a directory"""
        templates = []

        if not os.path.exists(directory):
            return templates

        try:
            for filename in os.listdir(directory):
                if filename.endswith('.json'):
                    filepath = os.path.join(directory, filename)

                    try:
                        with open(filepath, 'r') as f:
                            data = json.load(f)

                        template = ReportTemplate.from_dict(data)
                        templates.append(template)

                    except Exception as e:
                        print(f"Error loading template from {filepath}: {e}")

        except Exception as e:
            print(f"Error reading templates directory {directory}: {e}")

        return templates

    def create_report_from_template(self, template_name: str, parameters: Dict[str, Any] = None) -> Optional[CustomReport]:
        """Create a custom report from a template"""
        template = self.get_template_by_name(template_name)

        if not template:
            return None

        # Create report with template configuration
        report = CustomReport(self.db_path, template.config)

        # Apply any additional parameters
        if parameters:
            for key, value in parameters.items():
                report.set_parameter(key, value)

        return report

    def export_template(self, template_name: str, export_path: str) -> bool:
        """Export a template to a file"""
        template = self.get_template_by_name(template_name)

        if not template:
            return False

        try:
            with open(export_path, 'w') as f:
                json.dump(template.to_dict(), f, indent=2)

            return True
        except Exception as e:
            print(f"Error exporting template {template_name}: {e}")
            return False

    def import_template(self, import_path: str, is_user_template: bool = True) -> bool:
        """Import a template from a file"""
        try:
            with open(import_path, 'r') as f:
                data = json.load(f)

            template = ReportTemplate.from_dict(data)

            if is_user_template:
                return self.save_user_template(template)
            else:
                self._save_builtin_template(template)
                return True

        except Exception as e:
            print(f"Error importing template from {import_path}: {e}")
            return False

    def search_templates(self, search_term: str) -> List[ReportTemplate]:
        """Search templates by name, description, or tags"""
        all_templates = self.get_all_templates()
        search_term = search_term.lower()

        matching_templates = []

        for template in all_templates:
            # Search in name
            if search_term in template.name.lower():
                matching_templates.append(template)
                continue

            # Search in description
            if search_term in template.description.lower():
                matching_templates.append(template)
                continue

            # Search in tags
            if any(search_term in tag.lower() for tag in template.tags):
                matching_templates.append(template)
                continue

        return matching_templates

    def get_template_usage_stats(self) -> Dict[str, Any]:
        """Get statistics about template usage"""
        all_templates = self.get_all_templates()

        stats = {
            'total_templates': len(all_templates),
            'builtin_templates': len(self._load_templates_from_directory(self.builtin_templates_dir)),
            'user_templates': len(self._load_templates_from_directory(self.user_templates_dir)),
            'categories': {},
            'most_recent': None
        }

        # Count by category
        for template in all_templates:
            category = template.category
            if category not in stats['categories']:
                stats['categories'][category] = 0
            stats['categories'][category] += 1

        # Find most recent template
        if all_templates:
            most_recent = max(all_templates, key=lambda t: t.created_date)
            stats['most_recent'] = {
                'name': most_recent.name,
                'created_date': most_recent.created_date,
                'author': most_recent.author
            }

        return stats

    def validate_template_config(self, config: Dict[str, Any]) -> List[str]:
        """Validate a template configuration and return any errors"""
        errors = []

        # Check required fields
        required_fields = ['selected_fields', 'criteria', 'grouping_fields', 'sorting_fields']
        for field in required_fields:
            if field not in config:
                errors.append(f"Missing required field: {field}")

        # Validate selected fields
        if 'selected_fields' in config:
            if not isinstance(config['selected_fields'], list):
                errors.append("selected_fields must be a list")
            elif len(config['selected_fields']) == 0:
                errors.append("At least one field must be selected")
            else:
                for i, field in enumerate(config['selected_fields']):
                    if not isinstance(field, dict):
                        errors.append(f"Field {i} must be a dictionary")
                    else:
                        required_field_keys = ['name', 'display_name', 'field_type']
                        for key in required_field_keys:
                            if key not in field:
                                errors.append(f"Field {i} missing required key: {key}")

        # Validate criteria
        if 'criteria' in config and config['criteria']:
            for i, criteria in enumerate(config['criteria']):
                if not isinstance(criteria, dict):
                    errors.append(f"Criteria {i} must be a dictionary")
                else:
                    required_criteria_keys = ['field', 'operator', 'value']
                    for key in required_criteria_keys:
                        if key not in criteria:
                            errors.append(f"Criteria {i} missing required key: {key}")

        # Validate calculated fields
        if 'calculated_fields' in config and config['calculated_fields']:
            for i, calc_field in enumerate(config['calculated_fields']):
                if not isinstance(calc_field, dict):
                    errors.append(f"Calculated field {i} must be a dictionary")
                else:
                    required_calc_keys = ['name', 'formula', 'type']
                    for key in required_calc_keys:
                        if key not in calc_field:
                            errors.append(f"Calculated field {i} missing required key: {key}")

        return errors

    def clone_template(self, template_name: str, new_name: str, new_description: str = None) -> bool:
        """Clone an existing template with a new name"""
        template = self.get_template_by_name(template_name)

        if not template:
            return False

        # Create new template with same config
        new_template = ReportTemplate(
            new_name,
            new_description or f"Copy of {template.description}",
            template.category,
            template.config.copy(),
            "User"
        )

        new_template.tags = template.tags.copy()

        return self.save_user_template(new_template)
