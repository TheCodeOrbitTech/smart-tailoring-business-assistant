"""
Measurement Parser Skill.
Extracts standard clothing measurement details from user conversations.

Supports patterns like:
  - "Chest 40 inches"        (label followed immediately by number)
  - "Waist of 34"            (label + 'of' + number)
  - "Chest: 40.5"            (label + colon + number)
  - "Sleeve is 25 inches"    (label + 'is' + number)
"""

import re


def parse_measurements(text: str) -> dict:
    """
    Parses a string of text to extract tailoring dimensions.

    Uses regex patterns to find measurement labels followed by numeric values,
    handling connectors like 'of', 'is', ':' between the label and number.

    Args:
        text: Free-form natural language text describing measurements.

    Returns:
        Dictionary mapping measurement label (lowercase) to float value.

    Example:
        >>> parse_measurements("Chest of 40.5 inches, Waist 34, Sleeve is 25")
        {'chest': 40.5, 'waist': 34.0, 'sleeve': 25.0}
    """
    measurements = {}

    # Target measurement labels to search for
    targets = ["chest", "waist", "sleeve", "length", "shoulder", "hip", "neck", "bust"]

    for target in targets:
        # Pattern: label, optional connector ('of', 'is', ':'), then a float/int number
        pattern = rf"\b{target}\b[\s:]*(?:of|is)?\s*([\d]+(?:\.[\d]+)?)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                measurements[target] = float(match.group(1))
            except ValueError:
                pass

    return measurements
