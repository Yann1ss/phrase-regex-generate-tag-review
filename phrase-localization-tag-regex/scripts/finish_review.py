"""Validate a scope and deliver its populated HTML, optionally replaying reported issues."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPTS = Path(__file__).resolve().parent


def run(script, *args):
    subprocess.run([sys.executable, SCRIPTS / script, *args], check=True)


def replay(report, rows):
    """Compare reported examples only when the original texts still agree."""
    if report.get("format") != "phrase-review/1":
        raise ValueError("Unsupported issue report format")
    indexed = {(row["key"], row["location"]): row for row in rows}
    changes = []
    for issue in report["issues"]:
        row = indexed.get((issue["key"], issue["location"]))
        pair = [issue[k]["text"] for k in ("source", "target")]
        item = {"key": issue["key"], "location": issue["location"],
                "flagged": issue["flagged"], "previousMismatch": issue["sequenceMismatch"]}
        if not row or row["pair"] != pair:
            item["status"] = "check-location-or-edited-text"
        else:
            tags = []
            for text, ranges in zip(pair, row["spans"]):
                encoded = text.encode("utf-16-le")
                tags.append([encoded[2*a:2*b].decode("utf-16-le") for a, b in ranges])
            item.update(status="replayed", currentTags=tags, currentMismatch=tags[0] != tags[1])
        changes.append(item)
    return changes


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
            "--combined-regex", regex, "--require-all-families", "--out", folder / "validation.json")
        run("java_pattern_check.py", "--regex-file", regex)
        html = folder / "tag-review.html"
        run("build_review.py", "--evidence", args.evidence, "--regex-file", regex, "--out", html)
        slot = '<script id="project" type="application/json">'
        project = json.loads(html.read_text(encoding="utf8").split(slot, 1)[1].split("</script>", 1)[0])
        if not project["rows"] or project["regex"] != regex.read_text(encoding="utf8").rstrip("\n"):
            raise ValueError("Missing rows or preview regex mismatch")
        if args.issues:
            changes = replay(json.loads(args.issues.read_text(encoding="utf8")), project["rows"])
            (folder / "regression.json").write_text(
                json.dumps(changes, ensure_ascii=False, indent=2), encoding="utf8")
        folder.rename(args.out)
    print("Deliver together:", args.out / regex.name, args.out / html.name)


if __name__ == "__main__":
    main()
