import sys
import os
import pytest
import json
from datetime import date

# Adjust path to find modules in parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.order_agent import Order, OrderAgent
from agents.reminder_agent import (
    Reminder,
    ReminderAgent,
    ReminderValidationError,
    ReminderNotFoundError
)


def test_reminder_creation_valid():
    """Test creating a valid Reminder object."""
    reminder = Reminder(
        reminder_id="REM-001",
        order_id="ORD-001",
        customer_name="Alice Vance",
        delivery_date="2026-07-05",
        reminder_message="Friendly reminder that your order is due.",
        reminder_status="Pending"
    )
    assert reminder.reminder_id == "REM-001"
    assert reminder.order_id == "ORD-001"
    assert reminder.customer_name == "Alice Vance"
    assert reminder.delivery_date == "2026-07-05"
    assert reminder.reminder_message == "Friendly reminder that your order is due."
    assert reminder.reminder_status == "Pending"


def test_reminder_validation_invalid_id():
    """Test that invalid reminder ID format raises ReminderValidationError."""
    with pytest.raises(ReminderValidationError, match="Reminder ID must be a non-empty string"):
        Reminder(
            reminder_id="",
            order_id="ORD-001",
            customer_name="Alice",
            delivery_date="2026-07-05",
            reminder_message="Due soon."
        )

    with pytest.raises(ReminderValidationError, match="Invalid Reminder ID format"):
        Reminder(
            reminder_id="REM-abc",
            order_id="ORD-001",
            customer_name="Alice",
            delivery_date="2026-07-05",
            reminder_message="Due soon."
        )


def test_reminder_validation_invalid_status():
    """Test that invalid reminder status raises ReminderValidationError."""
    with pytest.raises(ReminderValidationError, match="Invalid reminder status"):
        Reminder(
            reminder_id="REM-001",
            order_id="ORD-001",
            customer_name="Alice",
            delivery_date="2026-07-05",
            reminder_message="Due soon.",
            reminder_status="Delivered"
        )


def test_reminder_validation_invalid_date():
    """Test that invalid date format raises ReminderValidationError."""
    with pytest.raises(ReminderValidationError, match="Invalid delivery date format"):
        Reminder(
            reminder_id="REM-001",
            order_id="ORD-001",
            customer_name="Alice",
            delivery_date="07-05-2026",
            reminder_message="Due soon."
        )


def test_reminder_validation_empty_fields():
    """Test that empty customer name or message raises ReminderValidationError."""
    with pytest.raises(ReminderValidationError, match="Customer name must be a non-empty string"):
        Reminder(
            reminder_id="REM-001",
            order_id="ORD-001",
            customer_name=" ",
            delivery_date="2026-07-05",
            reminder_message="Due soon."
        )

    with pytest.raises(ReminderValidationError, match="Reminder message must be a non-empty string"):
        Reminder(
            reminder_id="REM-001",
            order_id="ORD-001",
            customer_name="Alice",
            delivery_date="2026-07-05",
            reminder_message=" "
        )


@pytest.fixture
def temp_tailoring_db(tmp_path):
    """Fixture to create temp orders and reminders DB paths and seeds them."""
    orders_file = tmp_path / "orders.json"
    reminders_file = tmp_path / "reminders.json"

    # Seed order database with custom status and dates
    # Mocking current date for tests as 2026-06-25
    sample_orders = [
        {
            "order_id": "ORD-001",
            "customer_name": "John Doe",
            "phone_number": "+1-555-0199",
            "dress_type": "Three-Piece Suit",
            "order_date": "2026-06-20",
            "delivery_date": "2026-07-05",  # Far-future active
            "order_status": "In Progress",
            "estimated_cost": 450.0
        },
        {
            "order_id": "ORD-002",
            "customer_name": "Jane Smith",
            "phone_number": "+1-555-0145",
            "dress_type": "Evening Gown",
            "order_date": "2026-06-22",
            "delivery_date": "2026-06-27",  # Upcoming active (due in 2 days from 2026-06-25)
            "order_status": "Pending",
            "estimated_cost": 650.0
        },
        {
            "order_id": "ORD-003",
            "customer_name": "Bob Johnson",
            "phone_number": "555-0177",
            "dress_type": "Tuxedo",
            "order_date": "2026-06-15",
            "delivery_date": "2026-06-24",  # Overdue but completed (should NOT trigger overdue or reminder)
            "order_status": "Completed",
            "estimated_cost": 500.0
        },
        {
            "order_id": "ORD-004",
            "customer_name": "Charlie Brown",
            "phone_number": "555-0188",
            "dress_type": "Coat",
            "order_date": "2026-06-10",
            "delivery_date": "2026-06-20",  # Overdue active (due in past from 2026-06-25)
            "order_status": "In Progress",
            "estimated_cost": 300.0
        }
    ]

    with open(orders_file, "w", encoding="utf-8") as f:
        json.dump(sample_orders, f, indent=2)

    return str(orders_file), str(reminders_file)


