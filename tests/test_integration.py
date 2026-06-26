"""
Integration tests for Smart Tailoring Business Assistant.

These tests cover complete end-to-end workflows across all agents:
  - User login & authentication
  - Add order
  - Save measurements
  - Estimate cost
  - Generate invoice
  - Get design recommendations (Gemini is mocked)
  - Record expenses
  - Calculate profit
  - Generate reminders

All file I/O is redirected to a temporary directory (tmp_path fixture) so
tests are fully isolated and do not modify any real data files.
Gemini API calls are mocked with unittest.mock so no network access is needed.
"""

import os
import sys
import json
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Path setup — ensure project root is discoverable
# ---------------------------------------------------------------------------
_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


# ===========================================================================
# Fixtures
# ===========================================================================

@pytest.fixture()
def data_dir(tmp_path):
    """
    Provides an isolated temporary data directory for each test.
    Returns the path as a string.
    """
    d = tmp_path / "data"
    d.mkdir()
    return str(d)


@pytest.fixture()
def orders_db(data_dir):
    """Path to a fresh orders JSON file."""
    return os.path.join(data_dir, "orders.json")


@pytest.fixture()
def measurements_db(data_dir):
    """Path to a fresh measurements JSON file."""
    return os.path.join(data_dir, "measurements.json")


@pytest.fixture()
def invoices_db(data_dir):
    """Path to a fresh invoices JSON file."""
    return os.path.join(data_dir, "invoices.json")


@pytest.fixture()
def reminders_db(data_dir):
    """Path to a fresh reminders JSON file."""
    return os.path.join(data_dir, "reminders.json")


@pytest.fixture()
def expenses_db(data_dir):
    """Path to a fresh expenses JSON file."""
    return os.path.join(data_dir, "expenses.json")


@pytest.fixture()
def profits_db(data_dir):
    """Path to a fresh profits JSON file."""
    return os.path.join(data_dir, "profits.json")


@pytest.fixture()
def users_db(tmp_path):
    """Path to a fresh users JSON file."""
    return str(tmp_path / "users.json")


# ===========================================================================
# Workflow 1 — User Login & Authentication
# ===========================================================================

