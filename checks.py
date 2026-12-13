import re
from collections import Counter

# Deliberately narrow equivalents, not a general semantic equivalence test.
EQUIVALENTS = (
    (r"\bin the event that\b", "if"),
    (r"\bin order to\b", "to"),
    (r"\bunable to\b", "not able to"),
    (r"\bno more than\b", "up to"),
    (r"\bno fewer than\b", "at least"),
    (r"\b(?:cannot|can't)\b", "can not"),
    (r"\bwon't\b", "will not"),
    (r"n't\b", " not"),
)


def qualifiers(text):
    text = text.casefold().replace("’", "'")
    for pattern, replacement in EQUIVALENTS:
        text = re.sub(pattern, replacement, text)
    return Counter(re.findall(
        r"\b(?:not|never|unless|only|up to|at least|at most|may|might|must|if|except)\b",
        text,
    ))


def risk(source, candidate):
    if not candidate or "\n" in candidate:
        return "Expected one complete passage"
    patterns = {
        "Number or unit changed": r"(?:[$£€])?\d+(?:[.,]\d+)*(?:%|\s?(?:kg|mg|km|ms)\b)?",
        "Link or quoted text changed": r'https?://[^\s]+|"[^"]+"|“[^”]+”|`[^`]+`',
    }
    for reason, pattern in patterns.items():
        if Counter(re.findall(pattern, source)) != Counter(re.findall(pattern, candidate)):
            return reason
    if qualifiers(source) != qualifiers(candidate):
        return "Condition or qualifier changed"
    return None
