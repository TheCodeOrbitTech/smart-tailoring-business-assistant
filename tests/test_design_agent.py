"""
Comprehensive unit tests for agents/design_agent.py.

All Gemini API calls are mocked using unittest.mock so tests run offline
and without a real API key.  Tests cover:
  - DesignAgent initialisation (success and failure cases)
  - DesignContext construction and prompt fragment generation
  - Individual suggestion methods (success and API error paths)
  - suggest_outfit_ideas() validation (empty / non-string occasion)
  - generate_complete_design_recommendation() happy path and partial failure
  - _generate() exception wrapping
"""

import os
import unittest
from unittest.mock import MagicMock, patch, PropertyMock

# ---------------------------------------------------------------------------
# Patch genai.configure and genai.GenerativeModel BEFORE importing DesignAgent
# so that no real Gemini SDK initialisation happens.
# ---------------------------------------------------------------------------
import google.generativeai as genai  # noqa: F401 – imported to enable patching


class _FakeResponse:
    """Minimal stand-in for a Gemini GenerateContentResponse."""

    def __init__(self, text: str):
        self._text = text

    @property
    def text(self) -> str:
        return self._text


# ---------------------------------------------------------------------------
# Test: DesignContext
# ---------------------------------------------------------------------------

class TestDesignContext(unittest.TestCase):
    """Tests for the DesignContext helper class."""

    def setUp(self):
        # Import here so genai patches applied in other tests don't interfere
        from agents.design_agent import DesignContext
        self.DesignContext = DesignContext

    def test_empty_context_returns_empty_fragment(self):
        """An empty DesignContext should produce an empty prompt fragment."""
        ctx = self.DesignContext()
        self.assertEqual(ctx.to_prompt_fragment(), "")

    def test_full_context_contains_all_fields(self):
        """All provided fields should appear in the prompt fragment."""
        ctx = self.DesignContext(
            occasion="Wedding",
            body_type="Hourglass",
            preference="Embroidered",
            budget="High",
            region="South Indian",
        )
        fragment = ctx.to_prompt_fragment()
        self.assertIn("wedding", fragment.lower())
        self.assertIn("hourglass", fragment.lower())
        self.assertIn("embroidered", fragment.lower())
        self.assertIn("high", fragment.lower())
        self.assertIn("south indian", fragment.lower())

    def test_partial_context_only_includes_set_fields(self):
        """Only fields that are set should appear in the fragment."""
        ctx = self.DesignContext(occasion="Festival")
        fragment = ctx.to_prompt_fragment()
        self.assertIn("festival", fragment.lower())
        self.assertNotIn("body type", fragment.lower())
        self.assertNotIn("budget", fragment.lower())

    def test_whitespace_is_stripped(self):
        """Leading/trailing whitespace in field values should be stripped."""
        ctx = self.DesignContext(occasion="  Casual  ", body_type="  Petite  ")
        self.assertEqual(ctx.occasion, "casual")
        self.assertEqual(ctx.body_type, "Petite")

    def test_repr_includes_all_fields(self):
        """__repr__ should include all attribute names."""
        ctx = self.DesignContext(occasion="party")
        r = repr(ctx)
        self.assertIn("occasion", r)
        self.assertIn("body_type", r)
        self.assertIn("preference", r)
        self.assertIn("budget", r)
        self.assertIn("region", r)


# ---------------------------------------------------------------------------
# Test: DesignAgent initialisation
# ---------------------------------------------------------------------------

class TestDesignAgentInit(unittest.TestCase):
    """Tests for DesignAgent.__init__()."""

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-abc"})
    @patch("agents.design_agent.genai.GenerativeModel")
    @patch("agents.design_agent.genai.configure")
    def test_init_success(self, mock_configure, mock_model_cls):
        """Agent should initialise without error when GEMINI_API_KEY is set."""
        from agents.design_agent import DesignAgent
        agent = DesignAgent()
        mock_configure.assert_called_once_with(api_key="test-key-abc")
        self.assertIsNotNone(agent)

    @patch.dict(os.environ, {}, clear=True)  # ensure GEMINI_API_KEY is absent
    def test_init_raises_config_error_without_api_key(self):
        """DesignAgentConfigError should be raised when the API key is missing."""
        # Remove GEMINI_API_KEY if inherited from parent env
        os.environ.pop("GEMINI_API_KEY", None)
        from agents.design_agent import DesignAgentConfigError
        # Re-import to ensure env is read fresh
        import importlib
        import agents.design_agent as da_module
        importlib.reload(da_module)
        with self.assertRaises(da_module.DesignAgentConfigError):
            da_module.DesignAgent()

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-xyz"})
    @patch("agents.design_agent.genai.GenerativeModel")
    @patch("agents.design_agent.genai.configure")
    def test_custom_model_name_is_used(self, mock_configure, mock_model_cls):
        """A custom model name override should be passed to GenerativeModel."""
        from agents.design_agent import DesignAgent
        agent = DesignAgent(model_name="gemini-1.5-pro")
        call_kwargs = mock_model_cls.call_args
        self.assertEqual(call_kwargs.kwargs.get("model_name") or call_kwargs.args[0],
                         "gemini-1.5-pro")