class TestUserLoginWorkflow:
    """End-to-end authentication workflow tests."""

    def test_default_admin_seeded(self, users_db):
        """Verify admin account is created automatically on first run."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        assert "admin" in auth.users
        assert auth.users["admin"]["role"] == "Admin"

    def test_default_staff_seeded(self, users_db):
        """Verify staff account is created automatically on first run."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        assert "staff" in auth.users
        assert auth.users["staff"]["role"] == "Staff"

    def test_admin_login_success(self, users_db):
        """Full login flow: authenticate → get session → verify role."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        assert auth.get_current_user() is None  # no session before login

        result = auth.authenticate_user("admin", "admin123")
        assert result is True

        user = auth.get_current_user()
        assert user is not None
        assert user["username"] == "admin"
        assert user["role"] == "Admin"

    def test_staff_login_success(self, users_db):
        """Staff user can log in and has Staff role."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        auth.authenticate_user("staff", "staff123")
        user = auth.get_current_user()
        assert user["role"] == "Staff"

    def test_login_wrong_password_fails(self, users_db):
        """Wrong password raises CredentialsError."""
        from frontend.auth import AuthenticationManager, CredentialsError
        auth = AuthenticationManager(users_filepath=users_db)

        with pytest.raises(CredentialsError):
            auth.authenticate_user("admin", "wrongpassword")

        assert auth.get_current_user() is None

    def test_logout_clears_session(self, users_db):
        """Logout ends the current session."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        auth.authenticate_user("admin", "admin123")
        assert auth.get_current_user() is not None

        auth.logout_user()
        assert auth.get_current_user() is None

    def test_admin_has_both_permissions(self, users_db):
        """Admin can satisfy both Admin and Staff permission requirements."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        auth.authenticate_user("admin", "admin123")
        assert auth.has_permission("Admin") is True
        assert auth.has_permission("Staff") is True

    def test_staff_only_has_staff_permission(self, users_db):
        """Staff cannot satisfy Admin permission."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        auth.authenticate_user("staff", "staff123")
        assert auth.has_permission("Staff") is True
        assert auth.has_permission("Admin") is False

    def test_register_new_user_and_login(self, users_db):
        """Newly registered user can log in immediately."""
        from frontend.auth import AuthenticationManager
        auth = AuthenticationManager(users_filepath=users_db)

        auth.register_user("tailor_user", "secure999", "Staff")
        result = auth.authenticate_user("tailor_user", "secure999")
        assert result is True

    def test_user_persisted_across_instances(self, users_db):
        """Registered user is saved and can be retrieved by a new AuthenticationManager."""
        from frontend.auth import AuthenticationManager
        auth1 = AuthenticationManager(users_filepath=users_db)
        auth1.register_user("new_tailor", "pass1234", "Staff")

        auth2 = AuthenticationManager(users_filepath=users_db)
        assert "new_tailor" in auth2.users


# ===========================================================================
# Workflow 2 — Add Order
# ===========================================================================

class TestAddOrderWorkflow:
    """End-to-end order creation and management workflow tests."""

    def _make_agent(self, orders_db):
        from agents.order_agent import OrderAgent
        # Initialise with empty DB (no default samples)
        agent = OrderAgent(db_path=orders_db)
        # Clear default samples seeded by __init__
        agent.orders.clear()
        agent.save_orders()
        return agent

    def test_add_order_success(self, orders_db):
        """Successfully create a new order and verify it is persisted."""
        agent = self._make_agent(orders_db)

        order = agent.add_order(
            customer_name="Priya Sharma",
            phone_number="+91-9876543210",
            dress_type="Blouse",
            order_date="2026-06-25",
            delivery_date="2026-07-10",
            estimated_cost=120.0,
        )

        assert order.order_id.startswith("ORD-")
        assert order.customer_name == "Priya Sharma"
        assert order.order_status == "Pending"

        # Reload to verify persistence
        agent2 = agent.__class__(db_path=orders_db)
        found = agent2.get_order_by_id(order.order_id)
        assert found.customer_name == "Priya Sharma"

    def test_order_id_auto_increments(self, orders_db):
        """Successive orders receive sequential IDs."""
        agent = self._make_agent(orders_db)

        o1 = agent.add_order("Alice", "+1-555-0001", "Shirt", "2026-06-25", "2026-07-01", 50.0)
        o2 = agent.add_order("Bob", "+1-555-0002", "Trouser", "2026-06-25", "2026-07-01", 40.0)

        num1 = int(o1.order_id.split("-")[1])
        num2 = int(o2.order_id.split("-")[1])
        assert num2 == num1 + 1

    def test_update_order_status(self, orders_db):
        """Order status can be updated to a valid status."""
        agent = self._make_agent(orders_db)

        order = agent.add_order("Carol", "+1-555-0003", "Gown", "2026-06-25", "2026-07-15", 200.0)
        updated = agent.update_order_status(order.order_id, "In Progress")

        assert updated.order_status == "In Progress"

    def test_cancel_order(self, orders_db):
        """Cancelling an order sets its status to Cancelled."""
        agent = self._make_agent(orders_db)

        order = agent.add_order("Dave", "+1-555-0004", "Kurta", "2026-06-25", "2026-07-05", 80.0)
        cancelled = agent.cancel_order(order.order_id)
        assert cancelled.order_status == "Cancelled"

    def test_view_order_history(self, orders_db):
        """view_order_history returns all orders."""
        agent = self._make_agent(orders_db)

        agent.add_order("Eve", "+1-555-0005", "Suit", "2026-06-25", "2026-07-20", 300.0)
        agent.add_order("Frank", "+1-555-0006", "Sherwani", "2026-06-25", "2026-07-25", 400.0)

        all_orders = agent.view_order_history()
        assert len(all_orders) == 2

    def test_search_orders_by_customer(self, orders_db):
        """search_orders_by_customer returns matching orders only."""
        agent = self._make_agent(orders_db)

        agent.add_order("Lakshmi Devi", "+91-9000000001", "Saree", "2026-06-25", "2026-07-10", 150.0)
        agent.add_order("Ravi Kumar", "+91-9000000002", "Shirt", "2026-06-25", "2026-07-10", 50.0)

        results = agent.search_orders_by_customer("lakshmi")
        assert len(results) == 1
        assert results[0].customer_name == "Lakshmi Devi"

    def test_get_order_not_found_raises(self, orders_db):
        """Fetching a non-existent order raises OrderNotFoundError."""
        from agents.order_agent import OrderNotFoundError
        agent = self._make_agent(orders_db)

        with pytest.raises(OrderNotFoundError):
            agent.get_order_by_id("ORD-999")


# ===========================================================================
# Workflow 3 — Save Measurements
# ===========================================================================

class TestSaveMeasurementsWorkflow:
    """End-to-end customer measurement workflow tests."""

    def _make_agent(self, measurements_db):
        from agents.measurement_agent import MeasurementAgent
        agent = MeasurementAgent(db_path=measurements_db)
        agent.measurements.clear()
        agent.save_measurements()
        return agent

    def test_save_measurement_success(self, measurements_db):
        """Save a customer's measurements and verify persistence."""
        agent = self._make_agent(measurements_db)

        m = agent.add_measurement(
            customer_name="Sunita Patel",
            phone_number="+91-9876500001",
            bust=36.0,
            waist=30.0,
            hip=38.0,
            shoulder=14.5,
            sleeve_length=22.5,
            neck_size=13.0,
            notes="Prefers slim fit blouses",
        )

        assert m.customer_name == "Sunita Patel"
        assert m.bust == 36.0

        # Reload and verify
        agent2 = agent.__class__(db_path=measurements_db)
        found = agent2.get_measurement_by_phone("+91-9876500001")
        assert found.customer_name == "Sunita Patel"

    def test_duplicate_phone_raises(self, measurements_db):
        """Adding two measurements with the same phone number raises MeasurementValidationError."""
        from agents.measurement_agent import MeasurementValidationError
        agent = self._make_agent(measurements_db)

        agent.add_measurement("Anita", "+91-9000000010", 34.0, 28.0, 36.0, 14.0, 22.0, 12.5)

        with pytest.raises(MeasurementValidationError, match="already exists"):
            agent.add_measurement("Anita B", "+91-9000000010", 35.0, 29.0, 37.0, 14.5, 22.5, 13.0)

    def test_get_measurement_not_found_raises(self, measurements_db):
        """Fetching by non-existent phone raises MeasurementNotFoundError."""
        from agents.measurement_agent import MeasurementNotFoundError
        agent = self._make_agent(measurements_db)

        with pytest.raises(MeasurementNotFoundError):
            agent.get_measurement_by_phone("+91-0000000000")

    def test_update_measurement(self, measurements_db):
        """Update an existing measurement and verify new values."""
        agent = self._make_agent(measurements_db)

        agent.add_measurement("Geeta", "+91-9000000020", 36.0, 30.0, 38.0, 15.0, 23.0, 13.0)
        updated = agent.update_measurement("+91-9000000020", waist=31.5)
        assert updated.waist == 31.5

    def test_delete_measurement(self, measurements_db):
        """Delete a measurement record."""
        from agents.measurement_agent import MeasurementNotFoundError
        agent = self._make_agent(measurements_db)

        agent.add_measurement("Meera", "+91-9000000030", 35.0, 29.0, 37.0, 14.5, 22.0, 12.5)
        agent.delete_measurement("+91-9000000030")

        with pytest.raises(MeasurementNotFoundError):
            agent.get_measurement_by_phone("+91-9000000030")


