# ArabCheck Roadmap

This roadmap preserves the original seven-phase scope. Status labels describe the current implementation; partial progress does not remove any planned work.

## Original Seven Phases

### Phase 1 — Foundation (Completed)
Project structure, Arabic text cleaning and normalization, CLI, file/stdin input, JSON output, exit codes, tests, documentation, and CI.

### Phase 2 — Rules and Scanner (Completed)
- Modular `BaseRule` interface.
- Scanner engine and rule registration.
- Rule selection and validation.
- Integration with the existing CLI and backward compatibility.
- Standard issue details: type, location, and severity.

The Scanner registers rules and validates rule selection for the `scan` command. The legacy `--audit` option continues to work through its separate CLI path. The bilingual README documents the shared issue fields and the location fields for each rule. The CLI regression test verifies these fields across all five built-in rules ([PR #22](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/pull/22)).

### Phase 3 — Arabic Text Quality Rules (In Progress)
The rule scope remains:
1. Invisible Unicode characters.
2. Visual homoglyphs/confusables.
3. Mojibake.
4. Hamza spelling issues.
5. Whitespace and punctuation quality.

Current implementation includes the `invisible` rule, the conservative `hamzat_qat` rule, and the optional `punctuation_spacing` rule for ordinary spaces before `،`, `؛`, and `؟`, plus missing spaces after `،` and `؛` between words. The hamza rule reports suspicious forms for human review; its linguistic coverage and precision still require evaluation. The optional `mojibake` rule detects some Arabic UTF-8 text misread as Latin-1 or Windows-1252. The optional `confusables` rule reports selected Greek and Cyrillic lookalikes mixed with ASCII Latin letters in the same word. It also flags possible kaf and yeh encoding inconsistencies when a single form from one group occurs alongside at least two from the other in an eligible word. Broader coverage of visual confusables and mojibake, and wider whitespace and punctuation checks, remain planned.

**Deferred Phase 3 idea:** Explore how to flag multiple inconsistent kaf or yeh forms within a single word. The current check skips words with multiple outliers. All previously planned work remains in scope.

**Important principle:** Rules must flag suspicious cases for human review. They must not present uncertain cases as confirmed errors or silently alter source text.

### Phase 4 — Unified Scan CLI (Completed)
- `arabcheck scan` command.
- Rule selection and validation.
- Text, file, and stdin input handling.
- Structured JSON output.
- Error handling and CI integration.

The CLI tests cover text, file, and stdin input, rule selection, and structured JSON. They also verify exit codes for clean scans, findings, unreadable files, invalid UTF-8 from stdin, and explicit empty text ([PR #19](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/pull/19), [PR #20](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/pull/20), [PR #21](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/pull/21), and [PR #22](https://github.com/MOHAMEDKAMALSALLIH/arabcheck/pull/22)).

### Phase 5 — Safe Optional Fixes (Planned)
- Optional `--fix` support.
- Transparent proposed changes or diffs.
- Safeguards against silently damaging meaning or source text.

### Phase 6 — Dataset Scanning (Planned)
- CSV and JSONL input.
- Issue locations.
- Duplicate detection.
- Text-quality statistics, including the most frequent issue types.
- A strategy for processing large files without loading the entire dataset into memory.

### Phase 7 — Tests, Documentation, and Release (In Progress)
- Comprehensive regression tests.
- Arabic and English documentation.
- Release preparation and packaging verification.
- Contributor support.
- Compatibility verification across supported Python versions 3.8–3.12.
- Updating `README.md`, `README.ar.md`, and `CHANGELOG.md` when features, behavior, tests, or releases warrant it.

## Other Planned Items
- Extended audit rules: taa marbuta and tanween.
- PyPI publication is complete for versions 0.1.0 and 0.1.1; maintaining and publishing future releases remains ongoing work.

## Parallel Tracks

### Hardening and Reliability
Regression coverage, edge cases, output compatibility, and supported-Python-version verification.

### Post-v1.0 Backlog
- Performance optimization and benchmarking.
- Potential future enhancements such as Arabic-number auditing and PII auditing.

These items do not replace or reduce the original seven phases.

### Adoption and Validation
Measure real-world usefulness before any commercial planning: an evaluation corpus with precision/recall, runs on real datasets, and user feedback. Funding or commercial options stay out of scope until there is evidence of demand.

## Status Policy
- Phases 1, 2, and 4 are completed.
- Phases 3 and 7 are in progress.
- Phases 5 and 6 remain planned.
- Do not claim a feature or phase is complete without repository evidence.
- Distinguish implemented, partially implemented, and planned work.
