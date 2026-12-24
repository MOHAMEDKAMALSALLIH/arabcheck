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

Current implementation includes the `invisible` rule, the conservative `hamzat_qat` rule, and the optional `punctuation_spacing` rule for ordinary spaces before `،`, `؛`, and `؟`, plus missing spaces after `،` and `؛` between words. The hamza rule reports suspicious forms for human review; its linguistic coverage and precision still require evaluation. The optional `mojibake` rule detects some Arabic UTF-8 text misread once or twice as Latin-1 or Windows-1252. The optional `confusables` rule reports selected Greek and Cyrillic lookalikes mixed with ASCII Latin letters in the same word. It also flags possible kaf and yeh encoding inconsistencies when a single form from one group occurs alongside at least two from the other in an eligible word. Broader coverage of visual confusables and mojibake, and wider whitespace and punctuation checks, remain planned.

**Deferred Phase 3 idea:** Explore how to flag multiple inconsistent kaf or yeh forms within a single word. The current check skips words with multiple outliers. All previously planned work remains in scope.

**Important principle:** Rules must flag suspicious cases for human review. They must not present uncertain cases as confirmed errors or silently alter source text.

#### Mojibake work within Phase 3

The five extensions below are ordered by implementation priority. Only the first is implemented in this development version. Later extensions and the research ideas below remain planned or deferred. They do not replace earlier roadmap items.

1. **Double Western misreadings (implemented in development).** Cover all four ordered pairs of Latin-1 and web Windows-1252, keeping the existing letter range, two-letter minimum, single-layer warnings, JSON and input offsets.
2. **UTF-8 read as Windows-1256 (planned).** Compare two- and three-letter thresholds, distinct pairs and supporting evidence against legitimate Arabic, Persian and Urdu punctuation and letters.
3. **Diacritics, tatweel and extended letters (planned).** Study dependent marks, Quranic signs, alef wasla, Persian and Urdu letters, extended Arabic and presentation forms. Decide how to retain existing locations when a newly recognized run starts earlier.
4. **Legacy and repeated paths (planned).** Study the reverse Windows-1256 direction, mixed double paths involving Windows-1256, other historical encodings and bounded searches for three or more layers.
5. **Advanced diagnostics (planned).** Explore ambiguous paths, evidence of irreversible loss, recovery feasibility and a separately reviewed opt-in diagnostic interface. Preserve the current JSON contract.

**Overlap policy.** With the current repertoire, single and double runs have disjoint start characters that cannot occur inside the other layer. Both may be adjacent. Full path ties produce one warning. Single-layer matches retain the earliest start, longest at that start, skipping overlapping matches. Double runs keep the earliest compatible sequence and restart at the first incompatible unit. Recheck the disjointness guarantee before expanding the repertoire.

**Deferred overlap study.** When two candidate paths share several units, the earliest run can consume them all and leave too few letters for the next warning. Investigate whether moving the boundary within those shared units can recover more valid, non-overlapping runs while keeping at least two letters and a consistent path per run. Also study recovery of single-layer suffixes skipped after a partial overlap. Both changes could shift or duplicate warnings, so the current policy stays in place.

##### Development opportunities

The 22 opportunities below follow the order in section 17 of the technical study. The extension sequence above sets implementation priority. Deferred ideas remain open for evaluation, including work connected to other original phases.

| # | Opportunity | Value and reason for separate evaluation |
|---|---|---|
| 1 | Windows-1256 decoding | High priority for Arabic imports. Guard against genuine words and punctuation that also round-trip (extension 2). |
| 2 | Double corruption | High priority. Extension 1 covers Western pairs. Mixed Windows-1256 layers and further overlap handling remain deferred to extension 4. |
| 3 | Triple and deeper corruption | Promising for repeated migrations. Bound path growth and stop early (extension 4). |
| 4 | Diacritics and tatweel | High value for vocalized Arabic. Preserve offsets and count only base letters (extension 3). |
| 5 | Persian and Urdu letters | High value for multilingual documents. Check legitimate Latin lookalikes and multilingual examples (extension 3). |
| 6 | Windows-1256 bytes read as Latin-1 or Windows-1252 | Potentially high value. Legitimate accented Latin strings can look recoverable (extension 4). |
| 7 | ISO-8859-6 | Older Arabic documents need independent fixtures and coverage tests (extension 4). |
| 8 | IBM CP864 and CP720 | Archive support needs tests for presentation forms and visual versus logical order (extension 4). |
| 9 | MacArabic | Historical documents warrant a review of codec availability and repertoire (extension 4). |
| 10 | Misread UTF-16 and UTF-32 | Distinguish byte order and raw bytes from already decoded Unicode text (extensions 4–5). |
| 11 | U+FFFD replacement characters | High value for identifying irreversible loss. Distinguish literal examples from recoverable corruption (extension 5). |
| 12 | Loss through question mark substitution | Useful but ordinary question marks create many false positives (extension 5). |
| 13 | HTML entities | Explore a separate parsing layer that can preserve source positions in markup. |
| 14 | URL encoding | Evaluate percent escapes in context, including intentionally encoded URLs. |
| 15 | JSON Unicode escapes | Useful in technical datasets. Distinguish valid escaped text from unintended extra escaping. |
| 16 | Statistical or linguistic analysis | Promising for ambiguous paths. Evaluate multilingual bias and real-world performance separately under the existing validation protocol. |
| 17 | Identify possible encoding paths | Support diagnosis while representing competing explanations explicitly (extension 5). |
| 18 | Confidence estimates | Require calibration on reliable data before exposing scores (extension 5). |
| 19 | Suggest recovered text | High practical value. Study recoverability in extension 5 and keep any proposed edits within Phase 5 safeguards. |
| 20 | Raw byte inspection | High potential value. Review a separate input interface with Phase 4 CLI compatibility and strict UTF-8 scan behavior preserved. |
| 21 | Streaming large files | Important for Phase 6 datasets. Carry partial matches and original offsets across chunk boundaries. |
| 22 | Compare with specialized tools | Useful for verifying results and comparing detection coverage. Deferred pending an independent study of coverage and licensing for tools such as ftfy, charset-normalizer and chardet. |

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
