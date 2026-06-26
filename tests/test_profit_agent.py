"""
Unit tests for profit_agent.py

Covers:
  - Income calculation (calculate_total_income)
  - Expense recording (record_expense, load/save, validation)
  - Profit calculation (calculate_monthly_profit)
  - Monthly report generation (generate_monthly_report)
  - Input validation logic (Expense and ProfitReport models)
  - Analytics summary (analytics_summary)
"""

import sys
import re
import os
import json
import pytest
import tempfile
import shutil
from datetime import datetime

# Ensure the project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.profit_agent import (
    Expense,
    ProfitReport,
    ProfitAgent,
    ProfitValidationError,
    ExpenseNotFoundError,
    ProfitReportNotFoundError,
    load_json,
    save_json,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def tmp_dir(tmp_path):
    """Provides a temporary directory for test data files."""
    return tmp_path


@pytest.fixture
def sample_orders_data():
    """Minimal orders dataset used across tests."""
    return [
        {
            "order_id": "ORD-001",
            "customer_name": "Alice",
            "phone_number": "+1-555-0001",
            "dress_type": "Suit",
            "order_date": "2026-06-01",
            "delivery_date": "2026-06-15",
            "order_status": "Completed",
            "estimated_cost": 300.0,
        },
        {
            "order_id": "ORD-002",
            "customer_name": "Bob",
            "phone_number": "+1-555-0002",
            "dress_type": "Gown",
            "order_date": "2026-06-10",
            "delivery_date": "2026-06-25",
            "order_status": "Completed",
            "estimated_cost": 200.0,
        },
        {
            "order_id": "ORD-003",
            "customer_name": "Carol",
            "phone_number": "+1-555-0003",
            "dress_type": "Shirt",
            "order_date": "2026-06-20",
            "delivery_date": "2026-06-30",
            "order_status": "Pending",
            "estimated_cost": 50.0,
        },
        {
            "order_id": "ORD-004",
            "customer_name": "Dave",
            "phone_number": "+1-555-0004",
            "dress_type": "Trouser",
            "order_date": "2026-05-15",
            "delivery_date": "2026-05-30",
            "order_status": "Completed",
            "estimated_cost": 150.0,
        },
    ]


@pytest.fixture
def sample_expenses_data():
    """Minimal expenses dataset used across tests."""
    return [
        {
            "expense_id": "EXP-001",
            "category": "Fabric",
            "description": "Cotton rolls",
            "amount": 100.0,
            "expense_date": "2026-06-05",
            "month": "2026-06",
            "recorded_at": "2026-06-05",
        },
        {
            "expense_id": "EXP-002",
            "category": "Utilities",
            "description": "Electricity",
            "amount": 50.0,
            "expense_date": "2026-06-10",
            "month": "2026-06",
            "recorded_at": "2026-06-10",
        },
        {
            "expense_id": "EXP-003",
            "category": "Supplies",
            "description": "Buttons and thread",
            "amount": 25.0,
            "expense_date": "2026-05-20",
            "month": "2026-05",
            "recorded_at": "2026-05-20",
        },
    ]


@pytest.fixture
def agent(tmp_dir, sample_orders_data, sample_expenses_data):
    """
    Returns a ProfitAgent backed by temporary JSON files populated with
    sample_orders_data and sample_expenses_data.
    """
    orders_path = str(tmp_dir / "orders.json")
    expenses_path = str(tmp_dir / "expenses.json")
    profits_path = str(tmp_dir / "profits.json")

    # Write test data
    save_json(orders_path, sample_orders_data)
    save_json(expenses_path, sample_expenses_data)
    save_json(profits_path, [])

    return ProfitAgent(
        orders_path=orders_path,
        expenses_path=expenses_path,
        profits_path=profits_path,
    )


# ---------------------------------------------------------------------------
# JSON utilities
# ---------------------------------------------------------------------------

