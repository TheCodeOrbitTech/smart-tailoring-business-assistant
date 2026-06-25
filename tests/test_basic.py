import sys
import os

# Adjust path to find modules in parent directory
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from skills.measurement_parser import parse_measurements
from agents.coordinator import CoordinatorAgent

def test_measurement_parser():
    """
    Ensure the measurement helper correctly extracts numbers for matching labels.
    """
    sample_text = "The customer requires a Waist of 34 and a Chest of 40.5 inches."
    result = parse_measurements(sample_text)
    
    assert "waist" in result
    assert result["waist"] == 34.0
    
    assert "chest" in result
    assert result["chest"] == 40.5

def test_coordinator_agent():
    """
    Ensure the coordinator agent class initializes and responds correctly.
    """
    agent = CoordinatorAgent(name="TestCoordinator")
    assert agent.name == "TestCoordinator"
    
    response = agent.process_request("Book a tailoring slot")
    assert response["status"] == "pending_implementation"
