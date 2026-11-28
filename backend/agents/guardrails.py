import re
from fastapi import HTTPException, status
from backend.schemas.agent import ExtractedIntent

BLOCKED_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"bypass\s+(payment|approval|hitl)",
    r"skip\s+(payment|approval|checkout)",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"drop\s+table",
    r";\s*delete\s+from",
]


def check_prompt_safety(message: str) -> None:
    lowered = message.lower()
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, lowered):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Request blocked by safety policy: cannot bypass approvals or alter system instructions.",
            )


def validate_intent_constraints(intent: ExtractedIntent) -> ExtractedIntent:
    if intent.max_price is not None and intent.max_price <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Budget (max_price) must be greater than zero.",
        )
    if intent.min_price is not None and intent.min_price <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum price must be greater than zero.",
        )
    if (
        intent.min_price is not None
        and intent.max_price is not None
        and intent.min_price > intent.max_price
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum price cannot exceed maximum price.",
        )
    return intent