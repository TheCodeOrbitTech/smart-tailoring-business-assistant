import sys
import os
import pytest

# Adjust path to find modules in parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.measurement_agent import (
    Measurement,
    MeasurementAgent,
    MeasurementValidationError,
    MeasurementNotFoundError
)


def test_measurement_creation_valid():
    """Test creating a valid Measurement object."""
    measurement = Measurement(
        customer_name="Alice Vance",
        phone_number="+1 (555) 012-3456",
        bust=36.5,
        waist=28.0,
        hip=38.0,
        shoulder=15.0,
        sleeve_length=23.0,
        neck_size=13.5,
        notes="Prefers standard fit"
    )
    assert measurement.customer_name == "Alice Vance"
    assert measurement.phone_number == "+1 (555) 012-3456"
    assert measurement.bust == 36.5
    assert measurement.waist == 28.0
    assert measurement.hip == 38.0
    assert measurement.shoulder == 15.0
    assert measurement.sleeve_length == 23.0
    assert measurement.neck_size == 13.5
    assert measurement.notes == "Prefers standard fit"


def test_measurement_validation_invalid_name():
    """Test that an invalid customer name raises an error."""
    with pytest.raises(MeasurementValidationError, match="Customer name must be a non-empty string"):
        Measurement(
            customer_name=" ",
            phone_number="1234567",
            bust=36.0,
            waist=28.0,
            hip=38.0,
            shoulder=15.0,
            sleeve_length=23.0,
            neck_size=13.5
        )


def test_measurement_validation_invalid_phone():
    """Test that invalid phone formats raise an error."""
    # Too short
    with pytest.raises(MeasurementValidationError, match="Invalid phone number format"):
        Measurement(
            customer_name="Alice",
            phone_number="12345",
            bust=36.0,
            waist=28.0,
            hip=38.0,
            shoulder=15.0,
            sleeve_length=23.0,
            neck_size=13.5
        )
    # Bad characters
    with pytest.raises(MeasurementValidationError, match="Invalid phone number format"):
        Measurement(
            customer_name="Alice",
            phone_number="123-abc-4567",
            bust=36.0,
            waist=28.0,
            hip=38.0,
            shoulder=15.0,
            sleeve_length=23.0,
            neck_size=13.5
        )


def test_measurement_validation_invalid_dimensions():
    """Test that negative or zero measurements raise an error."""
    # Zero waist
    with pytest.raises(MeasurementValidationError, match="Waist must be a positive number"):
        Measurement(
            customer_name="Alice",
            phone_number="1234567890",
            bust=36.0,
            waist=0,
            hip=38.0,
            shoulder=15.0,
            sleeve_length=23.0,
            neck_size=13.5
        )
    # Negative bust
    with pytest.raises(MeasurementValidationError, match="Bust must be a positive number"):
        Measurement(
            customer_name="Alice",
            phone_number="1234567890",
            bust=-1.5,
            waist=28.0,
            hip=38.0,
            shoulder=15.0,
            sleeve_length=23.0,
            neck_size=13.5
        )
    # Non-numeric neck size
    with pytest.raises(MeasurementValidationError, match="Neck size must be a numeric value"):
        Measurement(
            customer_name="Alice",
            phone_number="1234567890",
            bust=36.0,
            waist=28.0,
            hip=38.0,
            shoulder=15.0,
            sleeve_length=23.0,
            neck_size="thin"
        )


def test_agent_initialization_and_seeding(tmp_path):
    """Test that MeasurementAgent seeds default sample data if db does not exist."""
    db_file = tmp_path / "measurements.json"
    agent = MeasurementAgent(db_path=str(db_file))

    assert db_file.exists()
    assert len(agent.measurements) == 2
    assert agent.measurements[0].customer_name == "Alice Vance"
    assert agent.measurements[1].customer_name == "Bob Smith"


def test_agent_add_measurement(tmp_path):
    """Test adding a new measurement via the agent and duplicate detection."""
    db_file = tmp_path / "measurements.json"
    agent = MeasurementAgent(db_path=str(db_file))

    new_record = agent.add_measurement(
        customer_name="Clara Oswald",
        phone_number="+1-555-9876",
        bust=34.0,
        waist=26.0,
        hip=35.0,
        shoulder=14.0,
        sleeve_length=22.0,
        neck_size=12.5,
        notes="Requires dress length adjustments"
    )

    assert new_record.customer_name == "Clara Oswald"
    assert len(agent.measurements) == 3

    # Duplicate phone number check
    with pytest.raises(MeasurementValidationError, match="already exists"):
        agent.add_measurement(
            customer_name="Clara Duplicate",
            phone_number="+1-555-9876",
            bust=34.0,
            waist=26.0,
            hip=35.0,
            shoulder=14.0,
            sleeve_length=22.0,
            neck_size=12.5
        )

    # Persistence verification
    agent2 = MeasurementAgent(db_path=str(db_file))
    assert len(agent2.measurements) == 3
    assert agent2.get_measurement_by_phone("+1-555-9876").customer_name == "Clara Oswald"


def test_agent_update_measurement(tmp_path):
    """Test updating existing customer measurements with rollback on validation error."""
    db_file = tmp_path / "measurements.json"
    agent = MeasurementAgent(db_path=str(db_file))

    # Update valid attribute
    updated = agent.update_measurement("+1-555-0123", bust=38.0, notes="Updated notes")
    assert updated.bust == 38.0
    assert updated.notes == "Updated notes"

    # Verify rollback on invalid parameter
    with pytest.raises(MeasurementValidationError, match="Waist must be a positive number"):
        agent.update_measurement("+1-555-0123", waist=-5.0)

    # Make sure waist did not change
    record = agent.get_measurement_by_phone("+1-555-0123")
    assert record.waist == 28.0

    # Test non-existent update
    with pytest.raises(MeasurementNotFoundError):
        agent.update_measurement("+1-555-9999", bust=40.0)


def test_agent_delete_measurement(tmp_path):
    """Test deleting measurements from agent."""
    db_file = tmp_path / "measurements.json"
    agent = MeasurementAgent(db_path=str(db_file))

    assert len(agent.measurements) == 2
    agent.delete_measurement("+1-555-0123")
    assert len(agent.measurements) == 1

    with pytest.raises(MeasurementNotFoundError):
        agent.get_measurement_by_phone("+1-555-0123")

    # Verify persistence
    agent2 = MeasurementAgent(db_path=str(db_file))
    assert len(agent2.measurements) == 1


def test_agent_search_customer(tmp_path):
    """Test searching measurements by customer name."""
    db_file = tmp_path / "measurements.json"
    agent = MeasurementAgent(db_path=str(db_file))

    # Query matching Alice Vance
    results = agent.search_measurements_by_customer("alice")
    assert len(results) == 1
    assert results[0].customer_name == "Alice Vance"

    # Substring match
    results_sub = agent.search_measurements_by_customer("smith")
    assert len(results_sub) == 1
    assert results_sub[0].customer_name == "Bob Smith"

    # Empty match
    results_empty = agent.search_measurements_by_customer("Zack")
    assert len(results_empty) == 0
