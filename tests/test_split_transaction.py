"""Tests for the SplitTransaction model."""

import pytest

from model.split_transaction import SplitTransaction


@pytest.fixture
def split_model(company_db):
    """Provide a SplitTransaction model instance connected to a test database."""
    return SplitTransaction(company_db)


@pytest.fixture
def seed_account_and_category(company_db):
    """Insert a minimal account and category so FK references are satisfiable.

    Returns (account_id, category_id_1, category_id_2).
    """
    from utils.db_utils import get_db_connection

    with get_db_connection(company_db) as (conn, cursor):
        cursor.execute(
            "INSERT INTO accounts (name, type, currency, opening_balance, current_balance, created_date) VALUES (?, ?, ?, ?, ?, ?)",
            ("Test Bank", "bank", "USD", 0.0, 0.0, "2026-01-01"),
        )
        account_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO categories (name, type) VALUES (?, ?)",
            ("Office Supplies", "expense"),
        )
        cat1 = cursor.lastrowid

        cursor.execute(
            "INSERT INTO categories (name, type) VALUES (?, ?)",
            ("Travel", "expense"),
        )
        cat2 = cursor.lastrowid

        conn.commit()

    return account_id, cat1, cat2


def _make_expense_lines(cat1, cat2):
    """Helper: two expense split lines totalling 100."""
    return [
        {"category_id": cat1, "amount": 60.0, "type": "expense", "description": "Pens"},
        {"category_id": cat2, "amount": 40.0, "type": "expense", "description": "Taxi"},
    ]


# ---- Tests ----------------------------------------------------------------


@pytest.mark.unit
class TestCreateSplitTransaction:
    """Creating a split transaction."""

    def test_create_returns_id(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-01-15",
            description="Office supplies & travel",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
            created_by="admin",
            notes="Test split",
        )

        assert split_id is not None
        assert isinstance(split_id, int)

    def test_create_validation_rejects_single_line(self, split_model, seed_account_and_category):
        account_id, cat1, _ = seed_account_and_category

        with pytest.raises(ValueError, match="at least 2 lines"):
            split_model.create_split_transaction(
                parent_transaction_id=None,
                date="2026-01-15",
                description="Bad split",
                total_amount=50.0,
                account_id=account_id,
                transaction_type="expense",
                split_lines=[{"category_id": cat1, "amount": 50.0, "type": "expense"}],
            )

    def test_create_validation_rejects_mismatched_total(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)  # total = 100

        with pytest.raises(ValueError, match="does not match"):
            split_model.create_split_transaction(
                parent_transaction_id=None,
                date="2026-01-15",
                description="Bad total",
                total_amount=999.0,
                account_id=account_id,
                transaction_type="expense",
                split_lines=lines,
            )


