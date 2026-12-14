#!/usr/bin/env python3
"""Non-semantic XLSX pre-extractor for Phrase localization-tag review.

The script scans every text cell, preserves cell/run formatting evidence,
collects lexical candidates, groups repeated structures and writes compact
Agent packets plus complete local indexes. It never classifies translatability.
"""
from __future__ import annotations
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from openpyxl import load_workbook

VERSION = "2.0.7"
try:
    from openpyxl.cell.rich_text import CellRichText, TextBlock
except Exception:  # older openpyxl
    CellRichText = ()
    TextBlock = ()

DEFAULT_SCHEMA = {
    "translation": {
        "header_row": 1,
        "columns": {
            "key": ["Ukey", "UKEY", "Key", "key"],
            "source": ["原文", "Source", "source", "English", "EN"],
            "target": ["译文", "Target", "target", "RU", "zh-TW", "zh-CN"],
            "note": ["备注", "本地化备注", "Note", "Localization Note"],
            "context": ["上下文", "关联词条", "翻译指南", "Context", "Usage"]
        }
    },
    "reference": {
        "header_row": 1,
        "columns": {
            "key": ["Key", "Ukey", "UKEY", "key"],
            "zh": ["中文原文", "原文", "ZH", "zh-CN", "Chinese"],
            "en": ["EN", "英文参考", "English", "Machine English"],
            "note": ["备注", "Note"]
        }
    },
    "specification": {
        "header_row": 1,
        "columns": {
            "category": ["类别", "Category"],
            "identifier": ["标签", "标识符", "Identifier", "Tag"],
            "function": ["用途", "功能", "Purpose", "Function"],
            "handling": ["本地化处理", "本地化要求", "Localization handling", "Handling"],
            "examples": ["实际使用实例", "示例", "Examples", "Example"],
            "note": ["说明", "备注", "Note", "Description"]
        }
    }
}