def test_agent_initialization_and_auto_gen(temp_tailoring_db):
    """Test that initializing agent generates reminders for overdue and upcoming active orders."""
    orders_db, reminders_db = temp_tailoring_db

    # Initialize agent - auto-generates reminders nearing delivery or overdue
    # We must patch or supply mocked current_date to test consistency
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)
    
    # Manually run auto_generate_reminders with fixed current_date "2026-06-25"
    # Note: initialization runs it with datetime.now().date(), which won't match our 2026 dates
    # So we clear the list and run it manually with our mocked current date
    agent.reminders = []
    agent.auto_generate_reminders(current_date="2026-06-25")

    # Should have reminders for ORD-002 (upcoming) and ORD-004 (overdue)
    # But NOT ORD-001 (far future) and NOT ORD-003 (completed)
    assert len(agent.reminders) == 2

    r_order_ids = [r.order_id for r in agent.reminders]
    assert "ORD-002" in r_order_ids
    assert "ORD-004" in r_order_ids
    assert "ORD-001" not in r_order_ids
    assert "ORD-003" not in r_order_ids

    # Check database persistence
    agent2 = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)
    # Clear auto-generated now-date reminders and load from file to check persistence
    assert os.path.exists(reminders_db)


def test_agent_track_pending_orders(temp_tailoring_db):
    """Test tracking pending orders."""
    orders_db, reminders_db = temp_tailoring_db
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)

    pending = agent.track_pending_orders()
    # ORD-002 is Pending. ORD-003 is Completed. ORD-001 and ORD-004 are In Progress.
    assert len(pending) == 1
    assert pending[0].order_id == "ORD-002"


def test_agent_list_completed_orders(temp_tailoring_db):
    """Test listing completed orders."""
    orders_db, reminders_db = temp_tailoring_db
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)

    completed = agent.list_completed_orders()
    assert len(completed) == 1
    assert completed[0].order_id == "ORD-003"


def test_agent_identify_overdue_deliveries(temp_tailoring_db):
    """Test identifying overdue deliveries against a mocked date."""
    orders_db, reminders_db = temp_tailoring_db
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)

    overdue = agent.identify_overdue_deliveries(current_date="2026-06-25")
    # ORD-004 is overdue and In Progress.
    # ORD-003 is overdue but Completed, so not active.
    assert len(overdue) == 1
    assert overdue[0].order_id == "ORD-004"


def test_agent_show_upcoming_deliveries(temp_tailoring_db):
    """Test showing upcoming deliveries within next 3 days."""
    orders_db, reminders_db = temp_tailoring_db
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)

    upcoming = agent.show_upcoming_deliveries(current_date="2026-06-25")
    # ORD-002 is due on 2026-06-27 (within 3 days of 2026-06-25).
    assert len(upcoming) == 1
    assert upcoming[0].order_id == "ORD-002"


def test_agent_generate_delivery_reminder_manual(temp_tailoring_db):
    """Test manually generating a delivery reminder for different orders."""
    orders_db, reminders_db = temp_tailoring_db
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)

    # For upcoming order
    r1 = agent.generate_delivery_reminder("ORD-002", current_date="2026-06-25")
    assert r1.order_id == "ORD-002"
    assert "friendly reminder" in r1.reminder_message.lower()
    assert r1.reminder_status == "Pending"

    # For overdue order
    r2 = agent.generate_delivery_reminder("ORD-004", current_date="2026-06-25")
    assert r2.order_id == "ORD-004"
    assert "overdue" in r2.reminder_message.lower()

    # For far future order
    r3 = agent.generate_delivery_reminder("ORD-001", current_date="2026-06-25")
    assert r3.order_id == "ORD-001"
    assert "scheduled for delivery" in r3.reminder_message.lower()

    # Verify duplicate prevention: generating again returns the same object
    r1_duplicate = agent.generate_delivery_reminder("ORD-002", current_date="2026-06-25")
    assert r1_duplicate.reminder_id == r1.reminder_id


def test_agent_update_reminder_status(temp_tailoring_db):
    """Test updating the status of a reminder."""
    orders_db, reminders_db = temp_tailoring_db
    agent = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)

    # Generate a reminder
    rem = agent.generate_delivery_reminder("ORD-002", current_date="2026-06-25")
    assert rem.reminder_status == "Pending"

    # Update to Sent
    updated = agent.update_reminder_status(rem.reminder_id, "Sent")
    assert updated.reminder_status == "Sent"

    # Check persistence
    agent2 = ReminderAgent(db_path=reminders_db, orders_db_path=orders_db)
    loaded_rem = agent2.get_reminder_by_id(rem.reminder_id)
    assert loaded_rem.reminder_status == "Sent"

    # Try invalid status
    with pytest.raises(ReminderValidationError):
        agent.update_reminder_status(rem.reminder_id, "Delivered")

    # Non-existent reminder ID
    with pytest.raises(ReminderNotFoundError):
        agent.update_reminder_status("REM-999", "Sent")