# ---------------------------------------------------------------------------
# Helper: build a patched DesignAgent
# ---------------------------------------------------------------------------

def _make_agent(mock_model_instance=None):
    """
    Return a DesignAgent with all Gemini SDK calls mocked.

    Args:
        mock_model_instance: Optional pre-built MagicMock to use as the model.

    Returns:
        Tuple (DesignAgent, mock_model_instance).
    """
    if mock_model_instance is None:
        mock_model_instance = MagicMock()

    with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), \
         patch("agents.design_agent.genai.configure"), \
         patch("agents.design_agent.genai.GenerativeModel", return_value=mock_model_instance):
        from agents.design_agent import DesignAgent
        agent = DesignAgent()
    return agent, mock_model_instance


# ---------------------------------------------------------------------------
# Test: _generate helper
# ---------------------------------------------------------------------------

class TestDesignAgentGenerate(unittest.TestCase):
    """Tests for DesignAgent._generate()."""

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        from agents.design_agent import DesignAgentAPIError
        self.DesignAgentAPIError = DesignAgentAPIError

    def test_generate_returns_stripped_text(self):
        """_generate should return stripped response text."""
        self.mock_model.generate_content.return_value = _FakeResponse("  Hello World  ")
        result = self.agent._generate("some prompt")
        self.assertEqual(result, "Hello World")

    def test_generate_wraps_exception_in_api_error(self):
        """Any exception from generate_content should be re-raised as DesignAgentAPIError."""
        self.mock_model.generate_content.side_effect = RuntimeError("network error")
        with self.assertRaises(self.DesignAgentAPIError) as ctx:
            self.agent._generate("some prompt")
        self.assertIn("network error", str(ctx.exception))


# ---------------------------------------------------------------------------
# Test: suggest_blouse_design()
# ---------------------------------------------------------------------------

class TestSuggestBlouseDesign(unittest.TestCase):
    """Tests for DesignAgent.suggest_blouse_design()."""

    FAKE_RESPONSE = (
        "1. Sweetheart neckline blouse with puffed sleeves...\n"
        "2. Mandarin collar blouse with full sleeves..."
    )

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        self.mock_model.generate_content.return_value = _FakeResponse(self.FAKE_RESPONSE)
        from agents.design_agent import DesignAgentAPIError
        self.DesignAgentAPIError = DesignAgentAPIError

    def test_returns_string(self):
        """suggest_blouse_design() should return a non-empty string."""
        result = self.agent.suggest_blouse_design()
        self.assertIsInstance(result, str)
        self.assertTrue(len(result) > 0)

    def test_calls_generate_content(self):
        """The underlying Gemini model should be called exactly once."""
        self.agent.suggest_blouse_design()
        self.mock_model.generate_content.assert_called_once()

    def test_context_injected_into_prompt(self):
        """When a DesignContext is provided, its fields should appear in the prompt."""
        from agents.design_agent import DesignContext
        ctx = DesignContext(occasion="wedding", body_type="petite")
        self.agent.suggest_blouse_design(context=ctx)
        call_args = self.mock_model.generate_content.call_args
        prompt_used = call_args.args[0] if call_args.args else call_args.kwargs.get("contents", "")
        self.assertIn("wedding", prompt_used.lower())
        self.assertIn("petite", prompt_used.lower())

    def test_api_error_propagates(self):
        """DesignAgentAPIError should propagate on Gemini failure."""
        self.mock_model.generate_content.side_effect = Exception("timeout")
        with self.assertRaises(self.DesignAgentAPIError):
            self.agent.suggest_blouse_design()


# ---------------------------------------------------------------------------
# Test: suggest_dress_style()
# ---------------------------------------------------------------------------

