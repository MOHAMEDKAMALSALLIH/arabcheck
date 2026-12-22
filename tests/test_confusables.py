"""Regression tests for both paths of the opt-in confusables rule."""

import json
import subprocess
import sys

import pytest

from arabcheck.rules.confusables import ConfusablesRule
from arabcheck.scanner import Scanner


@pytest.mark.parametrize("word, index, character, counterpart", [
    ("كیفك", 1, "ی", "ي"),
    ("يکتبك", 1, "ک", "ك"),
    ("کیفك", 3, "ك", "ک"),
    ("کيفک", 1, "ي", "ی"),
    ("كِیفَك", 2, "ی", "ي"),
    ("كـیـفك", 2, "ی", "ي"),
    ("كِـیـفَك", 3, "ی", "ي"),
    ("«كیفك»", 2, "ی", "ي"),
    ("یكيكي", 0, "ی", "ي"),
    ("يکیکی", 0, "ي", "ی"),
    ("ككک", 2, "ک", "ك"),
    ("ییي", 2, "ي", "ی"),
])
def test_single_outlier_in_either_direction(word, index, character, counterpart):
    issue, = ConfusablesRule().check(word)
    assert issue["character"] == word[index] == character
    assert issue["looks_like"] == counterpart
    assert issue["codepoint"] == f"U+{ord(character):04X}"
    assert issue["location"] == {"line": 1, "column": index + 1, "offset": index}
    assert "قد يشير" in issue["message"]
    assert "عدم اتساق الترميز" in issue["message"]


@pytest.mark.parametrize("text", [
    "كيف حالك", "کتاب فارسی", "پاکستان اردو", "العربية فارسی اردو",
    "على إلى مصطفى", "هي وهي", "كتاب کتاب", "می\u200cروم",
    "ـــ", "١٢٣ ۱۲۳ 123", "پ چ ژ گ ٹ ڈ ڑ", "", "ككيي", "ککیی",
    "كیف", "کيف", "ككکی", "كيکی", "كیْـ", "كیى", "يکى",
    "كيكکی", "کیكیي", "كككككیی", "یییییكك",
    "كيف كيف كیف", "كك،ی", "كك\r\nی", "كك«ی»", "ي ي ک",
])
def test_consistent_words_ties_multiple_outliers_and_separate_words(text):
    assert ConfusablesRule().check(text) == []


@pytest.mark.parametrize("excluded", list(
    "پچژگٹڈڑںھےہۃڪۂ" "0١۲aZéβа_\u200c\u200d"
))
def test_exclusion_applies_to_the_whole_word(excluded):
    word = "كِـیفك"
    rule = ConfusablesRule()
    for text in (
        excluded + word, word + excluded, word + excluded + word,
        excluded + "َـ" + word, word + "ـِ" + excluded,
    ):
        assert rule.check(text) == []
    # An excluded neighbor must not suppress a separate eligible word.
    text = excluded + word + "،" + word
    issue, = rule.check(text)
    assert issue["location"]["offset"] == text.rindex("ی")


def test_order_across_paths_and_adjacent_words():
    text = "Sаlma كیفك،يکتبك Tοm"
    issues = ConfusablesRule().check(text)
    assert [i["character"] for i in issues] == ["а", "ی", "ک", "ο"]
    assert [i["location"]["offset"] for i in issues] == [1, 7, 12, 18]


def test_legacy_messages_and_locations():
    text = "Sаlma\r\nTοm\rGroupΑ"
    issues = ConfusablesRule().check(text)
    assert len(issues) == 3
    for issue, char, target, line, column, offset in [
        (issues[0], "а", "a", 1, 2, 1),
        (issues[1], "ο", "o", 2, 2, 8),
        (issues[2], "Α", "A", 3, 6, 16),
    ]:
        assert issue == {
            "rule": "confusables",
            "type": "confusables",
            "severity": "warning",
            "character": char,
            "codepoint": f"U+{ord(char):04X}",
            "looks_like": target,
            "location": {"line": line, "column": column, "offset": offset},
            "message": f"المحرف «{char}» يشبه الحرف اللاتيني «{target}». راجع الكلمة.",
        }
    assert ConfusablesRule().check("Caféа Salma Москва Αθήνα") == []


