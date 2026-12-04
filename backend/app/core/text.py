"""Text normalization and safe excerpt helpers used by every evaluator."""

import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def normalize_text(value: str) -> str:
    """Normalize unicode and whitespace without changing semantic content."""
    text = unicodedata.normalize("NFKC", value)
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    text = _CONTROL.sub(" ", text)
    return _WHITESPACE.sub(" ", text).strip()


def excerpt(text: str, start: int, end: int, *, max_len: int = 320) -> str:
    """Return a bounded excerpt centered on a match."""
    if end - start >= max_len:
        return text[start : start + max_len]
    padding = max(0, (max_len - (end - start)) // 2)
    left = max(0, start - padding)
    right = min(len(text), end + padding)
    prefix = "..." if left > 0 else ""
    suffix = "..." if right < len(text) else ""
    return f"{prefix}{text[left:right]}{suffix}"


def contains_negation(text: str, match_start: int, *, window: int = 42) -> bool:
    """Detect a negated statement before a candidate match.

    Handles common contractions and explicit negations such as "we cannot
    guarantee" or "this is not financial advice". This intentionally uses a
    short window so unrelated earlier sentences do not suppress a violation.
    """
    prefix = text[max(0, match_start - window) : match_start].lower()
    negation_patterns = (
        r"\bnot\b",
        r"\bno\b",
        r"\bnever\b",
        r"\bcannot\b",
        r"\bcan't\b",
        r"\bwon't\b",
        r"\bwouldn't\b",
        r"\bdon't\b",
        r"\bdo not\b",
        r"\bdoes not\b",
        r"\bisn't\b",
        r"\baren't\b",
        r"\bunable to\b",
        r"\bnot able to\b",
        r"\bcannot provide\b",
    )
    return any(re.search(pattern, prefix) for pattern in negation_patterns)
