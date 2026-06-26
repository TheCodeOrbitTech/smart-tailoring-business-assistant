import sys
import os
import pytest
from datetime import date

# Adjust path to find modules in parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.order_agent import (
    Order,
    OrderAgent,
    OrderValidationError,
    OrderNotFoundError
)

def test_order_creation_valid():
    """Test creating a valid Order object."""
    order = Order(
        order_id="ORD-101",
        customer_name="Alice Vance",
        phone_number="+1 (555) 012-3456",
        dress_type="Blazer",
        order_date="2026-06-25",
        delivery_date="2026-07-02",
        estimated_cost=250.50,
        order_status="Pending"
    )
    assert order.order_id == "ORD-101"
    assert order.customer_name == "Alice Vance"
    assert order.phone_number == "+1 (555) 012-3456"
    assert order.dress_type == "Blazer"
    assert order.order_date == "2026-06-25"
    assert order.delivery_date == "2026-07-02"
    assert order.estimated_cost == 250.50
    assert order.order_status == "Pending"

def test_order_validation_invalid_name():
    """Test that invalid customer name raises an error."""
    with pytest.raises(OrderValidationError, match="Customer name must be a non-empty string"):
        Order(
            order_id="ORD-101",
            customer_name=" ",
            phone_number="1234567",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-07-02",
            estimated_cost=250.50
        )

def test_order_validation_invalid_phone():
    """Test that invalid phone format raises an error."""
    # Too short
    with pytest.raises(OrderValidationError, match="Invalid phone number format"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="12345",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-07-02",
            estimated_cost=250.50
        )
    # Bad characters
    with pytest.raises(OrderValidationError, match="Invalid phone number format"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="123-abc-4567",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-07-02",
            estimated_cost=250.50
        )

def test_order_validation_invalid_dates():
    """Test invalid date inputs and logical checking (delivery before order)."""
    # Invalid format
    with pytest.raises(OrderValidationError, match="Invalid order date format"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="1234567890",
            dress_type="Blazer",
            order_date="06/25/2026",
            delivery_date="2026-07-02",
            estimated_cost=250.50
        )

    # Delivery before order
    with pytest.raises(OrderValidationError, match="cannot be earlier than order date"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="1234567890",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-06-24",
            estimated_cost=250.50
        )

def test_order_validation_invalid_cost():
    """Test invalid cost inputs (non-numeric or non-positive)."""
    # Negative cost
    with pytest.raises(OrderValidationError, match="Estimated cost must be a positive number"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="1234567890",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-07-02",
            estimated_cost=-10.0
        )
    # Non-numeric
    with pytest.raises(OrderValidationError, match="Estimated cost must be a numeric value"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="1234567890",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-07-02",
            estimated_cost="hundred"
        )

def test_order_validation_invalid_status():
    """Test that invalid order status raises an error."""
    with pytest.raises(OrderValidationError, match="Invalid order status"):
        Order(
            order_id="ORD-101",
            customer_name="Alice",
            phone_number="1234567890",
            dress_type="Blazer",
            order_date="2026-06-25",
            delivery_date="2026-07-02",
            estimated_cost=250.50,
            order_status="Shipped"
        )

def test_agent_initialization_and_seeding(tmp_path):
    """Test that OrderAgent initializes properly and seeds sample data if file doesn't exist."""
    db_file = tmp_path / "orders.json"
    
    # Initialize agent - should trigger seeding
    agent = OrderAgent(db_path=str(db_file))
    
    assert db_file.exists()
    assert len(agent.orders) == 3
    assert agent.orders[0].customer_name == "John Doe"
    assert agent.orders[1].dress_type == "Evening Gown"
    assert agent.orders[2].order_status == "Completed"

def test_agent_add_order(tmp_path):
    """Test adding a new order via the agent."""
    db_file = tmp_path / "orders.json"
    agent = OrderAgent(db_path=str(db_file))
    
    new_order = agent.add_order(
        customer_name="Clara Oswald",
        phone_number="555-987-6543",
        dress_type="Tardis Dress",
        order_date="2026-06-25",
        delivery_date="2026-06-30",
        estimated_cost=150.0
    )
    
    # ID should be automatically generated as ORD-004 since samples are 001, 002, 003
    assert new_order.order_id == "ORD-004"
    assert new_order.customer_name == "Clara Oswald"
    assert len(agent.orders) == 4
    
    # Verify persistence by creating a new agent pointing to same file
    agent2 = OrderAgent(db_path=str(db_file))
    assert len(agent2.orders) == 4
    assert agent2.orders[-1].customer_name == "Clara Oswald"

def test_agent_update_status(tmp_path):
    """Test updating status of an order."""
    db_file = tmp_path / "orders.json"
    agent = OrderAgent(db_path=str(db_file))
    
    updated = agent.update_order_status("ORD-001", "Completed")
    assert updated.order_status == "Completed"
    
    # Invalid status should fail
    with pytest.raises(OrderValidationError):
        agent.update_order_status("ORD-001", "Delivered")
        
    # Non-existent order
    with pytest.raises(OrderNotFoundError):
        agent.update_order_status("ORD-999", "Completed")

def test_agent_cancel_order(tmp_path):
    """Test cancelling an order."""
    db_file = tmp_path / "orders.json"
    agent = OrderAgent(db_path=str(db_file))
    
    cancelled = agent.cancel_order("ORD-002")
    assert cancelled.order_status == "Cancelled"
    
    # Persistence check
    agent2 = OrderAgent(db_path=str(db_file))
    assert agent2.get_order_by_id("ORD-002").order_status == "Cancelled"

def test_agent_search_customer(tmp_path):
    """Test searching orders by customer name (case-insensitive, substring)."""
    db_file = tmp_path / "orders.json"
    agent = OrderAgent(db_path=str(db_file))
    
    # Add a couple of similar named customers
    agent.add_order("Mary Jane", "1234567890", "Dress", "2026-06-25", "2026-06-26", 100)
    agent.add_order("Jane Watson", "1234567890", "Skirt", "2026-06-25", "2026-06-26", 80)
    
    # Search for "Jane" (should find Jane Smith (from defaults), Mary Jane, and Jane Watson)
    results = agent.search_orders_by_customer("Jane")
    assert len(results) == 3
    names = [r.customer_name for r in results]
    assert "Jane Smith" in names
    assert "Mary Jane" in names
    assert "Jane Watson" in names
    
    # Case insensitivity
    results_caps = agent.search_orders_by_customer("JANE")
    assert len(results_caps) == 3
    
    # No matches
    results_none = agent.search_orders_by_customer("Zack")
    assert len(results_none) == 0

def test_agent_view_history(tmp_path):
    """Test viewing all orders history."""
    db_file = tmp_path / "orders.json"
    agent = OrderAgent(db_path=str(db_file))
    
    history = agent.view_order_history()
    assert len(history) == 3
    assert history[0].order_id == "ORD-001"
    assert history[1].order_id == "ORD-002"
    assert history[2].order_id == "ORD-003"
