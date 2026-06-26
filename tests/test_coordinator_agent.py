"""
Unit tests for the CoordinatorAgent class.

All Gemini API calls are mocked so these tests run without a live API key
or network connection. The tests cover:

  - Happy-path intent classification for all six supported agents.
  - Routing to each agent (with injected mock agents).
  - process_user_query end-to-end pipeline.
  - Error paths: unknown intent, API errors, empty queries, bad agent names.
  - CoordinatorAgentConfigError when GEMINI_API_KEY is missing.

Run with:
    pytest tests/test_coordinator_agent.py -v
"""

import os
import pytest
from unittest.mock import MagicMock, patch, PropertyMock


# ---------------------------------------------------------------------------
# Helpers: patch the Gemini SDK before importing the module under test
# ---------------------------------------------------------------------------

# We patch 'google.generativeai' at the module level so the SDK is never
# actually loaded (no real network / API key required).
GEMINI_MODULE = "agents.coordinator_agent.genai"


def _make_coordinator(mock_genai, mock_agents: dict = None):
    """
    Helper to build a CoordinatorAgent with:
      - GEMINI_API_KEY injected into the environment.
      - The Gemini SDK replaced by a mock.
      - Optional pre-built agent mocks injected via constructor.
    """
    from agents.coordinator_agent import CoordinatorAgent

    mock_agents = mock_agents or {}
    with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-12345"}):
        coordinator = CoordinatorAgent(
            order_agent=mock_agents.get("OrderAgent"),
            measurement_agent=mock_agents.get("MeasurementAgent"),
            cost_agent=mock_agents.get("CostAgent"),
            reminder_agent=mock_agents.get("ReminderAgent"),
            profit_agent=mock_agents.get("ProfitAgent"),
            design_agent=mock_agents.get("DesignAgent"),
        )
    return coordinator


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def patch_genai():
    """Auto-patch the Gemini SDK for every test in this module."""
    with patch(GEMINI_MODULE) as mock_genai:
        # Mock GenerativeModel so the constructor succeeds without a real key
        mock_model = MagicMock()
        mock_genai.GenerativeModel.return_value = mock_model
        yield mock_genai, mock_model


# ---------------------------------------------------------------------------
# 1. Configuration / Initialisation
# ---------------------------------------------------------------------------

class TestCoordinatorAgentInit:
    """Tests for __init__ and configuration validation."""

    def test_raises_config_error_without_api_key(self, patch_genai):
        """CoordinatorAgentConfigError must be raised if GEMINI_API_KEY is absent."""
        from agents.coordinator_agent import CoordinatorAgentConfigError, CoordinatorAgent

        # Remove the key from the environment
        env_without_key = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
        with patch.dict(os.environ, env_without_key, clear=True):
            with pytest.raises(CoordinatorAgentConfigError, match="GEMINI_API_KEY"):
                CoordinatorAgent()

    def test_init_succeeds_with_api_key(self, patch_genai):
        """CoordinatorAgent should initialise cleanly when GEMINI_API_KEY is set."""
        from agents.coordinator_agent import CoordinatorAgent

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            agent = CoordinatorAgent()
        assert agent is not None

    def test_custom_model_name_is_used(self, patch_genai):
        """A custom model_name passed to __init__ should be forwarded to GenerativeModel."""
        mock_genai, _ = patch_genai
        from agents.coordinator_agent import CoordinatorAgent

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            CoordinatorAgent(model_name="gemini-1.5-pro")

        call_kwargs = mock_genai.GenerativeModel.call_args
        assert call_kwargs[1]["model_name"] == "gemini-1.5-pro"


# ---------------------------------------------------------------------------
# 2. classify_intent — happy paths
# ---------------------------------------------------------------------------

