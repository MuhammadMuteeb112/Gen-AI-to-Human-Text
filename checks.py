import re
from collections import Counter


def risk(source, candidate):
    if not candidate or "\n" in candidate:
        return "Expected one complete passage"
    patterns = {
        "Number or unit changed": r"(?:[$£€])?\d+(?:[.,]\d+)*(?:%|\s?(?:kg|mg|km|ms)\b)?",
        "Link or quoted text changed": r'https?://[^\s]+|"[^"]+"|“[^”]+”|`[^`]+`',
        "Condition or qualifier changed": r"\b(?:not|never|unless|only|up to|at least|at most|may|might|must|if|except)\b|n’t\b|n't\b",
    }
    for reason, pattern in patterns.items():
        if Counter(re.findall(pattern, source, re.I)) != Counter(re.findall(pattern, candidate, re.I)):
            return reason
    return None
