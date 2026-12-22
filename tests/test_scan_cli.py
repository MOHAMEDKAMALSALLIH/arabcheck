"""Tests for the new scan CLI subcommand."""
import json
import subprocess
import sys


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "arabcheck", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def test_scan_help_is_available():
    result = run_cli("scan", "--help")
    assert result.returncode == 0
    assert "--rules" in result.stdout
    assert "--json" in result.stdout


def test_scan_json_reports_suspicious_hamza_and_location():
    result = run_cli("scan", "الأحمد الإستخدام الكتاب", "--json")
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert len(data["issues"]) == 1
    issue = data["issues"][0]
    assert issue["rule"] == "hamzat_qat"
    assert issue["word"] == "الإستخدام"
    assert issue["intended"] == "الاستخدام"
    assert issue["position"] == 2


def test_scan_clean_text_returns_zero():
    result = run_cli("scan", "الأحمد الأمر الإنسان", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout)["issues"] == []


def test_scan_can_select_hamza_rule():
    result = run_cli(
        "scan", "الإستخدام", "--rules", "hamzat_qat", "--json",
    )
    assert result.returncode == 1
    assert len(json.loads(result.stdout)["issues"]) == 1


def test_scan_unknown_rule_is_reported_as_usage_error():
    result = run_cli("scan", "نص", "--rules", "missing_rule", "--json")
    assert result.returncode == 2


def test_scan_empty_rules_is_reported_as_usage_error():
    for rules in ("", " , ", ",,,"):
        result = run_cli("scan", "الإستخدام", "--rules", rules, "--json")
        assert result.returncode == 2
        assert "قاعدة واحدة على الأقل" in result.stderr


def test_scan_accepts_composed_and_decomposed_conjunctions():
    result = run_cli("scan", "يعمل أو يعمل «ا\u0654و»", "--json")

    assert result.returncode == 0
    assert json.loads(result.stdout)["issues"] == []


def test_scan_still_reports_conjunction_without_hamza():
    result = run_cli("scan", "يعمل او يعمل", "--json")

    assert result.returncode == 1
    issues = json.loads(result.stdout)["issues"]
    assert [(issue["word"], issue["intended"]) for issue in issues] == [("او", "أو")]


def test_arabic_punctuation_spacing_is_opt_in():
    text = "كيف حالك ؟\nأهلاً  ، وسهلاً ؛"
    default = run_cli("scan", text, "--json")
    assert default.returncode == 0
    assert json.loads(default.stdout)["meta"]["rules"] == ["hamzat_qat", "invisible"]

    selected = run_cli("scan", text, "--rules", "punctuation_spacing", "--json")
    assert selected.returncode == 1
    data = json.loads(selected.stdout)
    assert data["input"] == text
    assert [issue["punctuation"] for issue in data["issues"]] == ["؟", "،", "؛"]
    assert data["issues"][0]["location"] == {"line": 1, "column": 9, "offset": 8}
    assert data["issues"][1]["location"] == {"line": 2, "column": 6, "offset": 16}


def test_punctuation_spacing_ignores_line_indentation_and_attached_marks():
    result = run_cli("scan", "نعم، تمام؛ كيف حالك؟\n  ؟ نص ?", "--rules", "punctuation_spacing", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout)["issues"] == []


def test_missing_space_between_words_preserves_json_and_offsets():
    text = "أ ؟\r\nحَقٌّ،نعم؛لَا\rس،ص\nك؛م"
    result = run_cli("scan", text, "--rules", "punctuation_spacing", "--json")
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["input"] == text
    extra, *missing = data["issues"]
    assert extra["location"] == {"line": 1, "column": 2, "offset": 1}
    assert len(missing) == 4
    offsets = [i for i, char in enumerate(text) if char in "،؛"]
    for issue, offset, line, column in zip(missing, offsets, [2, 2, 3, 4], [6, 10, 2, 2]):
        assert issue.keys() == extra.keys()
        assert issue["punctuation"] == text[offset]
        assert "مفقودة بعد" in issue["message"]
        assert issue["location"] == {"line": line, "column": column, "offset": offset}


def test_missing_space_is_optional_and_requires_words_on_both_sides():
    default = run_cli("scan", "نعم،تمام؛حسن", "--json")
    assert default.returncode == 0
    text = "،نعم؛ تمام،\tهنا،\nهناك؛\r\nنعم،\rلا ١،٢ 1؛2 س،٣ 4؛ص س؟ص س,ص س؛! ّ،ص س،"
    result = run_cli("scan", text, "--rules", "punctuation_spacing", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout)["issues"] == []


def test_scan_file_preserves_crlf_and_original_punctuation_offset(tmp_path):
    text = "أ\r\nب  ؟"
    path = tmp_path / "crlf.txt"
    path.write_bytes(text.encode("utf-8"))

    result = run_cli(
        "scan", "--file", str(path), "--rules", "punctuation_spacing", "--json",
    )
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["input"] == text
    assert len(data["issues"]) == 1
    location = data["issues"][0]["location"]
    assert location == {"line": 2, "column": 2, "offset": 4}
    assert text[location["offset"]:] == "  ؟"


