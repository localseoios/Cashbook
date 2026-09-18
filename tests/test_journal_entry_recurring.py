"""Regression test for recurring journal entry idempotency (issue #413).

process_recurring_entry() created the journal entry in one connection and
updated the schedule's next_run_date/total_runs in a second, separate
connection with no shared transaction. If the process crashed or the
second write failed between the two, the entry existed but the schedule
didn't advance - the next run would recreate a duplicate entry for the
same date.

Note: RecurringJournalEntry.process_recurring_entry/process_all_due_
recurring_entries aren't called from anywhere else in the app (confirmed
via repo-wide grep; JournalEntry's delegate wrappers are themselves never
invoked) - fixed and tested anyway since the automatic-processing feature
could be wired up later.
"""

import pytest

from model.account import Account
from model.journal_entry import JournalEntry
from model.journal_entry_recurring import RecurringJournalEntry
from model.journal_entry_templates import JournalEntryTemplate
from utils.db_utils import get_db_connection


def _seed_accounts(company_db):
    # recurring_journal_entries.template_id has a foreign key to
    # journal_entry_templates(id); that table is created by
    # JournalEntryTemplate's own _create_tables(), not RecurringJournalEntry's.
    JournalEntryTemplate(company_db)
    # journal_entries starts with an older/incomplete schema (from
    # utils/database_migration.py, run at company creation) missing
    # status/memo/etc.; JournalEntry's own _create_tables() ALTERs those
    # columns in via add_column_if_not_exists(). Needed here since this
    # test seeds journal_entries rows directly, before any JournalEntry
    # instance would otherwise trigger that migration.
    JournalEntry(company_db)
    account_model = Account(company_db)
    expense_id = account_model.create_account(
        name="Rent Expense", account_type="Expense", currency="USD",
        opening_balance=0.0, classification="Expense",
    )
    cash_id = account_model.create_account(
        name="Cash", account_type="Asset", currency="USD",
        opening_balance=0.0, classification="Asset",
    )
    return expense_id, cash_id


@pytest.mark.unit
class TestRecurringEntryIdempotency:
    def test_reuses_existing_entry_instead_of_duplicating(self, company_db):
        """The exact crash scenario from #413: the journal entry for this
        run already exists (a prior run created it but crashed before
        advancing the schedule) - process_recurring_entry must reuse it,
        not create a second one, while still advancing the schedule."""
        expense_id, cash_id = _seed_accounts(company_db)
        rjm = RecurringJournalEntry(company_db)

        recurring_id = rjm.create_recurring_entry(
            name="Monthly Rent",
            description="Office rent",
            lines=[
                {"account_id": expense_id, "debit_amount": 500.0, "credit_amount": 0.0},
                {"account_id": cash_id, "debit_amount": 0.0, "credit_amount": 500.0},
            ],
            frequency=RecurringJournalEntry.FREQ_MONTHLY,
            start_date="2026-01-01",
        )

        # Simulate the crash: an entry for this exact run already exists.
        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute('''
                INSERT INTO journal_entries
                (entry_number, date, description, reference, total_debits,
                 total_credits, is_balanced, status, created_at, updated_at)
                VALUES ('JE2026-9999', '2026-01-01', 'Office rent (Recurring: Monthly Rent)',
                        ?, 500.0, 500.0, 1, 'draft', datetime('now'), datetime('now'))
            ''', (f"REC-{recurring_id}",))
            pre_existing_entry_id = cursor.lastrowid
            conn.commit()

        entry_id = rjm.process_recurring_entry(recurring_id)

        assert entry_id == pre_existing_entry_id

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "SELECT COUNT(*) FROM journal_entries WHERE reference = ?",
                (f"REC-{recurring_id}",),
            )
            count = cursor.fetchone()[0]
        assert count == 1, "Must not have created a duplicate journal entry"

    def test_advances_schedule_even_when_reusing_existing_entry(self, company_db):
        expense_id, cash_id = _seed_accounts(company_db)
        rjm = RecurringJournalEntry(company_db)

        recurring_id = rjm.create_recurring_entry(
            name="Monthly Rent",
            description="Office rent",
            lines=[
                {"account_id": expense_id, "debit_amount": 500.0, "credit_amount": 0.0},
                {"account_id": cash_id, "debit_amount": 0.0, "credit_amount": 500.0},
            ],
            frequency=RecurringJournalEntry.FREQ_MONTHLY,
            start_date="2026-01-01",
        )

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute('''
                INSERT INTO journal_entries
                (entry_number, date, description, reference, total_debits,
                 total_credits, is_balanced, status, created_at, updated_at)
                VALUES ('JE2026-9999', '2026-01-01', 'Office rent (Recurring: Monthly Rent)',
                        ?, 500.0, 500.0, 1, 'draft', datetime('now'), datetime('now'))
            ''', (f"REC-{recurring_id}",))
            conn.commit()

        rjm.process_recurring_entry(recurring_id)

        with get_db_connection(company_db, row_factory=True) as (conn, cursor):
            cursor.execute(
                "SELECT next_run_date, total_runs FROM recurring_journal_entries WHERE id = ?",
                (recurring_id,),
            )
            row = cursor.fetchone()

        assert row["next_run_date"] == "2026-02-01"
        assert row["total_runs"] == 1

    def test_creates_new_entry_when_none_exists(self, company_db):
        expense_id, cash_id = _seed_accounts(company_db)
        rjm = RecurringJournalEntry(company_db)

        recurring_id = rjm.create_recurring_entry(
            name="Monthly Rent",
            description="Office rent",
            lines=[
                {"account_id": expense_id, "debit_amount": 500.0, "credit_amount": 0.0},
                {"account_id": cash_id, "debit_amount": 0.0, "credit_amount": 500.0},
            ],
            frequency=RecurringJournalEntry.FREQ_MONTHLY,
            start_date="2026-01-01",
        )

        entry_id = rjm.process_recurring_entry(recurring_id)
        assert entry_id is not None

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "SELECT COUNT(*) FROM journal_entries WHERE reference = ?",
                (f"REC-{recurring_id}",),
            )
            assert cursor.fetchone()[0] == 1
