"""Income and expense chart methods for ChartGenerator (mixin class)."""

import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import logging

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class IncomeExpenseCharts:
    """Mixin providing income/expense chart methods.

    Expects the host class to supply:
        self.db_path, self.figure,
        self.create_figure(), self._get_date_column_sql(cursor),
        self.diagnose_database()
    """

    def income_vs_expenses_bar_chart(self, date_from, date_to, account_id=None):
        """Generate income vs expenses bar chart"""
        # Create a new figure
        self.create_figure()

        # Connect to database
        with get_db_connection(self.db_path) as (conn, cursor):
            # Get the proper date column SQL for this database
            date_col = self._get_date_column_sql(cursor)

            # Get monthly income and expenses with proper date handling
            query = f"""
            SELECT strftime('%Y-%m', {date_col}) as month,
                   SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                   SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
            FROM transactions
            WHERE {date_col} >= ? AND {date_col} <= ?
            """

            params = [date_from, date_to]

            if account_id:
                query += " AND account_id = ?"
                params.append(account_id)

            query += " GROUP BY month ORDER BY month"

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            # No data - show diagnostic information
            ax = self.figure.add_subplot(111)
            diag = self.diagnose_database()

            if diag['total_transactions'] == 0:
                message = "No transactions found in database.\n\nPlease add some transactions first."
            elif diag['date_range'][0] and diag['date_range'][1]:
                db_min, db_max = diag['date_range']
                message = (f"No data found for period:\n{date_from} to {date_to}\n\n"
                          f"Database has {diag['total_transactions']} transactions\n"
                          f"Dates in DB: {db_min} to {db_max}\n\n"
                          f"Sample dates: {diag['sample_dates'][:3]}\n"
                          f"Try 'All Time' or check date format.")
            else:
                message = "No data available for the selected period"

            ax.text(0.5, 0.5, message,
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=10)
            ax.set_axis_off()
            return self.figure

        # Extract data
        months = [row[0] for row in results]
        income = [row[1] for row in results]
        expenses = [row[2] for row in results]

        # Format month labels
        month_labels = []
        for month_str in months:
            year, month = month_str.split('-')
            month_date = datetime.datetime(int(year), int(month), 1)
            month_labels.append(month_date.strftime('%b %Y'))

        # Create bar chart
        ax = self.figure.add_subplot(111)

        x = np.arange(len(months))
        width = 0.35

        income_bars = ax.bar(x - width/2, income, width, label='Income', color='#0072B2', alpha=0.7)
        expense_bars = ax.bar(x + width/2, expenses, width, label='Expenses', color='#D55E00', alpha=0.7)

        # Add net income/expense line
        net = [inc - exp for inc, exp in zip(income, expenses)]
        ax.plot(x, net, 'o-', color='blue', label='Net')

        # Add data labels
        def add_labels(bars):
            for bar in bars:
                height = bar.get_height()
                ax.annotate(f'${height:.0f}',
                            xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3),  # 3 points vertical offset
                            textcoords="offset points",
                            ha='center', va='bottom', fontsize=8)

        add_labels(income_bars)
        add_labels(expense_bars)

        # Set chart properties
        ax.set_title('Income vs Expenses')
        ax.set_xlabel('Period')
        ax.set_ylabel('Amount ($)')
        ax.set_xticks(x)
        ax.set_xticklabels(month_labels, rotation=45, ha='right')
        ax.legend()

        # Add grid
        ax.grid(True, linestyle='--', alpha=0.7)

        # Adjust layout
        self.figure.tight_layout()

        return self.figure

    def category_pie_chart(self, date_from, date_to, chart_type='expense', account_id=None):
        """Generate category pie chart for income or expenses"""
        self.create_figure()

        with get_db_connection(self.db_path) as (conn, cursor):
            # Get date column SQL for proper date format handling
            date_col = self._get_date_column_sql(cursor)

            query = f"""
            SELECT c.name, SUM(t.amount) as total_amount
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type = ? AND {date_col} >= ? AND {date_col} <= ?
            """

            params = [chart_type, date_from, date_to]

            if account_id:
                query += " AND t.account_id = ?"
                params.append(account_id)

            query += " GROUP BY c.name ORDER BY total_amount DESC"

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            # No data, show empty chart with message
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, f"No {chart_type} data available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        # Extract data
        categories = []
        amounts = []

        # Group small categories as "Other"
        total = sum(row[1] for row in results)
        threshold = total * 0.03  # Categories less than 3% go to "Other"

        other_amount = 0
        for category, amount in results:
            if amount >= threshold:
                categories.append(category or "Uncategorized")
                amounts.append(amount)
            else:
                other_amount += amount

        if other_amount > 0:
            categories.append("Other")
            amounts.append(other_amount)

        # Create pie chart
        ax = self.figure.add_subplot(111)

        # Calculate percentages for labels
        def autopct_format(values):
            def my_format(pct):
                total = sum(values)
                val = int(round(pct*total/100.0))
                return f'{pct:.1f}%\n(${val:,})'
            return my_format

        wedges, texts, autotexts = ax.pie(
            amounts,
            labels=categories,
            autopct=autopct_format(amounts),
            startangle=90,
            shadow=False,
            wedgeprops={'edgecolor': 'w', 'linewidth': 1},
            textprops={'fontsize': 9}
        )

        # Equal aspect ratio ensures that pie is drawn as a circle
        ax.axis('equal')

        # Set chart title
        title = f"{'Expense' if chart_type == 'expense' else 'Income'} Distribution by Category"
        ax.set_title(title)

        # Add legend if there are many categories
        if len(categories) > 6:
            ax.legend(wedges, categories, title="Categories", loc="center left", bbox_to_anchor=(1, 0, 0.5, 1))

        # Adjust layout
        self.figure.tight_layout()

        return self.figure

    def monthly_trend_chart(self, date_from, date_to, account_id=None):
        """Generate trend line chart"""
        self.create_figure()

        with get_db_connection(self.db_path) as (conn, cursor):
            date_col = self._get_date_column_sql(cursor)

            query = f"""
            SELECT strftime('%Y-%m', {date_col}) as period,
                   SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                   SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
            FROM transactions
            WHERE {date_col} >= ? AND {date_col} <= ?
            """

            params = [date_from, date_to]

            if account_id:
                query += " AND account_id = ?"
                params.append(account_id)

            query += " GROUP BY period ORDER BY period"

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            # No data, show empty chart with message
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No data available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        # Extract data
        months_str = [row[0] for row in results]
        income = [row[1] for row in results]
        expenses = [row[2] for row in results]
        net = [inc - exp for inc, exp in zip(income, expenses)]

        # Convert month strings to datetime objects for better x-axis formatting
        months = [datetime.datetime.strptime(m, '%Y-%m') for m in months_str]

        # Create line chart
        ax = self.figure.add_subplot(111)

        ax.plot(months, income, 'o-', color='#0072B2', label='Income', linewidth=2)
        ax.plot(months, expenses, 'o-', color='#D55E00', label='Expenses', linewidth=2)
        ax.plot(months, net, 'o-', color='blue', label='Net', linewidth=2)

        # Fill between income and expenses
        ax.fill_between(months, income, expenses, where=[i > e for i, e in zip(income, expenses)],
                        color='#0072B2', alpha=0.2, interpolate=True)
        ax.fill_between(months, income, expenses, where=[i <= e for i, e in zip(income, expenses)],
                        color='#D55E00', alpha=0.2, interpolate=True)

        # Format x-axis to show month and year
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

        # Set chart properties
        ax.set_title('Income and Expense Trends')
        ax.set_xlabel('Period')
        ax.set_ylabel('Amount ($)')
        ax.legend()

        # Add grid
        ax.grid(True, linestyle='--', alpha=0.7)

        # Add data labels
        for i, (m, inc, exp, n) in enumerate(zip(months, income, expenses, net)):
            ax.annotate(f'${inc:.0f}', xy=(m, inc), xytext=(0, 5),
                        textcoords='offset points', ha='center', fontsize=8)
            ax.annotate(f'${exp:.0f}', xy=(m, exp), xytext=(0, -15),
                        textcoords='offset points', ha='center', fontsize=8)
            ax.annotate(f'${n:.0f}', xy=(m, n), xytext=(0, 5 if n >= 0 else -15),
                        textcoords='offset points', ha='center', fontsize=8)

        # Adjust layout
        self.figure.tight_layout()

        return self.figure
