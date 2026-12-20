"""Split groups stay visually distinct and blank separators are not editable."""

from types import SimpleNamespace

from view.simple_split_management_frame import SimpleSplitManagementFrame


def test_each_split_after_first_has_a_non_editable_gap():
    class Tree:
        def __init__(self):
            self.rows = {}

        def get_children(self):
            return tuple(self.rows)

        def delete(self, item):
            del self.rows[item]

        def insert(self, _parent, _index, iid=None, values=(), tags=()):
            key = iid or f'line_{len(self.rows)}'
            self.rows[key] = (values, tags)
            return key

        def selection(self):
            return ('gap_2',)

        def item(self, iid, field):
            return self.rows[iid][0]

    splits = [
        {'id': 1, 'date': '2025-01-01', 'description': 'First',
         'lines': [{'type': 'income', 'amount': 100, 'category_name': 'Sales'}]},
        {'id': 2, 'date': '2025-01-02', 'description': 'Second',
         'lines': [{'type': 'expense', 'amount': 50, 'category_name': 'Fees'}]},
    ]
    frame = SimpleSplitManagementFrame.__new__(SimpleSplitManagementFrame)
    frame.tree = Tree()
    frame.currency_symbol = '$'
    frame.split_transaction_model = SimpleNamespace(get_all_split_transactions=lambda: splits)
    frame.status_var = SimpleNamespace(set=lambda value: None)

    SimpleSplitManagementFrame.load_split_transactions(frame)
    assert list(frame.tree.rows) == ['split_1', 'line_1', 'gap_2', 'split_2', 'line_4']
    assert frame.tree.rows['gap_2'] == (('',) * 8, ('group_gap',))
    assert frame.tree.rows['split_2'][1] == ('split_header',)
    assert SimpleSplitManagementFrame._get_selected_split_id(frame) is None
