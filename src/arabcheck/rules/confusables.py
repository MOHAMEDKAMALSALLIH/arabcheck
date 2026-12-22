"""Report selected lookalikes and possible kaf/yeh encoding inconsistencies."""

import re
import unicodedata
from bisect import bisect_right
from heapq import merge
from typing import Dict, Iterator, List, Tuple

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


# Unicode 18.0.0 confusables.txt maps 06A9 to 0643 and both yeh forms
# to 0649. Compare the yeh forms to each other only, never to alef maksura.
_KAF_YEH = {"ك": "ک", "ي": "ی", "ک": "ك", "ی": "ي"}
# A narrow repertoire excludes other scripts and distinctive Persian/Urdu
# letters. Tatweel, alef wasla and combining marks carry no vote.
_NEUTRAL = frozenset("ءآأؤإئابةتثجحخدذرزسشصضطظعغـفقلمنهوىٱ")


def _latin_offsets(text: str) -> Iterator[int]:
    for token in _TOKEN.finditer(text):
        word = token.group()
        if not _LATIN_LETTER.search(word):
            continue
        if any(not char.isascii() and char not in _LOOKALIKES for char in word):
            continue
        for index, char in enumerate(word):
            if char in _LOOKALIKES:
                yield token.start() + index


def _word_spans(text: str) -> Iterator[Tuple[int, int]]:
    # Keep disqualifying characters in the span for whole-word rejection.
    # Older Unicode databases may classify newer letters as unassigned (Cn).
    start = 0
    for index, char in enumerate(text):
        category = unicodedata.category(char)
        if category[0] in "LMN" or category in ("Pc", "Cf", "Cn", "Co"):
            continue
        if category == "Cc" and not char.isspace():
            continue
        if start < index:
            yield start, index
        start = index + 1
    if start < len(text):
        yield start, len(text)


def _arabic_offsets(text: str) -> Iterator[int]:
    for start, end in _word_spans(text):
        arabic = persian = 0
        for index in range(start, end):
            char = text[index]
            if char in "كي":
                arabic += 1
                arabic_offset = index
            elif char in "کی":
                persian += 1
                persian_offset = index
            elif char not in _NEUTRAL and not unicodedata.category(char).startswith("M"):
                break
        else:
            # Only a fully eligible word with a single outlier can qualify.
            if arabic >= 2 and persian == 1:
                yield persian_offset
            elif persian >= 2 and arabic == 1:
                yield arabic_offset


class ConfusablesRule(BaseRule):
    """Review Latin lookalikes and inconsistent kaf/yeh forms within words."""

    name = "confusables"
    description = "يرصد محارف تشبه الحروف اللاتينية واحتمال عدم اتساق ترميز الكاف والياء داخل الكلمة."

    def check(self, text: str) -> List[Dict]:
        issues = []
        line_starts = line_start_offsets(text)
        for offset in merge(_latin_offsets(text), _arabic_offsets(text)):
            char = text[offset]
            if char in _KAF_YEH:
                looks_like = _KAF_YEH[char]
                message = (
                    f"قد يشير المحرف «{char}» المشابه لـ«{looks_like}» إلى عدم اتساق "
                    "الترميز داخل الكلمة. راجع السياق."
                )
            else:
                looks_like = _LOOKALIKES[char]
                message = f"المحرف «{char}» يشبه الحرف اللاتيني «{looks_like}». راجع الكلمة."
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
                "message": message,
            })
        return issues
