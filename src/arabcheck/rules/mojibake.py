"""Detect common misdecodings of UTF-8 Arabic letters."""

import re
from bisect import bisect_right
from functools import lru_cache
from heapq import merge
from itertools import product
from typing import Dict, Iterable, Iterator, List, Set, Tuple

from .base import BaseRule
from .locations import line_start_offsets


_CODECS = ("latin-1", "cp1252")
_LETTERS = tuple(chr(i) for i in range(0x0621, 0x064B) if i != 0x0640)
# WHATWG Windows-1252 preserves these bytes as C1 controls. Python's
# strict cp1252 decoder leaves them undefined.
_WEB_CONTROLS = {0x81, 0x8D, 0x8F, 0x90, 0x9D}


def _misread(text: str, codec: str) -> str:
    """Generate reference strings only, never convert the user's text."""
    data = text.encode("utf-8")
    if codec == "latin-1":
        return data.decode(codec)
    return "".join(
        chr(b) if b in _WEB_CONTROLS else bytes([b]).decode(codec)
        for b in data
    )


def _alternatives(tokens: Iterable[str]) -> str:
    """Group exact tokens by prefix, allowing only their own final characters."""
    trails: Dict[str, Set[str]] = {}
    for token in tokens:
        trails.setdefault(token[:-1], set()).add(token[-1])
    alternatives = [
        re.escape(prefix) + "[" + re.escape("".join(sorted(chars))) + "]"
        for prefix, chars in trails.items()
    ]
    return "|".join(alternatives)


def _arabic_mojibake_pattern(codec: str) -> re.Pattern:
    """Match runs of at least two garbled basic Arabic letters."""
    pairs = _alternatives(_misread(letter, codec) for letter in _LETTERS)
    return re.compile("(?:%s){2,}" % pairs)


_ARABIC_MOJIBAKE = tuple(_arabic_mojibake_pattern(codec) for codec in _CODECS)


def _single_offsets(text: str) -> Iterator[int]:
    matches = merge(
        *(pattern.finditer(text) for pattern in _ARABIC_MOJIBAKE),
        key=lambda match: (match.start(), -match.end()),
    )
    reported_end = 0
    for match in matches:
        if match.start() >= reported_end:
            reported_end = match.end()
            yield match.start()


_Path = Tuple[str, str]


@lru_cache(maxsize=1)
def _double_tokens() -> Tuple[re.Pattern, Dict[str, Set[_Path]]]:
    """Index the distinct double misreadings of one original letter."""
    paths: Dict[str, Set[_Path]] = {}
    for first, second in product(_CODECS, repeat=2):
        for letter in _LETTERS:
            token = _misread(_misread(letter, first), second)
            paths.setdefault(token, set()).add((first, second))
    # Tokens are prefix-free and bounded (four or five code points).
    return re.compile(_alternatives(paths)), paths


def _double_offsets(text: str) -> Iterator[int]:
    # Every double token starts with Ã and contains neither Ø nor Ù.
    # Single-layer tokens never contain Ã, so the two scans cannot overlap.
    if "Ã" not in text:
        return
    pattern, paths = _double_tokens()
    possible: Set[_Path] = set()
    end = count = start = 0
    for match in pattern.finditer(text):
        candidates = paths[match.group()]
        shared = possible & candidates
        if match.start() != end or not shared:
            # Keep the earliest run intact. An incompatible token can
            # start a fresh run, but we never reuse a shared prefix.
            start = match.start()
            count = 1
            possible = candidates
        else:
            possible = shared
            count += 1
            if count == 2:
                yield start
        end = match.end()


class MojibakeRule(BaseRule):
    """Flag suspicious runs without decoding or changing the input."""

    name = "mojibake"
    description = "يرصد مقاطع يُحتمل أن ترميز النص العربي فيها قُرئ بطريقة خاطئة."

    def check(self, text: str) -> List[Dict]:
        issues = []
        line_starts = line_start_offsets(text)
        for offset in merge(_single_offsets(text), _double_offsets(text)):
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