# ===========================================================================
# Workflow 4 — Estimate Cost
# ===========================================================================

class TestEstimateCostWorkflow:
    """End-to-end cost estimation workflow tests."""

    def _make_agent(self, invoices_db):
        from agents.cost_agent import CostAgent
        agent = CostAgent(db_path=invoices_db)
        agent.invoices.clear()
        agent.save_invoices()
        return agent

    def test_estimate_cost_shirt_cotton(self, invoices_db):
        """Basic shirt with cotton fabric should return expected cost."""
        agent = self._make_agent(invoices_db)

        result = agent.calculate_cost("Shirt", "Cotton", "None", "Basic")

        assert result["base_cost"] == 30.0
        assert result["additional_charges"] == 0.0
        assert result["total_cost"] == 30.0

    def test_estimate_cost_with_surcharges(self, invoices_db):
        """Suit with Silk fabric, Heavy embroidery, Premium customization."""
        agent = self._make_agent(invoices_db)

        result = agent.calculate_cost("Suit", "Silk", "Heavy", "Premium")

        # base=150, fabric=20, embroidery=75, customization=30
        assert result["base_cost"] == 150.0
        assert result["additional_charges"] == pytest.approx(125.0)
        assert result["total_cost"] == pytest.approx(275.0)

    def test_estimate_cost_invalid_dress_type(self, invoices_db):
        """Invalid dress type raises CostValidationError."""
        from agents.cost_agent import CostValidationError
        agent = self._make_agent(invoices_db)

        with pytest.raises(CostValidationError, match="Unsupported dress type"):
            agent.calculate_cost("Spacesuit", "Cotton", "None", "Basic")

    def test_estimate_cost_invalid_fabric(self, invoices_db):
        """Invalid fabric type raises CostValidationError."""
        from agents.cost_agent import CostValidationError
        agent = self._make_agent(invoices_db)

        with pytest.raises(CostValidationError, match="Unsupported fabric type"):
            agent.calculate_cost("Shirt", "Plastic", "None", "Basic")

    def test_all_dress_types_valid(self, invoices_db):
        """All defined dress types should return a valid cost estimate."""
        from agents.cost_agent import CostAgent
        agent = self._make_agent(invoices_db)

        for dress in CostAgent.BASE_COSTS:
            result = agent.calculate_cost(dress, "Cotton", "None", "Basic")
            assert result["total_cost"] > 0


