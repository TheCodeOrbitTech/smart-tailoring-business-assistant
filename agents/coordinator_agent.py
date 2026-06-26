"""
Coordinator Agent module for the Smart Tailoring Business Assistant.

This module implements the CoordinatorAgent class, which:
  - Accepts natural-language user queries.
  - Uses the Google Gemini API to classify user intent.
  - Routes the request to the appropriate specialized sub-agent.
  - Returns a structured response from the chosen agent.

Supported agents
----------------
  - OrderAgent        : Manage tailoring orders (create, view, update, delete).
  - MeasurementAgent  : Record and retrieve customer measurements.
  - CostAgent         : Estimate costs and generate invoices.
  - ReminderAgent     : Set and query order reminders.
  - ProfitAgent       : Track expenses, income, and profit reports.
  - DesignAgent       : AI-powered fashion and design recommendations.

API key management
------------------
  The GEMINI_API_KEY is loaded exclusively from the .env file via python-dotenv.
  It is NEVER hardcoded in source code.

Usage example
-------------
  from agents.coordinator_agent import CoordinatorAgent

  coordinator = CoordinatorAgent()
  result = coordinator.process_user_query("Show Lakshmi's measurements")
  print(result)
"""

import os
import json
import logging
from typing import Optional

import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from the .env file at project root
load_dotenv()

# Module-level logger
logger = logging.getLogger("smart-tailoring-assistant.coordinator-agent")


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class CoordinatorAgentError(RuntimeError):
    """Base exception for all CoordinatorAgent failures."""
    pass


class CoordinatorAgentConfigError(CoordinatorAgentError):
    """Raised when the agent is misconfigured (e.g., missing API key)."""
    pass


class CoordinatorAgentAPIError(CoordinatorAgentError):
    """Raised when the Gemini API call fails."""
    pass


class UnknownIntentError(CoordinatorAgentError):
    """Raised when Gemini cannot map the query to a known agent."""
    pass


# ---------------------------------------------------------------------------
# Constants: Supported Agent Names
# ---------------------------------------------------------------------------

# Canonical names that Gemini must produce as its intent classification output.
SUPPORTED_AGENTS = {
    "OrderAgent",
    "MeasurementAgent",
    "CostAgent",
    "ReminderAgent",
    "ProfitAgent",
    "DesignAgent",
}


# ---------------------------------------------------------------------------
# CoordinatorAgent
# ---------------------------------------------------------------------------

