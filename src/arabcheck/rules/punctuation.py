"""Detect extra spaces before Arabic punctuation."""

import re
from typing import Dict, List

from .base import BaseRule


class PunctuationSpacingRule(BaseRule):
    """Flag ordinary spaces between text and punctuation on the same line."""

    name = "punctuation_spacing"
    description = "يرصد المسافات قبل علامات الترقيم العربية للمراجعة."

    _SPACE_BEFORE_MARK = re.compile(r"(?<=\S) +(?=[،؛؟])")

    def check(self, text: str) -> List[Dict]:
        issues = []
        offset = 0
        for line_number, line in enumerate(text.split("\n"), start=1):
            for match in self._SPACE_BEFORE_MARK.finditer(line):
                mark = line[match.end()]
                issues.append({
                    "rule": self.name,
                    "type": self.name,
                    "severity": self.severity,
                    "punctuation": mark,
                    "location": {
                        "line": line_number,
                        "column": match.start() + 1,
                        "offset": offset + match.start(),
                    },
                    "message": f"مسافة زائدة قبل علامة الترقيم «{mark}». راجع حذفها.",
                })
            offset += len(line) + 1
        return issues
