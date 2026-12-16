# Agent review prompt template

Use after running `extract_workbook_evidence.py`. Replace placeholders and read only the compact packets first.

```text
You are classifying localization markup for Phrase TMS import-time Convert to Phrase TMS tags.

Project: [PROJECT_ID]
Source language: [SOURCE_LANGUAGE]
Target languages: [TARGET_LANGUAGES]

Inputs:
- Identifier specification: [SPEC_FILE_OR_EVIDENCE_INDEX]
- Translation workbooks: [FILES]
- Chinese source/MT reference: [FILES_OR_IN-WORKBOOK_NOTES]
- Compact candidate packets: evidence/agent_review_packets.jsonl
- On-demand indexes: query_evidence.py (--family / --key / --spec-query)

Start with summary.json and the workbook catalog. Review every family in the packets; pull extra Keys or spec rows only when evidence is insufficient. Never load full workbook rows into the prompt.

Return exactly one action per family or scoped subfamily:
match_whole | match_wrapper | match_span | leave_visible | ignore | manual_review

For each decision emit one JSON object:
{"family": "...", "action": "...", "scope": "project/language/file-sheet", "evidence": ["spec row id / key / cell"], "rationale": "one sentence", "positive": ["exact token"], "negative": ["exact substring that must NOT match"], "confidence": 0.0-1.0, "exceptions": [...]}

Grounding rules:
- Classify by project semantics, never syntax shape. Correlate spec, source text, Key/context, Chinese reference, existing target translation (evidence, not authority) and rich-text colors.
- A branch expression with translatable alternatives stays leave_visible; no inner token may become a tag.
- A runtime/database expression with fixed lookup arguments is match_whole when the spec confirms it; readable strings inside arguments are keys, not UI text.
- Formatting wrappers are match_wrapper; inner wording stays editable. Boundary delimiters count as wrapper only on spec confirmation.
- Color-coded fixed spans are match_span with exact run boundaries; never infer boundaries from position.
- Notes examples are not an inventory. Classify every candidate family found in the corpus.
- printf placeholders: record every observed specifier and count. Each approved specifier needs a rule, a positive test, and presence in the final combined expression. No %[A-Za-z] catch-all without spec support and full negative testing.
- Conflicting or missing evidence → manual_review. Do not write production regex until every family has a decision or an explicit review status.

After decisions are approved, run the separate consolidation stage yourself: resolve duplicates and scope conflicts, then author the final one-line-per-scope phrase_regex.txt with literal | alternation. Python/Java validate your file; they never author, merge or rewrite it. On validator failure, revise the expression yourself and rerun both validators. Report any structure one global regex cannot express instead of guessing.

If the user returns a phrase-issues.json (phrase-review/2): read engine first (JavaScript means an edited trial, not the delivered expression), then diagnosis and tokens.missingInTarget/extraInTarget for rule gaps or overmatch, then the individual rows (diagnosis, missing[], extra[], tags, source/target segments with UTF-16 spans). Disposition every row as translation defect, legitimate reorder, rule overmatch, rule gap, or needs-confirmation. Never shrink protection to reduce the difference count; re-extract when locations no longer resolve; rerun finish_review.py --issues in a fresh directory and compare regression sequences.
```

## Mandatory final answer format

When the user asks for the regex, lead with the paste-ready value: one single-line combined Java Pattern per import scope in a plain fenced code block containing only the expression — approved alternatives joined with literal `|`, no JSON, quotes, comments, filenames or line breaks. Unmergeable scopes get one block each, scope named outside. If specification evidence is missing or validation fails, state the blocker and request the missing input instead of inventing a production regex; label drafts non-production. Coverage and validation notes follow the block, never replace it.
