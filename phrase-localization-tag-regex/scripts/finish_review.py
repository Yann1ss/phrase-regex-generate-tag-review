"""Validate a scope and deliver its populated HTML, optionally replaying reported issues."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parent
FORMATS = {"phrase-review/1", "phrase-review/2"}


def run(script, *args):
    """Run one pipeline stage; report which stage failed without a traceback wall."""
    result = subprocess.run([sys.executable, SCRIPTS / script, *args],
                            capture_output=True, text=True)
    if result.stdout.strip():
        print(result.stdout.strip())
    if result.returncode:
        detail = (result.stderr or result.stdout).strip().splitlines()
        tail = detail[-1] if detail else f"exit {result.returncode}"
        raise SystemExit(f"ERROR stage {script} failed: {tail}")


def tally(values):
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def diagnose(tags):
    """Classify one pair of ordinal tag sequences (phrase-review/2 semantics)."""
    source, target = tags
    here, there = tally(source), tally(target)
    missing = [k for k, n in here.items() for _ in range(max(0, n - there.get(k, 0)))]
    extra = [k for k, n in there.items() for _ in range(max(0, n - here.get(k, 0)))]
    if not missing and not extra:
        kind = "same" if source == target else "order"
    elif missing and extra:
        kind = "mismatch"
    else:
        kind = "missing" if missing else "extra"
    return {"diagnosis": kind, "missing": missing, "extra": extra,
            "tags": [list(side) for side in tags]}


def replay(report, rows):
    """Compare reported rows only when the original texts still agree."""
    if report.get("format") not in FORMATS:
        raise ValueError(f"Unsupported issue report format: {report.get('format')!r}")
    indexed = {(row["key"], row["location"]): row for row in rows}
    changes = []
    totals = {"replayed": 0, "stale": 0, "resolved": 0, "changed": 0}
    for issue in report["issues"]:
        row = indexed.get((issue["key"], issue["location"]))
        pair = [issue[k]["text"] for k in ("source", "target")]
        item = {"key": issue["key"], "location": issue["location"],
                "flagged": issue["flagged"],
                "reportedDiagnosis": issue.get("diagnosis"),
                "reportedMissing": issue.get("missing"),
                "reportedExtra": issue.get("extra"),
                "previousMismatch": issue["sequenceMismatch"]}
        if not row or row["pair"] != pair:
            item["status"] = "check-location-or-edited-text"
            totals["stale"] += 1
        else:
            tags = []
            for text, ranges in zip(pair, row["spans"]):
                encoded = text.encode("utf-16-le")
                tags.append([encoded[2 * a:2 * b].decode("utf-16-le") for a, b in ranges])
            current = diagnose(tags)
            item.update(status="replayed", currentTags=tags,
                        currentMismatch=tags[0] != tags[1], **current)
            before = issue.get("tags")
            item["changed"] = None if before is None else \
                [list(side) for side in before] != tags
            if item["changed"]:
                totals["changed"] += 1
            if not item["currentMismatch"]:
                totals["resolved"] += 1
            totals["replayed"] += 1
        changes.append(item)
    return changes, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--rules", required=True, type=Path)
    parser.add_argument("--regex-file", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path, help="Fresh output directory")
    parser.add_argument("--issues", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a fresh output directory for this review")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temp:
        folder = Path(temp) / "review"
        folder.mkdir()
        regex = folder / "phrase_regex.txt"
        regex.write_bytes(args.regex_file.read_bytes())
        run("validate_rules.py", "--rules", args.rules, "--evidence", args.evidence,
            "--combined-regex", regex, "--require-all-families",
            "--out", folder / "validation.json")
        run("java_pattern_check.py", "--regex-file", regex)
        html = folder / "tag-review.html"
        run("build_review.py", "--evidence", args.evidence, "--regex-file", regex,
            "--out", html)
        slot = '<script id="project" type="application/json">'
        project = json.loads(html.read_text(encoding="utf8").split(slot, 1)[1]
                             .split("</script>", 1)[0])
        if not project["rows"] or project["regex"] != regex.read_text(encoding="utf8").rstrip("\n"):
            raise ValueError("Missing rows or preview regex mismatch")
        summary = {}
        if args.issues:
            report = json.loads(args.issues.read_text(encoding="utf8"))
            changes, totals = replay(report, project["rows"])
            summary = {"reported": len(report["issues"]),
                       "reportFormat": report.get("format"),
                       "reportEngine": report.get("engine"),
                       "reportedDiagnosis": report.get("diagnosis"),
                       "reportedTokens": report.get("tokens"),
                       "omittedFromReport": report.get("omitted", 0),
                       **totals}
            (folder / "regression.json").write_text(
                json.dumps({"summary": summary, "rows": changes},
                           ensure_ascii=False, indent=2), encoding="utf8")
        folder.rename(args.out)
    print("Deliver together:", args.out / regex.name, args.out / html.name)
    if summary:
        print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
