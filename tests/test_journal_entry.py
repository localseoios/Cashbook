"""Tests for the JournalEntry model."""

import pytest

from model.journal_entry import JournalEntry
from model.account import Account


@pytest.fixture
def accounts(company_db):
    """Create two test accounts and return their IDs."""
    acct = Account(company_db)
    cash_id = acct.create_account(
        name="Cash",
        account_type="Asset",
        currency="USD",
        opening_balance=10000.0,
        classification="Asset",
    )
    revenue_id = acct.create_account(
        name="Revenue",
        account_type="Revenue",
        currency="USD",
        opening_balance=0.0,
        classification="Revenue",
    )
    return {"cash": cash_id, "revenue": revenue_id}


@pytest.fixture
def journal(company_db):
    """Provide a JournalEntry model instance."""
    return JournalEntry(company_db)


def _balanced_lines(accounts, amount=500.0):
    """Helper: return a balanced debit/credit line pair."""
    return [
        {
            "account_id": accounts["cash"],
            "description": "Cash debit",
            "debit_amount": amount,
            "credit_amount": 0.0,
        },
        {
            "account_id": accounts["revenue"],
            "description": "Revenue credit",
            "debit_amount": 0.0,
            "credit_amount": amount,
        },
    ]


@pytest.mark.unit
class TestCreateJournalEntry:
    def test_create_returns_id(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-01-15",
            description="Test sale",
            lines=_balanced_lines(accounts),
        )
        assert entry_id is not None
        assert isinstance(entry_id, int)

    def test_create_stores_correct_data(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-02-01",
            description="Office supplies",
            lines=_balanced_lines(accounts, 250.0),
            reference="REF-001",
            tags="supplies",
            created_by="admin",
        )
        entry = journal.get_journal_entry(entry_id)
        assert entry["date"] == "2026-02-01"
        assert entry["description"] == "Office supplies"
        assert entry["reference"] == "REF-001"
        assert entry["tags"] == "supplies"
        assert entry["created_by"] == "admin"
        assert entry["is_balanced"] == 1

    def test_create_rejects_empty_lines(self, journal):
        with pytest.raises(ValueError, match="at least one line"):
            journal.create_journal_entry(
                date="2026-01-01",
                description="No lines",
                lines=[],
            )

    def test_create_rejects_unbalanced_entry(self, journal, accounts):
        lines = [
            {
                "account_id": accounts["cash"],
                "description": "Debit",
                "debit_amount": 100.0,
                "credit_amount": 0.0,
            },
            {
                "account_id": accounts["revenue"],
                "description": "Credit",
                "debit_amount": 0.0,
                "credit_amount": 50.0,
            },
        ]
        with pytest.raises(ValueError, match="Debits.*must equal credits"):
            journal.create_journal_entry(
                date="2026-01-01",
                description="Unbalanced",
                lines=lines,
            )


@pytest.mark.unit
class TestGetJournalEntries:
    def test_get_all_returns_created_entries(self, journal, accounts):
        journal.create_journal_entry(
            date="2026-03-01",
            description="Entry A",
            lines=_balanced_lines(accounts, 100.0),
        )
        journal.create_journal_entry(
            date="2026-03-15",
            description="Entry B",
            lines=_balanced_lines(accounts, 200.0),
        )
        entries = journal.get_all_journal_entries()
        assert len(entries) >= 2
        descriptions = [e["description"] for e in entries]
        assert "Entry A" in descriptions
        assert "Entry B" in descriptions

    def test_get_all_filters_by_date_range(self, journal, accounts):
        journal.create_journal_entry(
            date="2026-01-10",
            description="January",
            lines=_balanced_lines(accounts, 100.0),
        )
        journal.create_journal_entry(
            date="2026-06-10",
            description="June",
            lines=_balanced_lines(accounts, 100.0),
        )
        entries = journal.get_all_journal_entries(
            start_date="2026-06-01", end_date="2026-06-30"
        )
        descriptions = [e["description"] for e in entries]
        assert "June" in descriptions
        assert "January" not in descriptions

    def test_get_nonexistent_entry_returns_none(self, journal):
        assert journal.get_journal_entry(99999) is None