def test_scan_file_positions_with_mixed_line_endings(tmp_path):
    text = "أ\rب  ؟\r\nج\u200b\nد\u200b\rهـ\u200b"
    path = tmp_path / "mixed.txt"
    path.write_bytes(text.encode("utf-8"))

    result = run_cli(
        "scan", "--file", str(path), "--rules", "punctuation_spacing,invisible",
        "--json",
    )
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["input"] == text
    assert [issue["rule"] for issue in data["issues"]] == [
        "punctuation_spacing", "invisible", "invisible", "invisible",
    ]
    assert [
        (location["line"], location["column"], location["offset"])
        for location in (issue["location"] for issue in data["issues"])
    ] == [(2, 2, 3), (3, 2, 9), (4, 2, 12), (5, 3, 16)]



def test_mojibake_is_opt_in_and_preserves_file_input(tmp_path):
    latin1 = "سلام".encode("utf-8").decode("latin-1")
    windows = "سلام".encode("utf-8").decode("cp1252")
    text = f"عربي café Øresund Ø§\r\nID {latin1}\rID {windows}"
    path = tmp_path / "text.txt"
    path.write_bytes(text.encode("utf-8"))

    default_scan = run_cli("scan", "--file", str(path), "--json")
    default_data = json.loads(default_scan.stdout)
    assert default_data["meta"]["rules"] == ["hamzat_qat", "invisible"]
    assert all(issue["rule"] != "mojibake" for issue in default_data["issues"])

    selected = run_cli("scan", "--file", str(path), "--rules", "mojibake", "--json")
    assert selected.returncode == 1
    data = json.loads(selected.stdout)
    assert data["input"] == text
    assert data["meta"]["rules"] == ["mojibake"]
    assert [issue["location"] for issue in data["issues"]] == [
        {"line": 2, "column": 4, "offset": text.index(latin1)},
        {"line": 3, "column": 4, "offset": text.index(windows)},
    ]


def test_mojibake_requires_a_single_encoding_per_match():
    mixed = "Ù\u0084Ù…"
    shared = "Ø²Ø³"
    result = run_cli("scan", mixed, "--rules", "mojibake", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout)["issues"] == []

    result = run_cli("scan", shared, "--rules", "mojibake", "--json")
    assert result.returncode == 1
    assert len(json.loads(result.stdout)["issues"]) == 1


def test_mojibake_detects_web_windows_1252_control_byte(tmp_path):
    # Web Windows-1252 maps UTF-8 bytes D9 81 D9 85 (فم) to these characters.
    garbled = "Ù\u0081Ù…"
    text = f"نص سليم\r\nID {garbled}\rعربي Ùltimo"
    path = tmp_path / "web-windows-1252.txt"
    path.write_bytes(text.encode("utf-8"))

    result = run_cli("scan", "--file", str(path), "--rules", "mojibake", "--json")

    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["input"] == text
    assert len(data["issues"]) == 1
    assert data["issues"][0]["location"] == {
        "line": 2, "column": 4, "offset": text.index(garbled),
    }


def test_confusables_detects_lookalikes_without_changing_input(tmp_path):
    text = "عربي Salma Москва Αθήνα\r\nS\u0430lma\rT\u03bfm"
    path = tmp_path / "text.txt"
    path.write_bytes(text.encode("utf-8"))

    default = json.loads(run_cli("scan", "--file", str(path), "--json").stdout)
    assert default["meta"]["rules"] == ["hamzat_qat", "invisible"]
    assert default["issues"] == []

    selected = run_cli("scan", "--file", str(path), "--rules", "confusables", "--json")
    assert selected.returncode == 1
    data = json.loads(selected.stdout)
    assert data["input"] == text
    assert data["meta"]["rules"] == ["confusables"]
    assert [issue["codepoint"] for issue in data["issues"]] == ["U+0430", "U+03BF"]
    assert [issue["looks_like"] for issue in data["issues"]] == ["a", "o"]
    assert [issue["location"] for issue in data["issues"]] == [
        {"line": 2, "column": 2, "offset": text.index("S\u0430") + 1},
        {"line": 3, "column": 2, "offset": text.index("\u03bf")},
    ]


def test_scan_unreadable_input_returns_usage_error(tmp_path):
    invalid_utf8 = tmp_path / "invalid.txt"
    invalid_utf8.write_bytes(b"\xff")
    for path in (tmp_path, invalid_utf8):
        result = run_cli("scan", "--file", str(path), "--json")
        assert result.returncode == 2
        assert result.stdout == ""
        assert "تعذّر" in result.stderr
        assert "Traceback" not in result.stderr


def test_scan_stdin_rejects_invalid_utf8():
    result = subprocess.run(
        [sys.executable, "-m", "arabcheck", "scan", "--json"],
        input=b"\xff",
        capture_output=True,
    )
    assert result.returncode == 2
    assert result.stdout == b""
    assert "تعذّر فك ترميز المدخل" in result.stderr.decode("utf-8")


