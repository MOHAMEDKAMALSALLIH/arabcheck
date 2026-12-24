# ArabCheck 🔍

> A lightweight, open-source Python toolkit and CLI for cleaning, normalizing, and auditing Arabic text for AI and NLP workflows.

[العربية →](README.ar.md)

[![PyPI - Version](https://img.shields.io/pypi/v/arabcheck)](https://pypi.org/project/arabcheck/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/arabcheck)](https://pypi.org/project/arabcheck/)
[![CI](https://img.shields.io/github/actions/workflow/status/MOHAMEDKAMALSALLIH/arabcheck/ci.yml?label=CI)](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/actions)
[![GitHub Repo stars](https://img.shields.io/github/stars/MOHAMEDKAMALSALLIH/arabcheck)](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

---

## Why ArabCheck?

Arabic text data can contain noise that complicates NLP workflows:

- Unicode variants and inconsistent character forms.
- Diacritics (tashkeel), Quranic marks, and tatweel.
- Invisible or control characters.
- Extra whitespace and inconsistent formatting.

ArabCheck provides text-cleaning and normalization utilities alongside rule-based checks. Detection rules report findings for review; they do not automatically rewrite the input.

## Features

- **Tashkeel removal** — harakat and supported Quranic marks.
- **Tatweel removal** — decorative stretching characters.
- **Text cleaning** — whitespace normalization.
- **Character normalization** — configurable normalization of alif, yaa, hamza, and optionally taa marbuta.
- **Invisible-character detection** — selected zero-width, bidirectional (Bidi), and other invisible/control characters.
- **Rule-based scanning** — `hamzat_qat` and `invisible` run by default.
- **File and stdin input**.
- **JSON output** for automation.
- **Extensible rule interface**.

## Install

**From PyPI:**

```bash
pip install arabcheck
```

**From source:**

```bash
git clone https://github.com/MOHAMEDKAMALSALLIH/arabcheck.git
cd arabcheck
pip install -e .
```

Requirements: Python 3.8+; no runtime dependencies.

**Published package and development source**

[ArabCheck 0.2.0 on PyPI](https://pypi.org/project/arabcheck/0.2.0/) includes `arabcheck scan` with `hamzat_qat` and `invisible`. The optional `punctuation_spacing`, `mojibake` and `confusables` rules are available in the development source only. The development checkout may report the same version number. Run `pip install -e .` from the checkout containing the feature you want to test.

## Quick Start

```bash
arabcheck "النَّصُّ العَرَبِيُّ لِلتَّجْرِبَة" --clean
```

Output:

```text
النص العربي للتجربة
```

## Usage Examples

### 1. Clean text

```bash
arabcheck "العَرَبِيَّةُ ـــ لُغَةٌ جَمِيلَةٌ" --clean
# العربية لغة جميلة
```

### 2. Normalize characters

```bash
arabcheck "أحمد إبراهيم آمن" --normalize
# احمد ابراهيم امن
```

Normalization is lossy. Use it only when that loss is appropriate for your search, indexing, or NLP workflow.

### 3. Run the scanner

When `--rules` is omitted, `arabcheck scan` runs the registered default rules: `hamzat_qat` and `invisible`.

```bash
arabcheck scan "الإستخدام"
```

To select one rule:

```bash
arabcheck scan "الإستخدام" --rules hamzat_qat
```

To test `invisible`, the input must contain an invisible character. This Bash example inserts U+200B ZERO WIDTH SPACE:

```bash
# Bash
arabcheck scan $'نص\u200bمخفي' --rules invisible
```

The `hamzat_qat` rule flags a defined set of suspicious forms as warnings for human review. A warning is not a confirmed correction; for example, the rule suggests a spelling for `الإستخدام`.

The `invisible` rule reports selected invisible and control characters, including U+200B ZERO WIDTH SPACE and U+FEFF BOM. Its Bidi coverage includes U+202A–U+202E (embedding, override, and POP DIRECTIONAL FORMATTING) and U+2066–U+2069 (isolates and POP DIRECTIONAL ISOLATE). U+200F RIGHT-TO-LEFT MARK is outside the rule’s coverage. It does not modify or remove them. A reported issue causes the scanner to return exit code `1`.

A UTF-8 file saved with a BOM begins with U+FEFF. The `invisible` rule reports that leading BOM, and `arabcheck scan --file file.txt` returns exit code `1` when it is the only reported issue.

The optional `punctuation_spacing` rule is available in the development version and is not enabled by default. It flags ordinary spaces (U+0020) between text and `،`, `؛`, or `؟` on the same line. It reports the location of the first extra space and does not change the input.

It also flags a missing space after `،` or `؛` between words, as in `نعم،تمام؛حسن`. The location points to the punctuation mark. Trailing diacritics on the first word are allowed. A digit on either side, whitespace, or a line break prevents this warning. The words can use any script, so `abc،def` also triggers a warning. Tatweel (U+0640) can touch the punctuation in a word, as in `نعمـ،ـتمام`, but tatweel alone does not count as a word.

```bash
arabcheck scan "كيف حالك ؟" --rules punctuation_spacing --json
```

**Development only.** PyPI 0.2.0 does not include `mojibake`. The first example shows a single misreading. The second requires a development checkout that includes double misreading detection.

The optional `mojibake` rule looks for two or more consecutive original Arabic letters (U+0621–U+064A except tatweel U+0640) whose UTF-8 bytes appear to have been read incorrectly once or twice. Each pass reads the bytes as Latin-1 or Windows-1252. A second pass encodes the first result as UTF-8 again, so all four combinations are covered. For example, reading `سلام` as Windows-1252 twice gives the second sample below.

Windows-1252 follows the [web mapping](https://encoding.spec.whatwg.org/index-windows-1252.txt) for bytes 81, 8D, 8F, 90 and 9D (hex), preserving the corresponding control characters. Each run must fit a single path. Several paths can produce the same text, so the rule reports the original start once and leaves the input unchanged. A literal example in a technical document can also trigger a warning.

Single and double runs can be adjacent. Double units start with `Ã` and contain neither `Ø` nor `Ù`, the single-layer leads. With partially overlapping double paths, the earliest run keeps the shared letters. The next run needs two complete letters of its own. The rule does not repair text, infer a file encoding, or join runs across diacritics or tatweel. Input files and stdin must still be valid UTF-8.

```bash
arabcheck scan 'Ø³Ù„Ø§Ù…' --rules mojibake --json
arabcheck scan 'Ã˜Â³Ã™â€žÃ˜Â§Ã™â€¦' --rules mojibake --json
```

The development version includes the optional `confusables` rule. It reports selected Greek and Cyrillic lookalikes when they appear alongside ASCII Latin letters in the same word, and preserves the input. The example reports Cyrillic `а` (U+0430). Intentional mixing, such as `GroupΑ` with Greek alpha, can also trigger a warning for review. The Latin check skips a word containing a non-ASCII letter or digit outside its lookalike list. For example, `Cafeа` triggers a warning, while `Caféа` is skipped because the list does not include `é`.

```bash
arabcheck scan 'Sаlma' --rules confusables --json
```

The same opt-in rule checks **kaf and yeh consistency within one word**. It counts occurrences of `ك ي` (U+0643, U+064A) versus `ک ی` (U+06A9, U+06CC). Exactly one occurrence from one group and at least two from the other trigger a warning at the lone character's original position. For example, `كیفك` flags `ی` and `کیفك` flags `ك`. Ties (`كیف`), multiple outliers (`كيكکی`) and separate words (`كتاب کتاب`) produce no such warning. This is a prompt to review possible encoding inconsistency. It cannot determine the language or correct spelling.

The check accepts basic Arabic letters (U+0621–U+063A, U+0641–U+064A), alef wasla, the two additional forms above, tatweel and combining marks. Tatweel and marks do not count or split words. Other letters (including Latin and distinctive Persian or Urdu letters such as `پ گ ٹ ں`), numbers, connector punctuation and format controls (including ZWJ and ZWNJ) exclude the whole word. Whitespace (as defined by Python's `str.isspace()`), including LF, CRLF and CR, and ordinary punctuation such as quotes and commas separate words.

The kaf/yeh check also excludes a whole word containing a character unassigned in the running Python version's Unicode database (`Cn`), a private-use character (`Co`, e.g. U+E000) or a non-whitespace control (`Cc`, e.g. NUL or DEL). These characters stay within the word so neither side is checked separately. Nonspacing marks (`Mn`), including U+034F and U+FE0F, remain neutral even when invisible. They occupy their original positions and neither split nor exclude the word.

The pairs draw on [UTS #39, revision 34](https://www.unicode.org/reports/tr39/tr39-34.html#Confusable_Detection) and [Unicode 18.0.0 data](https://www.unicode.org/Public/18.0.0/security/confusables.txt). U+06A9 maps to U+0643. Both yeh forms map to U+0649, but alef maksura (`ى`) is never counted or suggested. This limited check does not implement the full Unicode skeleton algorithm.

```bash
arabcheck scan 'كیفك' --rules confusables --json
```

### 4. JSON output

Run:

```bash
arabcheck scan "الإستخدام" --rules hamzat_qat --json
```

The JSON document contains `input`, `issues`, and `meta`. The following is a compact illustration of the issue structure; exact values and messages come from the selected rule:

```json
{
  "input": "الإستخدام",
  "issues": [
    {
      "rule": "hamzat_qat",
      "type": "hamzat_qat",
      "severity": "warning",
      "word": "الإستخدام",
      "intended": "الاستخدام",
      "position": 1,
      "location": {"word": 1},
      "message": "..."
    }
  ],
  "meta": {
    "rules": ["hamzat_qat"],
    "version": "0.2.0"
  }
}
```

For `invisible`, each issue also includes the character code, Unicode name, and location details (`word`, `line`, `column`, and `offset`). The `position` and `location.word` values can be `null` when the character is not associated with a word.

The JSON response contains `input` (the original text), `issues` (an array), and `meta` (including `rules` and `version`). Each finding includes `rule`, `type`, `severity`, `location`, and `message`. The location fields depend on the rule:

| Rule | Location fields |
| --- | --- |
| `hamzat_qat` | `word` |
| `invisible` | `word` (may be `null`), `line`, `column`, `offset` |
| `punctuation_spacing`, `mojibake`, `confusables` | `line`, `column`, `offset` |

Word, line, and column numbers start at 1. The offset starts at 0 and counts Unicode code points in the original text.

Exit codes for `scan` are `0` for no findings, `1` for findings, and `2` for usage or input errors. With `--json`, these errors are printed to stderr and stdout is empty.

### 5. Legacy audit and the scanner

The original `--audit` option remains available on the main command:

```bash
arabcheck "الإستخدام" --audit
```

It calls the legacy `ArabCheck.audit()` interface, which uses the `hamzat_qat` rule. The newer `arabcheck scan` command uses the modular `Scanner` interface and runs the registered rules (`hamzat_qat` and `invisible` by default). Use `scan` when you want to select modular rules with `--rules`; unlike the legacy audit, it can also report invisible characters.

### 6. Read from a file or stdin

```bash
arabcheck --file dataset.txt --clean
cat article.txt | arabcheck --clean
```

The scanner also accepts file and stdin input:

```bash
arabcheck scan --file dataset.txt
cat article.txt | arabcheck scan
```

## CLI Reference

### Main command

```text
arabcheck [-h] [-f FILE] [-c] [-n] [-a] [-j] [-q] [-V] [text]
```

| Option | Description |
|---|---|
| `-h, --help` | Show help |
| `-f, --file FILE` | Read from a UTF-8 file |
| `-c, --clean` | Remove tashkeel, tatweel, and extra whitespace |
| `-n, --normalize` | Normalize supported character variants |
| `-a, --audit` | Run the legacy spelling audit |
| `-j, --json` | JSON output |
| `-q, --quiet` | Suppress the processed text |
| `-V, --version` | Show package version |

### Scan command

```text
arabcheck scan [-h] [-f FILE] [--rules RULES] [-j] [-q] [text]
```

| Option | Description |
|---|---|
| `-h, --help` | Show help |
| `-f, --file FILE` | Read from a UTF-8 file |
| `--rules RULES` | Comma-separated rule names |
| `-j, --json` | JSON output |
| `-q, --quiet` | Suppress the input text |

### Exit codes

| Code | Meaning |
|:---:|---|
| `0` | No issues were reported |
| `1` | One or more issues were reported |
| `2` | Invalid arguments or input error |

## Use as a Python library

Use the legacy `ArabCheck` helpers for cleaning, normalization, and the legacy audit:

```python
from arabcheck import ArabCheck

checker = ArabCheck()

cleaned = checker.clean_text("النَّصُّ العَرَبِيُّ ـــ")
print(cleaned)  # النص العربي

normalized = checker.normalize("أحمد إبراهيم")
print(normalized)  # احمد ابراهيم

issues = checker.audit("الإستخدام")
for issue in issues:
    print(issue["message"])
```

Use the modular scanner through its module. The current constructor accepts rule objects (not rule-name strings):

```python
from arabcheck.scanner import Scanner
from arabcheck.rules.hamza import HamzatQatRule
from arabcheck.rules.invisible import InvisibleRule

scanner = Scanner(rules=[HamzatQatRule(), InvisibleRule()])
issues = scanner.scan("نص للإستخدام")
for issue in issues:
    print(issue["rule"], issue["message"])
```

## Examples

Working scripts are available in [`examples/`](examples/):

- [`clean_dataset.py`](examples/clean_dataset.py) — clean an Arabic text dataset.
- [`preprocess_for_ai.py`](examples/preprocess_for_ai.py) — prepare text for AI workflows.

Run them from the repository root:

```bash
python examples/clean_dataset.py
python examples/preprocess_for_ai.py
```

## Testing

Install development dependencies and run the test suite:

```bash
pip install -e ".[dev]"
pytest
```

## Roadmap

ArabCheck is under active development. The original seven-phase scope includes additional Arabic text-quality rules, safe optional fixes, dataset scanning, duplicate detection, and text-quality statistics. See [`ROADMAP.md`](ROADMAP.md) for implementation status and the full plan.

## Contributing

Contributions, issues, and feature requests are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Releases

See [GitHub Releases](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/releases) and [PyPI](https://pypi.org/project/arabcheck/) for published versions.

## License

MIT — see [`LICENSE`](LICENSE).
