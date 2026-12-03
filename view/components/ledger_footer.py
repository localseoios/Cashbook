"""A fixed ledger footer that tracks Treeview columns and horizontal scroll."""

import tkinter as tk


class LedgerFooter(tk.Canvas):
    """Draw two totals rows in the same column geometry as a Treeview.

    A Canvas avoids a second Treeview's heading and stretch behavior. Its
    scroll region and column positions are read from the actual table.
    """

    HEIGHT = 68

    def __init__(self, parent, tree, columns, format_currency, **kwargs):
        super().__init__(parent, height=self.HEIGHT, bg='#f5f9ff',
                         highlightthickness=1, highlightbackground='#d5e2ef', **kwargs)
        self.tree = tree
        self.columns = columns
        self.format_currency = format_currency
        self.visible_count = 0
        self.categorized_count = self.uncategorized_count = 0
        self.income = self.expenses = self.gst = 0.0
        self.company_balance = 0.0
        self.balance_error = False
        self.bind('<Configure>', lambda _event: self.redraw())

    def set_visible_totals(self, count, income, expenses, gst, categorized_count, uncategorized_count):
        self.visible_count = count
        self.categorized_count = categorized_count
        self.uncategorized_count = uncategorized_count
        self.income, self.expenses, self.gst = income, expenses, gst
        self.redraw()

    def set_company_balance(self, balance=None, error=False):
        self.balance_error = error
        if balance is not None:
            self.company_balance = balance
        self.redraw()

    def sync_with_tree(self):
        self.redraw()
        self.xview_moveto(self.tree.xview()[0])

    def redraw(self):
        self.delete('all')
        widths = [self.tree.column(column, 'width') for column in self.columns]
        total_width = sum(widths)
        width = max(total_width, self.winfo_width())
        self.configure(scrollregion=(0, 0, width, self.HEIGHT))
        self.create_rectangle(0, 0, width, 35, fill='#e8f2ff', outline='')
        self.create_rectangle(0, 35, width, self.HEIGHT, fill='#f5f9ff', outline='')
        self.create_line(0, 1, width, 1, fill='#3f7fe8', width=2)
        self.create_line(0, 35, width, 35, fill='#d5e4f7')

        left = {}
        right = {}
        x = 0
        for column, column_width in zip(self.columns, widths):
            left[column] = x
            x += column_width
            right[column] = x

        # The first five columns act like one label cell in the HTML design.
        label_x = left['id'] + 10
        self.create_text(label_x, 18,
                         text=(f'VISIBLE TOTALS · {self.visible_count} shown  ·  '
                               f'{self.categorized_count} categorized  ·  '
                               f'{self.uncategorized_count} uncategorized'),
                         anchor='w', fill='#22558d', font=('TkDefaultFont', 9, 'bold'))
        self.create_text(label_x, 51, text='COMPANY ENDING BALANCE · all accounts and dates',
                         anchor='w', fill='#4b6f96', font=('TkDefaultFont', 9, 'bold'))
        for column, value in (('income', self.income), ('expense', self.expenses), ('gst', self.gst)):
            self.create_text(right[column] - 10, 18, text=self.format_currency(value),
                             anchor='e', fill='#244d7b', font=('TkDefaultFont', 10, 'bold'))
        self.create_text(right['balance'] - 10, 51,
                         text='Error' if self.balance_error else self.format_currency(self.company_balance),
                         anchor='e', fill=('#a33b3b' if self.balance_error or self.company_balance < 0
                                           else '#16803c' if self.company_balance > 0 else '#22558d'),
                         font=('TkDefaultFont', 10, 'bold'))
