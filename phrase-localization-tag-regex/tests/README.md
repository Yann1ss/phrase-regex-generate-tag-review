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


## v2.0.7 workflow regression

The production sequence is Python extraction → Agent semantic decisions → Agent consolidation into `phrase_regex.txt` → Python full-corpus validation → Java compilation of that exact file. The Java checker must not create or rewrite the final regex from `patterns[]`.

### v2.0.7
- Formalized the two separate Agent stages: semantic classification, then final regex consolidation.
- Python extracts before Agent review and validates the Agent-authored combined expression afterward. Java compiles that exact expression.
- The Java checker no longer generates or overwrites `phrase_regex.txt`; the sample combined regex fixture now includes `%s` and `%d`.

### v2.1.0 preview regression

After the extraction above, run from the skill root:

```bash
python scripts/validate_rules.py --rules tests/sample-rules.json --evidence /tmp/phrase-evidence --combined-regex tests/sample-phrase-regex.txt --require-all-families
python scripts/java_pattern_check.py --regex-file tests/sample-phrase-regex.txt
python scripts/build_review.py --evidence /tmp/phrase-evidence --regex-file tests/sample-phrase-regex.txt --out /tmp/tag-review.html
```

Expect six pairs, five matches per side, zero differences and Java mode. In K-ASK only GREEN is marked. Remove GREEN from the translation, check the unmatched source tag and JavaScript mode, save a copy and reopen. Check that the change persists.

### v2.2.0

Install Playwright in the test environment and provide Chromium on PATH or run `python -m playwright install chromium`. Run `python tests/reviewer_browser.py` from the skill directory. Also follow [the review loop](../references/reviewer.md) with the generated Java report. Test inputs should include an order-only difference and a manually flagged matched pair.
