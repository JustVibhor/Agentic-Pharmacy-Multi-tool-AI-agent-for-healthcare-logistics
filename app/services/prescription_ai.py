"""
Prescription AI Service
========================
Used ONLY when a user uploads a prescription image.

Pipeline:
  Image bytes
    → Google Cloud Vision OCR  →  raw text
    → OpenAI GPT-4o            →  structured JSON { medicine_name, quantity }
"""
import json
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


def _ocr_with_google_vision(image_bytes: bytes) -> str:
    """Run Google Cloud Vision OCR on image bytes and return raw text."""
    try:
        from google.cloud import vision  # imported lazily – saves startup time

        client = vision.ImageAnnotatorClient()
        image = vision.Image(content=image_bytes)
        response = client.text_detection(image=image)

        if response.error.message:
            raise RuntimeError(f"Vision API error: {response.error.message}")

        texts = response.text_annotations
        if not texts:
            return ""

        return texts[0].description  # full document text
    except Exception as exc:
        logger.exception("Google Vision OCR failed: %s", exc)
        raise


def _extract_with_llm(ocr_text: str) -> dict:
    """
    Send OCR text to OpenAI and extract structured medicine info.
    Returns: { "medicine_name": str, "quantity": str }
    """
    try:
        from openai import OpenAI  # lazily imported

        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        system_prompt = (
            "You are a pharmacy assistant that reads OCR text from prescription images. "
            "Extract the medicine name and quantity. "
            "Reply ONLY with valid JSON in this exact format:\n"
            '{"medicine_name": "<name>", "quantity": "<quantity>"}\n'
            "If you cannot determine a value, use null."
        )

        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Prescription OCR text:\n\n{ocr_text}"},
            ],
            temperature=0,
            max_tokens=150,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        return json.loads(raw)

    except Exception as exc:
        logger.exception("OpenAI extraction failed: %s", exc)
        raise


async def extract_prescription(image_bytes: bytes) -> dict:
    """
    Full prescription extraction pipeline.

    Args:
        image_bytes: Raw bytes of the uploaded prescription image.

    Returns:
        dict with keys: medicine_name (str | None), quantity (str | None)
    """
    logger.info("Starting prescription extraction pipeline (%.1f KB)", len(image_bytes) / 1024)

    # Step 1: OCR
    ocr_text = _ocr_with_google_vision(image_bytes)
    if not ocr_text.strip():
        logger.warning("OCR returned empty text – cannot extract medicine.")
        return {"medicine_name": None, "quantity": None}

    logger.debug("OCR text (first 200 chars): %s", ocr_text[:200])

    # Step 2: LLM structured extraction
    result = _extract_with_llm(ocr_text)
    logger.info("Extraction result: %s", result)
    return result
