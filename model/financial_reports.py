import datetime
from model.report_framework import FinancialReport


class IncomeStatementReport(FinancialReport):
    """Income statement report showing income, expenses, and net income"""
    
    def __init__(self, db_path):
        super().__init__(db_path, "Income Statement", "Income statement showing income, expenses, and net income")
    
    def generate(self):
        """Generate the income statement report"""
        # Get parameters
        date_from = self.get_parameter("date_from")
        date_to = self.get_parameter("date_to")
        account_id = self.get_parameter("account_id")
        
        # Check if report is in cache
        if self.load_from_cache():
            return self.results
        
        # Generate report
        try:
            conn, cursor = self._get_connection()
            
            # Get income by category
            income_query = """
            SELECT c.name as category_name, SUM(t.amount) as total_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type = 'income'
            """
            
            income_params = []
            
            # Add filters
            if date_from:
                income_query += " AND t.date >= ?"
                income_params.append(date_from)
            
            if date_to:
                income_query += " AND t.date <= ?"
                income_params.append(date_to)
            
            if account_id:
                income_query += " AND t.account_id = ?"
                income_params.append(account_id)
            
            # Group by category
            income_query += " GROUP BY c.name"
            
            # Get expenses by category
            expense_query = """
            SELECT c.name as category_name, SUM(t.amount) as total_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type = 'expense'
            """
            
            expense_params = []
            
            # Add filters
            if date_from:
                expense_query += " AND t.date >= ?"
                expense_params.append(date_from)
            
            if date_to:
                expense_query += " AND t.date <= ?"
                expense_params.append(date_to)
            
            if account_id:
                expense_query += " AND t.account_id = ?"
                expense_params.append(account_id)
            
            # Group by category
            expense_query += " GROUP BY c.name"
            
            # Get total income
            total_income_query = """
            SELECT SUM(t.amount) as total_income
            FROM transactions t
            WHERE t.type = 'income'
            """
            
            total_income_params = []
            
            # Add filters
            if date_from:
                total_income_query += " AND t.date >= ?"
                total_income_params.append(date_from)
            
            if date_to:
                total_income_query += " AND t.date <= ?"
                total_income_params.append(date_to)
            
            if account_id:
                total_income_query += " AND t.account_id = ?"
                total_income_params.append(account_id)
            
            # Get total expenses
            total_expense_query = """
            SELECT SUM(t.amount) as total_expenses
            FROM transactions t
            WHERE t.type = 'expense'
            """
            
            total_expense_params = []
            
            # Add filters
            if date_from:
                total_expense_query += " AND t.date >= ?"
                total_expense_params.append(date_from)
            
            if date_to:
                total_expense_query += " AND t.date <= ?"
                total_expense_params.append(date_to)
            
            if account_id:
                total_expense_query += " AND t.account_id = ?"
                total_expense_params.append(account_id)
            
            # Execute queries
            cursor.execute(income_query, income_params)
            income_categories = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute(expense_query, expense_params)
            expense_categories = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute(total_income_query, total_income_params)
            total_income = cursor.fetchone()["total_income"] or 0
            
            cursor.execute(total_expense_query, total_expense_params)
            total_expenses = cursor.fetchone()["total_expenses"] or 0
            
            # Calculate net income
            net_income = total_income - total_expenses
            
            # Create report results
            self.results = {
                "income_categories": income_categories,
                "expense_categories": expense_categories,
                "total_income": total_income,
                "total_expenses": total_expenses,
                "net_income": net_income
            }
            
            # Close connection
            conn.close()
            
            # Save to cache
            self.save_to_cache()
            
            return self.results
            
        except Exception as e:
            print(f"Error generating income statement report: {str(e)}")
            return None


