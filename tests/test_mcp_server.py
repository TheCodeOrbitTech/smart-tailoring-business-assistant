"""
Unit tests for the tailoring MCP server implementation.
"""
import unittest
from unittest.mock import MagicMock, patch
import json

from mcp_server.server import (
    save_order,
    get_order,
    save_measurements,
    get_measurements,
    estimate_cost,
    generate_invoice,
    check_delivery_status,
    calculate_profit,
    suggest_design,
)
from agents.order_agent import Order, OrderValidationError, OrderNotFoundError
from agents.measurement_agent import Measurement, MeasurementValidationError, MeasurementNotFoundError
from agents.cost_agent import Invoice, CostValidationError, InvoiceNotFoundError
from agents.reminder_agent import Reminder
from agents.profit_agent import ProfitValidationError
from agents.design_agent import DesignContext, DesignAgentAPIError

class TestMCPServerTools(unittest.TestCase):

    @patch('mcp_server.server.order_agent')
    def test_save_order_success(self, mock_order_agent):
        mock_order = MagicMock()
        mock_order.to_dict.return_value = {
            "order_id": "ORD-001",
            "customer_name": "Test Customer"
        }
        mock_order_agent.add_order.return_value = mock_order

        response = save_order(
            customer_name="Test Customer",
            phone_number="+1-555-0199",
            dress_type="Suit",
            order_date="2026-06-20",
            delivery_date="2026-07-05",
            estimated_cost=450.0
        )
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["order"]["order_id"], "ORD-001")

    @patch('mcp_server.server.order_agent')
    def test_save_order_validation_error(self, mock_order_agent):
        mock_order_agent.add_order.side_effect = OrderValidationError("Invalid date")
        response = save_order(
            customer_name="Test Customer",
            phone_number="+1-555-0199",
            dress_type="Suit",
            order_date="2026-06-20",
            delivery_date="invalid",
            estimated_cost=450.0
        )
        data = json.loads(response)
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["error_type"], "OrderValidationError")

    @patch('mcp_server.server.order_agent')
    def test_get_order_success(self, mock_order_agent):
        mock_order = MagicMock()
        mock_order.to_dict.return_value = {"order_id": "ORD-001"}
        mock_order_agent.get_order_by_id.return_value = mock_order

        response = get_order("ORD-001")
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["order"]["order_id"], "ORD-001")

    @patch('mcp_server.server.order_agent')
    def test_get_order_not_found(self, mock_order_agent):
        mock_order_agent.get_order_by_id.side_effect = OrderNotFoundError("Not found")
        response = get_order("ORD-999")
        data = json.loads(response)
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["error_type"], "OrderNotFoundError")

    @patch('mcp_server.server.measurement_agent')
    def test_save_measurements_success(self, mock_measurement_agent):
        mock_measure = MagicMock()
        mock_measure.to_dict.return_value = {"customer_name": "Alice"}
        mock_measurement_agent.add_measurement.return_value = mock_measure

        response = save_measurements(
            customer_name="Alice",
            phone_number="+1-555-0123",
            bust=36.0, waist=28.0, hip=38.0, shoulder=15.0, sleeve_length=23.0, neck_size=13.5
        )
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["measurements"]["customer_name"], "Alice")

    @patch('mcp_server.server.measurement_agent')
    def test_get_measurements_not_found(self, mock_measurement_agent):
        mock_measurement_agent.get_measurement_by_phone.side_effect = MeasurementNotFoundError("Not found")
        response = get_measurements("+1-555-9999")
        data = json.loads(response)
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["error_type"], "MeasurementNotFoundError")

    @patch('mcp_server.server.cost_agent')
    def test_estimate_cost_success(self, mock_cost_agent):
        mock_cost_agent.calculate_cost.return_value = {
            "total_cost": 210.0
        }
        response = estimate_cost("Suit", "Wool", "Medium", "Standard")
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["cost_estimation"]["total_cost"], 210.0)

    @patch('mcp_server.server.cost_agent')
    def test_generate_invoice_success(self, mock_cost_agent):
        mock_invoice = MagicMock()
        mock_invoice.to_dict.return_value = {"invoice_id": "INV-001"}
        mock_cost_agent.generate_invoice.return_value = mock_invoice

        response = generate_invoice("Alice", "Shirt", "Cotton", "None", "Basic")
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["invoice"]["invoice_id"], "INV-001")

    @patch('mcp_server.server.reminder_agent')
    @patch('mcp_server.server.order_agent')
    def test_check_delivery_status_success(self, mock_order_agent, mock_reminder_agent):
        mock_order = MagicMock()
        mock_order.customer_name = "Alice"
        mock_order.order_status = "In Progress"
        mock_order.delivery_date = "2026-07-05"
        mock_order_agent.get_order_by_id.return_value = mock_order

        mock_reminder = MagicMock()
        mock_reminder.reminder_status = "Pending"
        mock_reminder.reminder_id = "REM-001"
        mock_reminder_agent.generate_delivery_reminder.return_value = mock_reminder

        response = check_delivery_status("ORD-001")
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["order_status"], "In Progress")
        self.assertIn("REM-001", data["reminder_status"])

    @patch('mcp_server.server.profit_agent')
    def test_calculate_profit_success(self, mock_profit_agent):
        mock_profit_agent.calculate_monthly_profit.return_value = {
            "net_profit": 500.0
        }
        response = calculate_profit("2026-06")
        data = json.loads(response)
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["profit_report"]["net_profit"], 500.0)

    @patch('mcp_server.server.DesignAgent')
    def test_suggest_design_blouse(self, mock_design_agent_class):
        mock_design_agent = MagicMock()
        mock_design_agent.suggest_blouse_design.return_value = "Trendy Boat Neck"
        mock_design_agent_class.return_value = mock_design_agent

        with patch('mcp_server.server.design_agent', mock_design_agent):
            response = suggest_design(suggestion_type="blouse", occasion="wedding")
            data = json.loads(response)
            self.assertEqual(data["status"], "success")
            self.assertEqual(data["recommendation"]["blouse_design"], "Trendy Boat Neck")

if __name__ == '__main__':
    unittest.main()
