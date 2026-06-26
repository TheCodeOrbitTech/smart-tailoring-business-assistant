import sys
import os
import json
import pytest
import bcrypt

# Adjust path to find modules in parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from frontend.auth import (
    AuthenticationManager,
    AuthenticationError,
    UserValidationError,
    CredentialsError
)

@pytest.fixture
def temp_users_file(tmp_path):
    """Fixture to provide a clean temporary user JSON file."""
    db_file = tmp_path / "test_users.json"
    return str(db_file)

def test_initialization_and_seeding(temp_users_file):
    """Verify that default admin and staff users are seeded on initialization."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    assert "admin" in manager.users
    assert "staff" in manager.users
    
    admin_user = manager.users["admin"]
    assert admin_user["role"] == "Admin"
    assert admin_user["username"] == "admin"
    
    # Assert password hash is secure and not plaintext
    assert admin_user["password"] != "admin123"
    assert admin_user["password"].startswith("$2")  # bcrypt hashes start with $2a$, $2b$, or $2y$

def test_user_registration_success(temp_users_file):
    """Test successful user registration."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    # Register new user
    result = manager.register_user("new_staff", "securepass123", "Staff")
    assert result is True
    assert "new_staff" in manager.users
    assert manager.users["new_staff"]["role"] == "Staff"
    
    # Reload database and ensure persistence
    new_manager = AuthenticationManager(users_filepath=temp_users_file)
    assert "new_staff" in new_manager.users
    assert new_manager.users["new_staff"]["role"] == "Staff"

def test_user_registration_validation(temp_users_file):
    """Test various input validation rules for registering a user."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    # Duplicate username
    with pytest.raises(UserValidationError, match="already registered"):
        manager.register_user("admin", "newpassword", "Staff")
        
    # Username format (too short)
    with pytest.raises(UserValidationError, match="Username must be 3-20 alphanumeric characters"):
        manager.register_user("ab", "password123", "Staff")
        
    # Username format (invalid characters)
    with pytest.raises(UserValidationError, match="Username must be 3-20 alphanumeric characters"):
        manager.register_user("user-name!", "password123", "Staff")

    # Empty username
    with pytest.raises(UserValidationError, match="Username must be a non-empty string"):
        manager.register_user("", "password123", "Staff")

    # Short password
    with pytest.raises(UserValidationError, match="Password must be at least 6 characters long"):
        manager.register_user("valid_user", "12345", "Staff")

    # Invalid role
    with pytest.raises(UserValidationError, match="Role must be either"):
        manager.register_user("valid_user", "password123", "SuperAdmin")

def test_authenticate_user_success(temp_users_file):
    """Test successful user authentication and session creation."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    # Initially no current user
    assert manager.get_current_user() is None
    
    # Authenticate admin
    success = manager.authenticate_user("admin", "admin123")
    assert success is True
    
    current = manager.get_current_user()
    assert current is not None
    assert current["username"] == "admin"
    assert current["role"] == "Admin"

def test_authenticate_user_failure(temp_users_file):
    """Test authentication failures for incorrect credentials or non-existent users."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    # Incorrect password
    with pytest.raises(CredentialsError, match="Invalid username or password"):
        manager.authenticate_user("admin", "wrong_password")
    assert manager.get_current_user() is None
        
    # Non-existent username
    with pytest.raises(CredentialsError, match="Invalid username or password"):
        manager.authenticate_user("nonexistent", "somepassword")
        
    # Empty credentials
    with pytest.raises(CredentialsError, match="cannot be empty"):
        manager.authenticate_user("", "")

def test_logout(temp_users_file):
    """Verify session is cleared on logout."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    manager.authenticate_user("admin", "admin123")
    assert manager.get_current_user() is not None
    
    manager.logout_user()
    assert manager.get_current_user() is None

def test_role_based_permissions(temp_users_file):
    """Test role verification for admin and staff roles."""
    manager = AuthenticationManager(users_filepath=temp_users_file)
    
    # No user session
    assert manager.has_permission("Staff") is False
    assert manager.has_permission("Admin") is False
    
    # Staff session
    manager.authenticate_user("staff", "staff123")
    assert manager.has_permission("Staff") is True
    assert manager.has_permission("Admin") is False
    
    # Admin session
    manager.logout_user()
    manager.authenticate_user("admin", "admin123")
    assert manager.has_permission("Staff") is True
    assert manager.has_permission("Admin") is True
