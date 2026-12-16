# Skill smoke tests

The sample rules and sample workbook are deliberately illustrative. They are not a production project profile.

Run:

```bash
python scripts/extract_workbook_evidence.py --translation tests/sample-corpus.xlsx --out /tmp/phrase-evidence
python scripts/validate_rules.py --rules tests/sample-rules.json --evidence /tmp/phrase-evidence --out /tmp/validation.json --require-all-families
# After the Agent has authored /tmp/phrase_regex.txt from approved decisions:
python scripts/java_pattern_check.py --regex-file /tmp/phrase_regex.txt
```

`richtext-smoke.xlsx` contains a cell with red and green rich-text runs. Run the extractor against it and inspect the `rich_text_runs` field in `agent_review_packets.jsonl`. The expected result is that RGB color metadata and run offsets are preserved.

A passing local test does not prove Phrase server import acceptance. Always run a small Phrase pilot Job and round-trip export.

## Printf placeholder regression

The illustrative rule registry includes separate `%s` and `%d` rules and positive tests. This guards against dropping a conversion type when a real corpus contains multiple printf placeholders. For a production project, approve each observed form from its own specification and corpus evidence; this smoke test is not a universal production rule set.

## Workflow regression (v2.0.7)

The production sequence is Python extraction → Agent semantic decisions → Agent consolidation into `phrase_regex.txt` → Python full-corpus validation → Java compilation of that exact file. The Java checker must not create or rewrite the final regex from `patterns[]`.

## Preview regression (v2.1.0)

After the extraction above, run from the skill root:

```bash
python scripts/validate_rules.py --rules tests/sample-rules.json --evidence /tmp/phrase-evidence --combined-regex tests/sample-phrase-regex.txt --require-all-families
python scripts/java_pattern_check.py --regex-file tests/sample-phrase-regex.txt
python scripts/build_review.py --evidence /tmp/phrase-evidence --regex-file tests/sample-phrase-regex.txt --out /tmp/tag-review.html
```

Expect six pairs, five matches per side, zero differences and Java mode. In K-ASK only GREEN is marked. Remove GREEN from the translation, check the unmatched source tag and JavaScript mode, save a copy and reopen.

## Browser regression (v2.2.0 / v2.3.0)

Install Playwright and provide Chromium on PATH: `python -m playwright install chromium`. From the skill root:

```bash
python tests/reviewer_browser.py
```

Covers chip filters (all / oneSidedExtra / matched / with / without / flagged), row flagging, hover and focus-visible tag effects across all three themes, issue export with `phrase-review/2` field validation (`diagnosis`, `tokens`, segment concatenation), reload clearing filters, invalid regex disabling statistics, column remapping and 10 000-row pagination at 60 per page.

## Offline pipeline regression (v2.3.0)

No JVM required:

```bash
python tests/pipeline_offline.py
```

Covers `diagnose()` (same / order / missing / extra / mismatch), `replay()` v2 semantics (resolved, changed, stale location detection, `phrase-review/1` backward compatibility) and `build_review.py` HTML embedding (payload regex and rows, UTF-16 spans, mapped columns, embedded library retained).

`finish_review.py` needs a JDK 17+ with `JAVA_HOME` set or `javac`/`java` on PATH for the Java compilation gate; without a JVM the stage stops with a one-line error naming the missing setup.
