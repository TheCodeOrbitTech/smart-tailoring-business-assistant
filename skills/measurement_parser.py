"""
Measurement Parser Skill.
Extracts standard clothing measurement details from user conversations.
"""

def parse_measurements(text: str) -> dict:
    """
    Parses a string of text to extract tailoring dimensions.
    Example text: 'Chest 40 inches, Waist 34 inches, Sleeve 25 inches'
    """
    # Simple regex or rule-based parser placeholder
    measurements = {}
    tokens = text.lower().replace(",", " ").split()
    
    # Very simple extraction mock
    for target in ["chest", "waist", "sleeve", "length", "shoulder"]:
        if target in tokens:
            try:
                idx = tokens.index(target)
                val = float(tokens[idx + 1])
                measurements[target] = val
            except (ValueError, IndexError):
                pass
                
    return measurements
