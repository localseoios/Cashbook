"""
Custom Report Implementation for Cashbook Application
Implements custom reports based on user-defined configurations from the report builder
"""
import sqlite3
import json
import re
from typing import Dict, List, Any, Optional
from model.report_framework import Report


class CustomReport(Report):
    """Custom report that can be configured through the report builder"""
    
    def __init__(self, db_path, report_config: Dict[str, Any] = None):
        super().__init__(db_path, "Custom Report", "User-defined custom report")
        self.report_config = report_config or {}
        
        # Parse configuration
        self.selected_fields = self.report_config.get('selected_fields', [])
        self.criteria = self.report_config.get('criteria', [])
        self.grouping_fields = self.report_config.get('grouping_fields', [])
        self.sorting_fields = self.report_config.get('sorting_fields', [])
        self.calculated_fields = self.report_config.get('calculated_fields', [])
        self.show_totals = self.report_config.get('show_totals', True)
        self.show_subtotals = self.report_config.get('show_subtotals', True)
    
    def generate(self):
        """Generate the custom report"""
        if not self.selected_fields:
            self.results = []
            return self.results
        
        # Check cache first
        if self.load_from_cache():
            return self.results
        
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Build and execute query
            query, params = self._build_query()
            cursor.execute(query, params)
            
            # Fetch results
            rows = cursor.fetchall()
            
            # Process results
            self.results = self._process_results(rows)
            
            # Save to cache
            self.save_to_cache()
            
            conn.close()
            return self.results
            
        except sqlite3.Error as e:
            print(f"Database error in custom report: {e}")
            self.results = []
            return self.results
    
    def _build_query(self):
        """Build SQL query based on configuration"""
        # Build SELECT clause
        select_fields = []
        table_aliases = {
            'transactions': 't',
            'accounts': 'a',
            'categories': 'c',
            'clients': 'cl',
            'invoices': 'i',
            'bills': 'b'
        }
        
        # Add selected fields
        for field_dict in self.selected_fields:
            field_name = field_dict['name']
            display_name = field_dict['display_name']
            
            # Handle calculated fields
            if field_dict.get('table') == 'calculated':
                calc_field = next((cf for cf in self.calculated_fields 
                                 if cf['name'] == display_name), None)
                if calc_field:
                    formula = self._process_formula(calc_field['formula'])
                    select_fields.append(f"({formula}) AS '{display_name}'")
                continue
            
            # Handle aggregation
            if field_dict.get('aggregation') and self.grouping_fields:
                agg_func = field_dict['aggregation']
                select_fields.append(f"{agg_func}({field_name}) AS '{display_name}'")
            else:
                select_fields.append(f"{field_name} AS '{display_name}'")
        
        # Add grouping fields to SELECT if not already included
        for group_field in self.grouping_fields:
            field_name = group_field['name']
            display_name = group_field['display_name']
            
            # Check if already in select fields
            if not any(sf for sf in select_fields if field_name in sf):
                select_fields.append(f"{field_name} AS '{display_name}'")
        
        select_clause = "SELECT " + ", ".join(select_fields)
        
        # Build FROM clause with JOINs
        from_clause = self._build_from_clause()
        
        # Build WHERE clause
        where_clause, params = self._build_where_clause()
        
        # Build GROUP BY clause
        group_by_clause = self._build_group_by_clause()
        
        # Build ORDER BY clause
        order_by_clause = self._build_order_by_clause()
        
        # Combine all clauses
        query_parts = [select_clause, from_clause]
        
        if where_clause:
            query_parts.append(where_clause)
        
        if group_by_clause:
            query_parts.append(group_by_clause)
        
        if order_by_clause:
            query_parts.append(order_by_clause)
        
        query = " ".join(query_parts)
        
        return query, params
    
    def _build_from_clause(self):
        """Build FROM clause with necessary JOINs"""
        # Determine which tables are needed
        tables_needed = set()
        
        # Check selected fields
        for field_dict in self.selected_fields:
            table = field_dict.get('table')
            if table and table != 'calculated':
                tables_needed.add(table)
        
        # Check criteria fields
        for criteria_dict in self.criteria:
            table = criteria_dict['field'].get('table')
            if table:
                tables_needed.add(table)
        
        # Check grouping fields
        for group_field in self.grouping_fields:
            table = group_field.get('table')
            if table:
                tables_needed.add(table)
        
        # Start with transactions as base table if needed
        if 'transactions' in tables_needed:
            from_clause = "FROM transactions t"
            
            # Add JOINs for other tables
            if 'accounts' in tables_needed:
                from_clause += " LEFT JOIN accounts a ON t.account_id = a.id"
            
            if 'categories' in tables_needed:
                from_clause += " LEFT JOIN categories c ON t.category_id = c.id"
            
            if 'clients' in tables_needed:
                from_clause += " LEFT JOIN clients cl ON t.client_id = cl.id"
        
        elif 'invoices' in tables_needed:
            from_clause = "FROM invoices i"
            
            if 'clients' in tables_needed:
                from_clause += " LEFT JOIN clients cl ON i.client_id = cl.id"
        
        elif 'bills' in tables_needed:
            from_clause = "FROM bills b"
        
        elif 'accounts' in tables_needed:
            from_clause = "FROM accounts a"
        
        elif 'categories' in tables_needed:
            from_clause = "FROM categories c"
        
        elif 'clients' in tables_needed:
            from_clause = "FROM clients cl"
        
        else:
            # Default to transactions
            from_clause = "FROM transactions t"
        
        return from_clause
    
    def _build_where_clause(self):
        """Build WHERE clause from criteria"""
        if not self.criteria:
            return "", []
        
        where_conditions = []
        params = []
        
        for criteria_dict in self.criteria:
            field_name = criteria_dict['field']['name']
            operator = criteria_dict['operator']
            value = criteria_dict['value']
            
            if operator == "=":
                where_conditions.append(f"{field_name} = ?")
                params.append(value)
            elif operator == "!=":
                where_conditions.append(f"{field_name} != ?")
                params.append(value)
            elif operator in [">", "<", ">=", "<="]:
                where_conditions.append(f"{field_name} {operator} ?")
                params.append(value)
            elif operator == "LIKE":
                where_conditions.append(f"{field_name} LIKE ?")
                params.append(f"%{value}%")
            elif operator == "IN":
                # Handle comma-separated values
                values = [v.strip() for v in str(value).split(',')]
                placeholders = ','.join(['?' for _ in values])
                where_conditions.append(f"{field_name} IN ({placeholders})")
                params.extend(values)
            elif operator == "BETWEEN":
                # Handle range values (e.g., "100,500")
                try:
                    values = [v.strip() for v in str(value).split(',')]
                    if len(values) == 2:
                        where_conditions.append(f"{field_name} BETWEEN ? AND ?")
                        params.extend(values)
                except:
                    pass  # Skip invalid BETWEEN values
        
        if where_conditions:
            return "WHERE " + " AND ".join(where_conditions), params
        
        return "", []
    
    def _build_group_by_clause(self):
        """Build GROUP BY clause"""
        if not self.grouping_fields:
            return ""
        
        group_fields = [field['name'] for field in self.grouping_fields]
        return "GROUP BY " + ", ".join(group_fields)
    
    def _build_order_by_clause(self):
        """Build ORDER BY clause"""
        if not self.sorting_fields:
            return ""
        
        order_fields = []
        for sort_field in self.sorting_fields:
            field_name = sort_field['field']
            direction = sort_field['direction']
            
            # Map display name to actual field name
            actual_field = None
            for field_dict in self.selected_fields:
                if field_dict['display_name'] == field_name:
                    actual_field = field_dict['name']
                    break
            
            if actual_field:
                order_fields.append(f"{actual_field} {direction}")
        
        if order_fields:
            return "ORDER BY " + ", ".join(order_fields)
        
        return ""
    
    def _process_formula(self, formula: str) -> str:
        """Process calculated field formula"""
        # Replace field references [field_name] with actual field names
        def replace_field_ref(match):
            field_ref = match.group(1)
            
            # Find the actual field name
            for field_dict in self.selected_fields:
                if field_dict['display_name'] == field_ref or field_dict['name'] == field_ref:
                    return field_dict['name']
            
            return field_ref  # Return as-is if not found
        
        # Replace [field_name] patterns
        processed_formula = re.sub(r'\[([^\]]+)\]', replace_field_ref, formula)
        
        return processed_formula
    
    def _process_results(self, rows):
        """Process query results"""
        results = []
        
        for row in rows:
            row_dict = dict(row)
            results.append(row_dict)
        
        # Add totals if requested
        if self.show_totals and results:
            totals_row = self._calculate_totals(results)
            if totals_row:
                results.append(totals_row)
        
        return results
    
    def _calculate_totals(self, results):
        """Calculate totals for numeric fields"""
        if not results:
            return None
        
        totals = {}
        numeric_fields = []
        
        # Identify numeric fields
        for field_dict in self.selected_fields:
            if field_dict['field_type'] == 'number':
                display_name = field_dict['display_name']
                numeric_fields.append(display_name)
                totals[display_name] = 0
        
        # Calculate totals
        for result in results:
            for field in numeric_fields:
                if field in result and result[field] is not None:
                    try:
                        totals[field] += float(result[field])
                    except (ValueError, TypeError):
                        pass
        
        # Create totals row
        if totals:
            totals_row = {field: "" for field in results[0].keys()}
            
            # Set first field to "TOTAL"
            first_field = list(totals_row.keys())[0]
            totals_row[first_field] = "TOTAL"
            
            # Set numeric totals
            for field, total in totals.items():
                totals_row[field] = total
            
            return totals_row
        
        return None
    
    def get_field_names(self):
        """Get list of field names for the report"""
        return [field['display_name'] for field in self.selected_fields]
    
    def get_report_summary(self):
        """Get a summary of the report configuration"""
        summary = {
            'total_fields': len(self.selected_fields),
            'total_criteria': len(self.criteria),
            'has_grouping': len(self.grouping_fields) > 0,
            'has_sorting': len(self.sorting_fields) > 0,
            'has_calculated_fields': len(self.calculated_fields) > 0,
            'show_totals': self.show_totals
        }
        
        return summary