class BalanceSheetReport(FinancialReport):
    """Balance sheet report showing assets, liabilities, and equity"""
    
    def __init__(self, db_path):
        super().__init__(db_path, "Balance Sheet", "Balance sheet showing assets, liabilities, and equity")
    
    def generate(self):
        """Generate the balance sheet report"""
        # Get parameters
        date = self.get_parameter("date", datetime.datetime.now().strftime("%Y-%m-%d"))
        
        # Check if report is in cache
        if self.load_from_cache():
            return self.results
        
        # Generate report
        try:
            conn, cursor = self._get_connection()
            
            # Get assets (accounts with positive balance)
            assets_query = """
            SELECT a.id, a.name, a.type, a.current_balance
            FROM accounts a
            WHERE a.current_balance >= 0
            """
            
            # Get liabilities (accounts with negative balance)
            liabilities_query = """
            SELECT a.id, a.name, a.type, a.current_balance
            FROM accounts a
            WHERE a.current_balance < 0
            """
            
            # Execute queries
            cursor.execute(assets_query)
            assets = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute(liabilities_query)
            liabilities = [dict(row) for row in cursor.fetchall()]
            
            # Calculate totals
            total_assets = sum(asset["current_balance"] for asset in assets)
            total_liabilities = sum(abs(liability["current_balance"]) for liability in liabilities)
            
            # Calculate equity
            equity = total_assets - total_liabilities
            
            # Create report results
            self.results = {
                "assets": assets,
                "liabilities": liabilities,
                "total_assets": total_assets,
                "total_liabilities": total_liabilities,
                "equity": equity,
                "date": date
            }
            
            # Close connection
            conn.close()
            
            # Save to cache
            self.save_to_cache()
            
            return self.results
            
        except Exception as e:
            print(f"Error generating balance sheet report: {str(e)}")
            return None


class CashFlowReport(FinancialReport):
    """Cash flow report showing cash inflows and outflows"""
    
    def __init__(self, db_path):
        super().__init__(db_path, "Cash Flow", "Cash flow report showing cash inflows and outflows")
    
    def generate(self):
        """Generate the cash flow report"""
        # Get parameters
        date_from = self.get_parameter("date_from")
        date_to = self.get_parameter("date_to")
        account_id = self.get_parameter("account_id")
        
        # Check if report is in cache
        if self.load_from_cache():
            return self.results
        
        # Generate report
        try:
            conn, cursor = self._get_connection()
            
            # Get cash inflows by month
            inflow_query = """
            SELECT strftime('%Y-%m', t.date) as month,
                   SUM(t.amount) as total_amount
            FROM transactions t
            WHERE t.type = 'income'
            """
            
            inflow_params = []
            
            # Add filters
            if date_from:
                inflow_query += " AND t.date >= ?"
                inflow_params.append(date_from)
            
            if date_to:
                inflow_query += " AND t.date <= ?"
                inflow_params.append(date_to)
            
            if account_id:
                inflow_query += " AND t.account_id = ?"
                inflow_params.append(account_id)
            
            # Group by month
            inflow_query += " GROUP BY month ORDER BY month"
            
            # Get cash outflows by month
            outflow_query = """
            SELECT strftime('%Y-%m', t.date) as month,
                   SUM(t.amount) as total_amount
            FROM transactions t
            WHERE t.type = 'expense'
            """
            
            outflow_params = []
            
            # Add filters
            if date_from:
                outflow_query += " AND t.date >= ?"
                outflow_params.append(date_from)
            
            if date_to:
                outflow_query += " AND t.date <= ?"
                outflow_params.append(date_to)
            
            if account_id:
                outflow_query += " AND t.account_id = ?"
                outflow_params.append(account_id)
            
            # Group by month
            outflow_query += " GROUP BY month ORDER BY month"
            
            # Execute queries
            cursor.execute(inflow_query, inflow_params)
            inflows = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute(outflow_query, outflow_params)
            outflows = [dict(row) for row in cursor.fetchall()]
            
            # Create a combined result with net cash flow
            months = set()
            for inflow in inflows:
                months.add(inflow["month"])
            for outflow in outflows:
                months.add(outflow["month"])
            
            months = sorted(list(months))
            
            # Create a map for quick lookup
            inflow_map = {inflow["month"]: inflow["total_amount"] for inflow in inflows}
            outflow_map = {outflow["month"]: outflow["total_amount"] for outflow in outflows}
            
            # Create combined results
            combined_results = []
            for month in months:
                inflow_amount = inflow_map.get(month, 0) or 0
                outflow_amount = outflow_map.get(month, 0) or 0
                net_flow = inflow_amount - outflow_amount
                
                combined_results.append({
                    "month": month,
                    "inflow": inflow_amount,
                    "outflow": outflow_amount,
                    "net_flow": net_flow
                })
            
            # Calculate totals
            total_inflow = sum(inflow_map.values())
            total_outflow = sum(outflow_map.values())
            total_net_flow = total_inflow - total_outflow
            
            # Create report results
            self.results = {
                "monthly_flows": combined_results,
                "total_inflow": total_inflow,
                "total_outflow": total_outflow,
                "total_net_flow": total_net_flow
            }
            
            # Close connection
            conn.close()
            
            # Save to cache
            self.save_to_cache()
            
            return self.results
            
        except Exception as e:
            print(f"Error generating cash flow report: {str(e)}")
            return None