class TestJsonUtilities:
    """Tests for load_json and save_json helpers."""

    def test_save_and_load_roundtrip(self, tmp_dir):
        """Data written by save_json must be identical when read by load_json."""
        path = str(tmp_dir / "test.json")
        original = [{"key": "value", "num": 42}]
        save_json(path, original)
        loaded = load_json(path)
        assert loaded == original

    def test_load_missing_file_raises(self, tmp_dir):
        """load_json must raise FileNotFoundError for a non-existent file."""
        with pytest.raises(FileNotFoundError):
            load_json(str(tmp_dir / "ghost.json"))

    def test_load_invalid_json_raises(self, tmp_dir):
        """load_json must raise ProfitValidationError for corrupt JSON."""
        bad_file = str(tmp_dir / "bad.json")
        with open(bad_file, "w") as fh:
            fh.write("{not valid json")
        with pytest.raises(ProfitValidationError, match="Invalid JSON"):
            load_json(bad_file)


# ---------------------------------------------------------------------------
# Expense model validation
# ---------------------------------------------------------------------------

class TestExpenseValidation:
    """Validates the Expense model's input checks."""

    def _make(self, **kwargs):
        """Helper that constructs a valid Expense with selective overrides."""
        defaults = dict(
            expense_id="EXP-001",
            category="Fabric",
            description="Cotton rolls",
            amount=100.0,
            expense_date="2026-06-01",
        )
        defaults.update(kwargs)
        return Expense(**defaults)

    def test_valid_expense_creation(self):
        """A fully valid Expense is created without errors."""
        exp = self._make()
        assert exp.expense_id == "EXP-001"
        assert exp.category == "Fabric"
        assert exp.amount == 100.0

    def test_invalid_id_format(self):
        """Expense ID must follow EXP-NNN pattern."""
        with pytest.raises(ProfitValidationError, match="Invalid Expense ID"):
            self._make(expense_id="EXP-abc")

    def test_empty_id_raises(self):
        """Empty expense ID must raise."""
        with pytest.raises(ProfitValidationError, match="Expense ID must be a non-empty"):
            self._make(expense_id="")

    def test_invalid_category_raises(self):
        """An unknown category must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="Invalid category"):
            self._make(category="Food")

    def test_negative_amount_raises(self):
        """Negative amount must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="non-negative"):
            self._make(amount=-10.0)

    def test_non_numeric_amount_raises(self):
        """Non-numeric amount must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="numeric value"):
            self._make(amount="free")

    def test_zero_amount_is_valid(self):
        """Zero-amount expenses are acceptable (e.g. in-kind donations)."""
        exp = self._make(amount=0.0)
        assert exp.amount == 0.0

    def test_invalid_date_format_raises(self):
        """Date strings not in YYYY-MM-DD format must raise."""
        with pytest.raises(ProfitValidationError, match="Invalid expense_date"):
            self._make(expense_date="01-06-2026")

    def test_month_derived_from_expense_date(self):
        """month defaults to the YYYY-MM portion of expense_date."""
        exp = self._make(expense_date="2026-09-15")
        assert exp.month == "2026-09"

    def test_to_dict_roundtrip(self):
        """to_dict → from_dict must reproduce the same Expense."""
        exp = self._make()
        exp2 = Expense.from_dict(exp.to_dict())
        assert exp2.expense_id == exp.expense_id
        assert exp2.amount == exp.amount
        assert exp2.category == exp.category

    def test_from_dict_missing_key_raises(self):
        """from_dict must raise ProfitValidationError if a required key is absent."""
        incomplete = {"expense_id": "EXP-001", "category": "Fabric"}
        with pytest.raises(ProfitValidationError, match="Missing required field"):
            Expense.from_dict(incomplete)


# ---------------------------------------------------------------------------
# ProfitReport model validation
# ---------------------------------------------------------------------------

class TestProfitReportValidation:
    """Validates the ProfitReport model's input checks."""

    def _make(self, **kwargs):
        defaults = dict(
            profit_id="PRF-001",
            month="2026-06",
            total_income=500.0,
            total_expenses=150.0,
            net_profit=350.0,
            order_count=3,
        )
        defaults.update(kwargs)
        return ProfitReport(**defaults)

    def test_valid_report_creation(self):
        """A fully valid ProfitReport is created without errors."""
        rpt = self._make()
        assert rpt.profit_id == "PRF-001"
        assert rpt.net_profit == 350.0

    def test_invalid_id_format(self):
        """Profit ID must follow PRF-NNN pattern."""
        with pytest.raises(ProfitValidationError, match="Invalid Profit ID"):
            self._make(profit_id="P-001")

    def test_invalid_month_format(self):
        """Month not in YYYY-MM format must raise."""
        with pytest.raises(ProfitValidationError, match="Invalid month"):
            self._make(month="June-2026")

    def test_negative_income_raises(self):
        """Negative total_income must raise."""
        with pytest.raises(ProfitValidationError, match="non-negative"):
            self._make(total_income=-1.0, net_profit=-151.0)

    def test_net_profit_mismatch_raises(self):
        """net_profit that doesn't equal income - expenses must raise."""
        with pytest.raises(ProfitValidationError, match="net_profit"):
            self._make(net_profit=999.0)

    def test_negative_order_count_raises(self):
        """Negative order_count must raise."""
        with pytest.raises(ProfitValidationError, match="order_count"):
            self._make(order_count=-1)

    def test_to_dict_roundtrip(self):
        """to_dict → from_dict must reproduce the same ProfitReport."""
        rpt = self._make()
        rpt2 = ProfitReport.from_dict(rpt.to_dict())
        assert rpt2.profit_id == rpt.profit_id
        assert rpt2.net_profit == rpt.net_profit

    def test_from_dict_missing_key_raises(self):
        """from_dict must raise when a required key is missing."""
        incomplete = {"profit_id": "PRF-001", "month": "2026-06"}
        with pytest.raises(ProfitValidationError, match="Missing required field"):
            ProfitReport.from_dict(incomplete)


