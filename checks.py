import re
from collections import Counter
from difflib import SequenceMatcher

PROTECTED = re.compile(
    r'https?://[^\s<>"“”]*[^\s<>"“”.,;:!?)]|[\w.+-]+@[\w.-]+\.\w+|'
    r'"[^"]+"|“[^”]+”|\x60[^\x60]+\x60'
)
QUANTITY = re.compile(
    r"[-+−]?(?:[$£€])?\d+(?:[.,]\d+)*(?:%|\s?(?:kg|mg|km|ms|GB|MB|miles?|hours?|"
    r"minutes?|seconds?|(?:working |business )?days?|weeks?|months?|years?)\b)?", re.I
)
EQUIVALENTS = (
    (r"\b(?:a |the )?lack of\b", "without"),
    (r"\bfrequently\b", "often"),
    (r"\b(?:particularly|in particular)\b", "especially"),
    (r"\b(?:is|are) able to\b", "can"),
    (r"\b(?:has|have) the ability to\b", "can"),
    (r"\bin the event that\b", "if"),
    (r"\bwith the exception of\b", "except for"),
    (r"\bunable to\b", "not able to"),
    (r"\bno more than\b", "up to"),
    (r"\bno fewer than\b", "at least"),
)
CONTRACTIONS = (
    (r"\b(?:cannot|can't)\b", "can not"),
    (r"\bwon't\b", "will not"),
    (r"n't\b", " not"),
    (r"'ll\b", " will"),
    (r"'re\b", " are"),
    (r"'ve\b", " have"),
    (r"\bit's\b", "it is"),
)
QUALIFIER = re.compile(
    r"\b(?:not|never|unless|only|up to|at least|at most|may|might|must|if|except|"
    r"without|can|could|should|will|approximately|more than|less than|within|"
    r"often|sometimes|rarely|always|generally|usually|typically|likely|especially)\b"
)


SIMPLE_LIST = re.compile(
    r"\b([a-z][\w-]*(?:,\s+[a-z][\w-]*)+),?\s+(?:and|or)\s+([a-z][\w-]*)\b", re.I
)


def list_terms(text):
    """Keep short enumerations intact without freezing whole coordinated clauses."""
    terms = []
    for match in SIMPLE_LIST.finditer(text):
        items, last = match.groups()
        terms.extend(re.split(r",\s+", items))
        # In 'tea, coffee, and other drinks', 'other' isn't an item.
        if last.lower() not in {"a", "an", "the", "other", "more", "some", "any", "even", "many"}:
            terms.append(last)
    return terms


def expanded(text):
    text = " ".join(text.casefold().replace("’", "'").split())
    for pattern, replacement in CONTRACTIONS:
        text = re.sub(pattern, replacement, text)
    return text


def qualifiers(text):
    text = expanded(text)
    for pattern, replacement in EQUIVALENTS:
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"\b(?:could not|was not able to|were not able to)\b", "not", text)
    return Counter(QUALIFIER.findall(text))


def words(text):
    return re.findall(r"\w+", expanded(text))


def change_ratio(source, candidate):
    before, after = words(source), words(candidate)
    return 1 - SequenceMatcher(None, before, after, autojunk=False).ratio()


def risk(source, candidate):
    if not candidate or "\n" in candidate or re.match(
        r"^(?:here(?:'s| is) (?:a|the|your) |(?:rewritten|revised|output|rewrite)(?: text)?:|[{\[])", candidate, re.I
    ):
        return "Return just the rewritten sentence"
    if QUANTITY.findall(source) != QUANTITY.findall(candidate):
        return "Number, order or unit changed"
    if Counter(PROTECTED.findall(source)) != Counter(PROTECTED.findall(candidate)):
        return "Link, address or quotation changed"
    missing = [term for term in list_terms(source) if not re.search(rf"\b{re.escape(term)}\b", candidate, re.I)]
    if missing:
        return "Keep these list items verbatim: " + ", ".join(missing)
    required, actual = qualifiers(source), qualifiers(candidate)
    if required != actual:
        details = []
        if required - actual:
            details.append("missing " + ", ".join((required - actual).elements()))
        if actual - required:
            details.append("added " + ", ".join((actual - required).elements()))
        return "Condition or qualifier changed: " + "; ".join(details)
    for actor, action, recipient in re.findall(
        r"\b([A-Z][a-z]+) (paid|hired|called|thanked|visited|helped|emailed) ([A-Z][a-z]+)\b",
        source,
    ):
        if f"{recipient} {action} {actor}" in candidate:
            return "Keep who did what to whom unchanged"
    # A passive temporal clause does not establish who performed the second action.
    for marker in re.findall(r"\b(before|after|once|until) (?:it|they|he|she) (?:was|were|is|are) \w+", source, re.I):
        if not re.search(rf"\b{marker}\b[^.!?]{{0,60}}\b(?:was|were|is|are|being|been)\b", candidate, re.I):
            return "Keep the unnamed actor unspecified"
    for actor in re.findall(r"\bthe (team|client|manager|supplier|company|author|researchers)\b", source, re.I):
        if not re.search(rf"\b{actor}\b", candidate, re.I):
            return "Keep the named participants explicit"
    names = re.findall(r"(?<=[a-z,] )\b[A-Z][A-Za-z]{1,}\b|\b[A-Z]{2,}\b", source)
    if any(not re.search(rf"\b{name}\b", candidate) for name in names):
        return "Keep names and acronyms unchanged"
    before, after = words(source), words(candidate)
    if len(after) > len(before) * 1.35 + 3 or (len(before) >= 8 and len(after) < len(before) * .42):
        return "Possible added or missing details"
    if before == after or "".join(before) == "".join(after):
        return "No meaningful wording change"
    return None
