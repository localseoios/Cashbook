"""Analysis chart methods for ChartGenerator (mixin class)."""

import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import logging

from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class AnalysisCharts:
    """Mixin providing analysis chart methods.

    Expects the host class to supply:
        self.db_path, self.figure,
        self.create_figure(), self._get_date_column_sql(cursor),
        self._parse_db_date(date_str)
    """

    def top_expenses_chart(self, date_from, date_to, account_id=None, limit=10):
        """Generate horizontal bar chart of top expense categories"""
        self.create_figure(figsize=(10, 7))

        with get_db_connection(self.db_path) as (conn, cursor):
            # Get date column SQL for proper date format handling
            date_col = self._get_date_column_sql(cursor).replace('date', 't.date')

            query = f"""
            SELECT COALESCE(c.name, 'Uncategorized') as category, SUM(t.amount) as total
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type = 'expense' AND {date_col} >= ? AND {date_col} <= ?
            """

            params = [date_from, date_to]

            if account_id:
                query += " AND t.account_id = ?"
                params.append(account_id)

            limit = int(limit)
            query += " GROUP BY category ORDER BY total DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No expense data available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        categories = [row[0] for row in results][::-1]  # Reverse for horizontal bar
        amounts = [row[1] for row in results][::-1]
        total = sum(amounts)

        ax = self.figure.add_subplot(111)

        # Colorblind-safe Okabe-Ito palette for multi-category charts
        COLORBLIND_PALETTE = [
            '#0072B2',  # blue
            '#D55E00',  # vermillion/orange
            '#009E73',  # bluish green
            '#F0E442',  # yellow
            '#56B4E9',  # sky blue
            '#E69F00',  # orange
            '#CC79A7',  # reddish purple
            '#000000',  # black
        ]
        colors = [COLORBLIND_PALETTE[i % len(COLORBLIND_PALETTE)] for i in range(len(categories))]

        bars = ax.barh(categories, amounts, color=colors, edgecolor='white', linewidth=0.5)

        # Add value labels and percentages
        for bar, amount in zip(bars, amounts):
            width = bar.get_width()
            pct = (amount / total) * 100 if total > 0 else 0
            ax.text(width + total * 0.01, bar.get_y() + bar.get_height()/2,
                    f'${amount:,.0f} ({pct:.1f}%)',
                    va='center', ha='left', fontsize=9, fontweight='bold')

        ax.set_title(f'Top {len(categories)} Expense Categories', fontsize=14, fontweight='bold', pad=15)
        ax.set_xlabel('Amount ($)', fontsize=11)
        ax.set_xlim(0, max(amounts) * 1.25)
        ax.grid(True, linestyle='--', alpha=0.4, axis='x')

        # Add total
        ax.text(0.98, 0.02, f'Total Expenses: ${total:,.0f}',
                transform=ax.transAxes, fontsize=11, fontweight='bold',
                ha='right', va='bottom', color='#D55E00',
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor='#D55E00', alpha=0.9))

        self.figure.tight_layout()
        return self.figure

    def income_sources_chart(self, date_from, date_to, account_id=None, limit=10):
        """Generate horizontal bar chart of income sources"""
        self.create_figure(figsize=(10, 7))

        with get_db_connection(self.db_path) as (conn, cursor):
            # Get date column SQL for proper date format handling
            date_col = self._get_date_column_sql(cursor).replace('date', 't.date')

            query = f"""
            SELECT COALESCE(c.name, 'Uncategorized') as category, SUM(t.amount) as total
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE t.type = 'income' AND {date_col} >= ? AND {date_col} <= ?
            """

            params = [date_from, date_to]

            if account_id:
                query += " AND t.account_id = ?"
                params.append(account_id)

            limit = int(limit)
            query += " GROUP BY category ORDER BY total DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No income data available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        categories = [row[0] for row in results][::-1]
        amounts = [row[1] for row in results][::-1]
        total = sum(amounts)

        ax = self.figure.add_subplot(111)

        # Colorblind-safe Okabe-Ito palette for multi-category charts
        COLORBLIND_PALETTE = [
            '#0072B2',  # blue
            '#D55E00',  # vermillion/orange
            '#009E73',  # bluish green
            '#F0E442',  # yellow
            '#56B4E9',  # sky blue
            '#E69F00',  # orange
            '#CC79A7',  # reddish purple
            '#000000',  # black
        ]
        colors = [COLORBLIND_PALETTE[i % len(COLORBLIND_PALETTE)] for i in range(len(categories))]

        bars = ax.barh(categories, amounts, color=colors, edgecolor='white', linewidth=0.5)

        for bar, amount in zip(bars, amounts):
            width = bar.get_width()
            pct = (amount / total) * 100 if total > 0 else 0
            ax.text(width + total * 0.01, bar.get_y() + bar.get_height()/2,
                    f'${amount:,.0f} ({pct:.1f}%)',
                    va='center', ha='left', fontsize=9, fontweight='bold')

        ax.set_title(f'Top {len(categories)} Income Sources', fontsize=14, fontweight='bold', pad=15)
        ax.set_xlabel('Amount ($)', fontsize=11)
        ax.set_xlim(0, max(amounts) * 1.25)
        ax.grid(True, linestyle='--', alpha=0.4, axis='x')

        ax.text(0.98, 0.02, f'Total Income: ${total:,.0f}',
                transform=ax.transAxes, fontsize=11, fontweight='bold',
                ha='right', va='bottom', color='#0072B2',
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor='#0072B2', alpha=0.9))

        self.figure.tight_layout()
        return self.figure

    def balance_history_chart(self, date_from, date_to, account_id=None):
        """Generate balance history chart"""
        # Create a new figure
        self.create_figure()

        # Connect to database
        with get_db_connection(self.db_path) as (conn, cursor):
            # Get the date column SQL for proper date format handling
            date_col = self._get_date_column_sql(cursor)

            # Get account information
            if account_id:
                cursor.execute("SELECT name, opening_balance FROM accounts WHERE id = ?", (account_id,))
                account_info = cursor.fetchone()
                if not account_info:
                    # Invalid account ID
                    ax = self.figure.add_subplot(111)
                    ax.text(0.5, 0.5, "Invalid account selected",
                            horizontalalignment='center', verticalalignment='center',
                            transform=ax.transAxes, fontsize=12)
                    ax.set_axis_off()
                    return self.figure

                account_name, opening_balance = account_info

                # Get all transactions for this account in chronological order
                cursor.execute(f"""
                    SELECT date,
                           CASE WHEN type = 'income' THEN amount ELSE -amount END as amount
                    FROM transactions
                    WHERE account_id = ? AND {date_col} >= ? AND {date_col} <= ?
                    ORDER BY {date_col}
                """, (account_id, date_from, date_to))
            else:
                # Get all accounts
                cursor.execute("SELECT SUM(opening_balance) FROM accounts")
                opening_balance = cursor.fetchone()[0] or 0
                account_name = "All Accounts"

                # Get all transactions in chronological order
                cursor.execute(f"""
                    SELECT date,
                           CASE WHEN type = 'income' THEN amount ELSE -amount END as amount
                    FROM transactions
                    WHERE {date_col} >= ? AND {date_col} <= ?
                    ORDER BY {date_col}
                """, (date_from, date_to))

            transactions = cursor.fetchall()

        if not transactions:
            # No transactions, show empty chart with message
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No transactions available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        # Calculate running balance
        dates = []
        balances = []

        # Start with opening balance
        current_balance = opening_balance

        # Add starting point - parse date_from which is in YYYY-MM-DD format
        try:
            start_date = datetime.datetime.strptime(date_from, '%Y-%m-%d').date()
        except ValueError:
            start_date = self._parse_db_date(date_from)
        dates.append(start_date)
        balances.append(current_balance)

        # Calculate running balance for each transaction
        for date_str, amount in transactions:
            transaction_date = self._parse_db_date(date_str)
            if transaction_date:
                current_balance += amount
                dates.append(transaction_date)
                balances.append(current_balance)

        # Create line chart
        ax = self.figure.add_subplot(111)

        # Plot balance history
        ax.plot(dates, balances, 'o-', color='blue', linewidth=2)

        # Fill above/below zero
        ax.fill_between(dates, balances, 0, where=[b > 0 for b in balances],
                        color='#0072B2', alpha=0.2, interpolate=True)
        ax.fill_between(dates, balances, 0, where=[b <= 0 for b in balances],
                        color='#D55E00', alpha=0.2, interpolate=True)

        # Add horizontal line at zero
        ax.axhline(y=0, color='gray', linestyle='-', alpha=0.5)

        # Format x-axis to show dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

        # Set chart properties
        ax.set_title(f'Balance History for {account_name}')
        ax.set_xlabel('Date')
        ax.set_ylabel('Balance ($)')

        # Add grid
        ax.grid(True, linestyle='--', alpha=0.7)

        # Add final balance annotation
        final_balance = balances[-1]
        ax.annotate(f'Final Balance: ${final_balance:.2f}',
                    xy=(dates[-1], final_balance),
                    xytext=(10, 0),
                    textcoords='offset points',
                    fontsize=10,
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", alpha=0.8))

        # Adjust layout
        self.figure.tight_layout()

        return self.figure

    def cash_flow_chart(self, date_from, date_to, account_id=None):
        """Generate cash flow breakdown chart (Operating/Investing/Financing)"""
        # Create a new figure
        self.create_figure(figsize=(10, 7))

        # Connect to database
        with get_db_connection(self.db_path) as (conn, cursor):
            # Get date column SQL for proper date format handling
            date_col = self._get_date_column_sql(cursor).replace('date', 't.date')

            # Get cash flow data by category type
            query = f"""
            SELECT c.type as category_type,
                   SUM(CASE WHEN t.type = 'income' THEN t.amount ELSE 0 END) as inflow,
                   SUM(CASE WHEN t.type = 'expense' THEN t.amount ELSE 0 END) as outflow
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE {date_col} >= ? AND {date_col} <= ?
            """

            params = [date_from, date_to]

            if account_id:
                query += " AND t.account_id = ?"
                params.append(account_id)

            query += " GROUP BY c.type"

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No cash flow data available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        # Classify into Operating, Investing, Financing
        operating_in, operating_out = 0, 0
        investing_in, investing_out = 0, 0
        financing_in, financing_out = 0, 0

        for category_type, inflow, outflow in results:
            if category_type in ['Revenue', 'Expense']:
                operating_in += inflow or 0
                operating_out += outflow or 0
            elif category_type in ['Current Asset', 'Non-Current Asset']:
                investing_in += inflow or 0
                investing_out += outflow or 0
            elif category_type in ['Current Liability', 'Current/Non-Current Liability', 'Equity']:
                financing_in += inflow or 0
                financing_out += outflow or 0

        # Calculate net flows
        operating_net = operating_in - operating_out
        investing_net = investing_in - investing_out
        financing_net = financing_in - financing_out

        # Create grouped bar chart
        ax = self.figure.add_subplot(111)

        categories = ['Operating\nActivities', 'Investing\nActivities', 'Financing\nActivities']
        inflows = [operating_in, investing_in, financing_in]
        outflows = [operating_out, investing_out, financing_out]
        nets = [operating_net, investing_net, financing_net]

        x = np.arange(len(categories))
        width = 0.25

        bars1 = ax.bar(x - width, inflows, width, label='Cash Inflow', color='#0072B2', alpha=0.85)
        bars2 = ax.bar(x, outflows, width, label='Cash Outflow', color='#D55E00', alpha=0.85)
        bars3 = ax.bar(x + width, nets, width, label='Net Flow',
                       color=['#3498db' if n >= 0 else '#9b59b6' for n in nets], alpha=0.85)

        # Add value labels
        for bars in [bars1, bars2, bars3]:
            for bar in bars:
                height = bar.get_height()
                if height != 0:
                    ax.annotate(f'${height:,.0f}',
                                xy=(bar.get_x() + bar.get_width() / 2, height),
                                xytext=(0, 3 if height >= 0 else -12),
                                textcoords="offset points",
                                ha='center', va='bottom' if height >= 0 else 'top',
                                fontsize=9, fontweight='bold')

        ax.set_title('Cash Flow Analysis', fontsize=14, fontweight='bold', pad=15)
        ax.set_ylabel('Amount ($)', fontsize=11)
        ax.set_xticks(x)
        ax.set_xticklabels(categories, fontsize=10)
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(True, linestyle='--', alpha=0.4, axis='y')
        ax.axhline(y=0, color='gray', linestyle='-', linewidth=0.8)

        # Add total net cash flow
        total_net = operating_net + investing_net + financing_net
        color = '#0072B2' if total_net >= 0 else '#D55E00'
        ax.text(0.98, 0.02, f'Net Cash Flow: ${total_net:,.0f}',
                transform=ax.transAxes, fontsize=12, fontweight='bold',
                ha='right', va='bottom', color=color,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor=color, alpha=0.9))

        self.figure.tight_layout()
        return self.figure

    def profit_margin_chart(self, date_from, date_to, account_id=None):
        """Generate profit margin trend chart"""
        self.create_figure(figsize=(10, 7))

        with get_db_connection(self.db_path) as (conn, cursor):
            # Get date column SQL for proper date format handling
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
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No data available for the selected period",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        months_str = [row[0] for row in results]
        income = [row[1] or 0 for row in results]
        expense = [row[2] or 0 for row in results]
        profit = [i - e for i, e in zip(income, expense)]
        margins = [(p / i * 100) if i > 0 else 0 for p, i in zip(profit, income)]

        months = [datetime.datetime.strptime(m, '%Y-%m') for m in months_str]

        # Create dual-axis chart
        fig = self.figure
        ax1 = fig.add_subplot(111)
        ax2 = ax1.twinx()

        x = np.arange(len(months))
        width = 0.6

        # Profit bars
        colors = ['#0072B2' if p >= 0 else '#D55E00' for p in profit]
        bars = ax1.bar(x, profit, width, color=colors, alpha=0.7, label='Net Profit/Loss')

        # Margin line
        line = ax2.plot(x, margins, 'o-', color='#3498db', linewidth=2.5, markersize=8, label='Profit Margin %')

        # Add margin labels
        for i, (xi, m) in enumerate(zip(x, margins)):
            color = '#0072B2' if m >= 0 else '#D55E00'
            ax2.annotate(f'{m:.1f}%', xy=(xi, m), xytext=(0, 8),
                         textcoords="offset points", ha='center', va='bottom',
                         fontsize=9, fontweight='bold', color=color)

        month_labels = [datetime.datetime.strptime(m, '%Y-%m').strftime('%b %Y') for m in months_str]
        ax1.set_xticks(x)
        ax1.set_xticklabels(month_labels, rotation=45, ha='right')

        ax1.set_title('Profitability Analysis', fontsize=14, fontweight='bold', pad=15)
        ax1.set_ylabel('Profit/Loss ($)', fontsize=11, color='#2c3e50')
        ax2.set_ylabel('Profit Margin (%)', fontsize=11, color='#3498db')

        ax1.axhline(y=0, color='gray', linestyle='-', linewidth=0.8)
        ax2.axhline(y=0, color='#3498db', linestyle='--', linewidth=0.8, alpha=0.5)

        ax1.grid(True, linestyle='--', alpha=0.4, axis='y')

        # Combined legend
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=10)

        # Summary stats
        total_income = sum(income)
        total_expense = sum(expense)
        total_profit = total_income - total_expense
        avg_margin = (total_profit / total_income * 100) if total_income > 0 else 0

        color = '#0072B2' if total_profit >= 0 else '#D55E00'
        summary = f'Total Income: ${total_income:,.0f}\nTotal Expense: ${total_expense:,.0f}\nNet Profit: ${total_profit:,.0f}\nAvg Margin: {avg_margin:.1f}%'
        ax1.text(0.98, 0.98, summary, transform=ax1.transAxes, fontsize=10, fontweight='bold',
                 va='top', ha='right', color='#2c3e50',
                 bbox=dict(boxstyle='round,pad=0.5', facecolor='white', edgecolor=color, alpha=0.95))

        self.figure.tight_layout()
        return self.figure

    def gst_summary_chart(self, date_from, date_to, account_id=None):
        """Generate GST summary chart (Collected vs Paid)"""
        self.create_figure(figsize=(10, 7))

        with get_db_connection(self.db_path) as (conn, cursor):
            # Get date column SQL for proper date format handling
            date_col = self._get_date_column_sql(cursor).replace('date', 't.date')

            # Get GST data by period
            query = f"""
            SELECT strftime('%Y-%m', {date_col}) as period,
                   SUM(CASE WHEN t.type = 'income' THEN t.amount * c.gst_percentage / (100 + c.gst_percentage) ELSE 0 END) as gst_collected,
                   SUM(CASE WHEN t.type = 'expense' THEN t.amount * c.gst_percentage / (100 + c.gst_percentage) ELSE 0 END) as gst_paid
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            WHERE {date_col} >= ? AND {date_col} <= ? AND c.gst_percentage > 0
            """

            params = [date_from, date_to]

            if account_id:
                query += " AND t.account_id = ?"
                params.append(account_id)

            query += " GROUP BY period ORDER BY period"

            cursor.execute(query, params)
            results = cursor.fetchall()

        if not results:
            ax = self.figure.add_subplot(111)
            ax.text(0.5, 0.5, "No GST data available for the selected period\n(Categories must have GST % configured)",
                    horizontalalignment='center', verticalalignment='center',
                    transform=ax.transAxes, fontsize=12)
            ax.set_axis_off()
            return self.figure

        months_str = [row[0] for row in results]
        gst_collected = [row[1] or 0 for row in results]
        gst_paid = [row[2] or 0 for row in results]
        net_gst = [c - p for c, p in zip(gst_collected, gst_paid)]

        months = [datetime.datetime.strptime(m, '%Y-%m') for m in months_str]

        ax = self.figure.add_subplot(111)

        x = np.arange(len(months))
        width = 0.35

        bars1 = ax.bar(x - width/2, gst_collected, width, label='GST Collected', color='#3498db', alpha=0.85)
        bars2 = ax.bar(x + width/2, gst_paid, width, label='GST Paid', color='#e67e22', alpha=0.85)

        # Net GST line
        ax.plot(x, net_gst, 'o-', color='#9b59b6', label='Net GST (Payable)', linewidth=2, markersize=6)

        # Add value labels
        for bar in bars1:
            height = bar.get_height()
            if height > 0:
                ax.annotate(f'${height:,.0f}', xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8)

        for bar in bars2:
            height = bar.get_height()
            if height > 0:
                ax.annotate(f'${height:,.0f}', xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontsize=8)

        month_labels = [m.strftime('%b %Y') for m in months]
        ax.set_xticks(x)
        ax.set_xticklabels(month_labels, rotation=45, ha='right')

        ax.set_title('GST Summary', fontsize=14, fontweight='bold', pad=15)
        ax.set_ylabel('Amount ($)', fontsize=11)
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(True, linestyle='--', alpha=0.4, axis='y')

        # Add totals
        total_collected = sum(gst_collected)
        total_paid = sum(gst_paid)
        net_total = total_collected - total_paid
        color = '#0072B2' if net_total >= 0 else '#D55E00'

        summary = f'Total GST Collected: ${total_collected:,.0f}\nTotal GST Paid: ${total_paid:,.0f}\nNet GST Payable: ${net_total:,.0f}'
        ax.text(0.02, 0.98, summary, transform=ax.transAxes, fontsize=10, fontweight='bold',
                va='top', ha='left', color='#2c3e50',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white', edgecolor='#bdc3c7', alpha=0.95))

        self.figure.tight_layout()
        return self.figure
