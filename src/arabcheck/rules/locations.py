"""Line starts in the original text, measured in Unicode code points."""

import re
from typing import List


_LINE_ENDING = re.compile(r"\r\n|[\r\n]")


def line_start_offsets(text: str) -> List[int]:
    """Count LF, CRLF and bare CR as line breaks without changing offsets."""
    return [0] + [match.end() for match in _LINE_ENDING.finditer(text)]
