"""Local editing alternatives for verbose English. Never rewrite inside protected spans."""

import re

from checks import PROTECTED

PHRASES = {
    "the opportunity to": "the chance to",
    "find it challenging to": "struggle to",
    "make it difficult for": "make it hard for",
    "making it difficult for": "making it hard for",
    "is primarily due to the fact that": "is mainly because",
    "in multiple locations": "in several places",
    "large volumes of": "large amounts of",
    "by leveraging": "by using",
    "by utilizing": "by using",
    "rapidly evolving": "fast-changing",
    "in today's rapidly evolving digital landscape": "in today's fast-changing digital world",
    "in the event that": "if",
    "in order to": "to",
    "due to the fact that": "because",
    "owing to the fact that": "because",
    "despite the fact that": "although",
    "at this point in time": "now",
    "at the present time": "now",
    "on a daily basis": "every day",
    "on a regular basis": "regularly",
    "in a timely manner": "promptly",
    "in the near future": "soon",
    "in the process of developing": "developing",
    "in the process of being developed": "being developed",
    "a large number of": "many",
    "a wide range of": "a variety of",
    "with the exception of": "except for",
    "for the purpose of": "for",
    "has the ability to": "can",
    "have the ability to": "can",
    "is able to": "can",
    "are able to": "can",
    "made a decision to": "decided to",
    "conducted an evaluation of": "evaluated",
    "conducted a review of": "reviewed",
    "provide an explanation of": "explain",
    "make use of": "use",
    "take into consideration": "consider",
    "is of great importance": "is very important",
    "plays a crucial role in ensuring the success of": "is crucial to the success of",
    "plays a crucial role in": "is crucial to",
    "plays a vital role in": "is vital to",
    "prior to": "before",
    "subsequent to": "after",
    "additional information": "more information",
    "require additional": "need more",
    "contact you by email": "email you",
    "we are writing to express our gratitude for": "thank you for",
    "the purpose of this document is to provide an explanation of": "this document explains",
}

WORDY = re.compile(r"\b(?:" + "|".join(map(re.escape, PHRASES)) + r")\b", re.I)
INTRO = re.compile(
    r"^(?:it is (?:important|worth|essential) to (?:note|mention) that|"
    r"we would like to inform you that|please be advised that|"
    r"it should be noted that)\s+(?=\w)", re.I
)
PASSIVE = re.compile(
    r"^(The [\w -]+?) was (reviewed|approved|checked|written|signed|prepared|inspected) "
    r"by ([A-Z][a-z]+(?: [A-Z][a-z]+)?)(?= (?:before|after|on|in)\b|[.!?]$)"
)
OPPORTUNITY = re.compile(
    r"\b(has|have) provided ([\w-]+(?: [\w-]+){0,2}) with the opportunity to\b", re.I
)
DIFFICULTY = re.compile(
    r"\b([Aa]) lack of ([\w-]+(?: [\w-]+){0,4}) (can|may|might) make it (?:difficult|hard) "
    r"for (employees|workers|teams|students|people|customers|users|organizations|businesses) to\b"
)


def simplify(text):
    def edit_span(span):
        def reframe(match):
            article, missing, modal, subject = match.groups()
            opening = "Without" if article == "A" else "without"
            return f"{opening} {missing}, {subject} {modal} struggle to"

        span = DIFFICULTY.sub(reframe, span)
        span = OPPORTUNITY.sub(r"\1 allowed \2 to", span)
        return WORDY.sub(replace, span)

    def replace(match):
        phrase = match[0]
        replacement = PHRASES.get(phrase.lower(), phrase)
        if phrase[0].isupper():
            return replacement[0].upper() + replacement[1:]
        return replacement

    def active(match):
        subject, verb, person = match.groups()
        if verb == "written":
            verb = "wrote"
        return f"{person} {verb} the {subject[4:]}"

    result = []
    position = 0
    for match in PROTECTED.finditer(text):
        result.append(edit_span(text[position:match.start()]))
        result.append(match[0])
        position = match.end()
    result.append(edit_span(text[position:]))
    edited = INTRO.sub("", "".join(result))
    edited = re.sub(r"^The implementation of (?=.{1,90} (?:has|is|will|can|may) )", "Introducing ", edited)
    edited = re.sub(r"^The use of (?=.{1,90} (?:has|is|will|can|may) )", "Using ", edited)
    if edited != text and edited:
        edited = edited[0].upper() + edited[1:]
    return PASSIVE.sub(active, edited)