# ---------------------------------------------------------------------------
# Income calculation
# ---------------------------------------------------------------------------

class TestIncomeCalculation:
    """Tests for ProfitAgent.calculate_total_income."""

    def test_all_time_income_counts_only_completed(self, agent):
        """Only 'Completed' orders should contribute to income."""
        income = agent.calculate_total_income()
        # ORD-001 (300) + ORD-002 (200) + ORD-004 (150) = 650; ORD-003 Pending excluded
        assert income == 650.0

    def test_income_filtered_by_month(self, agent):
        """Income should only include completed orders within the given month."""
        income_june = agent.calculate_total_income(month="2026-06")
        # ORD-001 (300, June) + ORD-002 (200, June) = 500
        assert income_june == 500.0

    def test_income_for_month_with_no_orders(self, agent):
        """A month with no completed orders returns 0.0."""
        income = agent.calculate_total_income(month="2026-01")
        assert income == 0.0

    def test_income_invalid_month_format(self, agent):
        """Invalid month format must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="Invalid month"):
            agent.calculate_total_income(month="June-2026")

    def test_income_excludes_pending_orders(self, agent):
        """Pending orders must never contribute to income."""
        income = agent.calculate_total_income(month="2026-06")
        # ORD-003 is Pending and should be excluded
        assert income == 500.0  # not 550.0


# ---------------------------------------------------------------------------
# Expense recording
# ---------------------------------------------------------------------------

class TestExpenseRecording:
    """Tests for ProfitAgent.record_expense and related helpers."""

    def test_record_expense_creates_and_persists(self, agent):
        """Recording an expense increases the in-memory list and persists to disk."""
        initial_count = len(agent.expenses)
        exp = agent.record_expense(
            category="Fabric",
            description="Silk fabric purchase",
            amount=80.0,
            expense_date="2026-06-20",
        )
        assert exp.amount == 80.0
        assert exp.category == "Fabric"
        assert len(agent.expenses) == initial_count + 1

        # Verify persistence by reloading from disk
        agent.load_expenses()
        assert any(e.expense_id == exp.expense_id for e in agent.expenses)

    def test_record_expense_auto_increments_id(self, agent):
        """Sequential expenses should get incrementing IDs."""
        exp1 = agent.record_expense("Supplies", "Zippers", 15.0, "2026-06-21")
        exp2 = agent.record_expense("Utilities", "Water bill", 20.0, "2026-06-22")

        num1 = int(exp1.expense_id.split("-")[1])
        num2 = int(exp2.expense_id.split("-")[1])
        assert num2 == num1 + 1

    def test_record_expense_invalid_category_raises(self, agent):
        """Recording with an invalid category must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="Invalid category"):
            agent.record_expense("Snacks", "Birthday cake", 30.0, "2026-06-20")

    def test_record_expense_negative_amount_raises(self, agent):
        """Recording with a negative amount must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="non-negative"):
            agent.record_expense("Fabric", "Bad entry", -5.0, "2026-06-20")

    def test_record_expense_default_date_is_today(self, agent):
        """When expense_date is omitted, today's date should be used."""
        today = datetime.now().strftime("%Y-%m-%d")
        exp = agent.record_expense("Miscellaneous", "Misc item", 10.0)
        assert exp.expense_date == today

    def test_get_expense_by_id(self, agent):
        """get_expense_by_id should return the correct Expense."""
        exp = agent.get_expense_by_id("EXP-001")
        assert exp.expense_id == "EXP-001"

    def test_get_expense_by_id_not_found_raises(self, agent):
        """Requesting a non-existent expense ID must raise ExpenseNotFoundError."""
        with pytest.raises(ExpenseNotFoundError):
            agent.get_expense_by_id("EXP-999")

    def test_list_expenses_no_filter(self, agent):
        """list_expenses() without a filter returns all expenses."""
        all_expenses = agent.list_expenses()
        assert len(all_expenses) == 3  # 3 from sample_expenses_data

    def test_list_expenses_month_filter(self, agent):
        """list_expenses(month=...) returns only expenses for that month."""
        june_expenses = agent.list_expenses(month="2026-06")
        assert all(e.month == "2026-06" for e in june_expenses)
        assert len(june_expenses) == 2  # EXP-001 and EXP-002

    def test_list_expenses_invalid_month_raises(self, agent):
        """Invalid month format must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="Invalid month"):
            agent.list_expenses(month="06-2026")

    def test_delete_expense(self, agent):
        """Deleting an expense removes it from memory and disk."""
        agent.delete_expense("EXP-001")
        with pytest.raises(ExpenseNotFoundError):
            agent.get_expense_by_id("EXP-001")

    def test_delete_nonexistent_expense_raises(self, agent):
        """Deleting an expense that doesn't exist must raise ExpenseNotFoundError."""
        with pytest.raises(ExpenseNotFoundError):
            agent.delete_expense("EXP-999")


