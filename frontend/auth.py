"""
Authentication Module
Provides secure authentication, session management, and role-based access control.
"""

import json
import os
import re
from typing import Dict, Optional, Union
import bcrypt

class AuthenticationError(Exception):
    """Base exception for authentication-related errors."""
    pass

class UserValidationError(AuthenticationError):
    """Exception raised when user input validation fails."""
    pass

class UserNotFoundError(AuthenticationError):
    """Exception raised when the user is not found."""
    pass

class CredentialsError(AuthenticationError):
    """Exception raised for invalid username or password."""
    pass


class AuthenticationManager:
    """
    Manages user registration, authentication, session state, and permissions.
    Persists data in a JSON file.
    """

    def __init__(self, users_filepath: str = "data/users.json"):
        """
        Initializes the authentication manager, loading existing users or
        creating the database with default users if it does not exist.
        """
        self.users_filepath = users_filepath
        self._current_user: Optional[Dict[str, str]] = None
        self.users: Dict[str, Dict[str, str]] = {}
        
        # Ensure the directory for users database exists
        dir_name = os.path.dirname(users_filepath)
        if dir_name and not os.path.exists(dir_name):
            os.makedirs(dir_name, exist_ok=True)
            
        self._load_users()
        
        # Seed default users if the database is empty
        if not self.users:
            self._seed_default_users()

    def _load_users(self) -> None:
        """Loads users from the JSON file."""
        if os.path.exists(self.users_filepath):
            try:
                with open(self.users_filepath, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        self.users = json.loads(content)
                    else:
                        self.users = {}
            except (json.JSONDecodeError, IOError) as e:
                raise AuthenticationError(f"Failed to load user database: {e}")
        else:
            self.users = {}

    def _save_users(self) -> None:
        """Saves users to the JSON file securely."""
        try:
            with open(self.users_filepath, "w", encoding="utf-8") as f:
                json.dump(self.users, f, indent=4)
        except IOError as e:
            raise AuthenticationError(f"Failed to save user database: {e}")

    def _seed_default_users(self) -> None:
        """Seeds the default admin and staff users into the database."""
        # admin/admin123
        self.register_user("admin", "admin123", "Admin")
        # staff/staff123
        self.register_user("staff", "staff123", "Staff")

    def register_user(self, username: str, password: str, role: str) -> bool:
        """
        Registers a new user with a secure password hash.
        
        Args:
            username: The unique username.
            password: The plain-text password.
            role: The role assigned to the user ('Admin' or 'Staff').
            
        Returns:
            True if registration was successful.
            
        Raises:
            UserValidationError: If validation checks fail.
        """
        # Input validation
        if not username or not isinstance(username, str):
            raise UserValidationError("Username must be a non-empty string.")
        
        username = username.strip().lower()
        if not re.match(r"^[a-zA-Z0-9_]{3,20}$", username):
            raise UserValidationError("Username must be 3-20 alphanumeric characters or underscores.")
            
        if not password or not isinstance(password, str):
            raise UserValidationError("Password must be a non-empty string.")
            
        if len(password) < 6:
            raise UserValidationError("Password must be at least 6 characters long.")
            
        if role not in ["Admin", "Staff"]:
            raise UserValidationError("Role must be either 'Admin' or 'Staff'.")
            
        if username in self.users:
            raise UserValidationError(f"Username '{username}' is already registered.")

        # Hash password securely using bcrypt
        # bcrypt requires bytes
        password_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt()
        hashed_password = bcrypt.hashpw(password_bytes, salt)

        # Store user details (store hash as string in database)
        self.users[username] = {
            "username": username,
            "password": hashed_password.decode("utf-8"),
            "role": role
        }
        
        self._save_users()
        return True

    def authenticate_user(self, username: str, password: str) -> bool:
        """
        Authenticates a user and starts a session if credentials are correct.
        
        Args:
            username: The username to authenticate.
            password: The plain-text password.
            
        Returns:
            True if authentication succeeded.
            
        Raises:
            CredentialsError: If username or password is correct/incorrect.
        """
        if not username or not password:
            raise CredentialsError("Username and password cannot be empty.")
            
        username_clean = username.strip().lower()
        if username_clean not in self.users:
            raise CredentialsError("Invalid username or password.")
            
        user_record = self.users[username_clean]
        hashed_password_str = user_record["password"]
        
        # Verify password hash
        try:
            password_bytes = password.encode("utf-8")
            hashed_bytes = hashed_password_str.encode("utf-8")
            
            if bcrypt.checkpw(password_bytes, hashed_bytes):
                # Start session
                self._current_user = {
                    "username": user_record["username"],
                    "role": user_record["role"]
                }
                return True
            else:
                raise CredentialsError("Invalid username or password.")
        except Exception as e:
            if isinstance(e, CredentialsError):
                raise
            raise AuthenticationError(f"Authentication process failed: {e}")

    def logout_user(self) -> None:
        """Ends the current user session."""
        self._current_user = None

    def get_current_user(self) -> Optional[Dict[str, str]]:
        """
        Retrieves the currently authenticated user session details.
        
        Returns:
            A dictionary containing user info, or None if not logged in.
        """
        return self._current_user

    def has_permission(self, required_role: str) -> bool:
        """
        Checks if the currently logged-in user has the required permission.
        'Admin' permission includes 'Staff' capabilities, but 'Staff' does not
        include 'Admin' capabilities.
        
        Args:
            required_role: The role required ('Admin' or 'Staff').
            
        Returns:
            True if the user has permission, False otherwise.
        """
        if not self._current_user:
            return False
            
        current_role = self._current_user.get("role")
        if not current_role:
            return False
            
        if required_role == "Staff":
            # Both Admin and Staff satisfy the 'Staff' permission level
            return current_role in ["Admin", "Staff"]
        elif required_role == "Admin":
            # Only Admin satisfies the 'Admin' permission level
            return current_role == "Admin"
            
        return False
