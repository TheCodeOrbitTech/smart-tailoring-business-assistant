"""
Profit Agent module for tracking business finances in a tailoring business.
Provides OOP classes to:
  - Record business expenses
  - Calculate total income from completed orders
  - Calculate monthly profit (income - expenses)
  - Generate monthly business reports
  - Display analytics summaries

Data sources:
  - data/orders.json   : completed orders providing income
  - data/expenses.json : recorded business expenses
  - data/profits.json  : persisted monthly profit reports
"""

import os
import json
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# Setup module-level logger
logger = logging.getLogger("smart-tailoring-assistant.profit-agent")


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class ProfitValidationError(ValueError):
    """Exception raised for input validation failures in the Profit Agent."""
    pass


class ExpenseNotFoundError(KeyError):
    """Exception raised when a requested expense record is not found."""
    pass


class ProfitReportNotFoundError(KeyError):
    """Exception raised when a requested profit report is not found."""
    pass


# ---------------------------------------------------------------------------
# Expense Model
# ---------------------------------------------------------------------------

class Expense:
    """
    Represents a single business expense entry.

    Attributes:
        expense_id  : Unique identifier in format EXP-NNN.
        category    : Broad category (e.g. 'Fabric', 'Utilities', 'Equipment').
        description : Short description of the expense.
        amount      : Monetary value (must be >= 0).
        expense_date: Date the expense was incurred (YYYY-MM-DD).
        month       : Derived month string (YYYY-MM) for grouping.
        recorded_at : Date the expense was recorded in the system (YYYY-MM-DD).
    """

    # Allowed expense categories
    VALID_CATEGORIES = {
        "Fabric",
        "Thread & Notions",
        "Supplies",
        "Equipment",
        "Utilities",
        "Rent",
        "Labor",
        "Marketing",
        "Miscellaneous",
    }

    def __init__(
        self,
        expense_id: str,
        category: str,
        description: str,
        amount: float,
        expense_date: str,
        month: Optional[str] = None,
        recorded_at: Optional[str] = None,
    ):
        self.expense_id = expense_id
        self.category = category
        self.description = description
        self.amount = amount
        self.expense_date = expense_date
        # Derive month from expense_date if not provided
        self.month = month or expense_date[:7]
        self.recorded_at = recorded_at or datetime.now().strftime("%Y-%m-%d")

        self.validate()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self) -> None:
        """
        Validates all expense fields.
        Raises ProfitValidationError on the first failed check.
        """
        # expense_id must match EXP-NNN
        if not self.expense_id or not isinstance(self.expense_id, str):
            raise ProfitValidationError("Expense ID must be a non-empty string.")
        if not re.match(r"^EXP-\d+$", self.expense_id):
            raise ProfitValidationError(
                f"Invalid Expense ID format: '{self.expense_id}'. Expected EXP-NNN (e.g. EXP-001)."
            )

        # category must be one of the allowed values
        if not self.category or not isinstance(self.category, str) or not self.category.strip():
            raise ProfitValidationError("Expense category must be a non-empty string.")
        if self.category not in self.VALID_CATEGORIES:
            raise ProfitValidationError(
                f"Invalid category: '{self.category}'. "
                f"Allowed values: {sorted(self.VALID_CATEGORIES)}"
            )

        # description must be non-empty
        if not self.description or not isinstance(self.description, str) or not self.description.strip():
            raise ProfitValidationError("Expense description must be a non-empty string.")

        # amount must be a non-negative number
        try:
            val_float = float(self.amount)
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Expense amount must be a numeric value. Got: {self.amount!r}"
            )
        if val_float < 0:
            raise ProfitValidationError(
                f"Expense amount must be non-negative. Got: {self.amount}"
            )
        self.amount = val_float

        # expense_date must be YYYY-MM-DD
        try:
            datetime.strptime(self.expense_date, "%Y-%m-%d")
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Invalid expense_date format: '{self.expense_date}'. Must be YYYY-MM-DD."
            )

        # month must be YYYY-MM (derived or provided)
        try:
            datetime.strptime(self.month, "%Y-%m")
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Invalid month format: '{self.month}'. Must be YYYY-MM."
            )

        # recorded_at must be YYYY-MM-DD
        try:
            datetime.strptime(self.recorded_at, "%Y-%m-%d")
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Invalid recorded_at format: '{self.recorded_at}'. Must be YYYY-MM-DD."
            )

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the Expense to a plain dictionary for JSON storage."""
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "description": self.description,
            "amount": self.amount,
            "expense_date": self.expense_date,
            "month": self.month,
            "recorded_at": self.recorded_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Expense":
        """
        Creates an Expense instance from a dictionary (e.g. loaded from JSON).
        Raises ProfitValidationError if any required key is missing.
        """
        try:
            return cls(
                expense_id=data["expense_id"],
                category=data["category"],
                description=data["description"],
                amount=data["amount"],
                expense_date=data["expense_date"],
                month=data.get("month"),
                recorded_at=data.get("recorded_at"),
            )
        except KeyError as exc:
            raise ProfitValidationError(
                f"Missing required field in expense data: {exc}"
            )

    def __repr__(self) -> str:
        return (
            f"Expense({self.expense_id}, {self.category}, "
            f"${self.amount:.2f}, {self.expense_date})"
        )


# ---------------------------------------------------------------------------
# Monthly Profit Report Model
# ---------------------------------------------------------------------------

class ProfitReport:
    """
    Represents a monthly profit report for the business.

    Attributes:
        profit_id     : Unique identifier in format PRF-NNN.
        month         : Report month in YYYY-MM format.
        total_income  : Sum of completed-order revenue for the month.
        total_expenses: Sum of all recorded expenses for the month.
        net_profit    : total_income - total_expenses.
        order_count   : Number of completed orders contributing to income.
        generated_at  : Date the report was generated (YYYY-MM-DD).
    """

    def __init__(
        self,
        profit_id: str,
        month: str,
        total_income: float,
        total_expenses: float,
        net_profit: float,
        order_count: int,
        generated_at: Optional[str] = None,
    ):
        self.profit_id = profit_id
        self.month = month
        self.total_income = total_income
        self.total_expenses = total_expenses
        self.net_profit = net_profit
        self.order_count = order_count
        self.generated_at = generated_at or datetime.now().strftime("%Y-%m-%d")

        self.validate()

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate(self) -> None:
        """
        Validates all profit report fields.
        Raises ProfitValidationError on failure.
        """
        # profit_id format
        if not self.profit_id or not isinstance(self.profit_id, str):
            raise ProfitValidationError("Profit ID must be a non-empty string.")
        if not re.match(r"^PRF-\d+$", self.profit_id):
            raise ProfitValidationError(
                f"Invalid Profit ID format: '{self.profit_id}'. Expected PRF-NNN."
            )

        # month format YYYY-MM
        if not re.match(r"^\d{4}-\d{2}$", self.month):
            raise ProfitValidationError(
            f"Invalid month format: '{self.month}'. Must be YYYY-MM."
        )
        try:
            datetime.strptime(self.month, "%Y-%m")
        except (ValueError, TypeError):
            raise ProfitValidationError(
        f"Invalid month format: '{self.month}'. Must be YYYY-MM."
    )
        # numeric financial fields (allow negative net_profit for loss months)
        for attr in ("total_income", "total_expenses"):
            val = getattr(self, attr)

            try:
                numeric = float(val)
            except (ValueError, TypeError):
                raise ProfitValidationError(
                    f"{attr} must be a numeric value. Got: {val!r}"
                )

            if numeric < 0:
                raise ProfitValidationError(
                f"{attr} must be non-negative. Got: {val}"
            )

            setattr(self, attr, numeric)
        try:
            self.net_profit = float(self.net_profit)
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"net_profit must be a numeric value. Got: {self.net_profit!r}"
            )

        # Sanity check: net_profit == income - expenses (within 1 cent)
        expected_net = self.total_income - self.total_expenses
        if abs(self.net_profit - expected_net) > 1e-2:
            raise ProfitValidationError(
                f"net_profit ({self.net_profit:.2f}) must equal "
                f"total_income ({self.total_income:.2f}) - "
                f"total_expenses ({self.total_expenses:.2f}) = {expected_net:.2f}."
            )

        # order_count must be a non-negative integer
        if not isinstance(self.order_count, int) or self.order_count < 0:
            raise ProfitValidationError(
                f"order_count must be a non-negative integer. Got: {self.order_count!r}"
            )

        # generated_at date format
        try:
            datetime.strptime(self.generated_at, "%Y-%m-%d")
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Invalid generated_at format: '{self.generated_at}'. Must be YYYY-MM-DD."
            )

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        """Serializes the ProfitReport to a plain dictionary for JSON storage."""
        return {
            "profit_id": self.profit_id,
            "month": self.month,
            "total_income": self.total_income,
            "total_expenses": self.total_expenses,
            "net_profit": self.net_profit,
            "order_count": self.order_count,
            "generated_at": self.generated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProfitReport":
        """
        Creates a ProfitReport instance from a dictionary.
        Raises ProfitValidationError if any required key is missing.
        """
        try:
            return cls(
                profit_id=data["profit_id"],
                month=data["month"],
                total_income=data["total_income"],
                total_expenses=data["total_expenses"],
                net_profit=data["net_profit"],
                order_count=data["order_count"],
                generated_at=data.get("generated_at"),
            )
        except KeyError as exc:
            raise ProfitValidationError(
                f"Missing required field in profit report data: {exc}"
            )

    def __repr__(self) -> str:
        return (
            f"ProfitReport({self.profit_id}, {self.month}, "
            f"Income: ${self.total_income:.2f}, "
            f"Expenses: ${self.total_expenses:.2f}, "
            f"Net: ${self.net_profit:.2f})"
        )


# ---------------------------------------------------------------------------
# JSON Utilities
# ---------------------------------------------------------------------------

def load_json(file_path: str) -> Any:
    """
    Reads and returns the parsed content of a JSON file.

    Args:
        file_path: Absolute or relative path to the JSON file.

    Returns:
        Parsed Python object (list or dict).

    Raises:
        FileNotFoundError : if the file does not exist.
        ProfitValidationError: if the file contains invalid JSON.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise FileNotFoundError(f"JSON file not found: {file_path}")
    except json.JSONDecodeError as exc:
        raise ProfitValidationError(f"Invalid JSON in file '{file_path}': {exc}")


