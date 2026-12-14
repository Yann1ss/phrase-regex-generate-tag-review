# Pre-extraction, evidence packets and cache architecture

## Goal

Move deterministic work out of the model context. The script should read the complete workbooks, preserve provenance, identify candidate syntax and group duplicates. The agent should receive a compact evidence packet per structure family and request full rows only when necessary.

## Responsibilities

### Script responsibilities (no semantic decisions)

- Inventory files, sheet names, header rows, column names, dimensions and file SHA-256 hashes.
- Read all relevant text cells, including source, target, notes, context, reference sheets, specification examples and comments.
- Capture rich-text runs and character-level font colors when supported by the spreadsheet library. Record when rich-text extraction is unavailable. The current adapter does not OCR embedded images or screenshots; pass visual instructions separately and inspect them directly.
- Extract broad candidate spans: angle markup, `${...}` expressions, `{...}` placeholders, numbered brackets, square-bracket codes, hash controls/resources, printf placeholders, escaped newlines, pipes and project-specific scanner patterns.
- Preserve start/end offsets, full cell text, cell coordinate, Key, sheet, row, column, file, language/field role and parent/nested candidate relationships.
- Align translation/reference rows by stable Key, never by row number alone.
- Group by lexical family and normalized structure, count occurrences and unique forms, and choose diverse representative examples.
- Emit complete local indexes and compact agent packets. Keep all original workbooks unchanged.

### Agent responsibilities (two distinct stages)

**Stage A — semantic classification:**
- Read the identifier specification and compare source, Chinese reference/notes, target translation, context and visual/color evidence.
- Decide `match_whole`, `match_wrapper`, `match_span`, `leave_visible`, `ignore` or `manual_review`.
- Split a lexical family when the same shape has different semantic uses.
- Explain why the translator should or should not see each structure.

**Stage B — final consolidation (after Stage A is complete):**
- Review all approved decisions and individual regex fragments together.
- Resolve duplicates, incompatible scopes, overlaps and exceptions.
- Personally author the final combined `phrase_regex.txt` for each safe import scope.
- Add exact positive/negative tests and record the final expression in the registry.

The Agent is the only component that decides and consolidates production regex semantics. Python performs extraction before Stage A and deterministic validation after Stage B; Java only compiles the exact Agent-authored final file. Neither script may infer decisions or silently generate/overwrite the final regex.

## Recommended disk outputs

| File | Contents | Agent loading strategy |
|---|---|---|
| `summary.json` | Counts, hashes, schema mapping warnings, payload sizes | Read first |
| `workbook_catalog.json` | Sheet/header/column inventory | Read if mapping is unclear |
| `agent_review_packets.jsonl` | One compact packet per candidate family | First semantic review input |
| `spec_catalog.jsonl` | Full identifier specification rows | Query relevant rows on demand |
| `row_index.jsonl` | Full local row/cell values and Key mapping | Query only relevant Keys |
| `occurrences.jsonl` | Full candidate offsets, nested spans and cell provenance | Query only relevant families/Keys |
| `manifest.json` | Input and schema fingerprints | Cache invalidation |
| `project-rules.json` | Approved project/language-specific decisions and regexes | Reuse only for same project/spec scope |
| `validation.json` | Full-corpus regression results | Read errors and summary |

## Evidence packet minimum fields

Each packet should include:

- `family`, `kind`, `occurrences`, `unique_forms`, `files`, `roles`;
- representative raw token forms and full local offsets;
- 2-5 diverse examples with Key, sheet, row, cell, source context, target context, Chinese note/reference and rich-text runs;
- matched specification references as **lexical retrieval hints only**;
- risk flags for nested candidates, source/target mismatch, missing Key alignment, conflicting use or missing specification evidence;
- `agent_decision: PENDING`.

Do not include all workbook rows in the first model request. Use `query_evidence.py` to retrieve one family, Key or specification phrase at a time.

## Cache keys and invalidation

### Extraction cache

Key by:

`extractor_version + input_file_SHA256s + schema_SHA256 + scanner_config_SHA256 + relevant_options`

A changed file, header mapping, scanner pattern, example limit or extractor version invalidates the extraction cache. The current extractor implements `--reuse-if-identical` using these fingerprints.

### Semantic decision cache

Key by:

`project_id + identifier_spec_SHA256 + source/target language scope + Phrase import mode + normalized family signature + evidence fingerprint`

Reuse an approved decision only when all scope fields match. A new variant, changed specification, changed language pair, changed branch count or conflicting evidence must reopen the decision. The current package defines this cache key and registry discipline; semantic-decision cache automation is not yet implemented by the scripts.

### Token efficiency

- First pass: summary + family packets.
- Second pass: query specification rows and a few representative Keys for each family.
- Third pass: query only conflicts, nested expressions, new variants and low-confidence families.
- Full-corpus regression stays local; send only exceptions and aggregate counts to the agent.

Measure actual prompt tokens when the platform exposes them. UTF-8 byte reduction is only a proxy, not an exact token-saving percentage. Keep prompt/schema order stable when using a platform with prompt caching, but do not promise cache hits.

## Large workbooks

For large files, use streaming or SQLite-backed indexes rather than placing all rows in memory. If run-level color data is required, use a rich-text-capable reader or a separate color-preserving extraction pass. Never discard the original file or rich-text evidence to save tokens.


## Mandatory end-to-end sequence

`Python extract → Agent classify every candidate family → Agent consolidate approved rules into final Phrase expression → Python full-corpus validate → Java compile exact final file → Phrase pilot import/export.`

Do not collapse the two Agent stages. A family may be correctly classified but still be omitted or conflict during consolidation; the final regex must be reviewed as a whole. If validation returns errors, the Agent revises the final expression and reruns validation. Scripts never auto-fix it.

The full-corpus validator accepts `--combined-regex phrase_regex.txt` and compares the Agent-authored final expression against the union of approved rule spans on every indexed cell. It reports omissions or extra matches; it never edits the expression.
