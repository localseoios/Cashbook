"""
Specialized Financial Reports for Cashbook Application
Implements aged balance reports, tax reports, cash flow forecasting, and KPI dashboards
"""
import sqlite3
import json
from datetime import datetime, timedelta, date
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal
from model.report_framework import Report


class AgedBalanceReport(Report):
    """Aged balance report for accounts receivable and payable"""
    
    def __init__(self, db_path: str, report_type: str = "receivable", as_of_date: str = None):
        title = f"Aged {report_type.title()} Report"
        description = f"Aging analysis of {report_type} balances"
        super().__init__(db_path, title, description)
        
        self.report_type = report_type  # 'receivable' or 'payable'
        self.as_of_date = as_of_date or datetime.now().strftime('%Y-%m-%d')
        self.aging_buckets = [
            ('Current', 0, 0),
            ('1-30 Days', 1, 30),
            ('31-60 Days', 31, 60),
            ('61-90 Days', 61, 90),
            ('Over 90 Days', 91, 999999)
        ]
    
    def generate(self):
        """Generate aged balance report"""
        if self.load_from_cache():
            return self.results
        
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if self.report_type == "receivable":
                self.results = self._generate_receivable_aging(cursor)
            else:
                self.results = self._generate_payable_aging(cursor)
            
            self.save_to_cache()
            conn.close()
            
            return self.results
            
        except sqlite3.Error as e:
            print(f"Database error in aged balance report: {e}")
            self.results = []
            return self.results
    
    def _generate_receivable_aging(self, cursor):
        """Generate accounts receivable aging"""
        # Get outstanding invoices
        query = """
        SELECT 
            i.id,
            i.invoice_number,
            i.client_id,
            c.name as client_name,
            i.amount,
            i.due_date,
            i.status,
            COALESCE(SUM(p.amount), 0) as paid_amount
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        LEFT JOIN payments p ON i.id = p.invoice_id
        WHERE i.status IN ('Outstanding', 'Overdue', 'Partial')
        GROUP BY i.id, i.invoice_number, i.client_id, c.name, i.amount, i.due_date, i.status
        HAVING i.amount > COALESCE(SUM(p.amount), 0)
        ORDER BY c.name, i.due_date
        """
        
        cursor.execute(query)
        invoices = cursor.fetchall()
        
        results = []
        client_totals = {}
        
        for invoice in invoices:
            outstanding_amount = float(invoice['amount']) - float(invoice['paid_amount'])
            days_overdue = self._calculate_days_overdue(invoice['due_date'])
            aging_bucket = self._get_aging_bucket(days_overdue)
            
            # Client summary
            client_name = invoice['client_name']
            if client_name not in client_totals:
                client_totals[client_name] = {bucket[0]: 0 for bucket in self.aging_buckets}
                client_totals[client_name]['Total'] = 0
            
            client_totals[client_name][aging_bucket] += outstanding_amount
            client_totals[client_name]['Total'] += outstanding_amount
            
            # Individual invoice record
            results.append({
                'Client': client_name,
                'Invoice Number': invoice['invoice_number'],
                'Due Date': invoice['due_date'],
                'Days Overdue': days_overdue,
                'Outstanding Amount': outstanding_amount,
                'Aging Bucket': aging_bucket,
                'Status': invoice['status']
            })
        
        # Add client summary rows
        summary_results = []
        for client, totals in client_totals.items():
            summary_results.append({
                'Client': f"TOTAL - {client}",
                'Invoice Number': '',
                'Due Date': '',
                'Days Overdue': '',
                'Outstanding Amount': totals['Total'],
                'Current': totals['Current'],
                '1-30 Days': totals['1-30 Days'],
                '31-60 Days': totals['31-60 Days'],
                '61-90 Days': totals['61-90 Days'],
                'Over 90 Days': totals['Over 90 Days']
            })
        
        # Add grand total
        grand_totals = {bucket[0]: 0 for bucket in self.aging_buckets}
        grand_total = 0
        
        for totals in client_totals.values():
            for bucket_name in grand_totals:
                grand_totals[bucket_name] += totals[bucket_name]
            grand_total += totals['Total']
        
        summary_results.append({
            'Client': 'GRAND TOTAL',
            'Invoice Number': '',
            'Due Date': '',
            'Days Overdue': '',
            'Outstanding Amount': grand_total,
            'Current': grand_totals['Current'],
            '1-30 Days': grand_totals['1-30 Days'],
            '31-60 Days': grand_totals['31-60 Days'],
            '61-90 Days': grand_totals['61-90 Days'],
            'Over 90 Days': grand_totals['Over 90 Days']
        })
        
        return results + summary_results
    
    def _generate_payable_aging(self, cursor):
        """Generate accounts payable aging"""
        # Get outstanding bills
        query = """
        SELECT 
            b.id,
            b.payee,
            b.amount,
            b.due_date,
            b.status,
            b.description,
            COALESCE(SUM(p.amount), 0) as paid_amount
        FROM bills b
        LEFT JOIN bill_payments p ON b.id = p.bill_id
        WHERE b.status IN ('Outstanding', 'Overdue', 'Partial')
        GROUP BY b.id, b.payee, b.amount, b.due_date, b.status, b.description
        HAVING b.amount > COALESCE(SUM(p.amount), 0)
        ORDER BY b.payee, b.due_date
        """
        
        cursor.execute(query)
        bills = cursor.fetchall()
        
        results = []
        payee_totals = {}
        
        for bill in bills:
            outstanding_amount = float(bill['amount']) - float(bill['paid_amount'])
            days_overdue = self._calculate_days_overdue(bill['due_date'])
            aging_bucket = self._get_aging_bucket(days_overdue)
            
            # Payee summary
            payee = bill['payee']
            if payee not in payee_totals:
                payee_totals[payee] = {bucket[0]: 0 for bucket in self.aging_buckets}
                payee_totals[payee]['Total'] = 0
            
            payee_totals[payee][aging_bucket] += outstanding_amount
            payee_totals[payee]['Total'] += outstanding_amount
            
            # Individual bill record
            results.append({
                'Payee': payee,
                'Description': bill['description'],
                'Due Date': bill['due_date'],
                'Days Overdue': days_overdue,
                'Outstanding Amount': outstanding_amount,
                'Aging Bucket': aging_bucket,
                'Status': bill['status']
            })
        
        return results
    
    def _calculate_days_overdue(self, due_date_str: str) -> int:
        """Calculate days overdue from due date"""
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
            as_of = datetime.strptime(self.as_of_date, '%Y-%m-%d').date()
            return max(0, (as_of - due_date).days)
        except:
            return 0
    
    def _get_aging_bucket(self, days_overdue: int) -> str:
        """Get aging bucket for days overdue"""
        for bucket_name, min_days, max_days in self.aging_buckets:
            if min_days <= days_overdue <= max_days:
                return bucket_name
        return "Over 90 Days"


