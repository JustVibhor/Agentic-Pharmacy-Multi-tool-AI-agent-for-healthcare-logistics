"""
Medicine Matching Service
=========================
Implements the 3-step matching strategy from ARCHITECTURE.md:

  Step 1: Normalize input (lowercase, strip, remove specials)
  Step 2: Alias table lookup
  Step 3: RapidFuzz trigram similarity
      > 90%  → auto select
      70-90% → show top 3 suggestions
      < 70%  → not found, ask for clarification
"""
import re
import logging
from typing import Optional

from rapidfuzz import fuzz, process
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.medicine import Medicine
from app.models.medicine_alias import MedicineAlias
from app.schemas.medicine import MedicineMatchResult, MedicineRead

logger = logging.getLogger(__name__)

_AUTO_THRESHOLD = 90
_SUGGESTION_THRESHOLD = 70
_MAX_SUGGESTIONS = 3


def normalize(text: str) -> str:
    """Lowercase, strip whitespace, remove special characters."""
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9 ]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


async def match_medicine(db: AsyncSession, user_input: str) -> MedicineMatchResult:
    """
    Match a user-supplied medicine name against the database.

    Returns a MedicineMatchResult with status and matched/suggestions.
    """
    normalized = normalize(user_input)
    logger.debug("Matching medicine: %r → normalized %r", user_input, normalized)

    # ── Step 2: Alias lookup ──────────────────────────────────────────────────
    alias_result = await db.execute(
        select(MedicineAlias)
        .where(MedicineAlias.alias == normalized)
        .limit(1)
    )
    alias = alias_result.scalar_one_or_none()
    if alias:
        med_result = await db.execute(
            select(Medicine).where(Medicine.id == alias.medicine_id)
        )
        medicine = med_result.scalar_one_or_none()
        if medicine:
            logger.info("Alias match: %r → %s", normalized, medicine.name)
            return MedicineMatchResult(
                status="exact",
                matched=MedicineRead.model_validate(medicine),
                input_text=user_input,
            )

    # ── Step 3: Fuzzy matching ────────────────────────────────────────────────
    all_meds_result = await db.execute(select(Medicine))
    all_meds: list[Medicine] = all_meds_result.scalars().all()

    if not all_meds:
        return MedicineMatchResult(status="not_found", input_text=user_input)

    name_to_med: dict[str, Medicine] = {normalize(m.name): m for m in all_meds}
    choices = list(name_to_med.keys())

    # Use token_set_ratio to handle word-order variations
    results = process.extract(
        normalized,
        choices,
        scorer=fuzz.token_set_ratio,
        limit=_MAX_SUGGESTIONS,
    )

    if not results:
        return MedicineMatchResult(status="not_found", input_text=user_input)

    best_match_name, best_score, _ = results[0]
    logger.debug("Best fuzzy match: %r score=%s", best_match_name, best_score)

    if best_score >= _AUTO_THRESHOLD:
        med = name_to_med[best_match_name]
        return MedicineMatchResult(
            status="auto",
            matched=MedicineRead.model_validate(med),
            input_text=user_input,
        )

    if best_score >= _SUGGESTION_THRESHOLD:
        suggestions = [
            MedicineRead.model_validate(name_to_med[name])
            for name, score, _ in results
            if score >= _SUGGESTION_THRESHOLD
        ]
        return MedicineMatchResult(
            status="suggestions",
            suggestions=suggestions,
            input_text=user_input,
        )

    return MedicineMatchResult(status="not_found", input_text=user_input)


async def get_medicine_by_id(db: AsyncSession, medicine_id) -> Optional[Medicine]:
    result = await db.execute(select(Medicine).where(Medicine.id == medicine_id))
    return result.scalar_one_or_none()
