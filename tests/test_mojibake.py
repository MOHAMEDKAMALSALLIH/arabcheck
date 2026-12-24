"""Regression coverage for single and double UTF-8 misreadings."""

import json
import subprocess
import sys
from itertools import product

import pytest

from arabcheck.rules.mojibake import MojibakeRule, _misread

# Independent reference for bytes 80..9F from the WHATWG windows-1252 index.
_WEB = dict(enumerate("€\x81‚ƒ„…†‡ˆ‰Š‹Œ\x8dŽ\x8f\x90‘’“”•–—˜™š›œ\x9džŸ", 128))
_LETTERS = "".join(chr(i) for i in range(0x621, 0x64B) if i != 0x640)
_PATHS = ("LL", "LW", "WL", "WW")
_MESSAGE = "مقطع يُحتمل أن ترميزه قُرئ بطريقة خاطئة. راجع ترميز المصدر."


def broken(text, path):
    for step in path:
        text = text.encode("utf-8").decode("latin-1")
        if step == "W":
            text = text.translate(_WEB)
    return text


def warning(offset, line=1, column=None):
    return {
        "rule": "mojibake",
        "type": "mojibake",
        "severity": "warning",
        "location": {"line": line, "column": column or offset + 1, "offset": offset},
        "message": _MESSAGE,
    }


@pytest.mark.parametrize("path", ("L", "W") + _PATHS)
def test_all_original_pairs_preserve_full_issue_contract(path):
    rule = MojibakeRule()
    assert len(_LETTERS) == 41
    for a, b in product(_LETTERS, repeat=2):
        text = broken(a + b, path)
        assert rule.check("🙂 " + text) == [warning(2)], (path, a, b, text)


@pytest.mark.parametrize("byte", [0x81, 0x8D, 0x8F, 0x90, 0x9D])
def test_web_control_mapping_without_extending_letter_range(byte):
    # Some controls are outside the current repertoire. Exercise the mapping
    # directly without treating the corresponding diacritics as letters.
    char = bytes([0xD9, byte]).decode("utf-8")
    assert _misread(char, "cp1252") == "Ù" + chr(byte)
    for path in _PATHS:
        expected = [warning(0)] if byte == 0x81 else []
        assert MojibakeRule().check(broken(char + "م", path)) == expected


def test_single_and_double_layers_cannot_overlap_even_partially():
    singles = {broken(c, p) for c in _LETTERS for p in ("L", "W")}
    doubles = {broken(c, p) for c in _LETTERS for p in _PATHS}
    assert all(t[0] in "ØÙ" and "Ã" not in t for t in singles)
    assert all(t.startswith("Ã") and not set("ØÙÃ").intersection(t[1:]) for t in doubles)
    assert all(not a.startswith(b) for a in doubles for b in doubles if a != b)
    # No shared start or interior start in either direction. Check adjacency.
    single = broken("سلام", "W")
    double = broken("سلام", "WW")
    for a, b in [(single, double), (double, single)]:
        assert MojibakeRule().check(a + b + a) == [
            warning(0), warning(len(a)), warning(len(a + b)),
        ]


def test_legacy_full_and_partial_overlap_with_interleaved_double():
    shared = "Ø²Ø³"
    partial = "Ù\x84Ø§Ù…Ø³"
    double = broken("فم", "WW")
    text = shared + " " + double + " " + partial
    assert MojibakeRule().check(text) == [
        warning(0), warning(5), warning(6 + len(double)),
    ]


@pytest.mark.parametrize("second", ["L", "W"])
def test_double_overlap_and_incompatible_first_layers(second):
    rule = MojibakeRule()
    left = broken("ل", "L" + second)
    shared = broken("س", "L" + second)
    right = broken("م", "W" + second)
    assert shared == broken("س", "W" + second)
    assert rule.check(shared * 3) == [warning(0)]
    assert rule.check(left + right) == []
    assert rule.check(shared + right) == [warning(0)]
    # Keep the earliest match. Reuse no shared units for a second warning.
    assert rule.check(left + shared + right) == [warning(0)]
    assert rule.check(left + shared + right * 2) == [
        warning(0), warning(len(left + shared)),
    ]


def test_double_overlap_keeps_earliest_multiple_shared_units():
    rule = MojibakeRule()

    left = broken("ل", "LW")
    shared = broken("س", "LW")
    right = broken("م", "WW")

    assert shared == broken("س", "WW")
    assert len(left + shared) == 8

    # Both non-overlapping segments are valid separately.
    assert rule.check(left + shared) == [warning(0)]
    assert rule.check(shared + right) == [warning(0)]

    # Current policy: the earliest run consumes both shared units.
    text = left + shared * 2 + right
    assert rule.check(text) == [warning(0)]

    # Two independent units after the boundary allow a new warning.
    assert rule.check(text + right) == [
        warning(0), warning(12),
    ]


