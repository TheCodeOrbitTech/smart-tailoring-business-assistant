import sys
import os
import pytest
from datetime import datetime

# Adjust path to find modules in parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.cost_agent import (
    Invoice,
    CostAgent,
    CostValidationError,
    InvoiceNotFoundError
)


def test_invoice_creation_valid():
    """Test creating a valid Invoice object."""
    invoice = Invoice(
        invoice_id="INV-001",
        customer_name="Alice Vance",
        dress_type="Shirt",
        fabric_type="Cotton",
        embroidery_level="None",
        customization_level="Basic",
        base_cost=30.0,
        additional_charges=15.0,
        total_cost=45.0,
        created_at="2026-06-25"
    )
    assert invoice.invoice_id == "INV-001"
    assert invoice.customer_name == "Alice Vance"
    assert invoice.dress_type == "Shirt"
    assert invoice.fabric_type == "Cotton"
    assert invoice.embroidery_level == "None"
    assert invoice.customization_level == "Basic"
    assert invoice.base_cost == 30.0
    assert invoice.additional_charges == 15.0
    assert invoice.total_cost == 45.0
    assert invoice.created_at == "2026-06-25"


def test_invoice_validation_invalid_fields():
    """Test that invalid values in Invoice initialization raise validation errors."""
    # Empty name
    with pytest.raises(CostValidationError, match="Customer name must be a non-empty string"):
        Invoice(
            invoice_id="INV-001",
            customer_name=" ",
            dress_type="Shirt",
            fabric_type="Cotton",
            embroidery_level="None",
            customization_level="Basic",
            base_cost=30.0,
            additional_charges=0.0,
            total_cost=30.0
        )

    # Negative cost
    with pytest.raises(CostValidationError, match="Base cost must be a non-negative number"):
        Invoice(
            invoice_id="INV-001",
            customer_name="Alice",
            dress_type="Shirt",
            fabric_type="Cotton",
            embroidery_level="None",
            customization_level="Basic",
            base_cost=-5.0,
            additional_charges=0.0,
            total_cost=-5.0
        )

    # Cost mismatch (base + additional != total)
    with pytest.raises(CostValidationError, match="Total cost .* must equal Base Cost .* \\+ Additional Charges"):
        Invoice(
            invoice_id="INV-001",
            customer_name="Alice",
            dress_type="Shirt",
            fabric_type="Cotton",
            embroidery_level="None",
            customization_level="Basic",
            base_cost=30.0,
            additional_charges=10.0,
            total_cost=50.0  # Should be 40.0
        )

    # Invalid date format
    with pytest.raises(CostValidationError, match="Invalid created_at date format"):
        Invoice(
            invoice_id="INV-001",
            customer_name="Alice",
            dress_type="Shirt",
            fabric_type="Cotton",
            embroidery_level="None",
            customization_level="Basic",
            base_cost=30.0,
            additional_charges=0.0,
            total_cost=30.0,
            created_at="06-25-2026"
        )


def test_agent_initialization_and_seeding(tmp_path):
    """Test that CostAgent seeds default sample data if db does not exist."""
    db_file = tmp_path / "invoices.json"
    agent = CostAgent(db_path=str(db_file))

    assert db_file.exists()
    assert len(agent.invoices) == 2
    assert agent.invoices[0].invoice_id == "INV-001"
    assert agent.invoices[0].customer_name == "Alice Vance"
    assert agent.invoices[1].invoice_id == "INV-002"
    assert agent.invoices[1].customer_name == "Bob Smith"