# ---------------------------------------------------------------------------
# Profit calculation
# ---------------------------------------------------------------------------

class TestProfitCalculation:
    """Tests for ProfitAgent.calculate_monthly_profit."""

    def test_profit_for_june(self, agent):
        """
        June: income = 500 (ORD-001 + ORD-002),
              expenses = 150 (EXP-001 + EXP-002),
              net = 350.
        """
        result = agent.calculate_monthly_profit("2026-06")
        assert result["total_income"] == 500.0
        assert result["total_expenses"] == 150.0
        assert result["net_profit"] == 350.0
        assert result["order_count"] == 2
        assert result["month"] == "2026-06"

    def test_profit_for_may(self, agent):
        """
        May: income = 150 (ORD-004),
             expenses = 25 (EXP-003),
             net = 125.
        """
        result = agent.calculate_monthly_profit("2026-05")
        assert result["total_income"] == 150.0
        assert result["total_expenses"] == 25.0
        assert result["net_profit"] == 125.0
        assert result["order_count"] == 1

    def test_profit_for_empty_month(self, agent):
        """A month with no activity should have all-zero values."""
        result = agent.calculate_monthly_profit("2026-01")
        assert result["total_income"] == 0.0
        assert result["total_expenses"] == 0.0
        assert result["net_profit"] == 0.0
        assert result["order_count"] == 0

    def test_profit_invalid_month_raises(self, agent):
        """Invalid month format must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="Invalid month"):
            agent.calculate_monthly_profit("2026-6")

    def test_loss_month_negative_net(self, agent, tmp_dir, sample_orders_data):
        """A month where expenses > income should yield a negative net profit."""
        # Create an agent with a very expensive month in May
        expensive_data = [
            {
                "expense_id": "EXP-001",
                "category": "Equipment",
                "description": "New industrial sewing machine",
                "amount": 2000.0,
                "expense_date": "2026-05-01",
                "month": "2026-05",
                "recorded_at": "2026-05-01",
            }
        ]
        save_json(str(tmp_dir / "big_expenses.json"), expensive_data)
        agent2 = ProfitAgent(
            orders_path=agent.orders_path,
            expenses_path=str(tmp_dir / "big_expenses.json"),
            profits_path=str(tmp_dir / "profits2.json"),
        )
        result = agent2.calculate_monthly_profit("2026-05")
        assert result["net_profit"] < 0

    def test_calculate_total_expenses_all_time(self, agent):
        """calculate_total_expenses() without filter sums all expenses."""
        total = agent.calculate_total_expenses()
        assert total == pytest.approx(175.0)  # 100 + 50 + 25


# ---------------------------------------------------------------------------
# Monthly report generation
# ---------------------------------------------------------------------------

class TestMonthlyReportGeneration:
    """Tests for ProfitAgent.generate_monthly_report."""

    def test_generate_report_creates_and_persists(self, agent):
        """generate_monthly_report should create a ProfitReport and save it."""
        report = agent.generate_monthly_report("2026-06")
        assert report.month == "2026-06"
        assert report.net_profit == 350.0
        assert report.order_count == 2

        # Verify saved to disk
        agent.load_profit_reports()
        assert any(r.month == "2026-06" for r in agent.profit_reports)

    def test_report_id_format(self, agent):
        """Generated report IDs must follow PRF-NNN format."""
        report = agent.generate_monthly_report("2026-06")
        assert re.match(r"^PRF-\d+$", report.profit_id), (
            f"Unexpected ID format: {report.profit_id}"
        )

    def test_regenerate_overwrites_existing(self, agent):
        """Regenerating a report for the same month should overwrite, not duplicate."""
        agent.generate_monthly_report("2026-06")
        agent.generate_monthly_report("2026-06")

        june_reports = [r for r in agent.profit_reports if r.month == "2026-06"]
        assert len(june_reports) == 1

    def test_multiple_months_generate_distinct_reports(self, agent):
        """Different months should each get their own report."""
        r_june = agent.generate_monthly_report("2026-06")
        r_may = agent.generate_monthly_report("2026-05")
        assert r_june.month != r_may.month
        assert r_june.profit_id != r_may.profit_id

    def test_get_report_by_month(self, agent):
        """get_report_by_month should return the stored report."""
        agent.generate_monthly_report("2026-06")
        rpt = agent.get_report_by_month("2026-06")
        assert rpt.month == "2026-06"

    def test_get_report_by_month_not_found_raises(self, agent):
        """Requesting a non-existent month must raise ProfitReportNotFoundError."""
        with pytest.raises(ProfitReportNotFoundError):
            agent.get_report_by_month("2020-01")

    def test_get_report_by_id(self, agent):
        """get_report_by_id should return the matching report."""
        rpt = agent.generate_monthly_report("2026-06")
        fetched = agent.get_report_by_id(rpt.profit_id)
        assert fetched.profit_id == rpt.profit_id

    def test_get_report_by_id_not_found_raises(self, agent):
        """Requesting a non-existent ID must raise ProfitReportNotFoundError."""
        with pytest.raises(ProfitReportNotFoundError):
            agent.get_report_by_id("PRF-999")

    def test_generate_report_invalid_month_raises(self, agent):
        """generate_monthly_report with a bad month must raise ProfitValidationError."""
        with pytest.raises(ProfitValidationError, match="Invalid month"):
            agent.generate_monthly_report("June-2026")


# ---------------------------------------------------------------------------
# Analytics summary
# ---------------------------------------------------------------------------

class TestAnalyticsSummary:
    """Tests for ProfitAgent.analytics_summary."""

    def test_summary_all_time_income(self, agent):
        """All-time income should include all completed-order costs."""
        summary = agent.analytics_summary()
        assert summary["total_all_time_income"] == 650.0  # 300+200+150

    def test_summary_all_time_expenses(self, agent):
        """All-time expenses should sum all records."""
        summary = agent.analytics_summary()
        assert summary["total_all_time_expenses"] == 175.0  # 100+50+25

    def test_summary_net_profit(self, agent):
        """Net all-time profit = income - expenses."""
        summary = agent.analytics_summary()
        assert summary["net_all_time_profit"] == pytest.approx(650.0 - 175.0)

    def test_summary_completed_orders_count(self, agent):
        """Completed order count must match the orders with status Completed."""
        summary = agent.analytics_summary()
        assert summary["total_completed_orders"] == 3

    def test_summary_expense_count(self, agent):
        """total_expenses_recorded should equal number of expense records."""
        summary = agent.analytics_summary()
        assert summary["total_expenses_recorded"] == 3

    def test_summary_expense_by_category(self, agent):
        """expense_by_category should map each category to its total spend."""
        summary = agent.analytics_summary()
        cats = summary["expense_by_category"]
        assert cats.get("Fabric") == 100.0
        assert cats.get("Utilities") == 50.0
        assert cats.get("Supplies") == 25.0

    def test_summary_best_and_worst_month(self, agent):
        """After generating reports for two months, best/worst should be detected."""
        agent.generate_monthly_report("2026-06")  # net = 350
        agent.generate_monthly_report("2026-05")  # net = 125
        summary = agent.analytics_summary()
        assert summary["best_month"] == "2026-06"
        assert summary["worst_month"] == "2026-05"

    def test_summary_no_reports_yields_none_for_monthly_stats(self, agent):
        """When no reports exist, monthly stats should be None."""
        summary = agent.analytics_summary()
        assert summary["avg_monthly_profit"] is None
        assert summary["best_month"] is None
        assert summary["worst_month"] is None
        assert summary["monthly_summaries"] == []

    def test_display_analytics_summary_runs_without_error(self, agent, capsys):
        """display_analytics_summary should print output without raising."""
        agent.generate_monthly_report("2026-06")
        agent.display_analytics_summary()
        captured = capsys.readouterr()
        assert "SMART TAILORING" in captured.out
        assert "Income" in captured.out


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    """Edge case tests for robustness."""

    def test_db_auto_initializes_missing_files(self, tmp_dir, sample_orders_data):
        """ProfitAgent should create expenses.json and profits.json if missing."""
        orders_path = str(tmp_dir / "orders.json")
        expenses_path = str(tmp_dir / "expenses.json")
        profits_path = str(tmp_dir / "profits.json")

        save_json(orders_path, sample_orders_data)
        # Do NOT pre-create expenses.json or profits.json

        agent = ProfitAgent(
            orders_path=orders_path,
            expenses_path=expenses_path,
            profits_path=profits_path,
        )

        assert os.path.exists(expenses_path)
        assert os.path.exists(profits_path)

    def test_order_with_invalid_cost_is_skipped_gracefully(self, tmp_dir):
        """Orders with non-numeric estimated_cost should be skipped, not crash."""
        bad_orders = [
            {
                "order_id": "ORD-BAD",
                "customer_name": "Ghost",
                "phone_number": "+1-000-0000",
                "dress_type": "Shirt",
                "order_date": "2026-06-01",
                "delivery_date": "2026-06-10",
                "order_status": "Completed",
                "estimated_cost": "N/A",
            }
        ]
        orders_path = str(tmp_dir / "orders_bad.json")
        expenses_path = str(tmp_dir / "expenses_e.json")
        profits_path = str(tmp_dir / "profits_p.json")

        save_json(orders_path, bad_orders)

        agent = ProfitAgent(
            orders_path=orders_path,
            expenses_path=expenses_path,
            profits_path=profits_path,
        )

        income = agent.calculate_total_income()
        assert income == 0.0

    def test_expense_repr(self):
        """Expense __repr__ must include ID and amount."""
        exp = Expense(
            expense_id="EXP-042",
            category="Fabric",
            description="Velvet",
            amount=99.99,
            expense_date="2026-06-01",
        )
        assert "EXP-042" in repr(exp)
        assert "99.99" in repr(exp)

    def test_profit_report_repr(self):
        """ProfitReport __repr__ must include ID and net profit."""
        rpt = ProfitReport(
            profit_id="PRF-007",
            month="2026-06",
            total_income=500.0,
            total_expenses=100.0,
            net_profit=400.0,
            order_count=2,
        )
        assert "PRF-007" in repr(rpt)
        assert "400.00" in repr(rpt)