@pytest.mark.unit
class TestAddSplitTransactionLines:
    """Split lines are persisted correctly."""

    def test_lines_stored_with_correct_amounts(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-02-01",
            description="Two-line split",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result = split_model.get_split_transaction(split_id)
        assert len(result["lines"]) == 2
        amounts = sorted(line["amount"] for line in result["lines"])
        assert amounts == [40.0, 60.0]

    def test_lines_preserve_order(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-02-01",
            description="Ordered split",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result = split_model.get_split_transaction(split_id)
        assert result["lines"][0]["line_order"] == 0
        assert result["lines"][1]["line_order"] == 1


@pytest.mark.unit
class TestGetSplitTransactions:
    """Retrieving split transactions."""

    def test_get_split_transaction_by_id(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-03-01",
            description="Fetch me",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result = split_model.get_split_transaction(split_id)
        assert result is not None
        assert result["description"] == "Fetch me"
        assert result["total_amount"] == 100.0

    def test_get_nonexistent_returns_none(self, split_model):
        assert split_model.get_split_transaction(99999) is None

    def test_get_all_split_transactions(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        for i in range(3):
            split_model.create_split_transaction(
                parent_transaction_id=None,
                date=f"2026-04-{10 + i:02d}",
                description=f"Split {i}",
                total_amount=100.0,
                account_id=account_id,
                transaction_type="expense",
                split_lines=lines,
            )

        all_splits = split_model.get_all_split_transactions()
        assert len(all_splits) >= 3

    def test_get_all_split_parent_ids(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-05-01",
            description="Parent ID test",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        parent_ids = split_model.get_all_split_parent_ids()
        assert isinstance(parent_ids, list)
        assert len(parent_ids) >= 1


@pytest.mark.unit
class TestDeleteSplitTransaction:
    """Deleting a split transaction."""

    def test_delete_removes_split(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-06-01",
            description="Delete me",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result = split_model.delete_split_transaction(split_id)
        assert result is True
        assert split_model.get_split_transaction(split_id) is None

    def test_delete_nonexistent_raises(self, split_model):
        with pytest.raises(ValueError, match="not found"):
            split_model.delete_split_transaction(99999)


@pytest.mark.unit
class TestSplitLinesAssociation:
    """Lines are correctly associated with their parent split transaction."""

    def test_lines_belong_to_correct_split(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id_a = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-07-01",
            description="Split A",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        split_id_b = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-07-02",
            description="Split B",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result_a = split_model.get_split_transaction(split_id_a)
        result_b = split_model.get_split_transaction(split_id_b)

        # Each split has exactly 2 lines
        assert len(result_a["lines"]) == 2
        assert len(result_b["lines"]) == 2

        # Lines reference the correct parent split
        for line in result_a["lines"]:
            assert line["split_transaction_id"] == split_id_a
        for line in result_b["lines"]:
            assert line["split_transaction_id"] == split_id_b

    def test_lines_have_correct_category(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-07-03",
            description="Category check",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result = split_model.get_split_transaction(split_id)
        category_ids = {line["category_id"] for line in result["lines"]}
        assert category_ids == {cat1, cat2}

    def test_percentage_calculated_correctly(self, split_model, seed_account_and_category):
        account_id, cat1, cat2 = seed_account_and_category
        lines = _make_expense_lines(cat1, cat2)  # 60 + 40 = 100

        split_id = split_model.create_split_transaction(
            parent_transaction_id=None,
            date="2026-07-04",
            description="Percentage check",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=lines,
        )

        result = split_model.get_split_transaction(split_id)
        percentages = sorted(line["percentage"] for line in result["lines"])
        assert percentages == pytest.approx([40.0, 60.0])


@pytest.mark.unit
class TestUpdateSplitTransaction:
    """Editing an existing bank transaction's split preserves its amount."""

    def test_update_total_amount_cannot_change_parent_transaction(
        self, split_model, seed_account_and_category, company_db
    ):
        from utils.db_utils import get_db_connection

        account_id, cat1, cat2 = seed_account_and_category

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO transactions (date, description, amount, type, account_id, category_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("2026-08-01", "Original", 100.0, "expense", account_id, cat1),
            )
            parent_id = cursor.lastrowid
            conn.commit()

        split_id = split_model.create_split_transaction(
            parent_transaction_id=parent_id,
            date="2026-08-01",
            description="Office supplies & travel",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="expense",
            split_lines=_make_expense_lines(cat1, cat2),
        )

        with pytest.raises(ValueError, match="original transaction amount"):
            split_model.update_split_transaction(
                split_id,
                total_amount=150.0,
                split_lines=[
                    {"category_id": cat1, "amount": 90.0, "type": "expense", "description": "Pens"},
                    {"category_id": cat2, "amount": 60.0, "type": "expense", "description": "Taxi"},
                ],
            )

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute("SELECT amount FROM transactions WHERE id = ?", (parent_id,))
            parent_amount = cursor.fetchone()[0]

        assert parent_amount == pytest.approx(100.0)


@pytest.mark.unit
class TestAlreadySplitDetection:
    """Regression test for a client-reported bug: the UI's "is this
    transaction already split?" check called a method name
    (`get_split_lines`) that never existed on SplitTransaction, so every
    split attempt either silently bypassed the check (old behavior) or, after
    a later fix made the check fail safe, was permanently blocked for every
    transaction. `get_transaction_splits` is the correct, already-existing
    method with the right semantics (looks up by the original transaction's
    id, not a split record's own id)."""

    def test_get_transaction_splits_detects_split_state(
        self, split_model, seed_account_and_category, company_db
    ):
        from utils.db_utils import get_db_connection

        account_id, cat1, cat2 = seed_account_and_category

        with get_db_connection(company_db) as (conn, cursor):
            cursor.execute(
                "INSERT INTO transactions (date, description, amount, type, account_id, category_id) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("2026-08-01", "Rent", 100.0, "income", account_id, cat1),
            )
            parent_id = cursor.lastrowid
            conn.commit()

        # Before splitting: no existing splits for this transaction
        assert split_model.get_transaction_splits(parent_id) == []

        split_model.create_split_transaction(
            parent_transaction_id=parent_id,
            date="2026-08-01",
            description="Rent split",
            total_amount=100.0,
            account_id=account_id,
            transaction_type="income",
            split_lines=[
                {"category_id": cat1, "amount": 60.0, "type": "income", "description": "Unit A"},
                {"category_id": cat2, "amount": 40.0, "type": "income", "description": "Unit B"},
            ],
        )

        # After splitting: the check must detect it (this is what
        # view/company_frame.py's split_transaction() relies on to show the
        # "already split" warning instead of allowing a duplicate split)
        existing_splits = split_model.get_transaction_splits(parent_id)
        assert len(existing_splits) == 1
