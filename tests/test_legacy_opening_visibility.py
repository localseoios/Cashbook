"""Restored backup opening entries stay in storage, outside the working ledger."""

from model.ledger_summary import company_ending_balance, dated_opening_events
from model.transaction import TransactionManager
from utils.db_utils import get_db_connection


def test_legacy_opening_is_hidden_but_still_applied_on_its_date(company_db):
    with get_db_connection(company_db) as (conn, cursor):
        cursor.execute('''INSERT INTO accounts
                          (name, type, currency, opening_balance, current_balance, created_date)
                          VALUES ('Bank', 'checking', 'NZD', -834.94, 3245.92, '2026-12-04')''')
        account_id = cursor.lastrowid
        cursor.execute('''INSERT INTO transactions (date, amount, description, account_id, type)
                          VALUES ('2026-09-30', 4080.86, 'Earlier receipt', ?, 'income')''',
                       (account_id,))
        cursor.execute('''INSERT INTO transactions (date, amount, description, account_id, type)
                          VALUES ('2026-12-04', -834.94, 'Opening Balance', ?, 'initial')''',
                       (account_id,))
        initial_id = cursor.lastrowid
        conn.commit()

    manager = TransactionManager(company_db)
    visible = manager.get_transactions(sort_order='ASC')
    assert [row['type'] for row in visible] == ['income']
    assert manager.get_transactions(include_opening_entries=True)[0]['id'] == initial_id
    assert dated_opening_events(company_db, account_id) == [('2026-12-04', -834.94)]
    running = sum(row['amount'] for row in visible)
    running += sum(amount for _, amount in dated_opening_events(company_db, account_id))
    assert round(running, 2) == 3245.92
    assert round(company_ending_balance(company_db), 2) == 3245.92
