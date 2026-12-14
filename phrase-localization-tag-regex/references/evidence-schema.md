# Evidence and rule-registry schema

## Extractor outputs

`extract_workbook_evidence.py` writes JSONL indexes. Each record retains provenance: file, sheet, row, cell, column, header, Key, character offsets, full cell text and rich-text runs where available.

### Candidate packet

```json
{
  "family": "angle:device:branch-like",
  "kind": "angle",
  "occurrences": 42,
  "unique_forms": 3,
  "roles": {"translation": 42},
  "files": ["strings.xlsx"],
  "candidate_only": true,
  "agent_decision": "PENDING",
  "spec_refs_lexical_hints_only": [],
  "examples": []
}
```

The `family` is a lexical grouping hint only. It is not a semantic class.

## Decision registry

Use `examples/decision-registry.template.json` as the starting point. Each `decisions[]` item should contain:

```json
{
  "family": "angle:device:branch-like",
  "action": "leave_visible",
  "scope": {
    "project": "PROJECT_ID",
    "source_language": "en",
    "target_languages": ["ru"],
    "phrase_import_mode": "Convert to Phrase TMS tags"
  },
  "rationale": "The branch alternatives are editable wording; translators need the complete expression visible.",
  "evidence": [
    {"file": "identifier-spec.xlsx", "sheet": "Tags", "row": 12},
    {"file": "strings.xlsx", "sheet": "Sheet1", "row": 34, "key": "KEY-34"}
  ],
  "positive_examples": [],
  "negative_examples": ["<device=Tap@@Click@@Press>"],
  "confidence": "high",
  "review_status": "approved"
}
```

## Production pattern registry

Each `patterns[]` item should include:

- stable `id`;
- exact Java-compatible `regex`;
- `action` (`match_whole`, `match_wrapper` or `match_span` only);
- one or more family scopes or exact documented variants;
- rationale and evidence references;
- positive and negative tests;
- project/language/import-mode scope.

Do not create production patterns for `leave_visible`, `ignore` or `manual_review` decisions.

## Test schema

```json
{
  "tests": [
    {
      "name": "green fixed span only",
      "text": "<ask>RED@GREEN</ask>",
      "expected_matches": ["GREEN"],
      "forbidden_matches": ["RED", "<ask>", "@", "</ask>"]
    },
    {
      "name": "branch remains entirely visible",
      "text": "<device=Tap@@Click@@Press>",
      "expected_matches": [],
      "forbidden_matches": ["device", "Tap", "@@", "Click", "Press"]
    }
  ]
}
```

The validator checks exact match lists. Add tests for all important variants and boundary conditions, not just one example per broad syntax.
