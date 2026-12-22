"""Detect spacing issues around Arabic punctuation."""

import re
import unicodedata
from bisect import bisect_right
from typing import Dict, List

from .base import BaseRule
from .locations import line_start_offsets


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
                # Skip trailing diacritics without changing source offsets.
                left = offset - 1
                while left >= 0 and unicodedata.category(text[left]).startswith("M"):
                    left -= 1
                if left < 0 or not text[left].isalpha() or not text[offset + 1:offset + 2].isalpha():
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
