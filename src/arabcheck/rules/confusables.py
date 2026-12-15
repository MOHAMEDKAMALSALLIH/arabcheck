"""Report selected Greek and Cyrillic lookalikes in Latin-like tokens."""

import re
from bisect import bisect_right
from typing import Dict, List

from .base import BaseRule
from .locations import line_start_offsets


_LOOKALIKES = {
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M",
    "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X",
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "у": "y", "х": "x", "і": "i", "ј": "j",
    "Α": "A", "Β": "B", "Ε": "E", "Η": "H", "Ι": "I",
    "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P",
    "Τ": "T", "Χ": "X", "ο": "o",
}
_TOKEN = re.compile(r"\w+")
_LATIN_LETTER = re.compile(r"[A-Za-z]")


class ConfusablesRule(BaseRule):
    """Flag lookalikes when they occur alongside ASCII Latin letters."""

    name = "confusables"
    description = "يرصد محارف سيريليّة ويونانيّة تشبه حروفاً لاتينية داخل الكلمة نفسها."

    def check(self, text: str) -> List[Dict]:
        issues = []
        line_starts = line_start_offsets(text)
        for token in _TOKEN.finditer(text):
            word = token.group()
            if not _LATIN_LETTER.search(word):
                continue
            if any(not char.isascii() and char not in _LOOKALIKES for char in word):
                continue
            for index, char in enumerate(word):
                looks_like = _LOOKALIKES.get(char)
                if looks_like is None:
                    continue
                offset = token.start() + index
                line = bisect_right(line_starts, offset)
                issues.append({
                    "rule": self.name,
                    "type": self.name,
                    "severity": self.severity,
                    "character": char,
                    "codepoint": f"U+{ord(char):04X}",
                    "looks_like": looks_like,
                    "location": {
                        "line": line,
                        "column": offset - line_starts[line - 1] + 1,
                        "offset": offset,
                    },
                    "message": f"المحرف «{char}» يشبه الحرف اللاتيني «{looks_like}». راجع الكلمة.",
                })
        return issues
