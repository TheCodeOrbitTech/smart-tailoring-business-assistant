"""
Unit and integration tests for the Streamlit frontend entrypoint logic.
"""
import unittest
from unittest.mock import MagicMock, patch
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from frontend.auth import AuthenticationManager

class TestFrontendAuthState(unittest.TestCase):

    @patch('frontend.auth.AuthenticationManager._save_users')
    @patch('frontend.auth.AuthenticationManager._load_users')
    def test_auth_manager_seeding(self, mock_load, mock_save):
        manager = AuthenticationManager(users_filepath="fake_path.json")
        self.assertIn("admin", manager.users)
        self.assertEqual(manager.users["admin"]["role"], "Admin")

if __name__ == '__main__':
    unittest.main()