class TestClassifyIntent:
    """Tests for the classify_intent() method."""

    @pytest.mark.parametrize("agent_name, sample_query", [
        ("OrderAgent",       "Create a new order for Priya's silk saree blouse"),
        ("MeasurementAgent", "Show Lakshmi's measurements"),
        ("CostAgent",        "Estimate the cost for a silk bridal blouse"),
        ("ReminderAgent",    "Remind me about Divya's order in 3 days"),
        ("ProfitAgent",      "How much profit did I make this month?"),
        ("DesignAgent",      "Suggest blouse designs for a wedding"),
    ])
    def test_classify_intent_returns_correct_agent(
        self, patch_genai, agent_name, sample_query
    ):
        """Gemini response matching a supported agent name should be returned as-is."""
        mock_genai, mock_model = patch_genai

        # Simulate Gemini returning the exact agent name
        mock_response = MagicMock()
        mock_response.text = agent_name
        mock_model.generate_content.return_value = mock_response

        coordinator = _make_coordinator(mock_genai)
        result = coordinator.classify_intent(sample_query)

        assert result == agent_name
        mock_model.generate_content.assert_called_once_with(sample_query)

    def test_classify_intent_strips_whitespace_from_gemini_response(self, patch_genai):
        """Extra whitespace / newlines in Gemini output should be stripped."""
        mock_genai, mock_model = patch_genai

        mock_response = MagicMock()
        mock_response.text = "  DesignAgent\n"
        mock_model.generate_content.return_value = mock_response

        coordinator = _make_coordinator(mock_genai)
        result = coordinator.classify_intent("Suggest colour palettes for a lehenga")

        assert result == "DesignAgent"

    def test_classify_intent_raises_unknown_intent_error(self, patch_genai):
        """If Gemini returns an unrecognised name, UnknownIntentError must be raised."""
        from agents.coordinator_agent import UnknownIntentError

        mock_genai, mock_model = patch_genai

        mock_response = MagicMock()
        mock_response.text = "UnknownAgent"
        mock_model.generate_content.return_value = mock_response

        coordinator = _make_coordinator(mock_genai)
        with pytest.raises(UnknownIntentError):
            coordinator.classify_intent("Tell me a joke")

    def test_classify_intent_raises_api_error_on_gemini_exception(self, patch_genai):
        """If the Gemini SDK raises, CoordinatorAgentAPIError should propagate."""
        from agents.coordinator_agent import CoordinatorAgentAPIError

        mock_genai, mock_model = patch_genai
        mock_model.generate_content.side_effect = RuntimeError("network timeout")

        coordinator = _make_coordinator(mock_genai)
        with pytest.raises(CoordinatorAgentAPIError, match="network timeout"):
            coordinator.classify_intent("How much did I earn?")

    def test_classify_intent_raises_value_error_on_empty_query(self, patch_genai):
        """An empty query string must raise ValueError immediately."""
        mock_genai, _ = patch_genai
        coordinator = _make_coordinator(mock_genai)

        with pytest.raises(ValueError, match="non-empty"):
            coordinator.classify_intent("")

    def test_classify_intent_raises_value_error_on_whitespace_query(self, patch_genai):
        """A whitespace-only query must raise ValueError."""
        mock_genai, _ = patch_genai
        coordinator = _make_coordinator(mock_genai)

        with pytest.raises(ValueError):
            coordinator.classify_intent("   ")


# ---------------------------------------------------------------------------
# 3. route_request — happy paths & edge cases
# ---------------------------------------------------------------------------

class TestRouteRequest:
    """Tests for the route_request() method."""

    @pytest.mark.parametrize("agent_name", [
        "OrderAgent",
        "MeasurementAgent",
        "CostAgent",
        "ReminderAgent",
        "ProfitAgent",
        "DesignAgent",
    ])
    def test_route_request_calls_process_query_when_available(
        self, patch_genai, agent_name
    ):
        """If the target agent exposes process_query, it must be invoked."""
        mock_genai, _ = patch_genai

        mock_agent = MagicMock()
        mock_agent.process_query.return_value = {"data": "sample_response"}

        coordinator = _make_coordinator(mock_genai, {agent_name: mock_agent})
        result = coordinator.route_request(agent_name, "some query")

        mock_agent.process_query.assert_called_once_with("some query")
        assert result["routed_to"] == agent_name
        assert result["status"] == "success"
        assert result["response"] == {"data": "sample_response"}
        assert result["error"] is None

    def test_route_request_fallback_when_process_query_absent(self, patch_genai):
        """If the agent has no process_query method, a fallback string is returned."""
        mock_genai, _ = patch_genai

        # Create a mock without the process_query attribute
        mock_agent = MagicMock(spec=[])  # empty spec → no attributes
        coordinator = _make_coordinator(mock_genai, {"DesignAgent": mock_agent})
        result = coordinator.route_request("DesignAgent", "any query")

        assert result["status"] == "success"
        assert "DesignAgent" in result["response"]

    def test_route_request_captures_agent_exception_in_result(self, patch_genai):
        """Exceptions from the sub-agent must be captured and returned as status=error."""
        mock_genai, _ = patch_genai

        mock_agent = MagicMock()
        mock_agent.process_query.side_effect = ValueError("invalid data")

        coordinator = _make_coordinator(mock_genai, {"CostAgent": mock_agent})
        result = coordinator.route_request("CostAgent", "generate invoice for order 001")

        assert result["status"] == "error"
        assert "invalid data" in result["error"]

    def test_route_request_raises_value_error_on_unsupported_agent(self, patch_genai):
        """Passing an unknown agent name to route_request must raise ValueError."""
        mock_genai, _ = patch_genai
        coordinator = _make_coordinator(mock_genai)

        with pytest.raises(ValueError, match="Unsupported agent"):
            coordinator.route_request("WeatherAgent", "what is the weather?")

    def test_route_request_result_contains_original_query(self, patch_genai):
        """The returned dict must always include the original query string."""
        mock_genai, _ = patch_genai

        mock_agent = MagicMock()
        mock_agent.process_query.return_value = "done"

        coordinator = _make_coordinator(mock_genai, {"ProfitAgent": mock_agent})
        query = "What is this month's net profit?"
        result = coordinator.route_request("ProfitAgent", query)

        assert result["query"] == query


