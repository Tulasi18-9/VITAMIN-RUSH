import unicodedata
from typing import Annotated

from pydantic import AfterValidator


def clean_text(value: str) -> str:
    """Collapses spaces and rejects control characters, which PostgreSQL text cannot always hold."""
    if any(unicodedata.category(char) in ("Cc", "Cs") for char in value):
        raise ValueError("contains characters that are not allowed")
    return " ".join(value.split())


CleanText = Annotated[str, AfterValidator(clean_text)]
