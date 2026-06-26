"""
Order Agent module for managing tailoring orders.
Provides OOP classes to represent, validate, and persist tailoring orders in a JSON database.
"""

import os
import json
import re
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

# Setup logger
logger = logging.getLogger("smart-tailoring-assistant.order-agent")

class OrderValidationError(ValueError):
    """Exception raised for errors in order input validation."""
    pass

class OrderNotFoundError(KeyError):
    """Exception raised when a requested order is not found."""
    pass

class Order:
    """
    Represents a tailoring order with detailed customer, dress, and tracking information.
    """

    VALID_STATUSES = {"Pending", "In Progress", "Completed", "Cancelled"}

    def __init__(
        self,
        order_id: str,
        customer_name: str,
        phone_number: str,
        dress_type: str,
        order_date: str,
        delivery_date: str,
        estimated_cost: float,
        order_status: str = "Pending"
    ):
        self.order_id = order_id
        self.customer_name = customer_name
        self.phone_number = phone_number
        self.dress_type = dress_type
        self.order_date = order_date
        self.delivery_date = delivery_date
        self.estimated_cost = estimated_cost
        self.order_status = order_status
        
        # Run validation on initialization
        self.validate()

    def validate(self) -> None:
        """
        Validates all order attributes. Raises OrderValidationError if any check fails.
        """
        # Validate Order ID
        if not self.order_id or not isinstance(self.order_id, str):
            raise OrderValidationError("Order ID must be a non-empty string.")

        # Validate Customer Name
        if not self.customer_name or not isinstance(self.customer_name, str) or not self.customer_name.strip():
            raise OrderValidationError("Customer name must be a non-empty string.")

        # Validate Phone Number
        # Allows digits, spaces, hyphens, parentheses, and optional leading +
        # Must contain at least 7 digits to prevent dummy/empty numbers
        phone_clean = re.sub(r'[\s\-()+]', '', self.phone_number)
        if not re.match(r'^\+?[\d\s\-()]{7,20}$', self.phone_number) or len(phone_clean) < 7:
            raise OrderValidationError(
                f"Invalid phone number format: '{self.phone_number}'. "
                "Must be between 7 and 20 characters and contain at least 7 digits."
            )

        # Validate Dress Type
        if not self.dress_type or not isinstance(self.dress_type, str) or not self.dress_type.strip():
            raise OrderValidationError("Dress type must be a non-empty string.")

        # Validate Dates
        try:
            o_date = datetime.strptime(self.order_date, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            raise OrderValidationError(f"Invalid order date format: '{self.order_date}'. Must be YYYY-MM-DD.")

        try:
            d_date = datetime.strptime(self.delivery_date, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            raise OrderValidationError(f"Invalid delivery date format: '{self.delivery_date}'. Must be YYYY-MM-DD.")

        if d_date < o_date:
            raise OrderValidationError(
                f"Delivery date ({self.delivery_date}) cannot be earlier than order date ({self.order_date})."
            )

        # Validate Estimated Cost
        try:
            cost = float(self.estimated_cost)
        except (ValueError, TypeError):
            raise OrderValidationError(f"Estimated cost must be a numeric value. Got: {self.estimated_cost}")
        if cost <= 0:
            raise OrderValidationError(f"Estimated cost must be a positive number. Got: {self.estimated_cost}")
        self.estimated_cost = cost

        # Validate Order Status
        if self.order_status not in self.VALID_STATUSES:
            raise OrderValidationError(
                f"Invalid order status: '{self.order_status}'. Must be one of {self.VALID_STATUSES}"
            )

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes the Order object to a dictionary representation.
        """
        return {
            "order_id": self.order_id,
            "customer_name": self.customer_name,
            "phone_number": self.phone_number,
            "dress_type": self.dress_type,
            "order_date": self.order_date,
            "delivery_date": self.delivery_date,
            "order_status": self.order_status,
            "estimated_cost": self.estimated_cost,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Order":
        """
        Creates an Order instance from a dictionary.
        """
        try:
            return cls(
                order_id=data["order_id"],
                customer_name=data["customer_name"],
                phone_number=data["phone_number"],
                dress_type=data["dress_type"],
                order_date=data["order_date"],
                delivery_date=data["delivery_date"],
                estimated_cost=data["estimated_cost"],
                order_status=data.get("order_status", "Pending")
            )
        except KeyError as e:
            raise OrderValidationError(f"Missing required field in order data: {str(e)}")

    def __repr__(self) -> str:
        return (f"Order({self.order_id}, {self.customer_name}, {self.dress_type}, "
                f"{self.order_status}, ${self.estimated_cost:.2f})")


class OrderAgent:
    """
    Manages order records stored in a JSON database file.
    Provides API for CRUD, searching, and status transitions.
    """

    DEFAULT_SAMPLES = [
        {
            "order_id": "ORD-001",
            "customer_name": "John Doe",
            "phone_number": "+1-555-0199",
            "dress_type": "Three-Piece Suit",
            "order_date": "2026-06-20",
            "delivery_date": "2026-07-05",
            "order_status": "In Progress",
            "estimated_cost": 450.0
        },
        {
            "order_id": "ORD-002",
            "customer_name": "Jane Smith",
            "phone_number": "+1-555-0145",
            "dress_type": "Evening Gown",
            "order_date": "2026-06-22",
            "delivery_date": "2026-07-10",
            "order_status": "Pending",
            "estimated_cost": 650.0
        },
        {
            "order_id": "ORD-003",
            "customer_name": "Bob Johnson",
            "phone_number": "555-0177",
            "dress_type": "Tuxedo",
            "order_date": "2026-06-15",
            "delivery_date": "2026-06-24",
            "order_status": "Completed",
            "estimated_cost": 500.0
        }
    ]

    def __init__(self, db_path: str = "data/orders.json"):
        self.db_path = db_path
        self.orders: List[Order] = []
        self._initialize_db()

    def _initialize_db(self) -> None:
        """
        Initializes the DB path, directories, and seeds default samples if not present.
        """
        # Ensure directory exists
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            logger.info(f"Creating database directory: {db_dir}")
            os.makedirs(db_dir, exist_ok=True)

        if not os.path.exists(self.db_path) or os.path.getsize(self.db_path) == 0:
            logger.info(f"Database file not found or empty. Seeding defaults into {self.db_path}")
            self._save_to_file(self.DEFAULT_SAMPLES)

        self.load_orders()

    def _save_to_file(self, data: List[Dict[str, Any]]) -> None:
        """
        Writes data directly to JSON file with exception handling.
        """
        try:
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except IOError as e:
            logger.error(f"Failed to write database file: {self.db_path}. Error: {str(e)}")
            raise

    def load_orders(self) -> None:
        """
        Loads orders from the JSON file into Order objects.
        """
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                if not isinstance(raw_data, list):
                    raise OrderValidationError("JSON database format must be a list.")
                
                loaded_orders = []
                for idx, entry in enumerate(raw_data):
                    try:
                        loaded_orders.append(Order.from_dict(entry))
                    except OrderValidationError as ve:
                        logger.warning(f"Skipping invalid order at index {idx}: {str(ve)}")
                self.orders = loaded_orders
                logger.info(f"Successfully loaded {len(self.orders)} orders from database.")

        except FileNotFoundError:
            # Should have been handled during init, but fallback gracefully
            logger.error(f"Database file {self.db_path} not found during load.")
            self.orders = []
        except json.JSONDecodeError as je:
            logger.error(f"Failed to parse database file {self.db_path}: {str(je)}")
            self.orders = []
            raise OrderValidationError(f"Invalid JSON format: {str(je)}")

    def save_orders(self) -> None:
        """
        Serializes and saves the loaded orders to the JSON file.
        """
        serialized = [order.to_dict() for order in self.orders]
        self._save_to_file(serialized)
        logger.info(f"Successfully saved {len(self.orders)} orders.")

    def _generate_order_id(self) -> str:
        """
        Generates a unique order ID incremented from the highest existing ID digit.
        Format: ORD-XXX (e.g. ORD-004)
        """
        max_id = 0
        for order in self.orders:
            match = re.match(r"^ORD-(\d+)$", order.order_id)
            if match:
                val = int(match.group(1))
                if val > max_id:
                    max_id = val
        next_id = max_id + 1
        return f"ORD-{next_id:03d}"

    def add_order(
        self,
        customer_name: str,
        phone_number: str,
        dress_type: str,
        order_date: str,
        delivery_date: str,
        estimated_cost: float,
        order_status: str = "Pending"
    ) -> Order:
        """
        Validates, creates, adds, and saves a new order.
        """
        # Generate new order ID
        order_id = self._generate_order_id()
        
        # Instantiate Order (this runs internal validation)
        new_order = Order(
            order_id=order_id,
            customer_name=customer_name,
            phone_number=phone_number,
            dress_type=dress_type,
            order_date=order_date,
            delivery_date=delivery_date,
            estimated_cost=estimated_cost,
            order_status=order_status
        )
        
        self.orders.append(new_order)
        self.save_orders()
        logger.info(f"Added new order: {new_order}")
        return new_order

    def update_order_status(self, order_id: str, status: str) -> Order:
        """
        Updates the status of an existing order.
        """
        order = self.get_order_by_id(order_id)
        
        # Create a temporary clone or check validation logic
        old_status = order.order_status
        order.order_status = status
        try:
            order.validate()
        except OrderValidationError:
            order.order_status = old_status  # Revert
            raise

        self.save_orders()
        logger.info(f"Updated status of order {order_id} from '{old_status}' to '{status}'.")
        return order

    def cancel_order(self, order_id: str) -> Order:
        """
        Cancels an order by setting its status to 'Cancelled'.
        """
        return self.update_order_status(order_id, "Cancelled")

    def get_order_by_id(self, order_id: str) -> Order:
        """
        Retrieves an order by its unique ID. Raises OrderNotFoundError if not found.
        """
        for order in self.orders:
            if order.order_id == order_id:
                return order
        raise OrderNotFoundError(f"Order with ID '{order_id}' was not found.")

    def view_order_history(self) -> List[Order]:
        """
        Returns a list of all order records.
        """
        return list(self.orders)

    def search_orders_by_customer(self, name_query: str) -> List[Order]:
        """
        Performs a case-insensitive substring search for customer names.
        """
        if not name_query:
            return []
        query = name_query.lower().strip()
        results = [
            order for order in self.orders
            if query in order.customer_name.lower()
        ]
        return results
