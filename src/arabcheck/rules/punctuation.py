"""Detect spacing issues around Arabic punctuation."""

import re
import unicodedata
from bisect import bisect_right
from typing import Dict, List

from .base import BaseRule
from .locations import line_start_offsets


def _has_letter(text: str, index: int, step: int) -> bool:
    """Look past tatweel and attached marks without changing source offsets."""
    # A combining mark cannot start the following word.
    allow_marks = step < 0
    while 0 <= index < len(text):
        char = text[index]
        if char == "\u0640":  # Tatweel is alphabetic in Unicode.
            allow_marks = True
        elif not (allow_marks and unicodedata.category(char).startswith("M")):
            return char.isalpha()
        index += step
    return False


class PunctuationSpacingRule(BaseRule):
    """Flag extra spaces before punctuation and missing spaces between words."""

    name = "punctuation_spacing"
    description = "يرصد مشكلات المسافات حول علامات الترقيم العربية للمراجعة."

    _SPACING = re.compile(r"(?<=\S) +(?=[،؛؟])|[،؛]")

    def check(self, text: str) -> List[Dict]:
        issues = []
        line_starts = line_start_offsets(text)
        for match in self._SPACING.finditer(text):
            offset = match.start()
            if text[offset] == " ":
                mark = text[match.end()]
                message = f"مسافة زائدة قبل علامة الترقيم «{mark}». راجع حذفها."
            else:
                if not (_has_letter(text, offset - 1, -1) and _has_letter(text, offset + 1, 1)):
                    continue
                mark = text[offset]
                message = f"مسافة مفقودة بعد علامة الترقيم «{mark}». راجع إضافتها."

            line_number = bisect_right(line_starts, offset)
            issues.append({
                "rule": self.name,
                "type": self.name,
                "severity": self.severity,
                "punctuation": mark,
                "location": {
                    "line": line_number,
                    "column": offset - line_starts[line_number - 1] + 1,
                    "offset": offset,
                },
                "message": message,
            })
        return issues