def test_agent_calculate_cost(tmp_path):
    """Test stitching cost calculation for various design configurations."""
    db_file = tmp_path / "invoices.json"
    agent = CostAgent(db_path=str(db_file))

    # Base tests
    # Shirt ($30) + Cotton ($0) + None ($0) + Basic ($0) = $30
    res1 = agent.calculate_cost("Shirt", "Cotton", "None", "Basic")
    assert res1["base_cost"] == 30.0
    assert res1["additional_charges"] == 0.0
    assert res1["total_cost"] == 30.0

    # Suit ($150) + Wool ($15) + Heavy ($75) + Premium ($30) = $270
    res2 = agent.calculate_cost("suit", "wool", "heavy", "premium") # test case normalization
    assert res2["base_cost"] == 150.0
    assert res2["additional_charges"] == 120.0
    assert res2["total_cost"] == 270.0
    assert res2["dress_type"] == "Suit"
    assert res2["fabric_type"] == "Wool"
    assert res2["embroidery_level"] == "Heavy"
    assert res2["customization_level"] == "Premium"


def test_agent_calculate_cost_invalid(tmp_path):
    """Test that invalid input specifications throw CostValidationError."""
    db_file = tmp_path / "invoices.json"
    agent = CostAgent(db_path=str(db_file))

    # Invalid Dress Type
    with pytest.raises(CostValidationError, match="Unsupported dress type"):
        agent.calculate_cost("T-Shirt", "Cotton", "None", "Basic")

    # Invalid Fabric Type
    with pytest.raises(CostValidationError, match="Unsupported fabric type"):
        agent.calculate_cost("Shirt", "Polyester", "None", "Basic")

    # Invalid Embroidery Level
    with pytest.raises(CostValidationError, match="Unsupported embroidery level"):
        agent.calculate_cost("Shirt", "Cotton", "Super-Heavy", "Basic")

    # Invalid Customization Level
    with pytest.raises(CostValidationError, match="Unsupported customization level"):
        agent.calculate_cost("Shirt", "Cotton", "None", "Gold")


def test_agent_generate_invoice(tmp_path):
    """Test generating invoice auto-calculates costs and persists them."""
    db_file = tmp_path / "invoices.json"
    agent = CostAgent(db_path=str(db_file))

    # Generate a new invoice
    inv = agent.generate_invoice(
        customer_name="Clara Oswald",
        dress_type="Gown",
        fabric_type="Silk",
        embroidery_level="Light",
        customization_level="Standard"
    )

    # Gown ($100) + Silk ($20) + Light ($15) + Standard ($10) = $145
    assert inv.invoice_id == "INV-003"  # Seeds are INV-001, INV-002
    assert inv.customer_name == "Clara Oswald"
    assert inv.dress_type == "Gown"
    assert inv.fabric_type == "Silk"
    assert inv.embroidery_level == "Light"
    assert inv.customization_level == "Standard"
    assert inv.base_cost == 100.0
    assert inv.additional_charges == 45.0
    assert inv.total_cost == 145.0

    # Verify persistent database is updated
    agent_reloaded = CostAgent(db_path=str(db_file))
    assert len(agent_reloaded.invoices) == 3
    last_inv = agent_reloaded.invoices[-1]
    assert last_inv.customer_name == "Clara Oswald"
    assert last_inv.invoice_id == "INV-003"


def test_agent_crud_operations(tmp_path):
    """Test retrieving, searching, listing, and deleting invoices."""
    db_file = tmp_path / "invoices.json"
    agent = CostAgent(db_path=str(db_file))

    # List Invoices
    all_invs = agent.list_invoices()
    assert len(all_invs) == 2

    # Get by ID
    inv1 = agent.get_invoice_by_id("INV-001")
    assert inv1.customer_name == "Alice Vance"

    with pytest.raises(InvoiceNotFoundError, match="Invoice with ID 'INV-999' not found"):
        agent.get_invoice_by_id("INV-999")

    # Get by Customer (search)
    results = agent.get_invoices_by_customer("alice")
    assert len(results) == 1
    assert results[0].invoice_id == "INV-001"

    no_results = agent.get_invoices_by_customer("Non-Existent")
    assert len(no_results) == 0

    # Delete Invoice
    agent.delete_invoice("INV-001")
    assert len(agent.invoices) == 1

    with pytest.raises(InvoiceNotFoundError):
        agent.get_invoice_by_id("INV-001")

    # Verify persistence after delete
    agent_reloaded = CostAgent(db_path=str(db_file))
    assert len(agent_reloaded.invoices) == 1
