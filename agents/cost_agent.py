"""
Cost Agent module for estimating tailoring costs and managing customer invoices.
Provides OOP classes to represent, validate, and persist invoices in a JSON database.
"""

import os
import json
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# Setup logger
logger = logging.getLogger("smart-tailoring-assistant.cost-agent")


class CostValidationError(ValueError):
    """Exception raised for errors in cost estimation or invoice validation."""
    pass


class InvoiceNotFoundError(KeyError):
    """Exception raised when a requested invoice is not found."""
    pass


class Invoice:
    """
    Represents a tailoring invoice with detailed customer order and cost breakdown.
    """

    def __init__(
        self,
        invoice_id: str,
        customer_name: str,
        dress_type: str,
        fabric_type: str,
        embroidery_level: str,
        customization_level: str,
        base_cost: float,
        additional_charges: float,
        total_cost: float,
        created_at: Optional[str] = None
    ):
        self.invoice_id = invoice_id
        self.customer_name = customer_name
        self.dress_type = dress_type
        self.fabric_type = fabric_type
        self.embroidery_level = embroidery_level
        self.customization_level = customization_level
        self.base_cost = base_cost
        self.additional_charges = additional_charges
        self.total_cost = total_cost
        self.created_at = created_at or datetime.now().strftime("%Y-%m-%d")

        # Run validation on initialization
        self.validate()

    def validate(self) -> None:
        """
        Validates all invoice attributes. Raises CostValidationError if any check fails.
        """
        # Validate IDs and Names
        if not self.invoice_id or not isinstance(self.invoice_id, str) or not self.invoice_id.strip():
            raise CostValidationError("Invoice ID must be a non-empty string.")

        if not self.customer_name or not isinstance(self.customer_name, str) or not self.customer_name.strip():
            raise CostValidationError("Customer name must be a non-empty string.")

        # Validate spec attributes
        for attr in ["dress_type", "fabric_type", "embroidery_level", "customization_level"]:
            val = getattr(self, attr)
            if not val or not isinstance(val, str) or not val.strip():
                raise CostValidationError(f"{attr.replace('_', ' ').capitalize()} must be a non-empty string.")

        # Validate Costs
        for attr in ["base_cost", "additional_charges", "total_cost"]:
            val = getattr(self, attr)
            try:
                numeric_val = float(val)
            except (ValueError, TypeError):
                raise CostValidationError(
                    f"{attr.replace('_', ' ').capitalize()} must be a numeric value. Got: {val}"
                )
            if numeric_val < 0:
                raise CostValidationError(
                    f"{attr.replace('_', ' ').capitalize()} must be a non-negative number. Got: {val}"
                )
            setattr(self, attr, numeric_val)

        # Mathematical sanity check
        if abs(self.base_cost + self.additional_charges - self.total_cost) > 1e-2:
            raise CostValidationError(
                f"Total cost ({self.total_cost}) must equal Base Cost ({self.base_cost}) + "
                f"Additional Charges ({self.additional_charges})."
            )

        # Validate Created At date
        try:
            datetime.strptime(self.created_at, "%Y-%m-%d")
        except (ValueError, TypeError):
            raise CostValidationError(f"Invalid created_at date format: '{self.created_at}'. Must be YYYY-MM-DD.")

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes the Invoice object to a dictionary representation.
        """
        return {
            "invoice_id": self.invoice_id,
            "customer_name": self.customer_name,
            "dress_type": self.dress_type,
            "fabric_type": self.fabric_type,
            "embroidery_level": self.embroidery_level,
            "customization_level": self.customization_level,
            "base_cost": self.base_cost,
            "additional_charges": self.additional_charges,
            "total_cost": self.total_cost,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Invoice":
        """
        Creates an Invoice instance from a dictionary.
        """
        try:
            return cls(
                invoice_id=data["invoice_id"],
                customer_name=data["customer_name"],
                dress_type=data["dress_type"],
                fabric_type=data["fabric_type"],
                embroidery_level=data["embroidery_level"],
                customization_level=data["customization_level"],
                base_cost=data["base_cost"],
                additional_charges=data["additional_charges"],
                total_cost=data["total_cost"],
                created_at=data.get("created_at")
            )
        except KeyError as e:
            raise CostValidationError(f"Missing required field in invoice data: {str(e)}")

    def __repr__(self) -> str:
        return (f"Invoice({self.invoice_id}, {self.customer_name}, {self.dress_type}, "
                f"Total: ${self.total_cost:.2f})")


class CostAgent:
    """
    Manages tailoring cost estimation and persistent customer invoices.
    Provides APIs for cost calculation, invoice generation, and CRUD operations.
    """

    # Pricing configurations
    BASE_COSTS = {
        "Shirt": 30.00,
        "Trouser": 25.00,
        "Suit": 150.00,
        "Gown": 100.00,
        "Kurta": 40.00,
        "Sherwani": 200.00
    }

    FABRIC_SURCHARGES = {
        "Cotton": 0.00,
        "Linen": 5.00,
        "Wool": 15.00,
        "Silk": 20.00,
        "Velvet": 25.00,
        "Denim": 10.00
    }

    EMBROIDERY_SURCHARGES = {
        "None": 0.00,
        "Light": 15.00,
        "Medium": 35.00,
        "Heavy": 75.00
    }

    CUSTOMIZATION_SURCHARGES = {
        "Basic": 0.00,
        "Standard": 10.00,
        "Premium": 30.00
    }

    DEFAULT_SAMPLES = [
        {
            "invoice_id": "INV-001",
            "customer_name": "Alice Vance",
            "dress_type": "Shirt",
            "fabric_type": "Cotton",
            "embroidery_level": "None",
            "customization_level": "Basic",
            "base_cost": 30.0,
            "additional_charges": 0.0,
            "total_cost": 30.0,
            "created_at": "2026-06-25"
        },
        {
            "invoice_id": "INV-002",
            "customer_name": "Bob Smith",
            "dress_type": "Suit",
            "fabric_type": "Wool",
            "embroidery_level": "Medium",
            "customization_level": "Standard",
            "base_cost": 150.0,
            "additional_charges": 60.0,
            "total_cost": 210.0,
            "created_at": "2026-06-25"
        }
    ]

    def __init__(self, db_path: str = "data/invoices.json"):
        self.db_path = db_path
        self.invoices: List[Invoice] = []
        self._initialize_db()

    def _initialize_db(self) -> None:
        """
        Initializes the DB directory structure, and writes default samples if the file doesn't exist.
        """
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            logger.info(f"Creating database directory: {db_dir}")
            os.makedirs(db_dir, exist_ok=True)

        if not os.path.exists(self.db_path) or os.path.getsize(self.db_path) == 0:
            logger.info(f"Database file not found or empty. Seeding defaults into {self.db_path}")
            self._save_to_file(self.DEFAULT_SAMPLES)

        self.load_invoices()

    def _save_to_file(self, data: List[Dict[str, Any]]) -> None:
        """
        Writes serialized invoice list to the database file.
        """
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except IOError as e:
            logger.error(f"Failed to write database file: {self.db_path}. Error: {str(e)}")
            raise

    def load_invoices(self) -> None:
        """
        Loads invoices from the JSON file into memory as Invoice objects.
        """
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                if not isinstance(raw_data, list):
                    raise CostValidationError("JSON database format must be a list of invoices.")

                loaded_invoices = []
                for idx, entry in enumerate(raw_data):
                    try:
                        loaded_invoices.append(Invoice.from_dict(entry))
                    except CostValidationError as cve:
                        logger.warning(f"Skipping invalid invoice record at index {idx}: {str(cve)}")
                self.invoices = loaded_invoices
                logger.info(f"Successfully loaded {len(self.invoices)} invoices from database.")

        except FileNotFoundError:
            logger.error(f"Database file {self.db_path} not found during load.")
            self.invoices = []
        except json.JSONDecodeError as je:
            logger.error(f"Failed to parse database file {self.db_path}: {str(je)}")
            self.invoices = []
            raise CostValidationError(f"Invalid JSON format in database: {str(je)}")

    def save_invoices(self) -> None:
        """
        Serializes and saves memory-loaded invoices back to the JSON file.
        """
        serialized = [inv.to_dict() for inv in self.invoices]
        self._save_to_file(serialized)
        logger.info(f"Successfully saved {len(self.invoices)} invoices to database.")

    def calculate_cost(
        self,
        dress_type: str,
        fabric_type: str,
        embroidery_level: str,
        customization_level: str
    ) -> Dict[str, Any]:
        """
        Calculates stitching cost breakdown based on design specifications.
        Performs case-insensitive validation and normalization.
        """
        # Validate inputs type and non-emptiness
        if not isinstance(dress_type, str) or not dress_type.strip():
            raise CostValidationError("Dress type must be a non-empty string.")
        dress_norm = dress_type.strip().title()
        if dress_norm not in self.BASE_COSTS:
            raise CostValidationError(
                f"Unsupported dress type: '{dress_type}'. Supported: {list(self.BASE_COSTS.keys())}"
            )

        if not isinstance(fabric_type, str) or not fabric_type.strip():
            raise CostValidationError("Fabric type must be a non-empty string.")
        fabric_norm = fabric_type.strip().title()
        if fabric_norm not in self.FABRIC_SURCHARGES:
            raise CostValidationError(
                f"Unsupported fabric type: '{fabric_type}'. Supported: {list(self.FABRIC_SURCHARGES.keys())}"
            )

        if not isinstance(embroidery_level, str) or not embroidery_level.strip():
            raise CostValidationError("Embroidery level must be a non-empty string.")
        emb_norm = embroidery_level.strip().title()
        if emb_norm not in self.EMBROIDERY_SURCHARGES:
            raise CostValidationError(
                f"Unsupported embroidery level: '{embroidery_level}'. Supported: {list(self.EMBROIDERY_SURCHARGES.keys())}"
            )

        if not isinstance(customization_level, str) or not customization_level.strip():
            raise CostValidationError("Customization level must be a non-empty string.")
        cust_norm = customization_level.strip().title()
        if cust_norm not in self.CUSTOMIZATION_SURCHARGES:
            raise CostValidationError(
                f"Unsupported customization level: '{customization_level}'. Supported: {list(self.CUSTOMIZATION_SURCHARGES.keys())}"
            )

        # Extract rates
        base_cost = self.BASE_COSTS[dress_norm]
        additional_charges = (
            self.FABRIC_SURCHARGES[fabric_norm] +
            self.EMBROIDERY_SURCHARGES[emb_norm] +
            self.CUSTOMIZATION_SURCHARGES[cust_norm]
        )
        total_cost = base_cost + additional_charges

        return {
            "base_cost": base_cost,
            "additional_charges": additional_charges,
            "total_cost": total_cost,
            "dress_type": dress_norm,
            "fabric_type": fabric_norm,
            "embroidery_level": emb_norm,
            "customization_level": cust_norm
        }

    def generate_invoice(
        self,
        customer_name: str,
        dress_type: str,
        fabric_type: str,
        embroidery_level: str,
        customization_level: str
    ) -> Invoice:
        """
        Runs calculation, auto-generates a unique sequential Invoice ID,
        creates an Invoice object, appends it to database, and writes it.
        """
        if not customer_name or not isinstance(customer_name, str) or not customer_name.strip():
            raise CostValidationError("Customer name must be a non-empty string.")

        cost_details = self.calculate_cost(
            dress_type=dress_type,
            fabric_type=fabric_type,
            embroidery_level=embroidery_level,
            customization_level=customization_level
        )

        # Generate invoice ID sequentially (INV-001, INV-002, etc.)
        next_id_num = 1
        if self.invoices:
            max_num = 0
            for inv in self.invoices:
                match = re.match(r"^INV-(\d+)$", inv.invoice_id)
                if match:
                    num = int(match.group(1))
                    if num > max_num:
                        max_num = num
            next_id_num = max_num + 1

        invoice_id = f"INV-{next_id_num:03d}"

        new_invoice = Invoice(
            invoice_id=invoice_id,
            customer_name=customer_name.strip(),
            dress_type=cost_details["dress_type"],
            fabric_type=cost_details["fabric_type"],
            embroidery_level=cost_details["embroidery_level"],
            customization_level=cost_details["customization_level"],
            base_cost=cost_details["base_cost"],
            additional_charges=cost_details["additional_charges"],
            total_cost=cost_details["total_cost"]
        )

        self.invoices.append(new_invoice)
        self.save_invoices()
        logger.info(f"Successfully generated and saved invoice '{invoice_id}'.")
        return new_invoice

    def get_invoice_by_id(self, invoice_id: str) -> Invoice:
        """
        Retrieves a specific invoice by ID. Raises InvoiceNotFoundError if not found.
        """
        for inv in self.invoices:
            if inv.invoice_id == invoice_id:
                return inv
        raise InvoiceNotFoundError(f"Invoice with ID '{invoice_id}' not found.")

    def get_invoices_by_customer(self, name_query: str) -> List[Invoice]:
        """
        Performs a case-insensitive search for invoices belonging to a customer name.
        """
        if not name_query:
            return []
        query = name_query.lower().strip()
        return [
            inv for inv in self.invoices
            if query in inv.customer_name.lower()
        ]

    def list_invoices(self) -> List[Invoice]:
        """
        Returns all currently loaded invoices.
        """
        return list(self.invoices)

    def delete_invoice(self, invoice_id: str) -> None:
        """
        Deletes an invoice by its ID and saves the updated list.
        Raises InvoiceNotFoundError if not found.
        """
        invoice = self.get_invoice_by_id(invoice_id)
        self.invoices.remove(invoice)
        self.save_invoices()
        logger.info(f"Deleted invoice '{invoice_id}'.")