class TaxReport(Report):
    """Tax report for deductible expenses and income"""
    
    def __init__(self, db_path: str, tax_year: int = None, report_type: str = "summary"):
        self.tax_year = tax_year or datetime.now().year
        self.report_type = report_type  # 'summary', 'detailed', 'schedule_c'
        
        title = f"Tax Report {self.tax_year} - {report_type.title()}"
        description = f"Tax report for {self.tax_year} showing deductible expenses and income"
        super().__init__(db_path, title, description)
    
    def generate(self):
        """Generate tax report"""
        if self.load_from_cache():
            return self.results
        
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if self.report_type == "summary":
                self.results = self._generate_tax_summary(cursor)
            elif self.report_type == "detailed":
                self.results = self._generate_detailed_tax_report(cursor)
            elif self.report_type == "schedule_c":
                self.results = self._generate_schedule_c_report(cursor)
            
            self.save_to_cache()
            conn.close()
            
            return self.results
            
        except sqlite3.Error as e:
            print(f"Database error in tax report: {e}")
            self.results = []
            return self.results
    
    def _generate_tax_summary(self, cursor):
        """Generate tax summary report"""
        # Get tax-deductible expenses by category
        query = """
        SELECT 
            c.name as category,
            c.tax_deductible,
            SUM(t.amount) as total_amount,
            COUNT(t.id) as transaction_count
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE strftime('%Y', t.date) = ?
        AND t.type = 'Expense'
        AND c.tax_deductible = 1
        GROUP BY c.id, c.name, c.tax_deductible
        ORDER BY total_amount DESC
        """
        
        cursor.execute(query, (str(self.tax_year),))
        expenses = cursor.fetchall()
        
        # Get business income
        income_query = """
        SELECT 
            c.name as category,
            SUM(t.amount) as total_amount,
            COUNT(t.id) as transaction_count
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE strftime('%Y', t.date) = ?
        AND t.type = 'Income'
        AND c.business_income = 1
        GROUP BY c.id, c.name
        ORDER BY total_amount DESC
        """
        
        cursor.execute(income_query, (str(self.tax_year),))
        income = cursor.fetchall()
        
        results = []
        
        # Add income section
        results.append({
            'Section': 'BUSINESS INCOME',
            'Category': '',
            'Amount': '',
            'Count': '',
            'Tax Savings': '',
            'Notes': ''
        })
        
        total_income = 0
        for inc in income:
            amount = float(inc['total_amount'])
            total_income += amount
            results.append({
                'Section': 'Income',
                'Category': inc['category'],
                'Amount': amount,
                'Count': inc['transaction_count'],
                'Tax Savings': '',
                'Notes': 'Business Income'
            })
        
        results.append({
            'Section': 'TOTAL INCOME',
            'Category': '',
            'Amount': total_income,
            'Count': '',
            'Tax Savings': '',
            'Notes': ''
        })
        
        # Add expenses section
        results.append({
            'Section': 'TAX DEDUCTIBLE EXPENSES',
            'Category': '',
            'Amount': '',
            'Count': '',
            'Tax Savings': '',
            'Notes': ''
        })
        
        total_deductions = 0
        for expense in expenses:
            amount = float(expense['total_amount'])
            total_deductions += amount
            
            # Calculate estimated tax savings (assuming 25% tax rate)
            tax_savings = amount * 0.25
            
            results.append({
                'Section': 'Expense',
                'Category': expense['category'],
                'Amount': amount,
                'Count': expense['transaction_count'],
                'Tax Savings': tax_savings,
                'Notes': 'Tax Deductible'
            })
        
        results.append({
            'Section': 'TOTAL DEDUCTIONS',
            'Category': '',
            'Amount': total_deductions,
            'Count': '',
            'Tax Savings': total_deductions * 0.25,
            'Notes': ''
        })
        
        # Add summary
        net_income = total_income - total_deductions
        results.append({
            'Section': 'NET BUSINESS INCOME',
            'Category': '',
            'Amount': net_income,
            'Count': '',
            'Tax Savings': '',
            'Notes': 'Income - Deductions'
        })
        
        return results
    
    def _generate_detailed_tax_report(self, cursor):
        """Generate detailed tax report with individual transactions"""
        query = """
        SELECT 
            t.date,
            t.description,
            t.amount,
            t.type,
            c.name as category,
            c.tax_deductible,
            a.name as account,
            t.notes
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        JOIN accounts a ON t.account_id = a.id
        WHERE strftime('%Y', t.date) = ?
        AND ((t.type = 'Expense' AND c.tax_deductible = 1) 
             OR (t.type = 'Income' AND c.business_income = 1))
        ORDER BY t.date, c.name
        """
        
        cursor.execute(query, (str(self.tax_year),))
        transactions = cursor.fetchall()
        
        results = []
        for trans in transactions:
            results.append({
                'Date': trans['date'],
                'Description': trans['description'],
                'Category': trans['category'],
                'Type': trans['type'],
                'Amount': float(trans['amount']),
                'Account': trans['account'],
                'Tax Status': 'Deductible' if trans['tax_deductible'] else 'Business Income',
                'Notes': trans['notes'] or ''
            })
        
        return results
    
    def _generate_schedule_c_report(self, cursor):
        """Generate Schedule C format report"""
        # This would map categories to Schedule C line items
        schedule_c_mapping = {
            'Advertising': 'Line 8 - Advertising',
            'Car and truck expenses': 'Line 9 - Car and truck expenses',
            'Commissions and fees': 'Line 10 - Commissions and fees',
            'Contract labor': 'Line 11 - Contract labor',
            'Depletion': 'Line 12 - Depletion',
            'Depreciation': 'Line 13 - Depreciation',
            'Employee benefit programs': 'Line 14 - Employee benefit programs',
            'Insurance': 'Line 15 - Insurance',
            'Interest': 'Line 16a - Interest',
            'Legal and professional services': 'Line 17 - Legal and professional services',
            'Office expense': 'Line 18 - Office expense',
            'Pension and profit-sharing plans': 'Line 19 - Pension and profit-sharing plans',
            'Rent or lease': 'Line 20a - Rent or lease',
            'Repairs and maintenance': 'Line 21 - Repairs and maintenance',
            'Supplies': 'Line 22 - Supplies',
            'Taxes and licenses': 'Line 23 - Taxes and licenses',
            'Travel': 'Line 24a - Travel',
            'Meals': 'Line 24b - Meals',
            'Utilities': 'Line 25 - Utilities',
            'Wages': 'Line 26 - Wages',
            'Other expenses': 'Line 27a - Other expenses'
        }
        
        query = """
        SELECT 
            c.name as category,
            SUM(t.amount) as total_amount
        FROM transactions t
        JOIN categories c ON t.category_id = c.id
        WHERE strftime('%Y', t.date) = ?
        AND t.type = 'Expense'
        AND c.tax_deductible = 1
        GROUP BY c.id, c.name
        ORDER BY c.name
        """
        
        cursor.execute(query, (str(self.tax_year),))
        expenses = cursor.fetchall()
        
        results = []
        for expense in expenses:
            category = expense['category']
            amount = float(expense['total_amount'])
            
            # Map to Schedule C line item
            schedule_line = schedule_c_mapping.get(category, 'Line 27a - Other expenses')
            
            results.append({
                'Schedule C Line': schedule_line,
                'Category': category,
                'Amount': amount,
                'Form Reference': schedule_line.split(' - ')[0]
            })
        
        return results


