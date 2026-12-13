import re

BOUNDARY = re.compile(r"^\s*(?:#{1,6}\s|>|\||[-*+]\s|\d+[.)]\s|\x60{3,}|~{3,})")
FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})")


def segments(text):
    """Group ordinary wrapped lines; retain original text for safe fallback."""
    lines = text.splitlines(keepends=True)
    position = 0
    fence = ""
    while position < len(lines):
        line = lines[position]
        marker = FENCE.match(line)
        if fence:
            yield line, False
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*", line):
                fence = ""
            position += 1
            continue
        if marker:
            fence = marker.group(1)
            yield line, False
            position += 1
            continue
        if not line.strip() or line.lstrip().startswith(("#", ">", "|")) or line.startswith(("    ", "\t")):
            yield line, False
            position += 1
            continue
        block = line
        position += 1
        # List items remain separate. Ordinary soft-wrapped lines form a paragraph.
        if not BOUNDARY.match(line):
            while position < len(lines) and lines[position].strip() and not BOUNDARY.match(lines[position]) and not lines[position].startswith(("    ", "\t")):
                block += lines[position]
                position += 1
        match = re.fullmatch(r"(\s*(?:(?:[-*+] |\d+[.)] )\s*)?)(\S(?:.*?\S)?)(\s*)", block, re.S)
        if match:
            prefix, body, suffix = match.groups()
            yield prefix, False
            yield body, True
            yield suffix, False
        else:
            yield block, False