SCANNERS = [
    ("social_topic", re.compile(r"<a\s+socialHot=[0-9]+>#[^#<>\r\n]+#</a>")),
    ("ask_compound", re.compile(r"<ask>[^<>\r\n]*</ask>")),
    ("angle", re.compile(r"<[^<>\r\n]{1,500}>")),
    ("double_curly", re.compile(r"\{\{[^{}\r\n]{1,160}\}\}")),
    ("dollar_variable", re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*")),
    ("numbered_bracket", re.compile(r"【[^】\r\n]{1,160}】")),
    ("curly", re.compile(r"(?<!\$)\{[^{}\r\n]{1,160}\}")),
    ("square", re.compile(r"\[[^\[\]\r\n]{1,160}\]")),
    ("hash", re.compile(r"##[^#\r\n]{1,160}##|#[A-Za-z_][A-Za-z0-9_]*(?:\([^()\r\n]{0,160}\))?|#[0-9]{1,12}")),
    ("printf", re.compile(r"%(?:\d+\$)?[-+ #0]*\d*(?:\.\d+)?[A-Za-z%]")),
    ("escape", re.compile(r"\\[nrt]")),
    ("double_at", re.compile(r"@@")),
    ("single_at", re.compile(r"@")),
    ("pipe", re.compile(r"\|{1,3}")),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def jsonl_write(path: Path, items):
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")


def text_value(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def color_value(color: Any):
    if color is None:
        return None
    kind = getattr(color, "type", None)
    result = {"type": kind}
    active_field = {"rgb": "rgb", "indexed": "indexed", "theme": "theme"}.get(kind)
    if active_field:
        value = getattr(color, active_field, None)
        if value is not None:
            result[active_field] = str(value) if active_field == "rgb" else value
    tint = getattr(color, "tint", None)
    if tint not in (None, 0):
        result["tint"] = tint
    return result


def nearby_rich_runs(runs, start, end, pad=120, limit=24):
    if not runs:
        return []
    left, right = max(0, start - pad), end + pad
    selected = []
    offset = 0
    for run in runs:
        value = run.get("text", "")
        run_start, run_end = offset, offset + len(value)
        if run_end >= left and run_start <= right:
            selected.append({**run, "run_start": run_start, "run_end": run_end})
        offset = run_end
    if len(selected) > limit:
        selected = selected[:limit]
    return selected


def rich_runs(value: Any):
    runs = []
    if CellRichText and isinstance(value, CellRichText):
        for part in value:
            if TextBlock and isinstance(part, TextBlock):
                runs.append({"text": part.text, "font_color": color_value(getattr(part.font, "color", None)),
                             "bold": getattr(part.font, "b", None), "italic": getattr(part.font, "i", None)})
            else:
                runs.append({"text": str(part), "font_color": None})
    return runs


def scan_balanced_templates(text: str):
    """Capture ${...} as a complete span while respecting nested braces/quotes."""
    hits = []
    i = 0
    while i < len(text) - 1:
        if text.startswith("${", i):
            start = i
            depth = 1
            j = i + 2
            quote = None
            escaped = False
            while j < len(text):
                ch = text[j]
                if quote:
                    if escaped:
                        escaped = False
                    elif ch == "\\":
                        escaped = True
                    elif ch == quote:
                        quote = None
                else:
                    if ch in ("'", '"', "`"):
                        quote = ch
                    elif ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            hits.append({"kind": "template", "value": text[start:j + 1],
                                         "start": start, "end": j + 1})
                            i = j
                            break
                j += 1
        i += 1
    return hits


def family_for(kind: str, value: str) -> str:
    if kind == "social_topic":
        return "compound:socialHot"
    if kind == "ask_compound":
        return "compound:ask"
    if kind == "double_curly":
        return "double_curly:template"
    if kind == "dollar_variable":
        return "dollar:named-variable"
    if kind == "template":
        m = re.match(r"\$\{\s*([A-Za-z_$][A-Za-z0-9_.$]*)", value)
        return "template:" + (m.group(1) if m else "expression")
    if kind == "angle":
        m = re.match(r"<\s*(/?)\s*([A-Za-z][A-Za-z0-9:_-]*)", value)
        if not m:
            return "angle:other"
        tag = m.group(2)
        if m.group(1):
            return f"angle:{tag}:close"
        body = value[1:-1]
        if "@@" in body or re.search(r"\b(?:device|sex|plurality|npcsex|controlledsex)\s*=", body, re.I):
            return f"angle:{tag}:branch-like"
        if "=" in body or re.search(r"\s+[A-Za-z_][\w:-]*\s*=", body):
            return f"angle:{tag}:parameterized-open"
        return f"angle:{tag}:open"
    if kind == "numbered_bracket":
        m = re.search(r":([A-Za-z][A-Za-z0-9_-]*)】$", value)
        return "numbered_bracket:" + (m.group(1) if m else "other")
    if kind == "curly":
        if re.fullmatch(r"\{\d+\}", value):
            return "curly:ordinal"
        if re.fullmatch(r"\{\d+:[^{}]+\}", value):
            return "curly:formatted"
        return "curly:expression"
    if kind == "square":
        return "square:expression"
    if kind == "hash":
        if value.startswith("##"):
            return "hash:double-delimited"
        m = re.match(r"#([A-Za-z_][A-Za-z0-9_]*)\(", value)
        if m:
            return "hash:function:" + m.group(1)
        if re.fullmatch(r"#\d+", value):
            return "hash:numeric"
        m = re.match(r"#([A-Za-z_][A-Za-z0-9_]*)", value)
        return "hash:control-or-resource:" + (m.group(1) if m else "other")
    if kind == "printf":
        return "printf:placeholder"
    if kind == "escape":
        return "escape:" + value
    if kind == "double_at":
        return "separator:double-at"
    if kind == "single_at":
        return "separator:at"
    if kind == "pipe":
        return "separator:pipe"
    return kind


def scan_candidates(text: str, extra_patterns=None):
    hits = scan_balanced_templates(text)
    for kind, pattern in SCANNERS:
        for match in pattern.finditer(text):
            hits.append({"kind": kind, "value": match.group(0),
                         "start": match.start(), "end": match.end()})
    for item in extra_patterns or []:
        try:
            pattern = re.compile(item["regex"])
        except Exception as exc:
            raise ValueError(f"Invalid extra candidate scanner {item.get('id')}: {exc}")
        for match in pattern.finditer(text):
            hits.append({"kind": "extra:" + item.get("id", "unnamed"), "value": match.group(0),
                         "start": match.start(), "end": match.end()})
    dedup = {}
    for hit in hits:
        key = (hit["start"], hit["end"], hit["value"], hit["kind"])
        dedup[key] = hit
    hits = sorted(dedup.values(), key=lambda x: (x["start"], -(x["end"] - x["start"]), x["kind"]))
    for hit in hits:
        hit["family"] = family_for(hit["kind"], hit["value"])
        parents = [p for p in hits if p is not hit and p["start"] <= hit["start"]
                   and hit["end"] <= p["end"] and (p["start"], p["end"]) != (hit["start"], hit["end"])]
        if parents:
            parent = min(parents, key=lambda x: x["end"] - x["start"])
            hit["inside_parent"] = parent["family"]
    return hits


def aliases_for(schema, role):
    return schema.get(role, {}).get("columns", {})


def map_headers(headers, schema, role):
    aliases = aliases_for(schema, role)
    index = {str(v).strip(): i for i, v in enumerate(headers) if v is not None}
    mapped = {}
    for field, options in aliases.items():
        if isinstance(options, str):
            options = [options]
        for name in options:
            if name in index:
                mapped[field] = index[name]
                break
    return mapped


def cell_plain(cell):
    return text_value(cell.value)


def read_workbook(path: Path, role: str, schema: dict, extra_patterns):
    try:
        wb = load_workbook(path, data_only=True, rich_text=True)
        rich_supported = True
    except TypeError:
        wb = load_workbook(path, data_only=True)
        rich_supported = False
    sheets = []
    rows = []
    occurrences = []
    specs = []
    warnings = []
    role_cfg = schema.get(role, {})
    header_row = int(role_cfg.get("header_row", 1))
    for ws in wb.worksheets:
        if header_row < 1:
            warnings.append(f"{path.name}/{ws.title}: invalid header_row {header_row}")
            continue
        headers = [cell_plain(c).strip() for c in ws[header_row]]
        mapped = map_headers(headers, schema, role)
        sheets.append({"file": path.name, "sheet": ws.title, "header_row": header_row,
                       "headers": headers, "mapped_fields": {k: headers[v] for k, v in mapped.items()},
                       "max_row": ws.max_row, "max_column": ws.max_column})
        if role in ("translation", "reference") and role_cfg.get("columns"):
            needed = ["key"] if role == "reference" else ["source", "target"]
            missing = [x for x in needed if x not in mapped]
            if missing:
                warnings.append(f"{path.name}/{ws.title}: schema fields not found: {missing}; scanned cells but did not map them")
        for row_num in range(header_row + 1, ws.max_row + 1):
            cells = []
            mapped_values = {}
            row_comments = []
            for col_num in range(1, ws.max_column + 1):
                cell = ws.cell(row_num, col_num)
                value = cell_plain(cell)
                if value == "":
                    continue
                runs = rich_runs(cell.value)
                cell_item = {"cell": cell.coordinate, "column": cell.column_letter,
                             "header": headers[col_num - 1] if col_num - 1 < len(headers) else "",
                             "value": value, "rich_text_runs": runs,
                             "cell_font_color": color_value(getattr(cell.font, "color", None))}
                if cell.comment:
                    cell_item["comment"] = cell.comment.text
                    row_comments.append({"cell": cell.coordinate, "text": cell.comment.text})
                cells.append(cell_item)
                for field, index in mapped.items():
                    if index + 1 == col_num:
                        mapped_values[field] = value
            if not cells:
                continue
            key = mapped_values.get("key", "")
            row_obj = {"file": path.name, "role": role, "sheet": ws.title, "row": row_num,
                       "row_id": f"{path.name}|{ws.title}|{row_num}", "key": key,
                       "fields": mapped_values, "cells": cells, "comments": row_comments,
                       "rich_text_supported": rich_supported}
            rows.append(row_obj)
            if role == "specification":
                specs.append({"id": f"{path.name}!{ws.title}!{row_num}", **mapped_values,
                              "raw_cells": cells})
            for cell_item in cells:
                text = cell_item["value"]
                hits = scan_candidates(text, extra_patterns)
                for hit in hits:
                    occ = {"family": hit["family"], "kind": hit["kind"], "value": hit["value"],
                           "start": hit["start"], "end": hit["end"], "cell_text": text,
                           "file": path.name, "role": role, "sheet": ws.title, "row": row_num,
                           "row_id": row_obj["row_id"], "key": key, "cell": cell_item["cell"],
                           "column": cell_item["column"], "header": cell_item["header"],
                           "inside_parent": hit.get("inside_parent", ""),
                           "context": text[max(0, hit["start"] - 100):min(len(text), hit["end"] + 100)],
                           "rich_text_runs": cell_item["rich_text_runs"]}
                    occurrences.append(occ)
    wb.close()
    return sheets, rows, occurrences, specs, warnings


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--translation", action="append", type=Path, required=True,
                    help="Translation workbook; repeat for multiple files")
    ap.add_argument("--reference", action="append", type=Path, default=[],
                    help="Optional Chinese/source reference workbook; repeatable")
    ap.add_argument("--spec", action="append", type=Path, default=[],
                    help="Optional identifier-spec workbook; repeatable")
    ap.add_argument("--schema", type=Path, help="JSON column/header mapping; defaults are aliases only")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--examples", type=int, default=4)
    ap.add_argument("--reuse-if-identical", action="store_true")
    args = ap.parse_args()
    if not 1 <= args.examples <= 12:
        ap.error("--examples must be 1..12")
    schema = load_json(args.schema) if args.schema else DEFAULT_SCHEMA
    schema_bytes = json.dumps(schema, ensure_ascii=False, sort_keys=True).encode("utf-8")
    all_inputs = [(p, "translation") for p in args.translation] + [(p, "reference") for p in args.reference] + [(p, "specification") for p in args.spec]
    for path, _ in all_inputs:
        if not path.exists():
            ap.error(f"Input file not found: {path}")
    fingerprints = {f"{role}:{idx}:{p.name}": sha256(p) for idx, (p, role) in enumerate(all_inputs)}
    manifest = {"extractor_version": VERSION, "extractor_sha256": sha256(Path(__file__)),
                "file_sha256": fingerprints,
                "schema_sha256": hashlib.sha256(schema_bytes).hexdigest(),
                "max_examples": args.examples}
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "manifest.json"
    required_outputs = ["summary.json", "agent_review_packets.jsonl", "row_index.jsonl",
                        "occurrences.jsonl", "spec_catalog.jsonl", "workbook_catalog.json"]
    if args.reuse_if_identical and manifest_path.exists():
        old = load_json(manifest_path)
        if old == manifest and all((args.out / name).exists() for name in required_outputs):
            print(json.dumps({"cache": "reused", "manifest": manifest}, ensure_ascii=False, indent=2))
            return
    extra = schema.get("extra_candidate_regexes", [])
    all_sheets, all_rows, all_occurrences, all_specs, warnings = [], [], [], [], []
    if not args.spec:
        warnings.append("No identifier specification workbook supplied; classify only what the available notes prove and mark uncertain families manual_review.")
    if not args.reference:
        warnings.append("No separate reference workbook supplied; inspect in-workbook notes, comments and user-provided reference material.")
    for path, role in all_inputs:
        sheets, rows, occs, specs, warns = read_workbook(path, role, schema, extra)
        all_sheets.extend(sheets); all_rows.extend(rows); all_occurrences.extend(occs)
        all_specs.extend(specs); warnings.extend(warns)
        if role == "translation" and not rows:
            warnings.append(f"{path.name}: no non-empty translation rows found")
    ref_by_key = {}
    ref_duplicates = []
    for row in all_rows:
        if row["role"] == "reference" and row["key"]:
            if row["key"] in ref_by_key:
                ref_duplicates.append(row["key"])
            else:
                ref_by_key[row["key"]] = row
    unmatched_translation_keys = []
    for row in all_rows:
        if row["role"] == "translation":
            row["aligned_references"] = [ref_by_key[row["key"]]] if row["key"] in ref_by_key else []
            if args.reference and row["key"] and row["key"] not in ref_by_key:
                unmatched_translation_keys.append(row["key"])
    spec_text = "\n".join(json.dumps(s, ensure_ascii=False) for s in all_specs)
    groups = {}
    for occ in all_occurrences:
        if occ["role"] == "specification":
            continue
        fam = occ["family"]
        group = groups.setdefault(fam, {"family": fam, "kind": occ["kind"], "occurrences": 0,
                                       "forms": set(), "roles": collections.Counter(),
                                       "files": set(), "examples": []})
        group["occurrences"] += 1
        group["forms"].add(occ["value"])
        group["roles"][occ["role"]] += 1
        group["files"].add(occ["file"])
        if len(group["examples"]) < args.examples * 5:
            group["examples"].append(occ)
    row_by_id = {r["row_id"]: r for r in all_rows}
    def short_value(value, limit=260):
        value = str(value if value is not None else "")
        return value if len(value) <= limit else value[:limit] + "..."
    packets = []
    for fam, group in sorted(groups.items(), key=lambda kv: (-kv[1]["occurrences"], kv[0])):
        examples = []
        seen = set()
        for ex in group["examples"]:
            sig = (ex["value"], ex["file"], ex["role"], ex["header"])
            if sig in seen:
                continue
            seen.add(sig)
            row = row_by_id.get(ex["row_id"])
            example = {k: ex.get(k) for k in ("value", "file", "role", "sheet", "row", "key", "cell",
                                                "header", "start", "end", "context", "inside_parent")}
            example["context"] = short_value(example.get("context", ""), 220)
            if ex.get("rich_text_runs"):
                example["rich_text_runs"] = [
                    {"text": short_value(run.get("text", ""), 160), "font_color": run.get("font_color"),
                     "run_start": run.get("run_start"), "run_end": run.get("run_end")}
                    for run in nearby_rich_runs(ex["rich_text_runs"], ex["start"], ex["end"])
                ]
            if row:
                example["mapped_fields"] = {k: short_value(v, 240) for k, v in row["fields"].items()}
                example["comments"] = [{"cell": c["cell"], "text": short_value(c["text"], 180)}
                                        for c in row["comments"][:3]]
                refs = []
                for ref in row.get("aligned_references", [])[:1]:
                    refs.append({"file": ref["file"], "sheet": ref["sheet"], "row": ref["row"],
                                 "key": ref["key"],
                                 "fields": {k: short_value(v, 240) for k, v in ref["fields"].items()}})
                example["aligned_references"] = refs
            examples.append(example)
            if len(examples) >= args.examples:
                break
        spec_refs = []
        family_terms = re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", fam)
        for spec in all_specs:
            blob = json.dumps(spec, ensure_ascii=False).lower()
            if any(term.lower() in blob for term in family_terms):
                spec_refs.append(spec["id"])
        packets.append({"family": fam, "kind": group["kind"], "occurrences": group["occurrences"],
                        "unique_forms": len(group["forms"]), "forms_sample": sorted(group["forms"])[:20],
                        "roles": dict(group["roles"]), "files": sorted(group["files"]),
                        "candidate_only": True, "agent_decision": "PENDING",
                        "spec_refs_lexical_hints_only": spec_refs[:20], "examples": examples})
    jsonl_write(args.out / "row_index.jsonl", all_rows)
    jsonl_write(args.out / "occurrences.jsonl", all_occurrences)
    jsonl_write(args.out / "spec_catalog.jsonl", all_specs)
    jsonl_write(args.out / "agent_review_packets.jsonl", packets)
    (args.out / "workbook_catalog.json").write_text(json.dumps(all_sheets, ensure_ascii=False, indent=2), encoding="utf-8")
    agent_relevant_rows = [r for r in all_rows if r["role"] in ("translation", "reference")]
    all_rows_bytes = sum(len(json.dumps(r, ensure_ascii=False).encode("utf-8")) for r in agent_relevant_rows)
    packet_bytes = (args.out / "agent_review_packets.jsonl").stat().st_size
    translation_key_count = sum(1 for r in all_rows if r["role"] == "translation" and r["key"])
    rich_cells = [c for r in all_rows for c in r.get("cells", []) if c.get("rich_text_runs")]
    rich_run_count = sum(len(c.get("rich_text_runs", [])) for c in rich_cells)
    summary = {"extractor_version": VERSION, "classification_performed": False,
               "translation_files": [p.name for p in args.translation],
               "reference_files": [p.name for p in args.reference],
               "specification_files": [p.name for p in args.spec],
               "translation_rows": sum(r["role"] == "translation" for r in all_rows),
               "reference_rows": sum(r["role"] == "reference" for r in all_rows),
               "specification_rows": len(all_specs), "candidate_occurrences_all_roles": len(all_occurrences),
               "candidate_families": len(packets), "rich_text_cells": len(rich_cells),
               "rich_text_runs": rich_run_count, "rows_json_utf8_bytes": all_rows_bytes,
               "agent_packets_utf8_bytes": packet_bytes,
               "payload_reduction_percent": round(100 * (1 - packet_bytes / max(1, all_rows_bytes)), 1),
               "note": "UTF-8 byte reduction compares translation/reference row payloads with compact family packets. It is not an exact token reduction; spec catalog and on-demand evidence reads are excluded.",
               "reference_duplicate_keys": sorted(set(ref_duplicates)),
               "unmatched_translation_key_count": len(set(unmatched_translation_keys)),
               "reference_key_match_rate": round(1 - len(set(unmatched_translation_keys)) / max(1, translation_key_count), 3) if args.reference else None,
               "warnings": sorted(set(warnings)), "file_sha256": fingerprints,
               "schema_sha256": manifest["schema_sha256"]}
    (args.out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.out / "README.txt").write_text(
        "Read summary.json and agent_review_packets.jsonl first.\n"
        "Use query_evidence.py to retrieve exact Keys/families/spec entries on demand.\n"
        "row_index.jsonl and occurrences.jsonl are complete local evidence indexes.\n"
        "This extraction is lexical only; it does not classify or generate Phrase regex.\n", encoding="utf-8")
    if args.reference and unmatched_translation_keys:
        print("WARNING: some translation Keys have no aligned reference row; see unmatched_translation_key_count.")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
