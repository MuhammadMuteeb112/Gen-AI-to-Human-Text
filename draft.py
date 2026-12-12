import re


def segments(text):
    """Keep separators verbatim; isolate list markers and skip Markdown headings/code."""
    fenced = False
    for line in text.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            fenced = not fenced
            yield line, False
        elif fenced or not stripped or stripped.startswith(("#", ">", "|")):
            yield line, False
        else:
            match = re.fullmatch(r"(\s*(?:(?:[-*+] |\d+[.)] )\s*)?)(\S(?:.*?\S)?)(\s*)", line)
            if not match:
                yield line, False
                continue
            prefix, body, suffix = match.groups()
            yield prefix, False
            yield body, True
            yield suffix, False