class TestSuggestDressStyle(unittest.TestCase):
    """Tests for DesignAgent.suggest_dress_style()."""

    FAKE_RESPONSE = "1. A-line kurta with yoke...\n2. Anarkali with empire waist..."

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        self.mock_model.generate_content.return_value = _FakeResponse(self.FAKE_RESPONSE)
        from agents.design_agent import DesignAgentAPIError
        self.DesignAgentAPIError = DesignAgentAPIError

    def test_returns_string(self):
        result = self.agent.suggest_dress_style()
        self.assertIsInstance(result, str)
        self.assertTrue(len(result) > 0)

    def test_calls_generate_content_once(self):
        self.agent.suggest_dress_style()
        self.mock_model.generate_content.assert_called_once()

    def test_api_error_propagates(self):
        self.mock_model.generate_content.side_effect = Exception("server error")
        with self.assertRaises(self.DesignAgentAPIError):
            self.agent.suggest_dress_style()


# ---------------------------------------------------------------------------
# Test: suggest_fabric()
# ---------------------------------------------------------------------------

class TestSuggestFabric(unittest.TestCase):
    """Tests for DesignAgent.suggest_fabric()."""

    FAKE_RESPONSE = "1. Banarasi silk – rich drape, ideal for weddings...\n2. Cotton voile..."

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        self.mock_model.generate_content.return_value = _FakeResponse(self.FAKE_RESPONSE)
        from agents.design_agent import DesignAgentAPIError
        self.DesignAgentAPIError = DesignAgentAPIError

    def test_returns_string(self):
        result = self.agent.suggest_fabric()
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)

    def test_budget_context_included_in_prompt(self):
        from agents.design_agent import DesignContext
        ctx = DesignContext(budget="high")
        self.agent.suggest_fabric(context=ctx)
        prompt = self.mock_model.generate_content.call_args.args[0]
        self.assertIn("high", prompt.lower())

    def test_api_error_propagates(self):
        self.mock_model.generate_content.side_effect = Exception("quota exceeded")
        with self.assertRaises(self.DesignAgentAPIError):
            self.agent.suggest_fabric()


# ---------------------------------------------------------------------------
# Test: suggest_color_combinations()
# ---------------------------------------------------------------------------

class TestSuggestColorCombinations(unittest.TestCase):
    """Tests for DesignAgent.suggest_color_combinations()."""

    FAKE_RESPONSE = (
        "1. Emerald green + gold – suitable for all skin tones...\n"
        "2. Rose pink + ivory – delicate and feminine..."
    )

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        self.mock_model.generate_content.return_value = _FakeResponse(self.FAKE_RESPONSE)
        from agents.design_agent import DesignAgentAPIError
        self.DesignAgentAPIError = DesignAgentAPIError

    def test_returns_string(self):
        result = self.agent.suggest_color_combinations()
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)

    def test_region_context_included(self):
        from agents.design_agent import DesignContext
        ctx = DesignContext(region="Rajasthani")
        self.agent.suggest_color_combinations(context=ctx)
        prompt = self.mock_model.generate_content.call_args.args[0]
        self.assertIn("rajasthani", prompt.lower())

    def test_api_error_propagates(self):
        self.mock_model.generate_content.side_effect = Exception("api error")
        with self.assertRaises(self.DesignAgentAPIError):
            self.agent.suggest_color_combinations()


# ---------------------------------------------------------------------------
# Test: suggest_outfit_ideas()
# ---------------------------------------------------------------------------

class TestSuggestOutfitIdeas(unittest.TestCase):
    """Tests for DesignAgent.suggest_outfit_ideas()."""

    FAKE_RESPONSE = "1. Silk lehenga with embroidered blouse for Diwali..."

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        self.mock_model.generate_content.return_value = _FakeResponse(self.FAKE_RESPONSE)
        from agents.design_agent import DesignAgentAPIError
        self.DesignAgentAPIError = DesignAgentAPIError

    def test_festival_occasion(self):
        """Festival occasion should appear in the generated prompt."""
        self.agent.suggest_outfit_ideas(occasion="festival")
        prompt = self.mock_model.generate_content.call_args.args[0]
        self.assertIn("festival", prompt.lower())

    def test_wedding_occasion(self):
        """Wedding occasion should appear in the generated prompt."""
        self.agent.suggest_outfit_ideas(occasion="Wedding")
        prompt = self.mock_model.generate_content.call_args.args[0]
        self.assertIn("wedding", prompt.lower())

    def test_casual_occasion_default(self):
        """Default occasion 'casual' should appear in the prompt."""
        self.agent.suggest_outfit_ideas()
        prompt = self.mock_model.generate_content.call_args.args[0]
        self.assertIn("casual", prompt.lower())

    def test_empty_occasion_raises_value_error(self):
        """An empty occasion string should raise ValueError."""
        with self.assertRaises(ValueError):
            self.agent.suggest_outfit_ideas(occasion="")

    def test_whitespace_only_occasion_raises_value_error(self):
        """A whitespace-only occasion string should raise ValueError."""
        with self.assertRaises(ValueError):
            self.agent.suggest_outfit_ideas(occasion="   ")

    def test_api_error_propagates(self):
        self.mock_model.generate_content.side_effect = Exception("connection refused")
        with self.assertRaises(self.DesignAgentAPIError):
            self.agent.suggest_outfit_ideas(occasion="casual")

    def test_returns_string(self):
        result = self.agent.suggest_outfit_ideas(occasion="party")
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)


