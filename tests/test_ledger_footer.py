"""Ledger totals stay aligned beneath their columns and follow visible rows."""

from model.ledger_summary import company_ending_balance, summarize_transactions
from unittest.mock import Mock
from view.company_frame import CompanyFrame
from view.components.ledger_footer import LedgerFooter


def test_filtered_totals_and_gst_count_split_lines_once():
    transactions = [
        {'id': 1, 'type': 'initial', 'amount': 50},
        {'id': 2, 'type': 'income', 'amount': 115, 'category_id': 10},
        {'id': 3, 'type': 'expense', 'amount': 40, 'category_id': None},
    ]
    splits = {3: [{'lines': [
        {'type': 'expense', 'amount': 115, 'category_id': 20},
        {'type': 'income', 'amount': 75, 'category_id': 10},
    ]}]}
    totals = summarize_transactions(transactions, {10: 15, 20: 15}, splits)
    assert totals == {'income': 190, 'expenses': 115, 'gst': 39.78, 'ending_balance': 125}
    assert summarize_transactions(transactions[:2], {10: 15})['gst'] == 15
    assert summarize_transactions([], {10: 15})['income'] == 0


def test_company_balance_includes_opening_and_split_net(company_db):
    from utils.db_utils import get_db_connection
    from model.split_transaction import SplitTransaction

    with get_db_connection(company_db) as (connection, cursor):
        cursor.execute("INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) "
                       "VALUES ('Cash', 'bank', 'NZD', 50, 50, '2026-01-01')")
        account_id = cursor.lastrowid
        cursor.execute("INSERT INTO categories (name, type) VALUES ('Office', 'expense')")
        expense_cat = cursor.lastrowid
        cursor.execute("INSERT INTO categories (name, type) VALUES ('Sales', 'income')")
        income_cat = cursor.lastrowid
        cursor.execute("INSERT INTO transactions (date, amount, description, account_id, type) "
                       "VALUES ('2026-01-01', 50, 'Opening', ?, 'initial')", (account_id,))
        cursor.execute("INSERT INTO transactions (date, amount, description, account_id, type) "
                       "VALUES ('2026-01-02', 20, 'Fee', ?, 'expense')", (account_id,))
        connection.commit()
    split_model = SplitTransaction(company_db)
    split_model.create_split_transaction(
        parent_transaction_id=None, date='2026-01-03', description='Mixed',
        total_amount=40, account_id=account_id, transaction_type='expense',
        split_lines=[
            {'category_id': expense_cat, 'amount': 100, 'type': 'expense'},
            {'category_id': income_cat, 'amount': 60, 'type': 'income'},
        ],
    )
    assert company_ending_balance(company_db) == -10


def test_footer_amounts_are_placed_at_the_matching_column_right_edges():
    ledger_columns = tuple(CompanyFrame.COL)
    widths = (80, 120, 150, 180, 300, 120, 120, 75, 125, 140)

    class FakeTree:
        def column(self, name, field):
            assert field == 'width'
            return widths[ledger_columns.index(name)]

    class FakeFooter:
        tree = FakeTree()
        format_currency = staticmethod(lambda n: f'NZ$ {n:,.2f}')
        columns = ledger_columns
        HEIGHT = LedgerFooter.HEIGHT
        visible_count = 4
        categorized_count, uncategorized_count = 3, 1
        income, expenses, gst, company_balance = 115, 230, 30, 905
        balance_error = False

        def __init__(self):
            self.text = []
            self.colors = {}

        def delete(self, _tag):
            self.text.clear()

        def winfo_width(self):
            return 1000

        def configure(self, **kwargs):
            self.scrollregion = kwargs['scrollregion']

        def create_rectangle(self, *args, **kwargs):
            pass

        def create_line(self, *args, **kwargs):
            pass

        def create_text(self, x, y, **kwargs):
            self.text.append((x, y, kwargs['text']))
            self.colors[(x, y)] = kwargs['fill']

    footer = FakeFooter()
    LedgerFooter.redraw(footer)
    right = lambda name: sum(widths[:ledger_columns.index(name) + 1]) - 10
    assert (right('income'), 18, 'NZ$ 115.00') in footer.text
    assert (right('expense'), 18, 'NZ$ 230.00') in footer.text
    assert (right('gst'), 18, 'NZ$ 30.00') in footer.text
    assert (right('balance'), 51, 'NZ$ 905.00') in footer.text
    assert footer.colors[(right('balance'), 51)] == '#16803c'
    assert any('3 categorized' in label and '1 uncategorized' in label for _, _, label in footer.text)
    footer.company_balance = -10
    LedgerFooter.redraw(footer)
    assert footer.colors[(right('balance'), 51)] == '#a33b3b'
    assert footer.scrollregion[2] == sum(widths)


def test_inline_coding_recalculates_visible_footer_without_reloading_tree():
    class Tree:
        def get_children(self):
            return ('a', 'b')

        def item(self, item, field):
            assert field == 'values'
            return {
                'a': (1, '', '', 'Sales', '', 'NZ$115.00', '', '15%', 'NZ$15.00', ''),
                'b': (2, '', '', 'Uncategorized', '', '', 'NZ$20.00', '-', '-', ''),
            }[item]

    class Footer:
        def set_visible_totals(self, *values):
            self.values = values

    frame = CompanyFrame.__new__(CompanyFrame)
    frame.tree = Tree()
    frame.ledger_footer = Footer()
    CompanyFrame._refresh_visible_totals_from_tree(frame)
    assert frame.ledger_footer.values == (2, 115, 20, 15, 1, 1)


def test_horizontal_scroll_moves_the_table_and_footer_together():
    frame = CompanyFrame.__new__(CompanyFrame)
    frame.horizontal_scrollbar = Mock()
    frame.ledger_footer = Mock()
    frame.tree = Mock()
    frame.tree.xview.return_value = (0.35, 0.85)

    CompanyFrame._on_tree_horizontal_change(frame, '0.35', '0.85')
    frame.horizontal_scrollbar.set.assert_called_once_with('0.35', '0.85')
    frame.ledger_footer.xview_moveto.assert_called_with(0.35)

    CompanyFrame._scroll_ledger_horizontally(frame, 'moveto', '0.35')
    frame.tree.xview.assert_any_call('moveto', '0.35')
    frame.ledger_footer.xview_moveto.assert_called_with(0.35)