# ===========================================================================
# Workflow 5 — Generate Invoice
# ===========================================================================

class TestGenerateInvoiceWorkflow:
    """End-to-end invoice generation and retrieval workflow tests."""

    def _make_agent(self, invoices_db):
        from agents.cost_agent import CostAgent
        agent = CostAgent(db_path=invoices_db)
        agent.invoices.clear()
        agent.save_invoices()
        return agent

    def test_generate_invoice_success(self, invoices_db):
        """Generate an invoice and verify all fields are correct."""
        agent = self._make_agent(invoices_db)

        invoice = agent.generate_invoice(
            customer_name="Rajesh Gupta",
            dress_type="Suit",
            fabric_type="Wool",
            embroidery_level="Medium",
            customization_level="Standard",
        )

        assert invoice.invoice_id.startswith("INV-")
        assert invoice.customer_name == "Rajesh Gupta"
        assert invoice.dress_type == "Suit"
        assert invoice.total_cost > 0

    def test_invoice_persisted(self, invoices_db):
        """Generated invoice is saved and retrievable by ID."""
        agent = self._make_agent(invoices_db)

        invoice = agent.generate_invoice("Kavita", "Gown", "Silk", "Light", "Premium")
        inv_id = invoice.invoice_id

        # Reload from disk
        agent2 = agent.__class__(db_path=invoices_db)
        found = agent2.get_invoice_by_id(inv_id)
        assert found.customer_name == "Kavita"

    def test_invoice_id_auto_increments(self, invoices_db):
        """Multiple invoices get sequential IDs."""
        agent = self._make_agent(invoices_db)

        i1 = agent.generate_invoice("A", "Shirt", "Cotton", "None", "Basic")
        i2 = agent.generate_invoice("B", "Shirt", "Cotton", "None", "Basic")

        n1 = int(i1.invoice_id.split("-")[1])
        n2 = int(i2.invoice_id.split("-")[1])
        assert n2 == n1 + 1

    def test_list_invoices(self, invoices_db):
        """list_invoices returns all generated invoices."""
        agent = self._make_agent(invoices_db)

        agent.generate_invoice("C", "Kurta", "Linen", "None", "Standard")
        agent.generate_invoice("D", "Trouser", "Denim", "None", "Basic")

        all_inv = agent.list_invoices()
        assert len(all_inv) == 2

    def test_get_invoices_by_customer(self, invoices_db):
        """Search invoices by customer name (case-insensitive)."""
        agent = self._make_agent(invoices_db)

        agent.generate_invoice("Amrita Singh", "Gown", "Silk", "Heavy", "Premium")
        agent.generate_invoice("Ramesh Kumar", "Suit", "Wool", "None", "Standard")

        results = agent.get_invoices_by_customer("amrita")
        assert len(results) == 1
        assert results[0].customer_name == "Amrita Singh"


# ===========================================================================
# Workflow 6 — Get Design Recommendations (Gemini mocked)
# ===========================================================================

GEMINI_AGENT_MODULE = "agents.design_agent.genai"