class CashFlowForecast(Report):
    """Cash flow forecasting report"""
    
    def __init__(self, db_path: str, forecast_months: int = 12):
        self.forecast_months = forecast_months
        title = f"Cash Flow Forecast - {forecast_months} Months"
        description = f"Cash flow projection for the next {forecast_months} months"
        super().__init__(db_path, title, description)
    
    def generate(self):
        """Generate cash flow forecast"""
        if self.load_from_cache():
            return self.results
        
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get historical data for trend analysis
            historical_data = self._get_historical_data(cursor)
            
            # Get scheduled/recurring items
            scheduled_items = self._get_scheduled_items(cursor)
            
            # Generate forecast
            self.results = self._generate_forecast(historical_data, scheduled_items)
            
            self.save_to_cache()
            conn.close()
            
            return self.results
            
        except sqlite3.Error as e:
            print(f"Database error in cash flow forecast: {e}")
            self.results = []
            return self.results
    
    def _get_historical_data(self, cursor):
        """Get historical cash flow data for trend analysis"""
        # Get last 12 months of data
        query = """
        SELECT 
            strftime('%Y-%m', t.date) as month,
            t.type,
            SUM(t.amount) as total_amount
        FROM transactions t
        WHERE t.date >= date('now', '-12 months')
        GROUP BY strftime('%Y-%m', t.date), t.type
        ORDER BY month, t.type
        """
        
        cursor.execute(query)
        return cursor.fetchall()
    
    def _get_scheduled_items(self, cursor):
        """Get scheduled/recurring transactions"""
        # This would get recurring bills and invoices
        # For now, return empty list
        return []
    
    def _generate_forecast(self, historical_data, scheduled_items):
        """Generate cash flow forecast based on historical trends"""
        # Calculate monthly averages from historical data
        monthly_income = {}
        monthly_expenses = {}
        
        for row in historical_data:
            month = row['month']
            amount = float(row['total_amount'])
            
            if row['type'] == 'Income':
                monthly_income[month] = amount
            else:
                monthly_expenses[month] = amount
        
        # Calculate averages
        avg_income = sum(monthly_income.values()) / len(monthly_income) if monthly_income else 0
        avg_expenses = sum(monthly_expenses.values()) / len(monthly_expenses) if monthly_expenses else 0
        
        # Generate forecast for next months
        results = []
        current_date = datetime.now()
        running_balance = self._get_current_balance()
        
        for i in range(self.forecast_months):
            forecast_date = current_date + timedelta(days=30 * i)
            month_str = forecast_date.strftime('%Y-%m')
            
            # Apply some growth/decline trends (simplified)
            projected_income = avg_income * (1 + 0.02 * i)  # 2% growth
            projected_expenses = avg_expenses * (1 + 0.01 * i)  # 1% inflation
            
            net_cash_flow = projected_income - projected_expenses
            running_balance += net_cash_flow
            
            results.append({
                'Month': month_str,
                'Projected Income': projected_income,
                'Projected Expenses': projected_expenses,
                'Net Cash Flow': net_cash_flow,
                'Ending Balance': running_balance,
                'Cash Flow Trend': 'Positive' if net_cash_flow > 0 else 'Negative'
            })
        
        return results
    
    def _get_current_balance(self):
        """Get current total balance across all accounts"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            cursor = conn.cursor()
            
            cursor.execute("SELECT SUM(current_balance) FROM accounts WHERE type != 'Credit Card'")
            result = cursor.fetchone()
            
            conn.close()
            return float(result[0]) if result[0] else 0
        except:
            return 0


class KPIDashboard(Report):
    """Key Performance Indicators dashboard report"""

    def __init__(self, db_path: str, period: str = "monthly", periods_count: int = 12):
        self.period = period  # 'monthly', 'quarterly', 'yearly'
        self.periods_count = periods_count

        title = f"KPI Dashboard - {period.title()} ({periods_count} periods)"
        description = f"Key performance indicators dashboard showing {period} trends"
        super().__init__(db_path, title, description)

    def generate(self):
        """Generate KPI dashboard"""
        if self.load_from_cache():
            return self.results

        try:
            conn = sqlite3.connect(self.db_path, timeout=30)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            self.results = self._generate_kpi_data(cursor)

            self.save_to_cache()
            conn.close()

            return self.results

        except sqlite3.Error as e:
            print(f"Database error in KPI dashboard: {e}")
            self.results = []
            return self.results

    def _generate_kpi_data(self, cursor):
        """Generate KPI data based on period"""
        if self.period == "monthly":
            date_format = '%Y-%m'
            date_interval = '-1 month'
        elif self.period == "quarterly":
            date_format = '%Y-Q%q'
            date_interval = '-3 months'
        else:  # yearly
            date_format = '%Y'
            date_interval = '-1 year'

        # Get financial data by period
        query = f"""
        SELECT
            strftime('{date_format}', t.date) as period,
            t.type,
            SUM(t.amount) as total_amount,
            COUNT(t.id) as transaction_count,
            AVG(t.amount) as avg_amount
        FROM transactions t
        WHERE t.date >= date('now', '{date_interval}', 'start of month', '-{self.periods_count-1} months')
        GROUP BY strftime('{date_format}', t.date), t.type
        ORDER BY period DESC
        """

        cursor.execute(query)
        financial_data = cursor.fetchall()

        # Get client/invoice data
        invoice_query = f"""
        SELECT
            strftime('{date_format}', i.date) as period,
            COUNT(DISTINCT i.client_id) as unique_clients,
            COUNT(i.id) as invoice_count,
            SUM(i.amount) as total_invoiced,
            AVG(i.amount) as avg_invoice_amount
        FROM invoices i
        WHERE i.date >= date('now', '{date_interval}', 'start of month', '-{self.periods_count-1} months')
        GROUP BY strftime('{date_format}', i.date)
        ORDER BY period DESC
        """

        cursor.execute(invoice_query)
        invoice_data = cursor.fetchall()

        # Process and combine data
        results = self._process_kpi_data(financial_data, invoice_data)

        return results

    def _process_kpi_data(self, financial_data, invoice_data):
        """Process and combine KPI data"""
        # Organize financial data by period
        periods_data = {}

        for row in financial_data:
            period = row['period']
            if period not in periods_data:
                periods_data[period] = {
                    'period': period,
                    'income': 0,
                    'expenses': 0,
                    'income_transactions': 0,
                    'expense_transactions': 0,
                    'avg_income': 0,
                    'avg_expense': 0
                }

            if row['type'] == 'Income':
                periods_data[period]['income'] = float(row['total_amount'])
                periods_data[period]['income_transactions'] = row['transaction_count']
                periods_data[period]['avg_income'] = float(row['avg_amount'])
            else:
                periods_data[period]['expenses'] = float(row['total_amount'])
                periods_data[period]['expense_transactions'] = row['transaction_count']
                periods_data[period]['avg_expense'] = float(row['avg_amount'])

        # Add invoice data
        for row in invoice_data:
            period = row['period']
            if period in periods_data:
                periods_data[period].update({
                    'unique_clients': row['unique_clients'],
                    'invoice_count': row['invoice_count'],
                    'total_invoiced': float(row['total_invoiced']),
                    'avg_invoice_amount': float(row['avg_invoice_amount'])
                })

        # Calculate KPIs
        results = []
        previous_period_data = None

        for period, data in sorted(periods_data.items(), reverse=True):
            # Basic financial KPIs
            net_income = data['income'] - data['expenses']
            profit_margin = (net_income / data['income'] * 100) if data['income'] > 0 else 0
            expense_ratio = (data['expenses'] / data['income'] * 100) if data['income'] > 0 else 0

            # Growth calculations (compared to previous period)
            income_growth = 0
            expense_growth = 0
            net_income_growth = 0

            if previous_period_data:
                if previous_period_data['income'] > 0:
                    income_growth = ((data['income'] - previous_period_data['income']) / previous_period_data['income']) * 100

                if previous_period_data['expenses'] > 0:
                    expense_growth = ((data['expenses'] - previous_period_data['expenses']) / previous_period_data['expenses']) * 100

                prev_net = previous_period_data['income'] - previous_period_data['expenses']
                if prev_net != 0:
                    net_income_growth = ((net_income - prev_net) / abs(prev_net)) * 100

            # Client/Invoice KPIs
            revenue_per_client = (data.get('total_invoiced', 0) / data.get('unique_clients', 1)) if data.get('unique_clients', 0) > 0 else 0

            # Efficiency KPIs
            total_transactions = data['income_transactions'] + data['expense_transactions']
            avg_transaction_size = ((data['income'] + data['expenses']) / total_transactions) if total_transactions > 0 else 0

            kpi_record = {
                'Period': period,
                'Total Income': data['income'],
                'Total Expenses': data['expenses'],
                'Net Income': net_income,
                'Profit Margin %': round(profit_margin, 2),
                'Expense Ratio %': round(expense_ratio, 2),
                'Income Growth %': round(income_growth, 2),
                'Expense Growth %': round(expense_growth, 2),
                'Net Income Growth %': round(net_income_growth, 2),
                'Total Transactions': total_transactions,
                'Avg Transaction Size': round(avg_transaction_size, 2),
                'Unique Clients': data.get('unique_clients', 0),
                'Total Invoices': data.get('invoice_count', 0),
                'Revenue per Client': round(revenue_per_client, 2),
                'Avg Invoice Amount': round(data.get('avg_invoice_amount', 0), 2),
                'Cash Flow Trend': 'Positive' if net_income > 0 else 'Negative',
                'Performance Rating': self._calculate_performance_rating(profit_margin, income_growth, expense_ratio)
            }

            results.append(kpi_record)
            previous_period_data = data

        return results

    def _calculate_performance_rating(self, profit_margin, income_growth, expense_ratio):
        """Calculate overall performance rating"""
        score = 0

        # Profit margin scoring
        if profit_margin >= 20:
            score += 3
        elif profit_margin >= 10:
            score += 2
        elif profit_margin >= 0:
            score += 1

        # Income growth scoring
        if income_growth >= 10:
            score += 3
        elif income_growth >= 5:
            score += 2
        elif income_growth >= 0:
            score += 1

        # Expense ratio scoring (lower is better)
        if expense_ratio <= 60:
            score += 3
        elif expense_ratio <= 80:
            score += 2
        elif expense_ratio <= 100:
            score += 1

        # Convert score to rating
        if score >= 8:
            return "Excellent"
        elif score >= 6:
            return "Good"
        elif score >= 4:
            return "Fair"
        else:
            return "Poor"
