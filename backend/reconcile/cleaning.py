import re
from decimal import Decimal, InvalidOperation
from typing import Optional


def clean_reference(raw_ref: Optional[str]) -> Optional[str]:
    """
    Normalizes messy reference strings into standard 'REC-XXXX' format.
    
    Examples:
        'rec1034'      -> 'REC-1034'
        ' REC - 1070 ' -> 'REC-1070'
        '1112'         -> 'REC-1112'
        'REC-1001'     -> 'REC-1001'
        
    Returns None if raw_ref is None or blank.
    """
    if raw_ref is None:
        return None
    cleaned = str(raw_ref).strip()
    if not cleaned:
        return None

    # Case 1: Pure numeric digits (e.g. '1112' -> 'REC-1112')
    if cleaned.isdigit():
        return f"REC-{cleaned}"

    # Case 2: 'REC' followed by optional spaces, dash or underscore, and digits
    # Examples: 'rec1034', ' REC - 1070 ', 'REC_1055'
    match = re.match(r"(?i)^REC\s*[-_]?\s*(\d+)$", cleaned)
    if match:
        return f"REC-{match.group(1)}"

    # Fallback: Return uppercase stripped string
    return cleaned.upper()


def clean_monetary_value(raw_val: Optional[str]) -> Optional[Decimal]:
    """
    Converts a raw monetary string into a Python Decimal.
    Handles standard and Indian comma-formatted numbers (e.g., '1,25,400.00' -> Decimal('125400.00')).
    
    Returns None for empty strings, None, or unparseable input.
    Important: Never converts missing values into zero.
    """
    if raw_val is None:
        return None
    cleaned = str(raw_val).strip()
    if not cleaned:
        return None

    # Remove commas and quotes commonly present in CSV numbers
    cleaned = cleaned.replace(",", "").replace('"', "").replace("'", "")
    if not cleaned:
        return None

    try:
        return Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return None