def save_json(file_path: str, data: Any) -> None:
    """
    Serializes and writes a Python object to a JSON file (pretty-printed).

    Args:
        file_path: Path where JSON will be written.
        data     : Python list or dict to serialize.

    Raises:
        IOError: if the file cannot be written.
    """
    try:
        with open(file_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
    except IOError as exc:
        logger.error(f"Failed to write JSON file '{file_path}': {exc}")
        raise


# ---------------------------------------------------------------------------
# ProfitAgent
# ---------------------------------------------------------------------------

class ProfitAgent:
    """
    Manages financial tracking for the tailoring business.

    Responsibilities:
    - Record and persist business expenses.
    - Calculate total income from completed orders.
    - Calculate monthly profit (income minus expenses).
    - Generate and persist monthly profit reports.
    - Provide analytics summaries across all recorded data.

    Data files:
        orders_path  : JSON list of orders (used for income calculation).
        expenses_path: JSON list of Expense records.
        profits_path : JSON list of ProfitReport records.
    """

    # Default paths (relative to project root)
    DEFAULT_ORDERS_PATH = "data/orders.json"
    DEFAULT_EXPENSES_PATH = "data/expenses.json"
    DEFAULT_PROFITS_PATH = "data/profits.json"

    def __init__(
        self,
        orders_path: str = DEFAULT_ORDERS_PATH,
        expenses_path: str = DEFAULT_EXPENSES_PATH,
        profits_path: str = DEFAULT_PROFITS_PATH,
    ):
        self.orders_path = orders_path
        self.expenses_path = expenses_path
        self.profits_path = profits_path

        # In-memory caches
        self.expenses: List[Expense] = []
        self.profit_reports: List[ProfitReport] = []

        # Initialize database files and load data
        self._initialize_db()

    # ------------------------------------------------------------------
    # Initialization & Database helpers
    # ------------------------------------------------------------------

    def _initialize_db(self) -> None:
        """
        Ensures all data directories exist and initializes any missing
        JSON files before loading data into memory.
        """
        for path in (self.expenses_path, self.profits_path):
            db_dir = os.path.dirname(path)
            if db_dir and not os.path.exists(db_dir):
                logger.info(f"Creating data directory: {db_dir}")
                os.makedirs(db_dir, exist_ok=True)

            if not os.path.exists(path) or os.path.getsize(path) == 0:
                logger.info(f"Initializing empty database file: {path}")
                save_json(path, [])

        # Load data into memory
        self.load_expenses()
        self.load_profit_reports()

    # ------------------------------------------------------------------
    # Expense CRUD
    # ------------------------------------------------------------------

    def load_expenses(self) -> None:
        """Loads all expenses from the JSON file into self.expenses."""
        try:
            raw = load_json(self.expenses_path)
            if not isinstance(raw, list):
                raise ProfitValidationError(
                    "expenses.json must contain a JSON array."
                )
            loaded = []
            for idx, item in enumerate(raw):
                try:
                    loaded.append(Expense.from_dict(item))
                except ProfitValidationError as exc:
                    logger.warning(
                        f"Skipping invalid expense record at index {idx}: {exc}"
                    )
            self.expenses = loaded
            logger.info(f"Loaded {len(self.expenses)} expenses from {self.expenses_path}.")
        except FileNotFoundError:
            logger.warning(f"Expenses file not found: {self.expenses_path}. Starting empty.")
            self.expenses = []

    def save_expenses(self) -> None:
        """Persists current in-memory expenses to the JSON file."""
        save_json(self.expenses_path, [e.to_dict() for e in self.expenses])
        logger.info(f"Saved {len(self.expenses)} expenses to {self.expenses_path}.")

    def _next_expense_id(self) -> str:
        """
        Generates the next sequential expense ID (EXP-NNN) based on
        the highest existing numeric suffix found in loaded expenses.
        """
        max_num = 0
        for exp in self.expenses:
            match = re.match(r"^EXP-(\d+)$", exp.expense_id)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
        return f"EXP-{max_num + 1:03d}"

    def record_expense(
        self,
        category: str,
        description: str,
        amount: float,
        expense_date: Optional[str] = None,
    ) -> Expense:
        """
        Validates and records a new business expense, then persists it.

        Args:
            category    : Expense category (must be in Expense.VALID_CATEGORIES).
            description : Brief description of the expense.
            amount      : Expense amount (must be >= 0).
            expense_date: Date of expense in YYYY-MM-DD (defaults to today).

        Returns:
            The newly created Expense object.

        Raises:
            ProfitValidationError: on any validation failure.
        """
        # Use today as default date
        if expense_date is None:
            expense_date = datetime.now().strftime("%Y-%m-%d")

        expense_id = self._next_expense_id()
        new_expense = Expense(
            expense_id=expense_id,
            category=category,
            description=description,
            amount=amount,
            expense_date=expense_date,
        )

        self.expenses.append(new_expense)
        self.save_expenses()
        logger.info(f"Recorded expense '{expense_id}': {category} - ${amount:.2f}")
        return new_expense

    def get_expense_by_id(self, expense_id: str) -> Expense:
        """
        Retrieves a single expense by its ID.

        Raises:
            ExpenseNotFoundError: if no matching expense exists.
        """
        for exp in self.expenses:
            if exp.expense_id == expense_id:
                return exp
        raise ExpenseNotFoundError(
            f"Expense with ID '{expense_id}' not found."
        )

    def list_expenses(
        self, month: Optional[str] = None
    ) -> List[Expense]:
        """
        Returns all expenses, optionally filtered to a specific month.

        Args:
            month: Optional YYYY-MM filter string.

        Returns:
            List of matching Expense objects.
        """
        if month is None:
            return list(self.expenses)

        # Validate month format
        try:
            datetime.strptime(month, "%Y-%m")
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Invalid month format: '{month}'. Must be YYYY-MM."
            )

        return [e for e in self.expenses if e.month == month]

    def delete_expense(self, expense_id: str) -> None:
        """
        Deletes an expense by ID and persists the change.

        Raises:
            ExpenseNotFoundError: if the expense does not exist.
        """
        expense = self.get_expense_by_id(expense_id)
        self.expenses.remove(expense)
        self.save_expenses()
        logger.info(f"Deleted expense '{expense_id}'.")

    # ------------------------------------------------------------------
    # Income Calculation
    # ------------------------------------------------------------------

    def _load_raw_orders(self) -> List[Dict[str, Any]]:
        """
        Loads and returns the raw list of orders from orders.json.

        Returns:
            List of order dictionaries.

        Raises:
            ProfitValidationError: if the file cannot be read or is malformed.
        """
        raw = load_json(self.orders_path)
        if not isinstance(raw, list):
            raise ProfitValidationError("orders.json must contain a JSON array.")
        return raw

    def calculate_total_income(
        self, month: Optional[str] = None
    ) -> float:
        """
        Calculates total income from orders with status 'Completed'.

        Only orders whose order_date falls within the specified month
        are included when a month filter is provided.

        Args:
            month: Optional YYYY-MM filter. When None, all completed orders
                   are summed regardless of date.

        Returns:
            Total income as a float.

        Raises:
            ProfitValidationError: if the month format is invalid or data is corrupt.
        """
        if month is not None:
            try:
                datetime.strptime(month, "%Y-%m")
            except (ValueError, TypeError):
                raise ProfitValidationError(
                    f"Invalid month format: '{month}'. Must be YYYY-MM."
                )

        orders = self._load_raw_orders()
        total = 0.0

        for order in orders:
            # Only count completed orders
            if order.get("order_status") != "Completed":
                continue

            # Apply month filter on order_date if specified
            if month is not None:
                order_date = order.get("order_date", "")
                if not order_date.startswith(month):
                    continue

            # Sum estimated_cost (treat missing/invalid as 0)
            try:
                cost = float(order.get("estimated_cost", 0))
            except (ValueError, TypeError):
                logger.warning(
                    f"Order '{order.get('order_id', '?')}' has invalid estimated_cost; skipping."
                )
                continue

            total += cost

        logger.info(
            f"Calculated total income"
            + (f" for {month}" if month else "")
            + f": ${total:.2f}"
        )
        return total

    # ------------------------------------------------------------------
    # Expense Totals
    # ------------------------------------------------------------------

    def calculate_total_expenses(
        self, month: Optional[str] = None
    ) -> float:
        """
        Returns the sum of all recorded expense amounts, optionally for
        a specific month.

        Args:
            month: Optional YYYY-MM filter.

        Returns:
            Total expenses as a float.
        """
        expenses = self.list_expenses(month=month)
        total = sum(e.amount for e in expenses)
        logger.info(
            f"Calculated total expenses"
            + (f" for {month}" if month else "")
            + f": ${total:.2f}"
        )
        return total

    # ------------------------------------------------------------------
    # Profit Calculation
    # ------------------------------------------------------------------

    def calculate_monthly_profit(self, month: str) -> Dict[str, Any]:
        """
        Computes the net profit for a given month.

        Net profit = total income (completed orders) - total expenses

        Args:
            month: Target month in YYYY-MM format.

        Returns:
            Dictionary with keys: month, total_income, total_expenses, net_profit, order_count.

        Raises:
            ProfitValidationError: if the month format is invalid.
        """
        if not re.match(r"^\d{4}-\d{2}$", month):
          raise ProfitValidationError(
        f"Invalid month format: '{month}'. Must be YYYY-MM."
        )



        try:
            datetime.strptime(month, "%Y-%m")
        except (ValueError, TypeError):
            raise ProfitValidationError(
                f"Invalid month format: '{month}'. Must be YYYY-MM."
            )

        # Calculate income from completed orders in this month
        orders = self._load_raw_orders()
        income = 0.0
        order_count = 0
        for order in orders:
            if order.get("order_status") != "Completed":
                continue
            order_date = order.get("order_date", "")
            if not order_date.startswith(month):
                continue
            try:
                cost = float(order.get("estimated_cost", 0))
                income += cost
                order_count += 1
            except (ValueError, TypeError):
                logger.warning(
                    f"Skipping order '{order.get('order_id', '?')}' with invalid cost."
                )

        expenses = self.calculate_total_expenses(month=month)
        net_profit = income - expenses

        result = {
            "month": month,
            "total_income": round(income, 2),
            "total_expenses": round(expenses, 2),
            "net_profit": round(net_profit, 2),
            "order_count": order_count,
        }

        logger.info(
            f"Monthly profit for {month}: income=${income:.2f}, "
            f"expenses=${expenses:.2f}, net=${net_profit:.2f}"
        )
        return result

    # ------------------------------------------------------------------
    # Profit Report persistence
    # ------------------------------------------------------------------

    def load_profit_reports(self) -> None:
        """Loads all profit reports from JSON into self.profit_reports."""
        try:
            raw = load_json(self.profits_path)
            if not isinstance(raw, list):
                raise ProfitValidationError(
                    "profits.json must contain a JSON array."
                )
            loaded = []
            for idx, item in enumerate(raw):
                try:
                    loaded.append(ProfitReport.from_dict(item))
                except ProfitValidationError as exc:
                    logger.warning(
                        f"Skipping invalid profit report at index {idx}: {exc}"
                    )
            self.profit_reports = loaded
            logger.info(
                f"Loaded {len(self.profit_reports)} profit reports from {self.profits_path}."
            )
        except FileNotFoundError:
            logger.warning(
                f"Profits file not found: {self.profits_path}. Starting empty."
            )
            self.profit_reports = []

    def save_profit_reports(self) -> None:
        """Persists current in-memory profit reports to the JSON file."""
        save_json(self.profits_path, [r.to_dict() for r in self.profit_reports])
        logger.info(
            f"Saved {len(self.profit_reports)} profit reports to {self.profits_path}."
        )

    def _next_profit_id(self) -> str:
        """
        Generates the next sequential profit report ID (PRF-NNN).
        """
        max_num = 0
        for rpt in self.profit_reports:
            match = re.match(r"^PRF-(\d+)$", rpt.profit_id)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
        return f"PRF-{max_num + 1:03d}"

    def generate_monthly_report(self, month: str) -> ProfitReport:
        """
        Generates (or regenerates) the profit report for a given month,
        persists it to profits.json, and returns the ProfitReport object.

        If a report for the month already exists, it is overwritten with
        fresh calculations.

        Args:
            month: Target month in YYYY-MM format.

        Returns:
            The generated ProfitReport object.

        Raises:
            ProfitValidationError: if the month format is invalid.
        """
        profit_data = self.calculate_monthly_profit(month)

        # Reuse existing ID if report already exists for this month
        existing_id = None
        for rpt in self.profit_reports:
            if rpt.month == month:
                existing_id = rpt.profit_id
                self.profit_reports.remove(rpt)
                break

        profit_id = existing_id or self._next_profit_id()

        report = ProfitReport(
            profit_id=profit_id,
            month=profit_data["month"],
            total_income=profit_data["total_income"],
            total_expenses=profit_data["total_expenses"],
            net_profit=profit_data["net_profit"],
            order_count=profit_data["order_count"],
        )

        self.profit_reports.append(report)
        self.save_profit_reports()
        logger.info(f"Generated monthly report '{profit_id}' for {month}.")
        return report

    def get_report_by_month(self, month: str) -> ProfitReport:
        """
        Retrieves a persisted profit report for a given month.

        Args:
            month: YYYY-MM month string.

        Returns:
            Matching ProfitReport.

        Raises:
            ProfitReportNotFoundError: if no report exists for the month.
        """
        for rpt in self.profit_reports:
            if rpt.month == month:
                return rpt
        raise ProfitReportNotFoundError(
            f"No profit report found for month '{month}'."
        )

    def get_report_by_id(self, profit_id: str) -> ProfitReport:
        """
        Retrieves a persisted profit report by its unique ID.

        Raises:
            ProfitReportNotFoundError: if no report with the given ID exists.
        """
        for rpt in self.profit_reports:
            if rpt.profit_id == profit_id:
                return rpt
        raise ProfitReportNotFoundError(
            f"No profit report found with ID '{profit_id}'."
        )

    # ------------------------------------------------------------------
    # Analytics & Summary
    # ------------------------------------------------------------------

    def analytics_summary(self) -> Dict[str, Any]:
        """
        Computes and returns a high-level analytics summary across all data.

        Returns:
            Dictionary with the following keys:
            - total_all_time_income     : cumulative income from all completed orders.
            - total_all_time_expenses   : cumulative expenses across all records.
            - net_all_time_profit       : income minus expenses (all time).
            - total_completed_orders    : count of completed orders in orders.json.
            - total_expenses_recorded   : count of expense records.
            - avg_monthly_profit        : average net profit across all monthly reports.
            - best_month                : month with highest net profit (or None).
            - worst_month               : month with lowest net profit (or None).
            - expense_by_category       : dict mapping category → total spend.
            - monthly_summaries         : list of dicts for each profit report.
        """
        # All-time income & completed orders
        orders = self._load_raw_orders()
        all_time_income = 0.0
        completed_orders = 0
        for order in orders:
            if order.get("order_status") == "Completed":
                try:
                    all_time_income += float(order.get("estimated_cost", 0))
                    completed_orders += 1
                except (ValueError, TypeError):
                    pass

        # All-time expenses
        all_time_expenses = sum(e.amount for e in self.expenses)
        net_all_time = all_time_income - all_time_expenses

        # Expense breakdown by category
        expense_by_category: Dict[str, float] = {}
        for exp in self.expenses:
            expense_by_category[exp.category] = (
                expense_by_category.get(exp.category, 0.0) + exp.amount
            )

        # Monthly report analytics
        avg_monthly_profit = None
        best_month = None
        worst_month = None
        monthly_summaries = []

        if self.profit_reports:
            profits = [r.net_profit for r in self.profit_reports]
            avg_monthly_profit = round(sum(profits) / len(profits), 2)

            best_rpt = max(self.profit_reports, key=lambda r: r.net_profit)
            worst_rpt = min(self.profit_reports, key=lambda r: r.net_profit)
            best_month = best_rpt.month
            worst_month = worst_rpt.month

            monthly_summaries = [
                {
                    "profit_id": r.profit_id,
                    "month": r.month,
                    "total_income": r.total_income,
                    "total_expenses": r.total_expenses,
                    "net_profit": r.net_profit,
                    "order_count": r.order_count,
                    "generated_at": r.generated_at,
                }
                for r in sorted(self.profit_reports, key=lambda r: r.month)
            ]

        return {
            "total_all_time_income": round(all_time_income, 2),
            "total_all_time_expenses": round(all_time_expenses, 2),
            "net_all_time_profit": round(net_all_time, 2),
            "total_completed_orders": completed_orders,
            "total_expenses_recorded": len(self.expenses),
            "avg_monthly_profit": avg_monthly_profit,
            "best_month": best_month,
            "worst_month": worst_month,
            "expense_by_category": {
                k: round(v, 2) for k, v in sorted(expense_by_category.items())
            },
            "monthly_summaries": monthly_summaries,
        }

    def display_analytics_summary(self) -> None:
        """
        Prints a human-readable analytics summary to stdout.
        Useful for CLI or debugging sessions.
        """
        summary = self.analytics_summary()

        print("\n" + "=" * 60)
        print("       SMART TAILORING — BUSINESS ANALYTICS SUMMARY")
        print("=" * 60)

        print(f"\n{'All-Time Financials':}")
        print(f"  Total Income       : ${summary['total_all_time_income']:.2f}")
        print(f"  Total Expenses     : ${summary['total_all_time_expenses']:.2f}")
        print(f"  Net Profit (Total) : ${summary['net_all_time_profit']:.2f}")
        print(f"  Completed Orders   : {summary['total_completed_orders']}")
        print(f"  Expense Records    : {summary['total_expenses_recorded']}")

        if summary["avg_monthly_profit"] is not None:
            print(f"\n{'Monthly Averages':}")
            print(f"  Avg Monthly Profit : ${summary['avg_monthly_profit']:.2f}")
            print(f"  Best Month         : {summary['best_month']}")
            print(f"  Worst Month        : {summary['worst_month']}")

        if summary["expense_by_category"]:
            print(f"\n{'Expenses by Category':}")
            for cat, amt in summary["expense_by_category"].items():
                print(f"  {cat:<25}: ${amt:.2f}")

        if summary["monthly_summaries"]:
            print(f"\n{'Monthly Report History':}")
            header = f"  {'Month':<10} {'Income':>10} {'Expenses':>10} {'Net Profit':>12} {'Orders':>7}"
            print(header)
            print("  " + "-" * 54)
            for ms in summary["monthly_summaries"]:
                print(
                    f"  {ms['month']:<10} "
                    f"${ms['total_income']:>9.2f} "
                    f"${ms['total_expenses']:>9.2f} "
                    f"${ms['net_profit']:>11.2f} "
                    f"{ms['order_count']:>7}"
                )

        print("\n" + "=" * 60 + "\n")
