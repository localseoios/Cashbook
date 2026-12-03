"""Every visible uncategorized row keeps one brown style through sorting and edits."""

from view.company_frame import CompanyFrame


def _values(category, income='', expense='', notes='Payment'):
    return (1, '2026-01-01', 'Payment', category, notes,
            income, expense, '-', '-', 'NZ$ 0.00')


def test_uncategorized_style_does_not_compete_with_income_or_stripes():
    frame = CompanyFrame.__new__(CompanyFrame)
    assert frame._compute_row_tag(_values('Uncategorized', income='NZ$ 100.00'), 0) == ('uncategorized_row',)
    assert frame._compute_row_tag(_values('Uncategorized', expense='NZ$ 50.00'), 1) == ('uncategorized_row',)
    assert frame._compute_row_tag(_values('Bank Fees', expense='NZ$ 50.00'), 1) == ('ledger_alt',)


def test_split_popup_marker_does_not_override_row_background():
    frame = CompanyFrame.__new__(CompanyFrame)
    assert frame._compute_row_tag(_values('- Split -', notes='> SPLIT: payment'), 0) == (
        'split_row', 'is_split')


def test_inline_category_change_reapplies_the_correct_row_style():
    class Tree:
        def index(self, item):
            return 3

        def item(self, item, **kwargs):
            self.updated = (item, kwargs)

    frame = CompanyFrame.__new__(CompanyFrame)
    frame.tree = Tree()
    CompanyFrame._set_transaction_row_values(frame, 'row-4', _values('Uncategorized'))
    assert frame.tree.updated[1]['tags'] == ('uncategorized_row',)
    CompanyFrame._set_transaction_row_values(frame, 'row-4', _values('Bank Fees'))
    assert frame.tree.updated[1]['tags'] == ('ledger_alt',)
