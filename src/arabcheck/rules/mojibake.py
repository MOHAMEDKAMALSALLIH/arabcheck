"""Detect common misdecodings of UTF-8 Arabic letters."""

import re
from bisect import bisect_right
from heapq import merge
from typing import Dict, List

from .base import BaseRule
from .locations import line_start_offsets


def _arabic_mojibake_pattern(codec: str) -> re.Pattern:
    """Match runs of at least two garbled basic Arabic letters."""
    pairs_by_lead = {"Ø": set(), "Ù": set()}
    for codepoint in range(0x0621, 0x064B):
        if codepoint == 0x0640:  # Tatweel is not a letter for this check.
            continue
        encoded = chr(codepoint).encode("utf-8")
        if codec == "cp1252" and encoded == b"\xd9\x81":
            # Web Windows-1252 preserves byte 0x81 as U+0081 (Arabic ف).
            # Python's cp1252 decoder treats the byte as undefined.
            garbled = "Ù\u0081"
        else:
            garbled = encoded.decode(codec)
        if len(garbled) == 2:
            pairs_by_lead[garbled[0]].add(garbled[1])

    pairs = [
        lead + "[" + re.escape("".join(sorted(trails))) + "]"
        for lead, trails in pairs_by_lead.items()
    ]
    return re.compile("(?:%s){2,}" % "|".join(pairs))


_ARABIC_MOJIBAKE = tuple(
    _arabic_mojibake_pattern(codec) for codec in ("latin-1", "cp1252")
)


class MojibakeRule(BaseRule):
    """Flag suspicious runs without decoding or changing the input."""

    name = "mojibake"
    description = "يرصد مقاطع يُحتمل أن ترميز النص العربي فيها قُرئ بطريقة خاطئة."

    def check(self, text: str) -> List[Dict]:
        issues = []
        line_starts = line_start_offsets(text)
        matches = merge(
            *(pattern.finditer(text) for pattern in _ARABIC_MOJIBAKE),
            key=lambda match: (match.start(), -match.end()),
        )
        reported_end = 0
        for match in matches:
            offset = match.start()
            # Both encodings can match the same input span. Report the span once.
            if offset < reported_end:
                continue
            reported_end = match.end()
            line = bisect_right(line_starts, offset)
            issues.append({
                "rule": self.name,
                "type": self.name,
                "severity": self.severity,
                "location": {
                    "line": line,
                    "column": offset - line_starts[line - 1] + 1,
                    "offset": offset,
                },
                "message": "مقطع يُحتمل أن ترميزه قُرئ بطريقة خاطئة. راجع ترميز المصدر.",
            })
        return issues