# ---------------------------------------------------------------------------
# Test: generate_complete_design_recommendation()
# ---------------------------------------------------------------------------

class TestGenerateCompleteDesignRecommendation(unittest.TestCase):
    """Tests for DesignAgent.generate_complete_design_recommendation()."""

    FAKE_RESPONSE = "Sample AI-generated fashion recommendation."

    def setUp(self):
        self.agent, self.mock_model = _make_agent()
        self.mock_model.generate_content.return_value = _FakeResponse(self.FAKE_RESPONSE)

    def test_returns_dict_with_all_keys(self):
        """Result should be a dict containing all expected section keys."""
        result = self.agent.generate_complete_design_recommendation()
        expected_keys = {
            "blouse_design",
            "dress_style",
            "fabric",
            "color_combinations",
            "outfit_ideas",
            "errors",
        }
        self.assertEqual(set(result.keys()), expected_keys)

    def test_all_sections_populated_on_success(self):
        """All content sections should be non-None strings on success."""
        result = self.agent.generate_complete_design_recommendation()
        for key in ("blouse_design", "dress_style", "fabric", "color_combinations", "outfit_ideas"):
            self.assertIsNotNone(result[key], f"Section '{key}' should not be None")
            self.assertIsInstance(result[key], str)

    def test_no_errors_on_success(self):
        """The errors list should be empty when all API calls succeed."""
        result = self.agent.generate_complete_design_recommendation()
        self.assertEqual(result["errors"], [])

    def test_occasion_derived_from_context(self):
        """Occasion from context should be used in the outfit ideas prompt."""
        from agents.design_agent import DesignContext
        ctx = DesignContext(occasion="festival")
        self.agent.generate_complete_design_recommendation(context=ctx)
        # Find the call that included 'festival'
        found = False
        for call in self.mock_model.generate_content.call_args_list:
            prompt = call.args[0] if call.args else ""
            if "festival" in prompt.lower():
                found = True
                break
        self.assertTrue(found, "Festival should appear in at least one API call.")

    def test_partial_result_on_api_failure(self):
        """If one API call fails, remaining sections should still be attempted."""
        from agents.design_agent import DesignAgentAPIError

        call_count = {"n": 0}

        def selective_failure(prompt):
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise Exception("simulated failure on first call")
            return _FakeResponse(self.FAKE_RESPONSE)

        self.mock_model.generate_content.side_effect = selective_failure
        result = self.agent.generate_complete_design_recommendation()

        # Exactly one error recorded
        self.assertEqual(len(result["errors"]), 1)
        # At least one other section should have succeeded
        succeeded = [
            k for k in ("blouse_design", "dress_style", "fabric", "color_combinations", "outfit_ideas")
            if result[k] is not None
        ]
        self.assertGreater(len(succeeded), 0)

    def test_all_sections_fail_gracefully(self):
        """All sections failing should fill errors list without raising exceptions."""
        self.mock_model.generate_content.side_effect = Exception("total outage")
        result = self.agent.generate_complete_design_recommendation()
        self.assertEqual(len(result["errors"]), 5)
        for key in ("blouse_design", "dress_style", "fabric", "color_combinations", "outfit_ideas"):
            self.assertIsNone(result[key])


# ---------------------------------------------------------------------------
# Test: Package export
# ---------------------------------------------------------------------------

class TestPackageExport(unittest.TestCase):
    """Verify that DesignAgent is exported from the agents package."""

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    @patch("agents.design_agent.genai.GenerativeModel")
    @patch("agents.design_agent.genai.configure")
    def test_design_agent_importable_from_agents(self, mock_configure, mock_model_cls):
        """DesignAgent should be importable directly from the agents package."""
        from agents import DesignAgent  # noqa: F401
        self.assertTrue(callable(DesignAgent))

    def test_design_context_importable_from_design_agent(self):
        """DesignContext should be importable from agents.design_agent."""
        from agents.design_agent import DesignContext  # noqa: F401
        self.assertTrue(callable(DesignContext))

    def test_exceptions_importable_from_design_agent(self):
        """Custom exceptions should be importable from agents.design_agent."""
        from agents.design_agent import (  # noqa: F401
            DesignAgentError,
            DesignAgentAPIError,
            DesignAgentConfigError,
        )


if __name__ == "__main__":
    unittest.main()
