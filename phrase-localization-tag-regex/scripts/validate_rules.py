#!/usr/bin/env python3
"""Validate tests and replay Phrase regex rules against every indexed text cell.

The evidence directory must come from extract_workbook_evidence.py. The rule
registry contains patterns[], decisions[] and tests[].
"""
import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ACTIONS = {"match_whole", "match_wrapper", "match_span", "leave_visible", "ignore", "manual_review"}
PATTERN_ACTIONS = {"match_whole", "match_wrapper", "match_span"}


def read_jsonl(path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rules", type=Path, required=True)
    p.add_argument("--evidence", type=Path)
    p.add_argument("--combined-regex", type=Path, help="Agent-authored final Phrase regex; validator never rewrites it")
    p.add_argument("--out", type=Path)
    p.add_argument("--require-all-families", action="store_true")
    a = p.parse_args()
    cfg = json.loads(a.rules.read_text(encoding="utf-8"))
    errors, warnings = [], []
    compiled = []
    for entry in cfg.get("patterns", []):
        try:
            compiled.append((entry.get("id", "unnamed"), entry["regex"], re.compile(entry["regex"])))
        except Exception as exc:
            errors.append({"type": "python-compile", "pattern": entry.get("id"), "error": str(exc)})
        if entry.get("action") not in PATTERN_ACTIONS:
            errors.append({"type": "invalid-production-pattern-action", "pattern": entry.get("id"),
                           "action": entry.get("action")})
    combined_rx = None
    if a.combined_regex:
        try:
            combined_text = a.combined_regex.read_text(encoding="utf-8").rstrip("\n")
            if not combined_text or "\n" in combined_text or "\r" in combined_text:
                raise ValueError("expected a non-empty single-line expression")
            combined_rx = re.compile(combined_text)
        except Exception as exc:
            errors.append({"type": "combined-regex-invalid", "file": str(a.combined_regex), "error": str(exc)})

    decisions = {}
    for decision in cfg.get("decisions", []):
        action = decision.get("action")
        family = decision.get("family")
        if action not in ACTIONS:
            errors.append({"type": "invalid-decision-action", "family": family, "action": action})
        decisions[family] = action

    for test in cfg.get("tests", []):
        text = test.get("text", "")
        hits = []
        for pid, _, rx in compiled:
            for m in rx.finditer(text):
                hits.append((m.start(), m.end(), pid, m.group(0)))
                if m.start() == m.end():
                    errors.append({"type": "zero-width-test", "name": test.get("name"), "pattern": pid})
        hits.sort(key=lambda x: (x[0], x[1], x[2]))
        got = [h[3] for h in hits]
        expected = test.get("expected_matches", [])
        if sorted(got) != sorted(expected):
            errors.append({"type": "test-mismatch", "name": test.get("name"),
                           "expected": expected, "actual": got})
        for left, right in zip(hits, hits[1:]):
            if left[1] > right[0]:
                errors.append({"type": "overlap-test", "name": test.get("name"),
                               "left": left, "right": right})
        for forbidden in test.get("forbidden_matches", []):
            if forbidden in got:
                errors.append({"type": "forbidden-match", "name": test.get("name"), "value": forbidden})
        if combined_rx:
            combined_got = [m.group(0) for m in combined_rx.finditer(text)]
            if sorted(combined_got) != sorted(expected):
                errors.append({"type": "combined-regex-test-mismatch", "name": test.get("name"),
                               "expected": expected, "actual": combined_got})

    counts = Counter()
    unclassified = set()
    if a.evidence:
        occ_by_cell = defaultdict(list)
        for occ in read_jsonl(a.evidence / "occurrences.jsonl"):
            cell_id = (occ["file"], occ["sheet"], occ["row"], occ["cell"])
            occ_by_cell[cell_id].append(occ)
        for row in read_jsonl(a.evidence / "row_index.jsonl"):
            for cell in row.get("cells", []):
                cell_id = (row["file"], row["sheet"], row["row"], cell["cell"])
                text = cell.get("value", "")
                occs = occ_by_cell.get(cell_id, [])
                protected = []
                for occ in occs:
                    action = decisions.get(occ["family"])
                    if action in ("leave_visible", "manual_review"):
                        protected.append((occ.get("start", 0), occ.get("end", 0),
                                          occ["family"], occ.get("value", ""), action))
                for occ in occs:
                    action = decisions.get(occ["family"])
                    if action is None:
                        start, end = occ.get("start", 0), occ.get("end", 0)
                        covered = any(ps <= start and end <= pe for ps, pe, _, _, pa in protected
                                      if pa in ("leave_visible", "manual_review"))
                        if not covered:
                            unclassified.add(occ["family"])
                            warnings.append({"type": "unclassified-family", "family": occ["family"],
                                             "file": occ["file"], "sheet": occ["sheet"],
                                             "row": occ["row"], "cell": occ["cell"]})
                hits = []
                for pid, _, rx in compiled:
                    for m in rx.finditer(text):
                        counts[pid] += 1
                        if m.start() == m.end():
                            errors.append({"type": "zero-width", "pattern": pid, "location": cell_id})
                        hits.append((m.start(), m.end(), pid, m.group(0)))
                hits.sort(key=lambda x: (x[0], x[1], x[2]))
                if combined_rx:
                    combined_hits = [(m.start(), m.end(), m.group(0)) for m in combined_rx.finditer(text)]
                    approved_spans = sorted((h[0], h[1], h[3]) for h in hits)
                    final_spans = sorted(combined_hits)
                    if approved_spans != final_spans:
                        errors.append({"type": "combined-regex-corpus-diff", "location": cell_id,
                                       "approved_rule_spans": approved_spans[:30],
                                       "final_expression_spans": final_spans[:30]})
                for left, right in zip(hits, hits[1:]):
                    if left[1] > right[0]:
                        errors.append({"type": "overlapping-rules", "location": cell_id,
                                       "left": left, "right": right})
                for hit in hits:
                    for start, end, family, token, action in protected:
                        if hit[0] < end and start < hit[1]:
                            errors.append({"type": "protected-span-hit", "action": action,
                                           "family": family, "token": token,
                                           "matched": hit[3], "location": cell_id})
                for occ in occs:
                    action = decisions.get(occ["family"])
                    if action == "match_whole":
                        start, end = occ.get("start", 0), occ.get("end", 0)
                        exact = [h for h in hits if h[0] == start and h[1] == end]
                        if not exact:
                            errors.append({"type": "whole-token-not-protected", "family": occ["family"],
                                           "token": occ.get("value", ""), "location": cell_id})
                    elif action in ("match_wrapper", "match_span"):
                        start, end = occ.get("start", 0), occ.get("end", 0)
                        overlap = [h for h in hits if h[0] < end and start < h[1]]
                        if not overlap:
                            warnings.append({"type": "approved-span-not-hit", "action": action,
                                             "family": occ["family"], "token": occ.get("value", ""),
                                             "location": cell_id})
        if a.require_all_families and unclassified:
            for family in sorted(unclassified):
                errors.append({"type": "unclassified-family-blocker", "family": family})

    report = {"verdict": "PASS" if not errors else "FAIL", "combined_regex_checked": bool(a.combined_regex), "errors": errors[:500],
              "error_count": len(errors), "warnings": warnings[:500], "warning_count": len(warnings),
              "unclassified_families": sorted(unclassified), "match_counts": dict(counts),
              "note": "Python preflight scans all indexed text cells. Run Java Pattern compilation and a real Phrase pilot import/export."}
    if a.out:
        a.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("errors", "warnings")}, ensure_ascii=False, indent=2))
    if errors:
        for e in errors[:12]:
            print(json.dumps(e, ensure_ascii=False))
    raise SystemExit(0 if not errors else 1)

if __name__ == "__main__":
    main()
