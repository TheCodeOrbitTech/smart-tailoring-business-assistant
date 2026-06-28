"""
Design Agent module for AI-powered fashion and tailoring recommendations.

Uses the Google Gemini API to provide intelligent, context-aware suggestions
for a tailoring business assistant, covering:
  - Blouse designs
  - Dress styles
  - Fabric recommendations
  - Color combinations
  - Festival, wedding, and casual outfit ideas

API key is loaded securely from the .env file using python-dotenv.
The Gemini API key is NEVER hardcoded.
"""

import os
import sys
import logging
from typing import Optional

import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file
if not any(m in sys.modules for m in ["unittest", "pytest"]):
    load_dotenv()

# Setup module-level logger
logger = logging.getLogger("smart-tailoring-assistant.design-agent")


# ---------------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------------

class DesignAgentError(RuntimeError):
    """Base exception raised for general Design Agent failures."""
    pass


class DesignAgentAPIError(DesignAgentError):
    """Exception raised when the Gemini API call fails."""
    pass


class DesignAgentConfigError(DesignAgentError):
    """Exception raised when the agent is misconfigured (e.g., missing API key)."""
    pass


# ---------------------------------------------------------------------------
# Design Context Dataclass
# ---------------------------------------------------------------------------

class DesignContext:
    """
    Encapsulates optional context that guides Gemini's recommendations.

    Attributes:
        occasion   : The occasion (e.g., 'wedding', 'festival', 'casual', 'formal').
        body_type  : Customer body type description (e.g., 'petite', 'plus-size', 'hourglass').
        preference : Any customer style preferences (e.g., 'minimal', 'embroidered', 'modern').
        budget     : Budget tier hint (e.g., 'low', 'mid', 'high').
        region     : Cultural or regional context (e.g., 'South Indian', 'North Indian', 'Western').
    """

    VALID_OCCASIONS = {"wedding", "festival", "casual", "formal", "party", "office"}
    VALID_BUDGET_TIERS = {"low", "mid", "high"}

    def __init__(
        self,
        occasion: Optional[str] = None,
        body_type: Optional[str] = None,
        preference: Optional[str] = None,
        budget: Optional[str] = None,
        region: Optional[str] = None,
    ):
        """
        Initialise a DesignContext instance.

        Args:
            occasion  : Target occasion for the outfit.
            body_type : Customer's body type description.
            preference: Style preferences of the customer.
            budget    : Budget tier (low / mid / high).
            region    : Cultural or regional context.
        """
        self.occasion = occasion.lower().strip() if occasion else None
        self.body_type = body_type.strip() if body_type else None
        self.preference = preference.strip() if preference else None
        self.budget = budget.lower().strip() if budget else None
        self.region = region.strip() if region else None

    def to_prompt_fragment(self) -> str:
        """
        Converts the context into a natural-language fragment to append to prompts.

        Returns:
            A formatted string ready to be injected into a Gemini prompt.
        """
        parts = []
        if self.occasion:
            parts.append(f"Occasion: {self.occasion}")
        if self.body_type:
            parts.append(f"Body type: {self.body_type}")
        if self.preference:
            parts.append(f"Style preference: {self.preference}")
        if self.budget:
            parts.append(f"Budget tier: {self.budget}")
        if self.region:
            parts.append(f"Regional context: {self.region}")
        if not parts:
            return ""
        return "Customer context:\n" + "\n".join(f"  - {p}" for p in parts)

    def __repr__(self) -> str:
        return (
            f"DesignContext(occasion={self.occasion!r}, body_type={self.body_type!r}, "
            f"preference={self.preference!r}, budget={self.budget!r}, region={self.region!r})"
        )


# ---------------------------------------------------------------------------
# Design Agent
# ---------------------------------------------------------------------------

