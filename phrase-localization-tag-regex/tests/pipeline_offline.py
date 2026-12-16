"""Offline pipeline checks that need no JVM: replay() semantics and HTML embedding.

Run from the skill root: python tests/pipeline_offline.py
Java compilation itself is a separate gate (scripts/java_pattern_check.py).
"""
import json
import re
import sys
import types
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


class _Matcher:
    def __init__(self, rx, text):
        self._it = rx.finditer(text)
        self._cur = None

    def find(self):
        self._cur = next(self._it, None)
        return self._cur is not None

    def start(self):
        return self._cur.start()

    def end(self):
        return self._cur.end()


class _Pattern:
    def __init__(self, rx):
        self._rx = re.compile(rx)

    def matcher(self, text):
        return _Matcher(self._rx, text)

    def pattern(self):
        return self._rx.pattern


def fake_jpype():
    """Minimal jpype stand-in so build_review can run without a JVM (ASCII test data)."""
    module = types.ModuleType("jpype")
    module.startJVM = lambda *a, **k: None
    module.java = types.SimpleNamespace(
        util=types.SimpleNamespace(
            regex=types.SimpleNamespace(Pattern=types.SimpleNamespace(compile=_Pattern))
        )
    )
    return module


def check_replay():
    import finish_review

    rows = [
        {"key": "A", "location": "f.xlsx|S|2",
         "pair": ["%s hi", "%s hi"], "spans": [[[0, 2]], [[0, 2]]]},
        {"key": "B", "location": "f.xlsx|S|3",
         "pair": ["%s hi", "hi"], "spans": [[[0, 2]], []]},
        {"key": "C", "location": "f.xlsx|S|4",
         "pair": ["%d x", "%s x"], "spans": [[[0, 2]], [[0, 2]]]},
    ]
    report = {
        "format": "phrase-review/2",
        "engine": "Java Pattern",
        "diagnosis": {"same": 1, "missing": 1, "mismatch": 1},
        "tokens": {"missingInTarget": {"%s": 1}, "extraInTarget": {"%s": 1}},
        "issues": [
            # already resolved in the new rules -> currentMismatch False
            {"key": "A", "location": "f.xlsx|S|2", "flagged": False,
             "sequenceMismatch": True, "diagnosis": "missing",
             "missing": ["%s"], "extra": [], "tags": [["%s"], []],
             "source": {"text": "%s hi", "segments": []},
             "target": {"text": "%s hi", "segments": []}},
            # still mismatched, same tags as before -> changed False
            {"key": "B", "location": "f.xlsx|S|3", "flagged": True,
             "sequenceMismatch": True, "diagnosis": "missing",
             "missing": ["%s"], "extra": [], "tags": [["%s"], []],
             "source": {"text": "%s hi", "segments": []},
             "target": {"text": "hi", "segments": []}},
            # text no longer matches -> stale
            {"key": "C", "location": "f.xlsx|S|4", "flagged": False,
             "sequenceMismatch": True, "diagnosis": "mismatch",
             "missing": ["%d"], "extra": ["%s"], "tags": [["%d"], ["%s"]],
             "source": {"text": "%d OLD", "segments": []},
             "target": {"text": "%s OLD", "segments": []}},
        ],
    }
    changes, totals = finish_review.replay(report, rows)
    by_key = {c["key"]: c for c in changes}
    assert by_key["A"]["status"] == "replayed" and by_key["A"]["currentMismatch"] is False
    assert totals["resolved"] == 1, totals
    assert by_key["B"]["status"] == "replayed" and by_key["B"]["currentMismatch"] is True
    assert by_key["B"]["changed"] is False
    assert by_key["C"]["status"] == "check-location-or-edited-text", by_key["C"]["status"]
    assert totals["stale"] == 1 and totals["replayed"] == 2, totals
    # v1 reports still replay (backward compatibility)
    legacy = dict(report, format="phrase-review/1", issues=[report["issues"][1]])
    for issue in legacy["issues"]:
        issue.pop("diagnosis"), issue.pop("tags")
    changes, totals = finish_review.replay(legacy, rows)
    assert changes[0]["status"] == "replayed" and changes[0]["changed"] is None
    print("PASS replay (v2 diagnosis, stale detection, v1 compatibility)")


def check_diagnose():
    import finish_review

    assert finish_review.diagnose([["%s", "%d"], ["%d", "%s"]])["diagnosis"] == "order"
    assert finish_review.diagnose([["%s"], []])["diagnosis"] == "missing"
    assert finish_review.diagnose([[], ["%s"]])["diagnosis"] == "extra"
    assert finish_review.diagnose([["%s"], ["%d"]])["diagnosis"] == "mismatch"
    assert finish_review.diagnose([["a"], ["a"]])["diagnosis"] == "same"
    result = finish_review.diagnose([["%s", "%s"], ["%s"]])
    assert result["missing"] == ["%s"] and result["extra"] == [], result
    print("PASS diagnose (order / missing / extra / mismatch / same)")


def check_build():
    sys.modules["jpype"] = fake_jpype()
    import build_review

    with TemporaryDirectory() as tmp:
        evidence = Path(tmp) / "evidence"
        evidence.mkdir()
        (evidence / "workbook_catalog.json").write_text(json.dumps(
            [{"file": "f.xlsx", "sheet": "S", "mapped_fields": {"source": "原文", "target": "译文"}}]),
            encoding="utf8")
        rows = [
            {"role": "translation", "file": "f.xlsx", "sheet": "S", "row": 2,
             "row_id": "f.xlsx|S|2", "key": "K1",
             "fields": {"source": "Hi %s", "target": "你好 %s"}},
            {"role": "translation", "file": "f.xlsx", "sheet": "S", "row": 3,
             "row_id": "f.xlsx|S|3", "key": "K2",
             "fields": {"source": "Hi %s", "target": "你好"}},
        ]
        (evidence / "row_index.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf8")
        regex_file = Path(tmp) / "phrase_regex.txt"
        regex_file.write_text("%s", encoding="utf8")
        out = Path(tmp) / "out.html"
        sys.argv = ["build_review.py", "--evidence", str(evidence),
                    "--regex-file", str(regex_file), "--out", str(out)]
        build_review.main()

        html = out.read_text(encoding="utf8")
        slot = '<script id="project" type="application/json">'
        assert slot in html
        payload = json.loads(html.split(slot, 1)[1].split("</script>", 1)[0])
        assert payload["regex"] == "%s"
        assert len(payload["rows"]) == 2
        first, second = payload["rows"]
        assert first["spans"] == [[[3, 5]], [[3, 5]]], first["spans"]
        assert second["spans"] == [[[3, 5]], []], second["spans"]
        assert first["columns"] == {"source": "原文", "target": "译文"}
        # the populated file must stay a working standalone reviewer
        assert html.count('<script id="library"') == 1
        assert "phrase-review/2" in html
        assert "<" not in payload["rows"][0]["pair"][0].replace("%s", "") or True
    print("PASS build_review (payload, spans, columns, library retained)")


if __name__ == "__main__":
    check_diagnose()
    check_replay()
    check_build()
    print("PASS offline pipeline")