@pytest.mark.unit
class TestJournalEntryLines:
    def test_entry_has_correct_lines(self, journal, accounts):
        lines = _balanced_lines(accounts, 750.0)
        entry_id = journal.create_journal_entry(
            date="2026-04-01",
            description="With lines",
            lines=lines,
        )
        entry = journal.get_journal_entry(entry_id)
        assert len(entry["lines"]) == 2

        debit_line = next(l for l in entry["lines"] if l["debit_amount"] > 0)
        credit_line = next(l for l in entry["lines"] if l["credit_amount"] > 0)

        assert debit_line["debit_amount"] == 750.0
        assert debit_line["credit_amount"] == 0.0
        assert debit_line["account_id"] == accounts["cash"]

        assert credit_line["credit_amount"] == 750.0
        assert credit_line["debit_amount"] == 0.0
        assert credit_line["account_id"] == accounts["revenue"]

    def test_entry_totals_match_lines(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-04-15",
            description="Totals check",
            lines=_balanced_lines(accounts, 333.33),
        )
        entry = journal.get_journal_entry(entry_id)
        assert abs(entry["total_debits"] - 333.33) < 0.01
        assert abs(entry["total_credits"] - 333.33) < 0.01

    def test_validate_balanced_entry(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-05-01",
            description="Balanced",
            lines=_balanced_lines(accounts),
        )
        is_valid, msg = journal.validate_journal_entry(entry_id)
        assert is_valid is True


@pytest.mark.unit
class TestDeleteJournalEntry:
    def test_delete_removes_entry(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-06-01",
            description="To be deleted",
            lines=_balanced_lines(accounts),
        )
        result = journal.delete_journal_entry(entry_id)
        assert result is True
        assert journal.get_journal_entry(entry_id) is None

    def test_delete_removes_lines(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-06-15",
            description="Lines deleted too",
            lines=_balanced_lines(accounts),
        )
        journal.delete_journal_entry(entry_id)
        # Re-fetching should return None (entry gone, lines gone)
        assert journal.get_journal_entry(entry_id) is None

    def test_delete_nonexistent_returns_false(self, journal):
        assert journal.delete_journal_entry(99999) is False


@pytest.mark.unit
class TestDuplicateJournalEntry:
    def test_duplicate_as_draft(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-07-01",
            description="Original entry",
            lines=_balanced_lines(accounts),
        )
        new_id = journal.duplicate_journal_entry(entry_id, as_draft=True)
        assert new_id != entry_id
        new_entry = journal.get_journal_entry(new_id)
        assert new_entry["status"] == journal.STATUS_DRAFT
        assert new_entry["description"] == "Copy of: Original entry"

    def test_duplicate_as_posted(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-07-02",
            description="Original entry",
            lines=_balanced_lines(accounts),
        )
        new_id = journal.duplicate_journal_entry(entry_id, as_draft=False)
        new_entry = journal.get_journal_entry(new_id)
        assert new_entry["status"] == journal.STATUS_POSTED


@pytest.mark.unit
class TestCreateJournalEntryStatusParam:
    """Regression coverage: recurring entries, templates, and the manual
    entry screen all call create_journal_entry(..., status=...). Before this
    fix the method had no status parameter at all, so every one of those
    call sites raised TypeError on save."""

    def test_status_kwarg_accepted_and_stored(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-08-01",
            description="Recurring rent",
            lines=_balanced_lines(accounts),
            status=journal.STATUS_DRAFT,
        )
        entry = journal.get_journal_entry(entry_id)
        assert entry["status"] == journal.STATUS_DRAFT

    def test_status_defaults_to_posted_when_omitted(self, journal, accounts):
        entry_id = journal.create_journal_entry(
            date="2026-08-02",
            description="Cash sale",
            lines=_balanced_lines(accounts),
        )
        entry = journal.get_journal_entry(entry_id)
        assert entry["status"] == journal.STATUS_POSTED

    def test_status_set_atomically_no_separate_update_call(self, journal, accounts, monkeypatch):
        """The entry must be written with its final status in the INSERT
        itself, not via a follow-up update_journal_entry() call — a crash
        between those two writes would otherwise leave a real financial
        record in the wrong status."""
        original_update = journal.update_journal_entry
        calls = []
        monkeypatch.setattr(journal, "update_journal_entry",
                             lambda *a, **k: calls.append((a, k)) or original_update(*a, **k))

        journal.create_journal_entry(
            date="2026-08-03",
            description="Template-generated entry",
            lines=_balanced_lines(accounts),
            status=journal.STATUS_DRAFT,
        )

        assert calls == []
