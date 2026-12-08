"""Detect extra spaces before Arabic punctuation."""

import re
from bisect import bisect_right
from typing import Dict, List

from .base import BaseRule
from .locations import line_start_offsets


class PunctuationSpacingRule(BaseRule):
    """Flag ordinary spaces between text and punctuation on the same line."""

    name = "punctuation_spacing"
    description = "يرصد المسافات قبل علامات الترقيم العربية للمراجعة."

    _SPACE_BEFORE_MARK = re.compile(r"(?<=\S) +(?=[،؛؟])")

    def check(self, text: str) -> List[Dict]:
        issues = []
        line_starts = line_start_offsets(text)
        for match in self._SPACE_BEFORE_MARK.finditer(text):
            offset = match.start()
            line_number = bisect_right(line_starts, offset)
            mark = text[match.end()]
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
                "message": f"مسافة زائدة قبل علامة الترقيم «{mark}». راجع حذفها.",
            })
        return issues