def test_all_pairs_of_double_tokens_require_a_common_path():
    tokens = {}
    for c, path in product(_LETTERS, _PATHS):
        tokens.setdefault(broken(c, path), set()).add(path)
    rule = MojibakeRule()
    for a, b in product(tokens, repeat=2):
        expected = [warning(0)] if tokens[a] & tokens[b] else []
        assert rule.check(a + b) == expected, (a, b)


@pytest.mark.parametrize("path", _PATHS)
def test_short_incomplete_and_separated_units(path):
    rule = MojibakeRule()
    for c in _LETTERS:
        unit = broken(c, path)
        assert rule.check(unit) == []
        for cut in range(1, len(unit)):
            assert rule.check(unit + unit[:cut]) == []
            assert rule.check(unit[cut:] + unit) == []
            assert rule.check(unit[:cut] + unit * 2) == [warning(cut)]
        for separator in [" ", "\r", "\n", "\r\n", "\x00", "،", "\ufffd"]:
            assert rule.check(unit + separator + unit) == []
    for text in ("بَت", "سـم", "۱۲", "کی", "ــ"):
        assert rule.check(broken(text, path)) == []


@pytest.mark.parametrize("text", [
    "العربية فارسی پاکستان اردو 中文 Москва Αθήνα",
    "Øresund Ålesund Søren Ø 25 mm Ø² ± x³ Ùltimo",
    "café élève Español déjà vu São Paulo JOÃO Ã Â â€",
    "طريق طويل ظن ط،ط،ط، ط³ظ„ط§ظ… ÓáÇã",
    "https://example.org/%D8%B3 logs: \\u0633 &amp; \ufffd",
    "Ø§ Ù\x81 Ã˜Â³\nÃ™â€ž", "", "Ã" * 10000,
])
def test_clean_multilingual_and_out_of_scope_text(text):
    assert MojibakeRule().check(text) == []


def test_many_runs_and_adversarial_prefixes():
    rule = MojibakeRule()
    unit = broken("م", "WW")
    assert rule.check(unit * 50000) == [warning(0)]
    assert rule.check((unit + unit[:-1]) * 20000) == []
    line = "نص " + broken("سلام", "LW") + "\r\n"
    issues = rule.check(line * 2000)
    assert [i["location"] for i in issues] == [
        {"line": i + 1, "column": 4, "offset": i * len(line) + 3}
        for i in range(2000)
    ]


@pytest.mark.parametrize("mode", ["argument", "file", "stdin"])
def test_cli_input_json_and_mixed_line_endings(tmp_path, mode):
    text = "نَص\r\n🙂 " + broken("فم", "LW") + "\r" + broken("لم", "LL") + "\nØ³Ù„Ø§Ù…"
    command = [sys.executable, "-m", "arabcheck", "scan", "--json", "--rules", "mojibake"]
    stdin = None
    if mode == "argument":
        command.append(text)
    elif mode == "file":
        path = tmp_path / "mixed.txt"
        path.write_bytes(text.encode("utf-8"))
        command.extend(["--file", str(path)])
    else:
        stdin = text.encode("utf-8")
    result = subprocess.run(command, input=stdin, capture_output=True)
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert set(data) == {"input", "meta", "issues"}
    assert data["input"] == text
    assert data["meta"]["rules"] == ["mojibake"]
    assert isinstance(data["meta"]["version"], str)
    assert data["issues"] == [warning(7, 2, 3), warning(16, 3, 1), warning(25, 4, 1)]


def test_cli_defaults_combined_rules_and_exit_codes():
    command = [sys.executable, "-m", "arabcheck", "scan", "--json"]
    text = "Ã˜Â³Ã™â€žÃ˜Â§Ã™â€¦"
    default = subprocess.run(command + [text], capture_output=True)
    assert default.returncode == 0
    assert json.loads(default.stdout)["meta"]["rules"] == ["hamzat_qat", "invisible"]
    combined = subprocess.run(
        command + [text + "\u200b", "--rules", "invisible,mojibake"], capture_output=True,
    )
    assert combined.returncode == 1
    first, second = json.loads(combined.stdout)["issues"]
    assert first["rule"] == "invisible"
    assert second == warning(0)
    selected = command + ["--rules", "mojibake"]
    assert subprocess.run(selected + ["Ã˜Â³"], capture_output=True).returncode == 0
    bad = subprocess.run(selected, input=b"\xff", capture_output=True)
    assert bad.returncode == 2
    assert bad.stdout == b""