class CoordinatorAgent:
    """
    Orchestrates natural-language user queries by classifying intent with
    the Google Gemini API and delegating to the correct specialized agent.

    Attributes
    ----------
    _model        : The Gemini GenerativeModel used for intent classification.
    _agent_map    : Dictionary mapping agent name strings to agent instances.

    Methods
    -------
    classify_intent(query)          -> str
        Use Gemini to classify the user's intent and return the agent name.

    route_request(agent_name, query) -> dict
        Delegate the query to the identified sub-agent and return its response.

    process_user_query(query)        -> dict
        End-to-end pipeline: classify intent → route → return response.
    """

    # Gemini model used for intent classification (lightweight & fast)
    DEFAULT_MODEL = "gemini-1.5-flash"

    # System instruction that scopes Gemini strictly to intent classification
    CLASSIFIER_SYSTEM_INSTRUCTION = (
        "You are an intent classification assistant for a Smart Tailoring Business "
        "application. Given a user query, your ONLY task is to identify which "
        "specialized agent should handle it.\n\n"
        "Respond with EXACTLY ONE of the following agent names — no explanations, "
        "no punctuation, nothing else:\n"
        "  - OrderAgent\n"
        "  - MeasurementAgent\n"
        "  - CostAgent\n"
        "  - ReminderAgent\n"
        "  - ProfitAgent\n"
        "  - DesignAgent\n\n"
        "Agent responsibilities:\n"
        "  OrderAgent        : Creating, viewing, updating, or deleting tailoring orders.\n"
        "  MeasurementAgent  : Recording or retrieving customer body measurements.\n"
        "  CostAgent         : Estimating costs, generating or viewing invoices.\n"
        "  ReminderAgent     : Setting, viewing, or managing order reminders and deadlines.\n"
        "  ProfitAgent       : Tracking expenses, income, profit, and financial reports.\n"
        "  DesignAgent       : Suggesting blouse designs, fabrics, colours, or outfit ideas.\n\n"
        "If the query does not clearly match any agent, respond with: UnknownAgent"
    )

    def __init__(
        self,
        model_name: Optional[str] = None,
        order_agent=None,
        measurement_agent=None,
        cost_agent=None,
        reminder_agent=None,
        profit_agent=None,
        design_agent=None,
    ):
        """
        Initialise the CoordinatorAgent.

        Agent instances can be injected via constructor parameters (useful for
        testing with mocks). If not supplied, real agent instances are created
        on first use through lazy initialisation.

        Parameters
        ----------
        model_name        : Override the Gemini model (defaults to gemini-1.5-flash).
        order_agent       : Pre-built OrderAgent instance (optional).
        measurement_agent : Pre-built MeasurementAgent instance (optional).
        cost_agent        : Pre-built CostAgent instance (optional).
        reminder_agent    : Pre-built ReminderAgent instance (optional).
        profit_agent      : Pre-built ProfitAgent instance (optional).
        design_agent      : Pre-built DesignAgent instance (optional).

        Raises
        ------
        CoordinatorAgentConfigError
            If GEMINI_API_KEY is absent from the environment / .env file.
        """
        # ---- Validate API key ------------------------------------------------
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise CoordinatorAgentConfigError(
                "GEMINI_API_KEY is not set. "
                "Add it to your .env file or set it as an environment variable."
            )

        # ---- Configure Gemini SDK --------------------------------------------
        genai.configure(api_key=api_key)

        self._model_name = model_name or self.DEFAULT_MODEL
        self._model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction=self.CLASSIFIER_SYSTEM_INSTRUCTION,
        )
        logger.info(
            "CoordinatorAgent initialised with Gemini model '%s'.",
            self._model_name,
        )

        # ---- Store injected agent instances (may be None) -------------------
        self._injected_agents = {
            "OrderAgent": order_agent,
            "MeasurementAgent": measurement_agent,
            "CostAgent": cost_agent,
            "ReminderAgent": reminder_agent,
            "ProfitAgent": profit_agent,
            "DesignAgent": design_agent,
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_agent(self, agent_name: str):
        """
        Return an agent instance for the given agent name.

        If an instance was injected at construction time, it is returned
        directly. Otherwise, the appropriate agent class is imported lazily
        and instantiated.

        Parameters
        ----------
        agent_name : One of the SUPPORTED_AGENTS names.

        Returns
        -------
        An instance of the corresponding agent class.

        Raises
        ------
        CoordinatorAgentError
            If the agent cannot be instantiated.
        """
        # Return injected instance if available
        injected = self._injected_agents.get(agent_name)
        if injected is not None:
            return injected

        # Lazy import to avoid circular imports and heavy startup cost
        try:
            if agent_name == "OrderAgent":
                from agents.order_agent import OrderAgent
                return OrderAgent()

            elif agent_name == "MeasurementAgent":
                from agents.measurement_agent import MeasurementAgent
                return MeasurementAgent()

            elif agent_name == "CostAgent":
                from agents.cost_agent import CostAgent
                return CostAgent()

            elif agent_name == "ReminderAgent":
                from agents.reminder_agent import ReminderAgent
                return ReminderAgent()

            elif agent_name == "ProfitAgent":
                from agents.profit_agent import ProfitAgent
                return ProfitAgent()

            elif agent_name == "DesignAgent":
                from agents.design_agent import DesignAgent
                return DesignAgent()

        except Exception as exc:
            logger.error("Failed to instantiate %s: %s", agent_name, exc, exc_info=True)
            raise CoordinatorAgentError(
                f"Could not initialise {agent_name}: {exc}"
            ) from exc

        raise CoordinatorAgentError(f"Unknown agent name: {agent_name!r}")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify_intent(self, query: str) -> str:
        """
        Use the Gemini API to classify the user's intent.

        Sends the user query to Gemini with the intent-classification system
        instruction and parses the single-token response into one of the
        supported agent names.

        Parameters
        ----------
        query : Natural-language user input string.

        Returns
        -------
        str
            One of the SUPPORTED_AGENTS names, e.g. ``'MeasurementAgent'``.

        Raises
        ------
        ValueError
            If ``query`` is empty or not a string.
        CoordinatorAgentAPIError
            If the Gemini API call fails.
        UnknownIntentError
            If Gemini returns an unrecognised agent name.
        """
        if not isinstance(query, str) or not query.strip():
            raise ValueError("'query' must be a non-empty string.")

        logger.info("Classifying intent for query: %r", query)

        # Call Gemini for intent classification
        try:
            response = self._model.generate_content(query)
            raw_intent = response.text.strip()
            logger.debug("Gemini raw intent response: %r", raw_intent)
        except Exception as exc:
            logger.error("Gemini API error during classification: %s", exc, exc_info=True)
            raise CoordinatorAgentAPIError(
                f"Gemini API call failed during intent classification: {exc}"
            ) from exc

        # Validate that the returned intent is a known agent
        if raw_intent not in SUPPORTED_AGENTS:
            logger.warning(
                "Gemini returned unrecognised intent %r for query %r.",
                raw_intent,
                query,
            )
            raise UnknownIntentError(
                f"Could not determine the correct agent for your request. "
                f"Gemini returned: {raw_intent!r}"
            )

        logger.info("Intent classified as: %s", raw_intent)
        return raw_intent

    def route_request(self, agent_name: str, query: str) -> dict:
        """
        Delegate the user query to the specified sub-agent and return a response.

        The coordinator calls a generic ``process_query`` method on the target
        agent if it exists. If the agent does not expose ``process_query``,
        a descriptive fallback response is returned without raising an error.

        Parameters
        ----------
        agent_name : One of the SUPPORTED_AGENTS names.
        query      : The original natural-language user query.

        Returns
        -------
        dict with keys:
            - ``routed_to``    (str)  : The agent that handled the request.
            - ``query``        (str)  : The original user query.
            - ``response``     (any)  : The agent's response payload.
            - ``status``       (str)  : ``'success'`` or ``'error'``.
            - ``error``        (str|None) : Error message if status is ``'error'``.

        Raises
        ------
        ValueError
            If ``agent_name`` is not in SUPPORTED_AGENTS.
        CoordinatorAgentError
            If the sub-agent cannot be instantiated.
        """
        if agent_name not in SUPPORTED_AGENTS:
            raise ValueError(
                f"Unsupported agent name: {agent_name!r}. "
                f"Supported agents: {sorted(SUPPORTED_AGENTS)}"
            )

        logger.info("Routing query to %s.", agent_name)

        # Retrieve (or lazily create) the target agent
        agent = self._get_agent(agent_name)

        # Attempt to invoke a generic process_query entry-point on the agent
        response_payload = None
        status = "success"
        error_message = None

        try:
            if hasattr(agent, "process_query"):
                response_payload = agent.process_query(query)
            else:
                # Graceful fallback: acknowledge routing even without a
                # unified interface on the target agent
                response_payload = (
                    f"Request successfully routed to {agent_name}. "
                    f"Please call the appropriate method on the agent directly."
                )
                logger.warning(
                    "%s does not expose a 'process_query' method. "
                    "Returning routing acknowledgement.",
                    agent_name,
                )
        except Exception as exc:
            logger.error(
                "%s raised an exception while processing query: %s",
                agent_name,
                exc,
                exc_info=True,
            )
            status = "error"
            error_message = str(exc)

        return {
            "routed_to": agent_name,
            "query": query,
            "response": response_payload,
            "status": status,
            "error": error_message,
        }

    def process_user_query(self, query: str) -> dict:
        """
        End-to-end pipeline: classify intent → route to agent → return response.

        This is the primary public method consumers should call. It wraps
        ``classify_intent`` and ``route_request`` into a single convenient call,
        with top-level exception handling so that callers always receive a
        structured dictionary response.

        Parameters
        ----------
        query : Natural-language user input string.

        Returns
        -------
        dict with keys:
            - ``query``        (str)       : The original user query.
            - ``routed_to``    (str|None)  : Agent name, or None on failure.
            - ``response``     (any)       : The agent's response, or None on failure.
            - ``status``       (str)       : ``'success'``, ``'unknown_intent'``,
                                            or ``'error'``.
            - ``error``        (str|None)  : Error message when status != ``'success'``.

        Examples
        --------
        >>> coordinator = CoordinatorAgent()
        >>> result = coordinator.process_user_query("Show Lakshmi's measurements")
        >>> result["routed_to"]
        'MeasurementAgent'

        >>> result = coordinator.process_user_query("Suggest blouse designs for a wedding")
        >>> result["routed_to"]
        'DesignAgent'
        """
        if not isinstance(query, str) or not query.strip():
            return {
                "query": query,
                "routed_to": None,
                "response": None,
                "status": "error",
                "error": "Query must be a non-empty string.",
            }

        logger.info("Processing user query: %r", query)

        # Step 1: Classify intent via Gemini
        try:
            agent_name = self.classify_intent(query)
        except UnknownIntentError as exc:
            logger.warning("Unknown intent for query %r: %s", query, exc)
            return {
                "query": query,
                "routed_to": None,
                "response": None,
                "status": "unknown_intent",
                "error": str(exc),
            }
        except (CoordinatorAgentAPIError, ValueError) as exc:
            logger.error("Classification failed for query %r: %s", query, exc, exc_info=True)
            return {
                "query": query,
                "routed_to": None,
                "response": None,
                "status": "error",
                "error": str(exc),
            }

        # Step 2: Route to the identified agent
        try:
            result = self.route_request(agent_name, query)
        except (CoordinatorAgentError, ValueError) as exc:
            logger.error(
                "Routing to %s failed for query %r: %s", agent_name, query, exc, exc_info=True
            )
            return {
                "query": query,
                "routed_to": agent_name,
                "response": None,
                "status": "error",
                "error": str(exc),
            }

        logger.info(
            "Query %r successfully processed by %s (status=%s).",
            query,
            agent_name,
            result.get("status"),
        )
        return result
