"""Vietnamese spelling / grammar correction.

Interface contract (keep stable):
    def correct(text: str) -> str

The correction is performed by a hosted language model, called server-side via
config.CORRECTION_* . The provider is an implementation detail: the client only
ever sees /api/spell on this origin, and responses carry corrected text only.
If no key is configured or the call fails, we fall back to returning the input
unchanged so the app keeps working.
"""

from __future__ import annotations

import logging

import httpx

import config

logger = logging.getLogger(__name__)

# Instructions kept terse and output-only so the model returns just the fix.
_SYSTEM_PROMPT = (
    "Bạn là công cụ sửa lỗi chính tả và ngữ pháp tiếng Việt. "
    "Hãy sửa lỗi chính tả, thiếu dấu, dấu câu, viết hoa và lỗi OCR trong văn bản "
    "người dùng cung cấp, giữ nguyên ý nghĩa và thuật ngữ. "
    "Chỉ trả về văn bản đã sửa, không thêm giải thích, không thêm dấu ngoặc kép."
)


def correct(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return text
    if not config.CORRECTION_API_KEY:
        logger.warning("correction: no API key configured; returning text unchanged")
        return text
    try:
        return _remote_correct(stripped)
    except Exception:  # network/timeouts/quota — degrade gracefully, never 500
        logger.exception("correction: request failed; returning text unchanged")
        return text


def _remote_correct(text: str) -> str:
    resp = httpx.post(
        f"{config.CORRECTION_API_BASE}/chat/completions",
        headers={"Authorization": f"Bearer {config.CORRECTION_API_KEY}"},
        json={
            "model": config.CORRECTION_MODEL,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        },
        timeout=config.CORRECTION_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    corrected = data["choices"][0]["message"]["content"].strip()
    return corrected or text
