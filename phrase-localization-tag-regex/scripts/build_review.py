"""Replay one approved expression with Java and embed the translation pairs offline."""
import argparse
import json
import re
from pathlib import Path

import jpype

ROOT = Path(__file__).resolve().parents[1]


def java_spans(pattern, text):
    matcher = pattern.matcher(text)
    spans = []
    while matcher.find():
        if matcher.start() == matcher.end():
            raise ValueError("Zero-width Java match")
        spans.append([matcher.start(), matcher.end()])
    return spans


def python_spans(pattern, text):
    # Browser and Java indices count UTF-16 units, Python indexes code points.
    offsets = [0]
    for char in text:
        offsets.append(offsets[-1] + 1 + (ord(char) > 65535))
    return [[offsets[m.start()], offsets[m.end()]] for m in pattern.finditer(text)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--regex-file", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    regex = args.regex_file.read_text(encoding="utf8").rstrip("\n")
    if not regex or "\n" in regex:
        parser.error("Expected one non-empty regex line")
    jpype.startJVM()
    java = jpype.java.util.regex.Pattern.compile(regex)
    python = re.compile(regex)
    catalog = json.loads((args.evidence / "workbook_catalog.json").read_text(encoding="utf8"))
    mapped = {(item["file"], item["sheet"]): item["mapped_fields"] for item in catalog
              if "source" in item["mapped_fields"]}
    rows = []
    totals = [0, 0]
    differences = 0
    with (args.evidence / "row_index.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["role"] != "translation":
                continue
            fields = row["fields"]
            if (row["file"], row["sheet"]) not in mapped:
                parser.error(f"Check source mapping: {row['row_id']}")
            pair = [str(fields.get(key) or "") for key in ("source", "target")]
            spans = []
            tags = []
            for side, text in enumerate(pair):
                matches = java_spans(java, text)
                if matches != python_spans(python, text):
                    parser.error(f"Java/Python mismatch: {row['row_id']} side {side}")
                tags.append([m.group() for m in python.finditer(text)])
                spans.append(matches)
                totals[side] += len(matches)
            differences += tags[0] != tags[1]
            rows.append(dict(key=row["key"] or str(row["row"]), location=row["row_id"],
                             columns=mapped[row["file"], row["sheet"]], pair=pair, spans=spans))
    if not rows:
        parser.error("No translation rows")
    template = (ROOT / "assets/tag-reviewer.html").read_text(encoding="utf8")
    payload = json.dumps(dict(regex=regex, rows=rows), separators=(",", ":")).replace("<", r"\u003c")
    marker = '<script id="project" type="application/json">null</script>'
    if template.count(marker) != 1:
        parser.error("Missing reviewer data slot")
    args.out.write_text(template.replace(marker, marker.replace("null", payload)), encoding="utf8")
    print(f"Java/Python agreed on {len(rows)} rows. Source/target matches: {totals}. Different pairs: {differences}")


if __name__ == "__main__":
    main()
