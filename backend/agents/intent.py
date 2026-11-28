import json
import time
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from google import genai
from google.genai import types
from google.genai.errors import APIError as GenAIAPIError
from google.genai.errors import ServerError as GenAIServerError
from pydantic import BaseModel, Field

from backend.core.config import settings
from backend.schemas.agent import ExtractedIntent


# =========================================================
# GEMINI RESPONSE SCHEMAS
# =========================================================

class SpecFilter(BaseModel):
    key: str
    value: str


class GeminiIntentSchema(BaseModel):
    category: Optional[str] = None
    max_price: Optional[float] = None
    min_price: Optional[float] = None
    brand: Optional[str] = None

    specs: List[SpecFilter] = Field(default_factory=list)
    soft_preferences: List[str] = Field(default_factory=list)

    needs_clarification: bool = False
    clarifying_question: Optional[str] = None


# =========================================================
# SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = """
You are a shopping intent extractor for an e-commerce catalog.

Supported categories:
- laptop
- smartphone
- headphones

Rules:
1. Extract ONLY constraints explicitly stated by the user.
2. Never invent or assume unspecified specifications.
3. Separate hard constraints from soft preferences.
4. Use the following common specification keys:

Laptop:
- ram_gb
- storage_gb
- storage_type
- processor
- display_inch

Smartphone:
- ram_gb
- storage_gb
- battery_mah
- display_inch

Headphones:
- anc
- battery_hours
- bluetooth
- type

5. Each specification must contain a key and a string value.
6. Use "true" or "false" for boolean specifications.
7. If the user request is too vague or does not identify a product
   category or clear item type, set needs_clarification=true.
8. When clarification is needed, provide a short, natural
   clarifying_question.
9. Otherwise, set needs_clarification=false.
"""


# =========================================================
# SPECIFICATION VALUE CONVERSION
# =========================================================

def _coerce_spec_value(raw: str) -> Any:
    """
    Convert extracted specification values into appropriate Python types.

    Examples:
        "16"       -> 16
        "512"      -> 512
        "true"     -> True
        "false"    -> False
        "SSD"      -> "SSD"
        "3.5"      -> 3.5
    """

    value = raw.strip()
    lower_value = value.lower()

    if lower_value == "true":
        return True

    if lower_value == "false":
        return False

    try:
        return int(value)
    except ValueError:
        pass

    try:
        return float(value)
    except ValueError:
        pass

    return value


# =========================================================
# GEMINI CLIENT
# =========================================================

def _get_gemini_client() -> genai.Client:
    api_key = settings.GEMINI_API_KEY.strip()

    if not api_key or api_key == "your-gemini-api-key-here":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GEMINI_API_KEY is not configured. Set it in your .env file.",
        )

    return genai.Client(api_key=api_key)


# =========================================================
# GEMINI INTENT EXTRACTION
# =========================================================

def extract_intent(user_message: str) -> ExtractedIntent:

    client = _get_gemini_client()

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=GeminiIntentSchema,
        temperature=0.0,
    )

    response = None

    # -----------------------------------------------------
    # API REQUEST WITH RETRY
    # -----------------------------------------------------

    for attempt in range(2):

        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=user_message,
                config=config,
            )

            break

        except GenAIServerError as exc:

            if attempt == 0:
                time.sleep(1.5)
                continue

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "Gemini is temporarily busy (503). "
                    "Please try again in a few seconds."
                ),
            ) from exc

        except GenAIAPIError as exc:

            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Gemini API error: {exc}",
            ) from exc

    # -----------------------------------------------------
    # PARSE GEMINI RESPONSE
    # -----------------------------------------------------

    raw_text = (response.text if response else None) or "{}"

    try:
        parsed = GeminiIntentSchema.model_validate_json(raw_text)

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini returned an invalid intent response.",
        ) from exc

    # -----------------------------------------------------
    # CONVERT SPECIFICATIONS
    # -----------------------------------------------------

    specs_dict: Dict[str, Any] = {
        item.key: _coerce_spec_value(item.value)
        for item in parsed.specs
    }

    # -----------------------------------------------------
    # RETURN NORMALIZED INTENT
    # -----------------------------------------------------

    return ExtractedIntent(
        category=parsed.category,
        max_price=parsed.max_price,
        min_price=parsed.min_price,
        brand=parsed.brand,
        specs=specs_dict,
        soft_preferences=parsed.soft_preferences,
        needs_clarification=parsed.needs_clarification,
        clarifying_question=parsed.clarifying_question,
    )