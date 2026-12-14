# Agent review prompt template

Use this prompt after running `extract_workbook_evidence.py`. Replace the placeholders and attach/read only the compact packet first.

```text
You are classifying localization markup for Phrase TMS import-time Convert to Phrase TMS tags.

Project: [PROJECT_ID]
Source language: [SOURCE_LANGUAGE]
Target languages: [TARGET_LANGUAGES]
Phrase import mode: Phrase TMS / Convert to Phrase TMS tags

Inputs available:
- Identifier specification: [SPEC_FILE_OR_EVIDENCE_INDEX]
- Translation workbooks: [FILES]
- Chinese source/MT/reference: [FILES_OR_IN-WORKBOOK_NOTES]
- Compact candidate packets: evidence/agent_review_packets.jsonl
- Full local evidence indexes: evidence/row_index.jsonl and evidence/occurrences.jsonl

First inspect summary.json and the workbook catalog. Then review every candidate family in the compact packets. Use query_evidence.py to retrieve exact specification rows and additional Keys when evidence is insufficient. Do not load all workbook rows into the prompt unless a targeted family requires it.

For every meaningful family or scoped subfamily, return exactly one action:
- match_whole
- match_wrapper
- match_span
- leave_visible
- ignore
- manual_review

For each decision, include the project/language scope, exact evidence references, rationale, positive examples, negative examples, confidence and any exceptions. Correlate the identifier specification with source text, Chinese notes/reference, target translation, Key/context and rich-text colors. Existing translations are evidence, not authority.

Important:
- Do not classify by syntax shape alone.
- A semantic branch expression may contain translatable alternatives but must remain completely visible as ordinary text. No inner token may be converted to a Phrase tag.
- A pure runtime/database expression may need whole-expression protection, including human-readable strings that are actually lookup keys.
- Formatting wrappers should be protected without hiding inner translatable text.
- Color-coded fixed spans require exact color/run boundaries; never infer them from position alone.
- The examples in project notes are not an exhaustive inventory. Classify all other candidate variables, placeholders, markup and control codes found in the full corpus.
- For printf-style placeholders, inventory every observed conversion form and count (`%s`, `%d`, positional/width/precision variants, etc.). Do not assume `%d` is the only type. If `%s` occurs and the evidence confirms it is an immutable substitution, it must have an approved rule, positive test and presence in the final combined expression. Do not use a broad `%[A-Za-z]` catch-all without explicit specification support and full negative testing.
- Do not write production regex until all relevant candidate families have a decision or an explicit manual-review status.

After decisions are approved, perform a **separate Agent consolidation stage**: review all approved rule fragments, resolve duplicates and scope conflicts, and personally author the final one-line-per-scope `phrase_regex.txt` using literal `|` alternation. Do not ask Python to decide, merge, simplify or generate the final production expression. Python is used first for corpus extraction and later for deterministic full-corpus validation; Java is used only to compile the exact Agent-authored `phrase_regex.txt`. If either validator fails, inspect its diagnostics, revise the expression as the Agent, and rerun both validators. Report any structure that cannot be represented safely by one global regex instead of guessing.
```


## Mandatory final answer format

When the user asks for the regex, return the exact Phrase TMS import value first: one single-line combined Java Pattern in a plain fenced code block containing only the regex. For a single import scope, join all approved alternatives with literal `|`; do not provide only a table or separate per-token rules. Do not wrap the expression in JSON, quotes, comments, filenames, or line breaks. If scopes cannot safely be combined, provide one expression per scope. If required project specification evidence is missing or validation fails, do not invent a production regex; state the blocker and request the missing evidence. Coverage and validation notes follow the paste-ready expression, never replace it.