def test_default_and_combined_scans():
    scanner = Scanner()
    text = "كیفك ؟"
    assert scanner.default_rule_names() == ["hamzat_qat", "invisible"]
    assert scanner.scan(text) == []
    issues = scanner.scan(text, ["punctuation_spacing", "confusables"])
    assert [i["rule"] for i in issues] == ["punctuation_spacing", "confusables"]
    assert [i["location"]["offset"] for i in issues] == [4, 1]


def test_cli_json_and_original_locations_across_input_modes(tmp_path):
    text = "🙂ا\u0654\r\nكِّـیفك\rکیفك\nيکتبك"
    path = tmp_path / "words.txt"
    path.write_bytes(text.encode("utf-8"))
    command = [sys.executable, "-m", "arabcheck", "scan", "--json"]
    for args, stdin in [([text], None), (["--file", str(path)], None), ([], path.read_bytes())]:
        result = subprocess.run(
            command + ["--rules", "confusables"] + args,
            input=stdin, capture_output=True,
        )
        assert result.returncode == 1
        data = json.loads(result.stdout)
        assert set(data) == {"input", "issues", "meta"}
        assert data["input"] == text
        assert data["meta"]["rules"] == ["confusables"]
        assert isinstance(data["meta"]["version"], str)
        assert data["issues"] == ConfusablesRule().check(text)
        assert [i["location"] for i in data["issues"]] == [
            {"line": 2, "column": 5, "offset": 9},
            {"line": 3, "column": 4, "offset": 16},
            {"line": 4, "column": 2, "offset": 19},
        ]
        for issue in data["issues"]:
            assert set(issue) == {
                "rule", "type", "severity", "character", "codepoint",
                "looks_like", "location", "message",
            }
            assert issue["rule"] == issue["type"] == "confusables"
            assert issue["severity"] == "warning"
            assert issue["character"] == text[issue["location"]["offset"]]
    for args in [["كیفك"], ["--rules", "confusables", "كیف"]]:
        result = subprocess.run(command + args, capture_output=True)
        assert result.returncode == 0
        assert json.loads(result.stdout)["issues"] == []


def test_long_words_and_many_mixed_direction_lines():
    rule = ConfusablesRule()
    assert rule.check("كتاب فارسی " * 10000) == []
    long_word = "ك" + "ـِ" * 20000 + "یفك"
    assert rule.check(long_word + "\u200d") == []
    issue, = rule.check(long_word)
    assert issue["location"]["offset"] == 40001

    line = "abc كیفك Sаlma\r\n"
    issues = rule.check(line * 2000)
    assert [i["location"]["offset"] for i in issues] == [
        row * len(line) + pos for row in range(2000) for pos in (5, 10)
    ]


@pytest.mark.parametrize("excluded", [
    "\u0870", "\u1c89", "\U00010ec2",  # Cn or a letter, depending on Python
    "\x00", "\x7f", "\x80", "\ue000", "\U000f0000",
])
@pytest.mark.parametrize("template", [
    "{}كیفك", "كیفك{}", "ا{}كیفك", "كیفك{}ا", "كی{}فك", "كیفك{}كیفك",
])
def test_unknown_control_and_private_characters_reject_entire_word(excluded, template):
    assert ConfusablesRule().check(template.format(excluded)) == []


@pytest.mark.parametrize("separator", [
    " ", "\t", "\u00a0", "\x85", "،", "؛", "؟", ".", "«", "»", "\n", "\r\n", "\r",
])
def test_rejected_spans_stop_at_real_boundaries(separator):
    word = "كیفك"
    text = separator.join(["\x00" + word, word, word, word + "\ue000"])
    issues = ConfusablesRule().check(text)
    step = len(word) + len(separator)
    assert [issue["location"]["offset"] for issue in issues] == [step + 2, 2 * step + 2]
    if separator in ("\n", "\r\n", "\r"):
        assert [(i["location"]["line"], i["location"]["column"]) for i in issues] == [
            (2, 2), (3, 2),
        ]


@pytest.mark.parametrize("mark", ["\u034f", "\ufe0f"])
def test_nonspacing_marks_remain_neutral_and_preserve_offsets(mark):
    rule = ConfusablesRule()
    word = "ك" + mark + "یفك"
    issue, = rule.check(word)
    assert issue["character"] == "ی"
    assert issue["location"] == {"line": 1, "column": 3, "offset": 2}
    assert rule.check("ك" + mark + "ی") == []  # Still a tie.
    assert rule.check("كیفك" + mark + "كیفك") == []  # Still two outliers.
    assert rule.check("\x00" + mark + word) == []