class BudgetComparisonReport(FinancialReport):
    """Budget comparison report showing actual vs. budgeted amounts"""
    
    def __init__(self, db_path):
        super().__init__(db_path, "Budget Comparison", "Budget comparison report showing actual vs. budgeted amounts")
    
    def generate(self):
        """Generate the budget comparison report"""
        # Get parameters
        date_from = self.get_parameter("date_from")
        date_to = self.get_parameter("date_to")
        budget_id = self.get_parameter("budget_id")
        
        # Check if report is in cache
        if self.load_from_cache():
            return self.results
        
        # Generate report
        try:
            conn, cursor = self._get_connection()
            
            # Check if budget table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='budgets'")
            if not cursor.fetchone():
                # No budget table, return empty results
                self.results = {
                    "categories": [],
                    "total_budgeted": 0,
                    "total_actual": 0,
                    "total_variance": 0
                }
                return self.results
            
            # Get budget items
            budget_query = """
            SELECT b.id, b.category_id, c.name as category_name, b.amount as budgeted_amount
            FROM budgets b
            LEFT JOIN categories c ON b.category_id = c.id
            WHERE b.budget_id = ?
            """
            
            # Get actual expenses by category
            actual_query = """
            SELECT t.category_id, SUM(t.amount) as actual_amount
            FROM transactions t
            WHERE t.type = 'expense'
            """
            
            actual_params = []
            
            # Add filters
            if date_from:
                actual_query += " AND t.date >= ?"
                actual_params.append(date_from)
            
            if date_to:
                actual_query += " AND t.date <= ?"
                actual_params.append(date_to)
            
            # Group by category
            actual_query += " GROUP BY t.category_id"
            
            # Execute queries
            cursor.execute(budget_query, (budget_id,))
            budget_items = [dict(row) for row in cursor.fetchall()]
            
            cursor.execute(actual_query, actual_params)
            actual_expenses = [dict(row) for row in cursor.fetchall()]
            
            # Create a map for quick lookup
            actual_map = {expense["category_id"]: expense["actual_amount"] for expense in actual_expenses if expense["category_id"]}
            
            # Create combined results
            categories = []
            total_budgeted = 0
            total_actual = 0
            
            for item in budget_items:
                category_id = item["category_id"]
                budgeted_amount = item["budgeted_amount"] or 0
                actual_amount = actual_map.get(category_id, 0) or 0
                variance = budgeted_amount - actual_amount
                
                categories.append({
                    "category_id": category_id,
                    "category_name": item["category_name"],
                    "budgeted_amount": budgeted_amount,
                    "actual_amount": actual_amount,
                    "variance": variance,
                    "variance_percent": (variance / budgeted_amount * 100) if budgeted_amount else 0
                })
                
                total_budgeted += budgeted_amount
                total_actual += actual_amount
            
            # Calculate total variance
            total_variance = total_budgeted - total_actual
            
            # Create report results
            self.results = {
                "categories": categories,
                "total_budgeted": total_budgeted,
                "total_actual": total_actual,
                "total_variance": total_variance,
                "variance_percent": (total_variance / total_budgeted * 100) if total_budgeted else 0
            }
            
            # Close connection
            conn.close()
            
            # Save to cache
            self.save_to_cache()
            
            return self.results
            
        except Exception as e:
            print(f"Error generating budget comparison report: {str(e)}")
            return None
