#!/usr/bin/env python3
"""Retrieve bounded evidence by candidate family, row Key, or spec text."""
import argparse
import json
from pathlib import Path


def items(path):
    if not path.exists():
        return
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence", type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--family")
    g.add_argument("--key")
    g.add_argument("--spec-query")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--max-field-chars", type=int, default=800)
    a = p.parse_args()
    if not 1 <= a.limit <= 100:
        p.error("--limit must be 1..100")
    result = {"request": {"family": a.family, "key": a.key, "spec_query": a.spec_query},
              "packets": [], "rows": [], "occurrences": [], "spec_entries": []}
    if a.family:
        result["packets"] = [x for x in items(a.evidence / "agent_review_packets.jsonl") if x["family"] == a.family][:1]
        result["occurrences"] = [x for x in items(a.evidence / "occurrences.jsonl") if x["family"] == a.family][:a.limit]
        row_ids = {x["row_id"] for x in result["occurrences"]}
        result["rows"] = [x for x in items(a.evidence / "row_index.jsonl") if x["row_id"] in row_ids]
    elif a.key:
        result["rows"] = [x for x in items(a.evidence / "row_index.jsonl") if str(x.get("key", "")) == a.key][:a.limit]
        row_ids = {x["row_id"] for x in result["rows"]}
        result["occurrences"] = [x for x in items(a.evidence / "occurrences.jsonl") if x["row_id"] in row_ids][:a.limit * 20]
    else:
        q = a.spec_query.lower()
        result["spec_entries"] = [x for x in items(a.evidence / "spec_catalog.jsonl")
                                   if q in json.dumps(x, ensure_ascii=False).lower()][:a.limit]
    print(json.dumps(result, ensure_ascii=False, indent=2)[:a.max_field_chars * 20])

if __name__ == "__main__":
    main()
