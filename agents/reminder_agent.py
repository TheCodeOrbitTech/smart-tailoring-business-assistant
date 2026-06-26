"""
Reminder Agent module for tracking pending orders, overdue deliveries, and managing delivery reminders.
Provides OOP classes to represent, validate, and persist reminders in a JSON database.
"""

import os
import json
import re
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from agents.order_agent import Order, OrderAgent, OrderValidationError, OrderNotFoundError

# Setup logger
logger = logging.getLogger("smart-tailoring-assistant.reminder-agent")


class ReminderValidationError(ValueError):
    """Exception raised for errors in reminder input validation."""
    pass


class ReminderNotFoundError(KeyError):
    """Exception raised when a requested reminder is not found."""
    pass


class Reminder:
    """
    Represents a delivery reminder for a tailoring order.
    """

    VALID_STATUSES = {"Pending", "Sent"}

    def __init__(
        self,
        reminder_id: str,
        order_id: str,
        customer_name: str,
        delivery_date: str,
        reminder_message: str,
        reminder_status: str = "Pending"
    ):
        self.reminder_id = reminder_id
        self.order_id = order_id
        self.customer_name = customer_name
        self.delivery_date = delivery_date
        self.reminder_message = reminder_message
        self.reminder_status = reminder_status

        # Run validation on initialization
        self.validate()

    def validate(self) -> None:
        """
        Validates all reminder attributes. Raises ReminderValidationError if any check fails.
        """
        # Validate Reminder ID
        if not self.reminder_id or not isinstance(self.reminder_id, str):
            raise ReminderValidationError("Reminder ID must be a non-empty string.")
        if not re.match(r"^REM-\d+$", self.reminder_id):
            raise ReminderValidationError(f"Invalid Reminder ID format: '{self.reminder_id}'. Must be REM-XXX.")

        # Validate Order ID
        if not self.order_id or not isinstance(self.order_id, str):
            raise ReminderValidationError("Order ID must be a non-empty string.")

        # Validate Customer Name
        if not self.customer_name or not isinstance(self.customer_name, str) or not self.customer_name.strip():
            raise ReminderValidationError("Customer name must be a non-empty string.")

        # Validate Delivery Date
        try:
            datetime.strptime(self.delivery_date, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            raise ReminderValidationError(f"Invalid delivery date format: '{self.delivery_date}'. Must be YYYY-MM-DD.")

        # Validate Reminder Message
        if not self.reminder_message or not isinstance(self.reminder_message, str) or not self.reminder_message.strip():
            raise ReminderValidationError("Reminder message must be a non-empty string.")

        # Validate Reminder Status
        if self.reminder_status not in self.VALID_STATUSES:
            raise ReminderValidationError(
                f"Invalid reminder status: '{self.reminder_status}'. Must be one of {self.VALID_STATUSES}"
            )

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes the Reminder object to a dictionary representation.
        """
        return {
            "reminder_id": self.reminder_id,
            "order_id": self.order_id,
            "customer_name": self.customer_name,
            "delivery_date": self.delivery_date,
            "reminder_message": self.reminder_message,
            "reminder_status": self.reminder_status
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Reminder":
        """
        Creates a Reminder instance from a dictionary.
        """
        try:
            return cls(
                reminder_id=data["reminder_id"],
                order_id=data["order_id"],
                customer_name=data["customer_name"],
                delivery_date=data["delivery_date"],
                reminder_message=data["reminder_message"],
                reminder_status=data.get("reminder_status", "Pending")
            )
        except KeyError as e:
            raise ReminderValidationError(f"Missing required field in reminder data: {str(e)}")

    def __repr__(self) -> str:
        return (f"Reminder({self.reminder_id}, Order: {self.order_id}, "
                f"Customer: {self.customer_name}, Status: {self.reminder_status})")


class ReminderAgent:
    """
    Manages reminder records and tracks pending, overdue, and upcoming order deliveries.
    """

    def __init__(self, db_path: str = "data/reminders.json", orders_db_path: str = "data/orders.json"):
        self.db_path = db_path
        self.orders_db_path = orders_db_path
        self.reminders: List[Reminder] = []
        self.order_agent = OrderAgent(db_path=orders_db_path)
        
        self._initialize_db()

    def _initialize_db(self) -> None:
        """
        Initializes the DB directory structure and file if not present.
        """
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            logger.info(f"Creating database directory: {db_dir}")
            os.makedirs(db_dir, exist_ok=True)

        if not os.path.exists(self.db_path) or os.path.getsize(self.db_path) == 0:
            logger.info(f"Database file not found or empty. Initializing empty reminders db at {self.db_path}")
            self._save_to_file([])

        self.load_reminders()
        # Automatically generate reminder records for orders nearing their delivery date
        self.auto_generate_reminders()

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

    def load_reminders(self) -> None:
        """
        Loads reminders from the JSON file into Reminder objects.
        """
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                if not isinstance(raw_data, list):
                    raise ReminderValidationError("JSON database format must be a list of reminders.")

                loaded_reminders = []
                for idx, entry in enumerate(raw_data):
                    try:
                        loaded_reminders.append(Reminder.from_dict(entry))
                    except ReminderValidationError as ve:
                        logger.warning(f"Skipping invalid reminder record at index {idx}: {str(ve)}")
                self.reminders = loaded_reminders
                logger.info(f"Successfully loaded {len(self.reminders)} reminders from database.")

        except FileNotFoundError:
            logger.error(f"Database file {self.db_path} not found during load.")
            self.reminders = []
        except json.JSONDecodeError as je:
            logger.error(f"Failed to parse database file {self.db_path}: {str(je)}")
            self.reminders = []
            raise ReminderValidationError(f"Invalid JSON format in database: {str(je)}")

    def save_reminders(self) -> None:
        """
        Serializes and saves memory-loaded reminders back to the JSON file.
        """
        serialized = [reminder.to_dict() for reminder in self.reminders]
        self._save_to_file(serialized)
        logger.info(f"Successfully saved {len(self.reminders)} reminders to database.")

    def _generate_reminder_id(self) -> str:
        """
        Generates a unique reminder ID incremented from the highest existing ID digit.
        Format: REM-XXX (e.g. REM-001)
        """
        max_id = 0
        for rem in self.reminders:
            match = re.match(r"^REM-(\d+)$", rem.reminder_id)
            if match:
                val = int(match.group(1))
                if val > max_id:
                    max_id = val
        next_id = max_id + 1
        return f"REM-{next_id:03d}"

    def track_pending_orders(self) -> List[Order]:
        """
        Returns all orders currently in 'Pending' status.
        """
        # Load orders from db again to ensure fresh data
        self.order_agent.load_orders()
        return [order for order in self.order_agent.orders if order.order_status == "Pending"]

    def list_completed_orders(self) -> List[Order]:
        """
        Returns all orders currently in 'Completed' status.
        """
        # Load orders from db again to ensure fresh data
        self.order_agent.load_orders()
        return [order for order in self.order_agent.orders if order.order_status == "Completed"]

    def identify_overdue_deliveries(self, current_date: Optional[str] = None) -> List[Order]:
        """
        Identifies active orders ("Pending" or "In Progress") whose delivery date has passed.
        """
        self.order_agent.load_orders()
        
        if current_date is None:
            current_date_obj = datetime.now().date()
        else:
            try:
                current_date_obj = datetime.strptime(current_date, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                raise ReminderValidationError(f"Invalid current_date format: '{current_date}'. Must be YYYY-MM-DD.")

        overdue_orders = []
        for order in self.order_agent.orders:
            if order.order_status in {"Pending", "In Progress"}:
                try:
                    delivery_date_obj = datetime.strptime(order.delivery_date, "%Y-%m-%d").date()
                except ValueError:
                    continue  # skip orders with corrupted date in order DB

                if delivery_date_obj < current_date_obj:
                    overdue_orders.append(order)

        return overdue_orders

    def show_upcoming_deliveries(self, current_date: Optional[str] = None) -> List[Order]:
        """
        Shows active orders due within the next 3 days (inclusive).
        """
        self.order_agent.load_orders()

        if current_date is None:
            current_date_obj = datetime.now().date()
        else:
            try:
                current_date_obj = datetime.strptime(current_date, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                raise ReminderValidationError(f"Invalid current_date format: '{current_date}'. Must be YYYY-MM-DD.")

        three_days_later = current_date_obj + timedelta(days=3)
        upcoming_orders = []

        for order in self.order_agent.orders:
            if order.order_status in {"Pending", "In Progress"}:
                try:
                    delivery_date_obj = datetime.strptime(order.delivery_date, "%Y-%m-%d").date()
                except ValueError:
                    continue

                if current_date_obj <= delivery_date_obj <= three_days_later:
                    upcoming_orders.append(order)

        return upcoming_orders

    def generate_delivery_reminder(self, order_id: str, current_date: Optional[str] = None) -> Reminder:
        """
        Generates a delivery reminder for a specific order.
        If a reminder for the order already exists, returns the existing one.
        """
        # Check if reminder already exists
        for rem in self.reminders:
            if rem.order_id == order_id:
                logger.info(f"Reminder for order '{order_id}' already exists: {rem.reminder_id}")
                return rem

        # Retrieve order details
        order = self.order_agent.get_order_by_id(order_id)

        if current_date is None:
            current_date_obj = datetime.now().date()
        else:
            try:
                current_date_obj = datetime.strptime(current_date, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                raise ReminderValidationError(f"Invalid current_date format: '{current_date}'. Must be YYYY-MM-DD.")

        # Construct message based on deadline status
        try:
            delivery_date_obj = datetime.strptime(order.delivery_date, "%Y-%m-%d").date()
        except ValueError:
            raise ReminderValidationError(f"Order has an invalid delivery date format: '{order.delivery_date}'")

        days_diff = (delivery_date_obj - current_date_obj).days

        if days_diff < 0:
            message = (
                f"Hello {order.customer_name}, your tailoring order for {order.dress_type} "
                f"(ID: {order.order_id}) was scheduled for delivery on {order.delivery_date} and is now overdue. "
                f"Please contact us to arrange pickup or update."
            )
        elif 0 <= days_diff <= 3:
            message = (
                f"Hello {order.customer_name}, this is a friendly reminder that your tailoring order for "
                f"{order.dress_type} (ID: {order.order_id}) is due on {order.delivery_date}. "
                f"We are on track for delivery!"
            )
        else:
            message = (
                f"Hello {order.customer_name}, your tailoring order for {order.dress_type} "
                f"(ID: {order.order_id}) is scheduled for delivery on {order.delivery_date}."
            )

        reminder_id = self._generate_reminder_id()
        new_reminder = Reminder(
            reminder_id=reminder_id,
            order_id=order.order_id,
            customer_name=order.customer_name,
            delivery_date=order.delivery_date,
            reminder_message=message,
            reminder_status="Pending"
        )

        self.reminders.append(new_reminder)
        self.save_reminders()
        logger.info(f"Generated reminder {reminder_id} for order {order_id}")
        return new_reminder

    def auto_generate_reminders(self, current_date: Optional[str] = None) -> List[Reminder]:
        """
        Automatically generates reminder records for all active orders nearing their delivery date
        (due within next 3 days or already overdue) if no reminder exists yet.
        """
        if current_date is None:
            current_date_obj = datetime.now().date()
        else:
            try:
                current_date_obj = datetime.strptime(current_date, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                raise ReminderValidationError(f"Invalid current_date format: '{current_date}'. Must be YYYY-MM-DD.")

        # Identify orders nearing delivery (upcoming within 3 days or overdue)
        overdue = self.identify_overdue_deliveries(current_date=current_date)
        upcoming = self.show_upcoming_deliveries(current_date=current_date)
        
        target_orders = overdue + upcoming
        new_reminders = []

        for order in target_orders:
            # Check if reminder already exists
            if not any(rem.order_id == order.order_id for rem in self.reminders):
                try:
                    reminder = self.generate_delivery_reminder(order.order_id, current_date=current_date)
                    new_reminders.append(reminder)
                except (OrderNotFoundError, ReminderValidationError) as e:
                    logger.error(f"Error automatically generating reminder for order {order.order_id}: {str(e)}")

        return new_reminders

    def get_reminder_by_id(self, reminder_id: str) -> Reminder:
        """
        Retrieves a reminder by its ID. Raises ReminderNotFoundError if not found.
        """
        for rem in self.reminders:
            if rem.reminder_id == reminder_id:
                return rem
        raise ReminderNotFoundError(f"Reminder with ID '{reminder_id}' was not found.")

    def update_reminder_status(self, reminder_id: str, status: str) -> Reminder:
        """
        Updates the status of a reminder.
        """
        reminder = self.get_reminder_by_id(reminder_id)
        
        old_status = reminder.reminder_status
        reminder.reminder_status = status
        try:
            reminder.validate()
        except ReminderValidationError:
            reminder.reminder_status = old_status  # Revert
            raise

        self.save_reminders()
        logger.info(f"Updated status of reminder {reminder_id} from '{old_status}' to '{status}'.")
        return reminder
