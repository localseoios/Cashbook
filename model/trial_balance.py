import logging
import sqlite3
from datetime import datetime

from model.account import Account
from model.base_model import BaseModel
from utils.db_utils import get_db_connection

logger = logging.getLogger(__name__)


class TrialBalance(BaseModel):
    """Model for generating trial balance reports"""

    def __init__(self, db_path):
        super().__init__(db_path)

    def table_name(self):
        return "trial_balance_temp"  # This is a virtual table for reporting

    def fields(self):
        return ['account_number', 'account_name', 'classification', 'debit_balance', 'credit_balance']

    def primary_key(self):
        return 'account_number'

    def generate_trial_balance(self, as_of_date=None):
        """Generate trial balance as of a specific date"""
        if as_of_date is None:
            as_of_date = datetime.now().strftime("%Y-%m-%d")

        try:
            with get_db_connection(self.db_path) as (conn, cursor):
                # Get all accounts with their balances
                query = '''
                SELECT
                    a.id,
                    a.account_number,
                    a.name as account_name,
                    a.classification,
                    a.type as account_type,
                    a.current_balance,
                    COALESCE(
                        (SELECT SUM(
                            CASE
                                WHEN t.type = 'income' OR t.type = 'initial' THEN t.amount
                                WHEN t.type = 'expense' THEN -t.amount
                                ELSE 0
                            END
                        )
                        FROM transactions t
                        WHERE t.account_id = a.id
                        AND t.date <= ?), 0
                    ) as calculated_balance
                FROM accounts a
                WHERE a.is_active = 1
                ORDER BY a.account_number, a.name
                '''

                cursor.execute(query, (as_of_date,))
                accounts = cursor.fetchall()

                trial_balance_data = []
                total_debits = 0.0
                total_credits = 0.0

                for account in accounts:
                    account_id, account_number, account_name, classification, account_type, current_balance, calculated_balance = account

                    # calculated_balance already sums all transactions up to
                    # as_of_date, including the 'initial' opening-balance
                    # transaction, so it's the account balance as-is.
                    balance = calculated_balance

                    # Determine if this account normally has a debit or credit balance
                    if classification in ['Asset', 'Expense']:
                        # Debit accounts
                        debit_balance = balance if balance > 0 else 0
                        credit_balance = abs(balance) if balance < 0 else 0
                    else:
                        # Credit accounts (Liability, Equity, Revenue)
                        credit_balance = balance if balance > 0 else 0
                        debit_balance = abs(balance) if balance < 0 else 0

                    trial_balance_data.append({
                        'account_number': account_number or '',
                        'account_name': account_name,
                        'classification': classification or 'Unknown',
                        'account_type': account_type,
                        'debit_balance': debit_balance,
                        'credit_balance': credit_balance,
                        'balance': balance
                    })

                    total_debits += debit_balance
                    total_credits += credit_balance

                # Add totals row
                trial_balance_data.append({
                    'account_number': '',
                    'account_name': 'TOTALS',
                    'classification': '',
                    'account_type': '',
                    'debit_balance': total_debits,
                    'credit_balance': total_credits,
                    'balance': total_debits - total_credits
                })

                return {
                    'as_of_date': as_of_date,
                    'accounts': trial_balance_data,
                    'total_debits': total_debits,
                    'total_credits': total_credits,
                    'difference': total_debits - total_credits,
                    'is_balanced': abs(total_debits - total_credits) < 0.01
                }

        except sqlite3.Error as e:
            logger.error(f"Error generating trial balance: {e}")
            raise

    def validate_trial_balance(self, as_of_date=None):
        """Validate that the trial balance is in balance"""
        trial_balance = self.generate_trial_balance(as_of_date)

        validation_result = {
            'is_balanced': trial_balance['is_balanced'],
            'total_debits': trial_balance['total_debits'],
            'total_credits': trial_balance['total_credits'],
            'difference': trial_balance['difference'],
            'as_of_date': trial_balance['as_of_date']
        }

        if not trial_balance['is_balanced']:
            validation_result['errors'] = [
                f"Trial balance is out of balance by ${abs(trial_balance['difference']):.2f}",
                f"Total debits: ${trial_balance['total_debits']:.2f}",
                f"Total credits: ${trial_balance['total_credits']:.2f}"
            ]
        else:
            validation_result['message'] = "Trial balance is in balance"

        return validation_result

    def export_trial_balance_to_csv(self, file_path, as_of_date=None):
        """Export trial balance to CSV file"""
        import csv

        trial_balance = self.generate_trial_balance(as_of_date)

        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['Account Number', 'Account Name', 'Classification', 'Debit Balance', 'Credit Balance']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerow({
                'Account Number': '',
                'Account Name': f'Trial Balance as of {trial_balance["as_of_date"]}',
                'Classification': '',
                'Debit Balance': '',
                'Credit Balance': ''
            })
            writer.writerow({})  # Empty row

            for account in trial_balance['accounts']:
                writer.writerow({
                    'Account Number': account['account_number'],
                    'Account Name': account['account_name'],
                    'Classification': account['classification'],
                    'Debit Balance': f"${account['debit_balance']:.2f}" if account['debit_balance'] > 0 else '',
                    'Credit Balance': f"${account['credit_balance']:.2f}" if account['credit_balance'] > 0 else ''
                })

        return file_path
