from dataclasses import dataclass

@dataclass
class Transformation:
    name: str
    input_type: str
    output_type: str
    example: str
    failure_modes: str

TRANSFORMS = [
    Transformation("split_full_name", "TEXT", "TEXT,TEXT", "Amit Sharma -> (Amit, Sharma)", "single-token names"),
    Transformation("parse_date", "TEXT", "DATE", "14/02/1998 -> 1998-02-14", "invalid formats"),
    Transformation("money_text_to_real", "TEXT", "REAL", "₹1,200.50 -> 1200.50", "currency junk"),
    Transformation("phone_to_e164", "TEXT", "TEXT", "+91-987... -> +91987...", "missing digits"),
]
