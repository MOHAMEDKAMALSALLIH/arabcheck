# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Optional `mojibake` detects two consecutive UTF-8 misreadings in all four Latin-1 and Windows-1252 combinations. It reports one original location per compatible run of at least two letters and preserves existing single-layer warnings.
- Optional `confusables` now reports a single inconsistent kaf or yeh form against at least two matching indicators within an eligible word. It preserves the original text and character location.
- The optional `punctuation_spacing` rule also flags missing spaces after `،` and `؛` between words at the original punctuation offset.
- Optional `punctuation_spacing` rule that reports ordinary spaces before `،`, `؛`, or `؟` without modifying the input.
- Optional `mojibake` rule for suspected UTF-8 Arabic text misread as Latin-1 or Windows-1252. Reports the location without changing the input.
- Optional `confusables` rule for selected Greek and Cyrillic lookalikes mixed with ASCII Latin letters in the same word.

### Fixed
- Preserve original line endings in `scan --file`. Punctuation spacing and invisible-character findings report locations in the original text for LF, CRLF, and standalone CR.

## [0.2.0] - 2026-11-30

### Added
- Modular `BaseRule` interface and scanner engine.
- `arabcheck scan` command with selectable rules and JSON output.
- Conservative `hamzat_qat` rule that reports suspicious forms for human review.
- `invisible` rule for selected invisible Unicode and control characters.
- Issue location details, including word, line, column, and character offset, where applicable.
- Tests for invisible-character coverage, position reporting, edge cases, and performance behavior.

### Changed
- Integrated the modular rule system with the existing CLI while retaining the legacy commands.
- `arabcheck scan` runs `hamzat_qat` and `invisible` by default. A reported invisible character such as U+200B can make an otherwise spelling-clean input exit with code `1`. Use `arabcheck scan --rules hamzat_qat` for hamza-only scanning. The scanner reports findings for human review and preserves the input.
- Optimized invisible-character position lookup using binary search without changing the expected issue output.

### Fixed
- Preserve leading UTF-8 BOMs during `scan --file` so the `invisible` rule can report them.
- Correct the AI preprocessing example path and make lossy character normalization opt-in in that example.

## [0.1.1] - 2026-09-21

### Fixed
- Updated README formatting, badges, and examples.

### Added
- `examples/` folder with two working scripts.
- Arabic README (`README.ar.md`).

## [0.1.0] - 2026-09-20

### Added
- Initial release.
- Tashkeel (diacritics) removal — harakat and Quranic marks.
- Tatweel (kashida) removal.
- Character normalization (alif, yaa, hamza, taa marbuta).
- Text cleaning (whitespace normalization).
- Legacy spelling audit for common hamzat qat/wasl patterns.
- CLI with argparse.
- JSON output support for automation.
- File and stdin input support.
- Exit codes for CI/CD (0, 1, 2).
- Test suite and GitHub Actions CI for Python 3.8–3.12.

### Planned
- Visual homoglyph/confusable detection.
- Mojibake detection.
- Whitespace and punctuation quality rules.
- Extended audits for taa marbuta and tanween.
- CSV/JSONL dataset scanning, duplicate detection, and text-quality statistics.

[Unreleased]: https://github.com/MOHAMEDKAMALSALLIH/arabcheck/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/MOHAMEDKAMALSALLIH/arabcheck/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/MOHAMEDKAMALSALLIH/arabcheck/releases/tag/v0.1.1
[0.1.0]: https://github.com/MOHAMEDKAMALSALLIH/arabcheck/releases/tag/v0.1.0