def test_scan_stdin_preserves_utf8_input_and_locations():
    for text, expected_code in [("سلام", 0), ("نص\r\nأ\rب  ؟", 1)]:
        args = ["scan", "--rules", "punctuation_spacing", "--json"]
        result = subprocess.run(
            [sys.executable, "-m", "arabcheck", *args],
            input=text.encode("utf-8"),
            capture_output=True,
        )
        assert result.returncode == expected_code
        data = json.loads(result.stdout)
        assert data["input"] == text
        assert data == json.loads(run_cli(*args, text).stdout)
        if expected_code == 1:
            assert data["issues"][0]["location"] == {
                "line": 3, "column": 2, "offset": 7,
            }


def test_scan_empty_argument_does_not_fall_back_to_stdin(tmp_path):
    command = [sys.executable, "-m", "arabcheck", "scan", "--json"]
    path = tmp_path / "input.txt"
    path.write_text("من الملف", encoding="utf-8")
    cases = [
        ([""], ""),
        ([], "او"),
        (["", "--file", str(path)], "من الملف"),
    ]
    for args, expected in cases:
        result = subprocess.run(
            command + args, input="او".encode("utf-8"), capture_output=True,
        )
        data = json.loads(result.stdout)
        assert data["input"] == expected
        assert result.returncode == (1 if expected == "او" else 0)
        assert bool(data["issues"]) == (expected == "او")


def test_scan_json_contract_for_all_builtin_rules():
    text = "او أ\u200b  ؟ S\u0430lma Ø³Ù„Ø§Ù…"
    locations = {
        "hamzat_qat": {"word": 1},
        "invisible": {"word": 2, "line": 1, "column": 5, "offset": 4},
        "punctuation_spacing": {"line": 1, "column": 6, "offset": 5},
        "confusables": {"line": 1, "column": 11, "offset": 10},
        "mojibake": {"line": 1, "column": 16, "offset": 15},
    }
    result = run_cli("scan", text, "--rules", ",".join(locations), "--json")
    assert result.returncode == 1
    data = json.loads(result.stdout)
    assert data["input"] == text
    assert data["meta"]["rules"] == list(locations)
    assert isinstance(data["meta"]["version"], str)
    assert len(data["issues"]) == len(locations)
    for issue, (rule, location) in zip(data["issues"], locations.items()):
        assert issue["rule"] == issue["type"] == rule
        assert issue["severity"] == "warning"
        assert issue["location"] == location
        assert isinstance(issue["message"], str) and issue["message"]


def test_tatweel_alone_is_not_a_word():
    for text in ("ـ،ـ", "ـــ،تمام", "تمام؛ـــ", "ـَـ،نعم", "نعم،ـُـ"):
        result = run_cli("scan", text, "--rules", "punctuation_spacing", "--json")
        assert result.returncode == 0
        assert json.loads(result.stdout)["issues"] == []


def test_missing_space_with_tatweel_diacritics_and_latin_words():
    for text in ("نـعم،تمـام", "نعمــ،تمام", "نعم؛ــتمام", "نَعَمـْ،ـَتَمام", "abc،def"):
        result = run_cli("scan", text, "--rules", "punctuation_spacing", "--json")
        assert result.returncode == 1
        data = json.loads(result.stdout)
        assert data["input"] == text
        issue, = data["issues"]
        mark = "؛" if "؛" in text else "،"
        offset = text.index(mark)
        assert issue["punctuation"] == mark
        assert issue["location"] == {"line": 1, "column": offset + 1, "offset": offset}


def test_quotes_at_word_boundaries_block_missing_space_warning():
    text = '«نعم»،تمام نعم؛«تمام» "نعم"؛تمام نعم،"تمام" نعم،ـ«تمام»'
    result = run_cli("scan", text, "--rules", "punctuation_spacing", "--json")
    assert result.returncode == 0
    assert json.loads(result.stdout)["issues"] == []

    quoted = run_cli("scan", "«نعم،تمام»", "--rules", "punctuation_spacing", "--json")
    assert quoted.returncode == 1
    issue, = json.loads(quoted.stdout)["issues"]
    assert issue["location"] == {"line": 1, "column": 5, "offset": 4}


def test_missing_space_json_from_file_and_stdin(tmp_path):
    text = "نص\r\nنعمـ،ـتمام\rabc؛def\n"
    path = tmp_path / "spacing.txt"
    path.write_bytes(text.encode("utf-8"))
    args = ["scan", "--rules", "punctuation_spacing", "--json"]
    file_result = run_cli(*args, "--file", str(path))
    stdin_result = subprocess.run(
        [sys.executable, "-m", "arabcheck", *args],
        input=text.encode("utf-8"), capture_output=True,
    )
    assert file_result.returncode == stdin_result.returncode == 1
    data = json.loads(file_result.stdout)
    assert data == json.loads(stdin_result.stdout) == json.loads(run_cli(*args, text).stdout)
    assert data["input"] == text
    assert data["meta"]["rules"] == ["punctuation_spacing"]
    assert [issue["punctuation"] for issue in data["issues"]] == ["،", "؛"]
    assert [issue["location"] for issue in data["issues"]] == [
        {"line": 2, "column": 5, "offset": 8},
        {"line": 3, "column": 4, "offset": 18},
    ]