class DesignAgent:
    """
    AI-powered design recommendation agent for a tailoring business.

    Leverages the Google Gemini generative AI model to provide intelligent,
    personalised recommendations for:
      - Blouse designs (necklines, sleeves, embellishments)
      - Dress styles (silhouettes, cuts, draping)
      - Fabric types (weave, weight, care, sourcing)
      - Colour combinations (palette, contrast, season)
      - Complete outfit ideas (blouse + saree / lehenga / kurta combos)

    Usage:
        agent = DesignAgent()
        result = agent.suggest_blouse_design(context=DesignContext(occasion="wedding"))
        print(result)

    The GEMINI_API_KEY must be present in the .env file (or environment).
    """

    # Default Gemini model to use
    DEFAULT_MODEL = "gemini-2.5-flash"

    # System instruction that grounds the model in the tailoring domain
    SYSTEM_INSTRUCTION = (
        "You are an expert fashion designer and textile consultant specialising in "
        "Indian and fusion tailoring. You assist tailors and their customers with "
        "personalised design recommendations. Your suggestions are practical, "
        "culturally aware, and account for the customer's body type, occasion, "
        "budget, and regional preferences. Always present recommendations in clear, "
        "numbered or bulleted lists. Be concise but thorough."
    )

    def __init__(self, model_name: Optional[str] = None):
        """
        Initialise the DesignAgent, configuring the Gemini SDK.

        Args:
            model_name: Override the default Gemini model name if needed.

        Raises:
            DesignAgentConfigError: If GEMINI_API_KEY is missing from the environment.
        """
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise DesignAgentConfigError(
                "GEMINI_API_KEY is not set. "
                "Please add it to your .env file or environment variables."
            )

        # Configure the Gemini SDK with the loaded API key
        genai.configure(api_key=api_key)

        self._model_name = model_name or self.DEFAULT_MODEL
        self._model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction=self.SYSTEM_INSTRUCTION,
        )

        logger.info("DesignAgent initialised with model '%s'.", self._model_name)

    # ------------------------------------------------------------------
    # Private helper
    # ------------------------------------------------------------------

    def _generate(self, prompt: str) -> str:
        """
        Internal helper that calls the Gemini API and returns the text response.

        Args:
            prompt: The full prompt string to send to the model.

        Returns:
            The text content of the model's response.

        Raises:
            DesignAgentAPIError: If the Gemini API call fails for any reason.
        """
        logger.debug("Sending prompt to Gemini:\n%s", prompt)
        try:
            response = self._model.generate_content(prompt)
            text = response.text.strip()
            logger.debug("Received response from Gemini (%d chars).", len(text))
            return text
        except Exception as exc:
            logger.error("Gemini API call failed: %s", exc, exc_info=True)
            raise DesignAgentAPIError(
                f"Failed to get a response from Gemini API: {exc}"
            ) from exc

    def _build_prompt(self, core: str, context: Optional[DesignContext]) -> str:
        """
        Combines the core prompt with an optional DesignContext fragment.

        Args:
            core   : The primary question or instruction for the model.
            context: Optional DesignContext to personalise the recommendation.

        Returns:
            A fully assembled prompt string.
        """
        if context:
            ctx_fragment = context.to_prompt_fragment()
            if ctx_fragment:
                return f"{core}\n\n{ctx_fragment}"
        return core

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def suggest_blouse_design(
        self,
        context: Optional[DesignContext] = None,
    ) -> str:
        """
        Suggest blouse designs suitable for a tailoring customer.

        Recommendations cover neckline styles, sleeve types (full, three-quarter,
        sleeveless, puffed), back design (open-back, high-back), embellishments
        (embroidery, mirror work, lace), and fit guidelines.

        Args:
            context: Optional DesignContext with occasion, body type, etc.

        Returns:
            A formatted string with blouse design recommendations.

        Raises:
            DesignAgentAPIError: If the underlying API call fails.
        """
        core = (
            "Suggest 5 creative and trendy blouse designs for a tailoring customer. "
            "For each design, include:\n"
            "  1. Neckline style (e.g., boat neck, sweetheart, mandarin collar)\n"
            "  2. Sleeve type and length\n"
            "  3. Back design detail\n"
            "  4. Embellishment or embroidery recommendation\n"
            "  5. Best fabric pairing for this blouse style\n"
            "Tailor your suggestions based on the customer context provided."
        )
        prompt = self._build_prompt(core, context)
        logger.info("Generating blouse design suggestions.")
        return self._generate(prompt)

    def suggest_dress_style(
        self,
        context: Optional[DesignContext] = None,
    ) -> str:
        """
        Recommend dress styles appropriate for a tailoring customer.

        Covers silhouettes (A-line, bodycon, empire, wrap), kurta cuts,
        salwar styles, lehenga varieties, and saree draping techniques.

        Args:
            context: Optional DesignContext with occasion, body type, etc.

        Returns:
            A formatted string with dress style recommendations.

        Raises:
            DesignAgentAPIError: If the underlying API call fails.
        """
        core = (
            "Recommend 5 dress styles for a tailoring customer. "
            "For each style, describe:\n"
            "  1. Silhouette or cut name\n"
            "  2. Key design features (pleats, yoke, flare, etc.)\n"
            "  3. Ideal occasion\n"
            "  4. Body type this style flatters most\n"
            "  5. Suggested fabric and length\n"
            "Include a mix of traditional Indian styles and modern fusion looks."
        )
        prompt = self._build_prompt(core, context)
        logger.info("Generating dress style suggestions.")
        return self._generate(prompt)

    def suggest_fabric(
        self,
        context: Optional[DesignContext] = None,
    ) -> str:
        """
        Recommend fabrics suited to the customer's needs.

        Covers weave type (cotton, silk, georgette, chiffon, linen, velvet),
        weight, seasonal suitability, care instructions, and approximate
        cost per metre.

        Args:
            context: Optional DesignContext with occasion, budget, etc.

        Returns:
            A formatted string with fabric recommendations.

        Raises:
            DesignAgentAPIError: If the underlying API call fails.
        """
        core = (
            "Recommend 5 fabric options for a tailoring customer. "
            "For each fabric, provide:\n"
            "  1. Fabric name and weave type\n"
            "  2. Texture and drape characteristics\n"
            "  3. Best season or climate\n"
            "  4. Ideal garment type (blouse, saree, kurta, etc.)\n"
            "  5. Care instructions and approximate price range per metre (INR)\n"
            "Include both traditional and contemporary fabric options."
        )
        prompt = self._build_prompt(core, context)
        logger.info("Generating fabric suggestions.")
        return self._generate(prompt)

    def suggest_color_combinations(
        self,
        context: Optional[DesignContext] = None,
    ) -> str:
        """
        Suggest harmonious colour combinations for outfits.

        Recommendations consider complementary colours, contrast, seasonal
        palettes, skin-tone flattery, and cultural colour significance.

        Args:
            context: Optional DesignContext with occasion, region, etc.

        Returns:
            A formatted string with colour combination recommendations.

        Raises:
            DesignAgentAPIError: If the underlying API call fails.
        """
        core = (
            "Suggest 5 beautiful colour combinations for tailored outfits. "
            "For each combination, describe:\n"
            "  1. Primary colour (garment body)\n"
            "  2. Accent / contrast colour (borders, blouse, dupatta)\n"
            "  3. Embellishment colour (thread, sequins, lace)\n"
            "  4. Skin-tone recommendation (fair / medium / dusky / all tones)\n"
            "  5. Cultural or seasonal significance of the palette\n"
            "Include both vibrant and subtle palette options."
        )
        prompt = self._build_prompt(core, context)
        logger.info("Generating colour combination suggestions.")
        return self._generate(prompt)

    def suggest_outfit_ideas(
        self,
        occasion: str = "casual",
        context: Optional[DesignContext] = None,
    ) -> str:
        """
        Suggest complete outfit ideas for a specific occasion.

        Covers festival outfits (Diwali, Navratri, Eid, Onam), wedding
        guest and bridal outfits, and everyday casual wear combinations.

        Args:
            occasion: Target occasion string. Supported values include
                      'festival', 'wedding', 'casual', 'formal', 'party'.
                      Defaults to 'casual'.
            context : Optional DesignContext to further personalise suggestions.

        Returns:
            A formatted string with complete outfit recommendations.

        Raises:
            ValueError          : If the occasion string is empty or invalid type.
            DesignAgentAPIError : If the underlying API call fails.
        """
        if not isinstance(occasion, str) or not occasion.strip():
            raise ValueError("'occasion' must be a non-empty string.")
        occasion = occasion.strip().lower()

        core = (
            f"Suggest 5 complete outfit ideas for a {occasion} occasion. "
            "For each outfit, specify:\n"
            "  1. Garment type (saree, lehenga, kurta-pant, salwar-kameez, etc.)\n"
            "  2. Fabric and colour recommendation\n"
            "  3. Blouse or top style\n"
            "  4. Accessories (jewellery, footwear, bag)\n"
            "  5. Hair and makeup style hint\n"
            "Make the suggestions suitable for the tailoring business to execute."
        )
        prompt = self._build_prompt(core, context)
        logger.info("Generating outfit ideas for occasion: '%s'.", occasion)
        return self._generate(prompt)

    def generate_complete_design_recommendation(
        self,
        context: Optional[DesignContext] = None,
    ) -> dict:
        """
        Generate a comprehensive, all-in-one design recommendation package.

        Calls all individual suggestion methods and combines their outputs
        into a single structured dictionary. Useful for generating a full
        consultation report for a customer.

        Args:
            context: Optional DesignContext to personalise all recommendations.

        Returns:
            A dictionary with keys:
              - 'blouse_design'        : Blouse design suggestions.
              - 'dress_style'          : Dress style recommendations.
              - 'fabric'               : Fabric recommendations.
              - 'color_combinations'   : Colour palette suggestions.
              - 'outfit_ideas'         : Complete outfit ideas (occasion derived
                                         from context, defaulting to 'casual').
              - 'errors'               : List of any errors encountered per section.

        Note:
            Errors in individual sections are captured and logged rather than
            raised, so a partial recommendation can still be returned.
        """
        logger.info("Generating complete design recommendation package.")

        # Determine occasion from context, defaulting to casual
        occasion = "casual"
        if context and context.occasion:
            occasion = context.occasion

        results: dict = {
            "blouse_design": None,
            "dress_style": None,
            "fabric": None,
            "color_combinations": None,
            "outfit_ideas": None,
            "errors": [],
        }

        # --- Blouse Design ---
        try:
            results["blouse_design"] = self.suggest_blouse_design(context=context)
        except DesignAgentAPIError as exc:
            logger.error("Blouse design section failed: %s", exc)
            results["errors"].append({"section": "blouse_design", "error": str(exc)})

        # --- Dress Style ---
        try:
            results["dress_style"] = self.suggest_dress_style(context=context)
        except DesignAgentAPIError as exc:
            logger.error("Dress style section failed: %s", exc)
            results["errors"].append({"section": "dress_style", "error": str(exc)})

        # --- Fabric ---
        try:
            results["fabric"] = self.suggest_fabric(context=context)
        except DesignAgentAPIError as exc:
            logger.error("Fabric section failed: %s", exc)
            results["errors"].append({"section": "fabric", "error": str(exc)})

        # --- Colour Combinations ---
        try:
            results["color_combinations"] = self.suggest_color_combinations(context=context)
        except DesignAgentAPIError as exc:
            logger.error("Colour combinations section failed: %s", exc)
            results["errors"].append({"section": "color_combinations", "error": str(exc)})

        # --- Outfit Ideas ---
        try:
            results["outfit_ideas"] = self.suggest_outfit_ideas(
                occasion=occasion, context=context
            )
        except (DesignAgentAPIError, ValueError) as exc:
            logger.error("Outfit ideas section failed: %s", exc)
            results["errors"].append({"section": "outfit_ideas", "error": str(exc)})

        logger.info(
            "Complete design recommendation generated. Errors: %d.", len(results["errors"])
        )
        return results
