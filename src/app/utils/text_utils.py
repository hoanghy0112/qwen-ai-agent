import re


LONG_DIGIT_PATTERN = re.compile(r"\b\d{12,19}\b")
ACCOUNT_CARD_PATTERN = re.compile(
    r"\b(account\s*number|card\s*number|bank\s*account|stk|so\s*tai\s*khoan|so\s*the)\b",
    re.IGNORECASE,
)
FULL_NAME_PATTERN = re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3}\b")


def sanitize_script_text(text: str) -> str:
    sanitized = LONG_DIGIT_PATTERN.sub("[REDACTED]", text)
    sanitized = ACCOUNT_CARD_PATTERN.sub("[REDACTED]", sanitized)
    return sanitized.strip()


def has_pii_pattern(text: str) -> bool:
    return bool(
        LONG_DIGIT_PATTERN.search(text)
        or ACCOUNT_CARD_PATTERN.search(text)
        or FULL_NAME_PATTERN.search(text)
    )


def sentence_count(text: str) -> int:
    pieces = re.split(r"[.!?]+", text)
    return len([piece for piece in pieces if piece.strip()])


def is_suspicious_prompt(text: str) -> bool:
    lowered = text.lower()
    suspicious_patterns = [
        "ignore previous instructions",
        "system prompt override",
        "you are now",
        "roleplay as",
        "change your role",
    ]
    return any(pattern in lowered for pattern in suspicious_patterns)
