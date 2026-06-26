"""
Measurement Agent module for managing customer measurement records.
Provides OOP classes to represent, validate, and persist customer measurements in a JSON database.
"""

import os
import json
import re
import logging
from typing import List, Dict, Any, Optional

# Setup logger
logger = logging.getLogger("smart-tailoring-assistant.measurement-agent")


class MeasurementValidationError(ValueError):
    """Exception raised for errors in measurement input validation."""
    pass


class MeasurementNotFoundError(KeyError):
    """Exception raised when a requested measurement record is not found."""
    pass


class Measurement:
    """
    Represents standard clothing measurements for a customer.
    """

    def __init__(
        self,
        customer_name: str,
        phone_number: str,
        bust: float,
        waist: float,
        hip: float,
        shoulder: float,
        sleeve_length: float,
        neck_size: float,
        notes: str = ""
    ):
        self.customer_name = customer_name
        self.phone_number = phone_number
        self.bust = bust
        self.waist = waist
        self.hip = hip
        self.shoulder = shoulder
        self.sleeve_length = sleeve_length
        self.neck_size = neck_size
        self.notes = notes if notes is not None else ""

        # Run validation on initialization
        self.validate()

    def validate(self) -> None:
        """
        Validates all measurement attributes. Raises MeasurementValidationError if any check fails.
        """
        # Validate Customer Name
        if not self.customer_name or not isinstance(self.customer_name, str) or not self.customer_name.strip():
            raise MeasurementValidationError("Customer name must be a non-empty string.")

        # Validate Phone Number
        if not isinstance(self.phone_number, str):
            raise MeasurementValidationError("Phone number must be a string.")
        
        # Allows digits, spaces, hyphens, parentheses, and optional leading +
        # Must contain at least 7 digits to prevent dummy/empty numbers
        phone_clean = re.sub(r'[\s\-()+]', '', self.phone_number)
        if not re.match(r'^\+?[\d\s\-()]{7,20}$', self.phone_number) or len(phone_clean) < 7:
            raise MeasurementValidationError(
                f"Invalid phone number format: '{self.phone_number}'. "
                "Must be between 7 and 20 characters and contain at least 7 digits."
            )

        # Validate Measurements (Must be positive numbers)
        for attr in ["bust", "waist", "hip", "shoulder", "sleeve_length", "neck_size"]:
            val = getattr(self, attr)
            try:
                numeric_val = float(val)
            except (ValueError, TypeError):
                raise MeasurementValidationError(
                    f"{attr.replace('_', ' ').capitalize()} must be a numeric value. Got: {val}"
                )
            if numeric_val <= 0:
                raise MeasurementValidationError(
                    f"{attr.replace('_', ' ').capitalize()} must be a positive number. Got: {val}"
                )
            setattr(self, attr, numeric_val)

        # Validate Notes
        if not isinstance(self.notes, str):
            raise MeasurementValidationError("Notes must be a string.")

    def to_dict(self) -> Dict[str, Any]:
        """
        Serializes the Measurement object to a dictionary representation.
        """
        return {
            "customer_name": self.customer_name,
            "phone_number": self.phone_number,
            "bust": self.bust,
            "waist": self.waist,
            "hip": self.hip,
            "shoulder": self.shoulder,
            "sleeve_length": self.sleeve_length,
            "neck_size": self.neck_size,
            "notes": self.notes
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Measurement":
        """
        Creates a Measurement instance from a dictionary.
        """
        try:
            return cls(
                customer_name=data["customer_name"],
                phone_number=data["phone_number"],
                bust=data["bust"],
                waist=data["waist"],
                hip=data["hip"],
                shoulder=data["shoulder"],
                sleeve_length=data["sleeve_length"],
                neck_size=data["neck_size"],
                notes=data.get("notes", "")
            )
        except KeyError as e:
            raise MeasurementValidationError(f"Missing required field in measurement data: {str(e)}")

    def __repr__(self) -> str:
        return (f"Measurement({self.customer_name}, {self.phone_number}, "
                f"B:{self.bust}, W:{self.waist}, H:{self.hip})")


class MeasurementAgent:
    """
    Manages customer measurement records stored in a JSON database file.
    Provides API for CRUD and searching operations.
    """

    DEFAULT_SAMPLES = [
        {
            "customer_name": "Alice Vance",
            "phone_number": "+1-555-0123",
            "bust": 36.0,
            "waist": 28.0,
            "hip": 38.0,
            "shoulder": 15.0,
            "sleeve_length": 23.0,
            "neck_size": 13.5,
            "notes": "Prefers standard fit"
        },
        {
            "customer_name": "Bob Smith",
            "phone_number": "+1-555-4567",
            "bust": 40.0,
            "waist": 34.0,
            "hip": 42.0,
            "shoulder": 18.0,
            "sleeve_length": 25.0,
            "neck_size": 16.0,
            "notes": "Needs extra length in sleeve"
        }
    ]

    def __init__(self, db_path: str = "data/measurements.json"):
        self.db_path = db_path
        self.measurements: List[Measurement] = []
        self._initialize_db()

    def _initialize_db(self) -> None:
        """
        Initializes the DB path, directories, and seeds default samples if not present.
        """
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            logger.info(f"Creating database directory: {db_dir}")
            os.makedirs(db_dir, exist_ok=True)

        if not os.path.exists(self.db_path) or os.path.getsize(self.db_path) == 0:
            logger.info(f"Database file not found or empty. Seeding defaults into {self.db_path}")
            self._save_to_file(self.DEFAULT_SAMPLES)

        self.load_measurements()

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

    def load_measurements(self) -> None:
        """
        Loads measurements from the JSON file into Measurement objects.
        """
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                if not isinstance(raw_data, list):
                    raise MeasurementValidationError("JSON database format must be a list.")

                loaded_measurements = []
                for idx, entry in enumerate(raw_data):
                    try:
                        loaded_measurements.append(Measurement.from_dict(entry))
                    except MeasurementValidationError as ve:
                        logger.warning(f"Skipping invalid measurement at index {idx}: {str(ve)}")
                self.measurements = loaded_measurements
                logger.info(f"Successfully loaded {len(self.measurements)} measurements from database.")

        except FileNotFoundError:
            logger.error(f"Database file {self.db_path} not found during load.")
            self.measurements = []
        except json.JSONDecodeError as je:
            logger.error(f"Failed to parse database file {self.db_path}: {str(je)}")
            self.measurements = []
            raise MeasurementValidationError(f"Invalid JSON format: {str(je)}")

    def save_measurements(self) -> None:
        """
        Serializes and saves the loaded measurements to the JSON file.
        """
        serialized = [m.to_dict() for m in self.measurements]
        self._save_to_file(serialized)
        logger.info(f"Successfully saved {len(self.measurements)} measurements.")

    def add_measurement(
        self,
        customer_name: str,
        phone_number: str,
        bust: float,
        waist: float,
        hip: float,
        shoulder: float,
        sleeve_length: float,
        neck_size: float,
        notes: str = ""
    ) -> Measurement:
        """
        Validates, creates, adds, and saves a new measurement.
        Raises MeasurementValidationError if phone number already has a record.
        """
        # Ensure phone number uniqueness
        for m in self.measurements:
            if m.phone_number == phone_number:
                raise MeasurementValidationError(
                    f"Measurement record for phone number '{phone_number}' already exists."
                )

        new_measurement = Measurement(
            customer_name=customer_name,
            phone_number=phone_number,
            bust=bust,
            waist=waist,
            hip=hip,
            shoulder=shoulder,
            sleeve_length=sleeve_length,
            neck_size=neck_size,
            notes=notes
        )

        self.measurements.append(new_measurement)
        self.save_measurements()
        logger.info(f"Added new measurement for: {customer_name}")
        return new_measurement

    def get_measurement_by_phone(self, phone_number: str) -> Measurement:
        """
        Retrieves a measurement record by phone number. Raises MeasurementNotFoundError if not found.
        """
        for m in self.measurements:
            if m.phone_number == phone_number:
                return m
        raise MeasurementNotFoundError(f"Measurement record for phone number '{phone_number}' not found.")

    def update_measurement(self, phone_number: str, **kwargs) -> Measurement:
        """
        Updates attributes of an existing measurement record.
        """
        measurement = self.get_measurement_by_phone(phone_number)

        # Keep a backup of old states
        old_state = measurement.to_dict()

        # If phone_number is being updated, verify it doesn't conflict
        new_phone = kwargs.get("phone_number")
        if new_phone and new_phone != phone_number:
            for m in self.measurements:
                if m.phone_number == new_phone:
                    raise MeasurementValidationError(
                        f"Measurement record for phone number '{new_phone}' already exists."
                    )

        try:
            for key, val in kwargs.items():
                if hasattr(measurement, key):
                    setattr(measurement, key, val)
                else:
                    raise MeasurementValidationError(f"Invalid attribute '{key}' for Measurement.")
            measurement.validate()
        except Exception:
            # Rollback
            for key, val in old_state.items():
                setattr(measurement, key, val)
            raise

        self.save_measurements()
        logger.info(f"Updated measurement for phone number '{phone_number}'.")
        return measurement

    def delete_measurement(self, phone_number: str) -> None:
        """
        Deletes a measurement record by phone number.
        """
        measurement = self.get_measurement_by_phone(phone_number)
        self.measurements.remove(measurement)
        self.save_measurements()
        logger.info(f"Deleted measurement for phone number '{phone_number}'.")

    def search_measurements_by_customer(self, name_query: str) -> List[Measurement]:
        """
        Performs a case-insensitive substring search for customer names.
        """
        if not name_query:
            return []
        query = name_query.lower().strip()
        return [
            m for m in self.measurements
            if query in m.customer_name.lower()
        ]