class TestDesignRecommendationsWorkflow:
    """End-to-end design recommendation tests with Gemini API mocked."""

    @pytest.fixture(autouse=True)
    def mock_gemini(self):
        """Auto-mock the Gemini SDK for all tests in this class."""
        with patch(GEMINI_AGENT_MODULE) as mock_genai:
            mock_model = MagicMock()
            mock_genai.GenerativeModel.return_value = mock_model
            # Default response text
            mock_response = MagicMock()
            mock_response.text = "Mocked design suggestion from Gemini."
            mock_model.generate_content.return_value = mock_response
            self.mock_genai = mock_genai
            self.mock_model = mock_model
            yield mock_genai

    def _make_agent(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-integration"}):
            from agents.design_agent import DesignAgent
            return DesignAgent()

    def test_suggest_blouse_design(self):
        """suggest_blouse_design returns a non-empty string from Gemini."""
        agent = self._make_agent()
        result = agent.suggest_blouse_design()

        assert isinstance(result, str)
        assert len(result) > 0
        self.mock_model.generate_content.assert_called_once()

    def test_suggest_blouse_with_context(self):
        """suggest_blouse_design passes context correctly to Gemini."""
        from agents.design_agent import DesignContext
        agent = self._make_agent()
        context = DesignContext(occasion="wedding", body_type="hourglass", budget="high")
        result = agent.suggest_blouse_design(context=context)

        assert isinstance(result, str)
        # Verify the prompt contained context keywords
        call_args = self.mock_model.generate_content.call_args
        prompt_sent = call_args[0][0]
        assert "wedding" in prompt_sent.lower() or "hourglass" in prompt_sent.lower()

    def test_suggest_dress_style(self):
        """suggest_dress_style returns a mocked string."""
        agent = self._make_agent()
        result = agent.suggest_dress_style()
        assert isinstance(result, str)

    def test_suggest_fabric(self):
        """suggest_fabric returns a mocked string."""
        agent = self._make_agent()
        result = agent.suggest_fabric()
        assert isinstance(result, str)

    def test_suggest_color_combinations(self):
        """suggest_color_combinations returns a mocked string."""
        agent = self._make_agent()
        result = agent.suggest_color_combinations()
        assert isinstance(result, str)

    def test_suggest_outfit_ideas(self):
        """suggest_outfit_ideas returns a mocked string for a given occasion."""
        agent = self._make_agent()
        result = agent.suggest_outfit_ideas(occasion="festival")
        assert isinstance(result, str)

    def test_suggest_outfit_ideas_invalid_occasion(self):
        """suggest_outfit_ideas with empty occasion raises ValueError."""
        agent = self._make_agent()
        with pytest.raises(ValueError, match="non-empty"):
            agent.suggest_outfit_ideas(occasion="")

    def test_generate_complete_design_recommendation(self):
        """generate_complete_design_recommendation returns dict with all sections."""
        agent = self._make_agent()
        result = agent.generate_complete_design_recommendation()

        assert isinstance(result, dict)
        for key in ["blouse_design", "dress_style", "fabric", "color_combinations", "outfit_ideas"]:
            assert key in result
            assert result[key] is not None

        assert "errors" in result
        assert result["errors"] == []

    def test_design_agent_raises_on_missing_key(self):
        """DesignAgent raises DesignAgentConfigError when GEMINI_API_KEY is absent."""
        from agents.design_agent import DesignAgentConfigError, DesignAgent
        env_without_key = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
        with patch.dict(os.environ, env_without_key, clear=True):
            with pytest.raises(DesignAgentConfigError, match="GEMINI_API_KEY"):
                DesignAgent()

    def test_gemini_api_error_raises_design_agent_api_error(self):
        """Gemini SDK exception is wrapped in DesignAgentAPIError."""
        from agents.design_agent import DesignAgentAPIError
        self.mock_model.generate_content.side_effect = RuntimeError("500 Internal Server Error")

        agent = self._make_agent()
        with pytest.raises(DesignAgentAPIError, match="500"):
            agent.suggest_blouse_design()


# ===========================================================================
# Workflow 7 — Record Expenses
# ===========================================================================

class TestRecordExpensesWorkflow:
    """End-to-end expense recording workflow tests."""

    def _make_agent(self, data_dir):
        from agents.profit_agent import ProfitAgent
        return ProfitAgent(
            orders_path=os.path.join(data_dir, "orders.json"),
            expenses_path=os.path.join(data_dir, "expenses.json"),
            profits_path=os.path.join(data_dir, "profits.json"),
        )

    def _seed_orders(self, orders_db):
        """Write a minimal orders.json so ProfitAgent can load it."""
        with open(orders_db, "w") as f:
            json.dump([], f)

    def test_record_expense_success(self, data_dir):
        """Record a valid expense and verify it is persisted."""
        self._seed_orders(os.path.join(data_dir, "orders.json"))
        agent = self._make_agent(data_dir)

        exp = agent.record_expense(
            category="Fabric",
            description="Silk roll purchase",
            amount=250.0,
            expense_date="2026-06-20",
        )

        assert exp.expense_id.startswith("EXP-")
        assert exp.category == "Fabric"
        assert exp.amount == 250.0

    def test_expense_id_auto_increments(self, data_dir):
        """Sequential expense IDs are generated correctly."""
        self._seed_orders(os.path.join(data_dir, "orders.json"))
        agent = self._make_agent(data_dir)

        e1 = agent.record_expense("Utilities", "Electricity bill", 100.0, "2026-06-01")
        e2 = agent.record_expense("Rent", "Shop rent", 500.0, "2026-06-01")

        n1 = int(e1.expense_id.split("-")[1])
        n2 = int(e2.expense_id.split("-")[1])
        assert n2 == n1 + 1

    def test_invalid_category_raises(self, data_dir):
        """Recording an expense with an invalid category raises ProfitValidationError."""
        from agents.profit_agent import ProfitValidationError
        self._seed_orders(os.path.join(data_dir, "orders.json"))
        agent = self._make_agent(data_dir)

        with pytest.raises(ProfitValidationError, match="category"):
            agent.record_expense("Vacations", "Holiday trip", 1000.0, "2026-06-01")

    def test_list_expenses_empty(self, data_dir):
        """list_expenses returns empty list when no expenses recorded."""
        self._seed_orders(os.path.join(data_dir, "orders.json"))
        agent = self._make_agent(data_dir)
        assert agent.list_expenses() == []

    def test_list_expenses_filtered_by_month(self, data_dir):
        """list_expenses with month filter returns only matching expenses."""
        self._seed_orders(os.path.join(data_dir, "orders.json"))
        agent = self._make_agent(data_dir)

        agent.record_expense("Fabric", "June purchase", 200.0, "2026-06-15")
        agent.record_expense("Rent", "July rent", 500.0, "2026-07-01")

        june_expenses = agent.list_expenses(month="2026-06")
        assert len(june_expenses) == 1
        assert june_expenses[0].description == "June purchase"

    def test_delete_expense(self, data_dir):
        """Delete an expense by ID and verify removal."""
        from agents.profit_agent import ExpenseNotFoundError
        self._seed_orders(os.path.join(data_dir, "orders.json"))
        agent = self._make_agent(data_dir)

        exp = agent.record_expense("Labor", "Tailor wages", 300.0, "2026-06-10")
        agent.delete_expense(exp.expense_id)

        with pytest.raises(ExpenseNotFoundError):
            agent.get_expense_by_id(exp.expense_id)


# ===========================================================================
# Workflow 8 — Calculate Profit
# ===========================================================================

class TestCalculateProfitWorkflow:
    """End-to-end profit calculation workflow tests."""

    def _setup(self, data_dir, orders_data=None):
        """Helper to set up agents with optional seed order data."""
        orders_path = os.path.join(data_dir, "orders.json")
        expenses_path = os.path.join(data_dir, "expenses.json")
        profits_path = os.path.join(data_dir, "profits.json")

        # Write orders
        orders = orders_data or []
        with open(orders_path, "w") as f:
            json.dump(orders, f)

        from agents.profit_agent import ProfitAgent
        return ProfitAgent(
            orders_path=orders_path,
            expenses_path=expenses_path,
            profits_path=profits_path,
        )

    def test_calculate_profit_no_orders_no_expenses(self, data_dir):
        """Month with no data returns zero profit."""
        agent = self._setup(data_dir)
        result = agent.calculate_monthly_profit("2026-06")

        assert result["total_income"] == 0.0
        assert result["total_expenses"] == 0.0
        assert result["net_profit"] == 0.0
        assert result["order_count"] == 0

    def test_calculate_profit_with_completed_orders(self, data_dir):
        """Completed orders in month contribute to income."""
        orders = [
            {
                "order_id": "ORD-001",
                "customer_name": "Alice",
                "phone_number": "+91-9000000001",
                "dress_type": "Blouse",
                "order_date": "2026-06-10",
                "delivery_date": "2026-06-20",
                "order_status": "Completed",
                "estimated_cost": 500.0,
            },
            {
                "order_id": "ORD-002",
                "customer_name": "Bob",
                "phone_number": "+91-9000000002",
                "dress_type": "Suit",
                "order_date": "2026-06-12",
                "delivery_date": "2026-07-01",
                "order_status": "Pending",        # NOT counted
                "estimated_cost": 1000.0,
            },
        ]
        agent = self._setup(data_dir, orders)
        result = agent.calculate_monthly_profit("2026-06")

        assert result["total_income"] == 500.0
        assert result["order_count"] == 1

    def test_calculate_profit_deducts_expenses(self, data_dir):
        """Net profit = income - expenses."""
        orders = [
            {
                "order_id": "ORD-010",
                "customer_name": "Carol",
                "phone_number": "+91-9000000003",
                "dress_type": "Gown",
                "order_date": "2026-06-05",
                "delivery_date": "2026-06-15",
                "order_status": "Completed",
                "estimated_cost": 800.0,
            }
        ]
        agent = self._setup(data_dir, orders)
        agent.record_expense("Fabric", "Silk purchase", 200.0, "2026-06-08")

        result = agent.calculate_monthly_profit("2026-06")
        assert result["total_income"] == 800.0
        assert result["total_expenses"] == 200.0
        assert result["net_profit"] == 600.0

    def test_calculate_profit_invalid_month_format(self, data_dir):
        """Invalid month format raises ProfitValidationError."""
        from agents.profit_agent import ProfitValidationError
        agent = self._setup(data_dir)

        with pytest.raises(ProfitValidationError, match="YYYY-MM"):
            agent.calculate_monthly_profit("June-2026")

    def test_generate_monthly_report(self, data_dir):
        """generate_monthly_report creates and persists a ProfitReport."""
        agent = self._setup(data_dir)
        report = agent.generate_monthly_report("2026-06")

        assert report.profit_id.startswith("PRF-")
        assert report.month == "2026-06"


# ===========================================================================
# Workflow 9 — Generate Reminders
# ===========================================================================

class TestGenerateRemindersWorkflow:
    """End-to-end reminder generation and tracking workflow tests."""

    def _setup(self, data_dir, orders_data):
        """Create orders JSON and initialise ReminderAgent."""
        orders_path = os.path.join(data_dir, "orders.json")
        reminders_path = os.path.join(data_dir, "reminders.json")

        with open(orders_path, "w") as f:
            json.dump(orders_data, f)

        from agents.reminder_agent import ReminderAgent
        return ReminderAgent(db_path=reminders_path, orders_db_path=orders_path)

    def _order(self, order_id, customer, delivery_date, status="Pending"):
        return {
            "order_id": order_id,
            "customer_name": customer,
            "phone_number": "+91-9000099001",
            "dress_type": "Blouse",
            "order_date": "2026-06-01",
            "delivery_date": delivery_date,
            "order_status": status,
            "estimated_cost": 150.0,
        }

    def test_generate_reminder_for_upcoming_order(self, data_dir):
        """Reminder is generated for an order due within 3 days."""
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        orders = [self._order("ORD-001", "Sita Devi", tomorrow)]

        agent = self._setup(data_dir, orders)
        reminder = agent.generate_delivery_reminder("ORD-001")

        assert reminder.reminder_id.startswith("REM-")
        assert reminder.order_id == "ORD-001"
        assert reminder.reminder_status == "Pending"

    def test_generate_reminder_for_overdue_order(self, data_dir):
        """Reminder message indicates overdue when delivery date is past."""
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        orders = [self._order("ORD-002", "Meena Raj", yesterday)]

        agent = self._setup(data_dir, orders)
        reminder = agent.generate_delivery_reminder("ORD-002")

        assert "overdue" in reminder.reminder_message.lower()

    def test_duplicate_reminder_returns_existing(self, data_dir):
        """Calling generate_delivery_reminder twice returns the same reminder."""
        tomorrow = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        orders = [self._order("ORD-003", "Parvati", tomorrow)]

        agent = self._setup(data_dir, orders)
        r1 = agent.generate_delivery_reminder("ORD-003")
        r2 = agent.generate_delivery_reminder("ORD-003")

        assert r1.reminder_id == r2.reminder_id

    def test_identify_overdue_deliveries(self, data_dir):
        """identify_overdue_deliveries returns orders past their delivery date."""
        past = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
        future = (datetime.now() + timedelta(days=10)).strftime("%Y-%m-%d")

        orders = [
            self._order("ORD-010", "Late Customer", past, "In Progress"),
            self._order("ORD-011", "On Time Customer", future, "Pending"),
        ]
        agent = self._setup(data_dir, orders)
        overdue = agent.identify_overdue_deliveries()

        assert len(overdue) == 1
        assert overdue[0].order_id == "ORD-010"

    def test_show_upcoming_deliveries(self, data_dir):
        """show_upcoming_deliveries returns orders due within 3 days."""
        today = datetime.now().strftime("%Y-%m-%d")
        far_future = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

        orders = [
            self._order("ORD-020", "Near Customer", today, "Pending"),
            self._order("ORD-021", "Far Customer", far_future, "Pending"),
        ]
        agent = self._setup(data_dir, orders)
        upcoming = agent.show_upcoming_deliveries()

        assert len(upcoming) == 1
        assert upcoming[0].order_id == "ORD-020"

    def test_update_reminder_status(self, data_dir):
        """Reminder status can be updated from Pending to Sent."""
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        orders = [self._order("ORD-030", "Update Customer", tomorrow)]

        agent = self._setup(data_dir, orders)
        reminder = agent.generate_delivery_reminder("ORD-030")
        updated = agent.update_reminder_status(reminder.reminder_id, "Sent")

        assert updated.reminder_status == "Sent"

    def test_reminder_not_found_raises(self, data_dir):
        """get_reminder_by_id raises ReminderNotFoundError for unknown ID."""
        from agents.reminder_agent import ReminderNotFoundError
        orders = []
        with open(os.path.join(data_dir, "orders.json"), "w") as f:
            json.dump(orders, f)
        from agents.reminder_agent import ReminderAgent
        agent = ReminderAgent(
            db_path=os.path.join(data_dir, "reminders.json"),
            orders_db_path=os.path.join(data_dir, "orders.json"),
        )
        with pytest.raises(ReminderNotFoundError):
            agent.get_reminder_by_id("REM-999")


# ===========================================================================
# Workflow 10 — Measurement Parser Skill
# ===========================================================================

class TestMeasurementParserSkill:
    """Tests for the measurement_parser skill (including the bug-fixed version)."""

    def test_parse_simple_pattern(self):
        """Parses 'chest 40 inches' pattern."""
        from skills.measurement_parser import parse_measurements
        result = parse_measurements("chest 40 inches, waist 32")
        assert result.get("chest") == 40.0
        assert result.get("waist") == 32.0

    def test_parse_of_connector(self):
        """Parses 'Chest of 40.5' pattern (previously broken)."""
        from skills.measurement_parser import parse_measurements
        result = parse_measurements("The customer requires a Waist of 34 and a Chest of 40.5 inches.")
        assert result.get("waist") == 34.0
        assert result.get("chest") == 40.5

    def test_parse_colon_separator(self):
        """Parses 'Shoulder: 15.5' pattern."""
        from skills.measurement_parser import parse_measurements
        result = parse_measurements("Shoulder: 15.5, Sleeve is 22.0")
        assert result.get("shoulder") == 15.5
        assert result.get("sleeve") == 22.0

    def test_parse_case_insensitive(self):
        """Labels are matched case-insensitively."""
        from skills.measurement_parser import parse_measurements
        result = parse_measurements("WAIST 30 HIP 38")
        assert result.get("waist") == 30.0
        assert result.get("hip") == 38.0

    def test_parse_returns_empty_for_no_match(self):
        """Returns empty dict when no measurements found."""
        from skills.measurement_parser import parse_measurements
        result = parse_measurements("Please send an estimate for my order.")
        assert result == {}


# ===========================================================================
# Workflow 11 — CoordinatorAgent routing (Gemini fully mocked)
# ===========================================================================

class TestCoordinatorAgentWorkflow:
    """Integration tests for CoordinatorAgent intent classification and routing."""

    GEMINI_MODULE = "agents.coordinator_agent.genai"

    @pytest.fixture(autouse=True)
    def mock_gemini(self):
        with patch(self.GEMINI_MODULE) as mock_genai:
            mock_model = MagicMock()
            mock_genai.GenerativeModel.return_value = mock_model
            self.mock_model = mock_model
            yield mock_genai

    def _make_coordinator(self, intent_response, mock_agent=None, agent_name=None):
        from agents.coordinator_agent import CoordinatorAgent
        mock_resp = MagicMock()
        mock_resp.text = intent_response
        self.mock_model.generate_content.return_value = mock_resp

        kwargs = {}
        if mock_agent and agent_name:
            key_map = {
                "OrderAgent": "order_agent",
                "MeasurementAgent": "measurement_agent",
                "CostAgent": "cost_agent",
                "ReminderAgent": "reminder_agent",
                "ProfitAgent": "profit_agent",
                "DesignAgent": "design_agent",
            }
            kwargs[key_map[agent_name]] = mock_agent

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            return CoordinatorAgent(**kwargs)

    @pytest.mark.parametrize("agent_name,query", [
        ("OrderAgent",       "Show me all tailoring orders"),
        ("MeasurementAgent", "What are Alice's measurements?"),
        ("CostAgent",        "How much would a silk blouse cost?"),
        ("ReminderAgent",    "Any pending delivery reminders?"),
        ("ProfitAgent",      "What was our profit in June?"),
        ("DesignAgent",      "Suggest fabric for a wedding blouse"),
    ])
    def test_classify_intent_all_agents(self, agent_name, query):
        """classify_intent correctly maps each query to the right agent."""
        coord = self._make_coordinator(agent_name)
        result = coord.classify_intent(query)
        assert result == agent_name

    def test_process_user_query_end_to_end(self):
        """Full pipeline: query → classify → route → return result."""
        mock_agent = MagicMock()
        mock_agent.process_query.return_value = {"orders": []}

        coord = self._make_coordinator("OrderAgent", mock_agent, "OrderAgent")
        result = coord.process_user_query("List all pending orders")

        assert result["status"] == "success"
        assert result["routed_to"] == "OrderAgent"
        mock_agent.process_query.assert_called_once()

    def test_process_unknown_intent_returns_status(self):
        """Unknown intent returns status='unknown_intent' not an exception."""
        coord = self._make_coordinator("UnknownAgent")
        result = coord.process_user_query("Play a song for me")

        assert result["status"] == "unknown_intent"
        assert result["routed_to"] is None

    def test_empty_query_returns_error(self):
        """Empty query returns status='error' without calling Gemini."""
        coord = self._make_coordinator("OrderAgent")
        result = coord.process_user_query("")
        assert result["status"] == "error"
        self.mock_model.generate_content.assert_not_called()