# ---------------------------------------------------------------------------
# 4. process_user_query — end-to-end pipeline
# ---------------------------------------------------------------------------

class TestProcessUserQuery:
    """Tests for the process_user_query() end-to-end method."""

    @pytest.mark.parametrize("gemini_agent, query", [
        ("MeasurementAgent", "Show Lakshmi's measurements"),
        ("CostAgent",        "Estimate the cost for a silk bridal blouse"),
        ("DesignAgent",      "Suggest blouse designs for a wedding"),
        ("ProfitAgent",      "How much profit did I make this month?"),
        ("ReminderAgent",    "Any pending reminders for today?"),
        ("OrderAgent",       "List all orders placed this week"),
    ])
    def test_process_user_query_happy_path(self, patch_genai, gemini_agent, query):
        """
        Full pipeline: Gemini returns agent name → routing succeeds →
        result dict is returned with status='success'.
        """
        mock_genai, mock_model = patch_genai

        # Gemini classifies intent as gemini_agent
        mock_response = MagicMock()
        mock_response.text = gemini_agent
        mock_model.generate_content.return_value = mock_response

        # Inject a mock for the target agent
        mock_agent = MagicMock()
        mock_agent.process_query.return_value = "mocked agent response"

        coordinator = _make_coordinator(mock_genai, {gemini_agent: mock_agent})
        result = coordinator.process_user_query(query)

        assert result["routed_to"] == gemini_agent
        assert result["query"] == query
        assert result["status"] == "success"
        assert result["response"] == "mocked agent response"
        assert result["error"] is None

    def test_process_user_query_unknown_intent_returns_unknown_intent_status(
        self, patch_genai
    ):
        """If Gemini returns an unrecognised label, status should be 'unknown_intent'."""
        mock_genai, mock_model = patch_genai

        mock_response = MagicMock()
        mock_response.text = "UnknownAgent"
        mock_model.generate_content.return_value = mock_response

        coordinator = _make_coordinator(mock_genai)
        result = coordinator.process_user_query("Play music please")

        assert result["status"] == "unknown_intent"
        assert result["routed_to"] is None
        assert result["error"] is not None

    def test_process_user_query_api_error_returns_error_status(self, patch_genai):
        """If the Gemini API call fails, status should be 'error'."""
        mock_genai, mock_model = patch_genai
        mock_model.generate_content.side_effect = Exception("503 service unavailable")

        coordinator = _make_coordinator(mock_genai)
        result = coordinator.process_user_query("How much profit did I make?")

        assert result["status"] == "error"
        assert result["routed_to"] is None
        assert "503" in result["error"]

    def test_process_user_query_empty_string_returns_error(self, patch_genai):
        """An empty query must return status='error' without calling Gemini."""
        mock_genai, mock_model = patch_genai
        coordinator = _make_coordinator(mock_genai)

        result = coordinator.process_user_query("")

        assert result["status"] == "error"
        mock_model.generate_content.assert_not_called()

    def test_process_user_query_whitespace_only_returns_error(self, patch_genai):
        """A whitespace-only query must return status='error'."""
        mock_genai, _ = patch_genai
        coordinator = _make_coordinator(mock_genai)

        result = coordinator.process_user_query("   \t\n")

        assert result["status"] == "error"

    def test_process_user_query_result_keys(self, patch_genai):
        """The result dict must always contain the expected keys."""
        mock_genai, mock_model = patch_genai

        mock_response = MagicMock()
        mock_response.text = "OrderAgent"
        mock_model.generate_content.return_value = mock_response

        mock_agent = MagicMock()
        mock_agent.process_query.return_value = []

        coordinator = _make_coordinator(mock_genai, {"OrderAgent": mock_agent})
        result = coordinator.process_user_query("List all orders")

        required_keys = {"query", "routed_to", "response", "status", "error"}
        assert required_keys.issubset(result.keys())


# ---------------------------------------------------------------------------
# 5. Constants and supported agents
# ---------------------------------------------------------------------------

class TestSupportedAgents:
    """Tests for the SUPPORTED_AGENTS constant."""

    def test_all_six_agents_are_supported(self):
        """Exactly the six required agent names must be in SUPPORTED_AGENTS."""
        from agents.coordinator_agent import SUPPORTED_AGENTS

        expected = {
            "OrderAgent",
            "MeasurementAgent",
            "CostAgent",
            "ReminderAgent",
            "ProfitAgent",
            "DesignAgent",
        }
        assert expected == SUPPORTED_AGENTS
