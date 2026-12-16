"""Run with Python Playwright and Chromium from the skill root."""
import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

CASES = """plain\ttranslated
%s\t%s
%s\tnone
none\t%d
%s\t%d
%s%d\t%d%s
"""
ROOT = Path(__file__).resolve().parents[1]


def ready(page):
    page.wait_for_selector("#issues:enabled", timeout=10000)


def load(page, name, text):
    page.set_input_files("#file", {"name": name, "mimeType": "text/plain", "buffer": text.encode()})
    page.click("#apply")
    ready(page)


def check(page):
    page.set_default_timeout(8000)
    page.set_content((ROOT / "assets/tag-reviewer.html").read_text(encoding="utf8"))
    ready(page)
    load(page, "pairs.txt", CASES)

    # --- base counts ---
    assert page.inner_text("#matched") == "匹配 2", page.inner_text("#matched")
    assert page.inner_text("#oneSidedExtra") == "单侧多出 4", page.inner_text("#oneSidedExtra")

    # --- chip filter: matched ---
    page.click("[data-mode='matched']")
    keys = page.locator(".meta b").all_text_contents()
    assert keys == ["1", "2"], keys
    page.click("[data-mode='matched']")
    assert page.locator("section.row").count() == 6

    # --- chip filter: oneSidedExtra ---
    page.click("[data-mode='oneSidedExtra']")
    assert page.locator("section.row").count() == 4
    assert page.locator(".tag.diff").count() >= 1
    page.click("[data-mode='oneSidedExtra']")
    assert page.locator("section.row").count() == 6

    # --- flag one row, verify flaggedOnly chip ---
    page.locator("section.row").first.locator(".flagBtn").click()
    page.wait_for_timeout(100)
    assert "1" in page.inner_text("#flaggedOnly")
    page.click("[data-mode='flagged']")
    assert page.locator("section.row").count() == 1
    page.click("[data-mode='flagged']")

    # --- tag hover and focus-visible across all 3 themes ---
    for theme in range(3):
        page.select_option("#theme", index=theme)
        tag = page.locator(".tag").first
        page.mouse.move(0, 0)
        page.wait_for_timeout(240)
        style = "(t) => [getComputedStyle(t).boxShadow, getComputedStyle(t).transform]"
        normal = tag.evaluate(style)
        tag.hover()
        page.wait_for_timeout(240)
        shadow, transform = tag.evaluate(style)
        assert shadow not in ("none", normal[0]) and transform != "none", \
            f"theme {theme}: hover shadow={shadow!r} transform={transform!r}"
        assert "正则已匹配" in page.inner_text("#tip")
        page.mouse.move(0, 0)
        page.locator("section.row").nth(1).locator("button").last.focus()
        page.keyboard.press("Tab")
        assert tag.evaluate("t => t.matches(':focus-visible')")
        page.wait_for_timeout(240)
        assert tag.evaluate(style)[0] != "none"
        page.keyboard.press("Tab")

    # --- issue export: phrase-review/2 format ---
    with page.expect_download() as dl:
        page.click("#issues")
    report = json.loads(dl.value.path().read_text(encoding="utf8"))
    assert report["format"] == "phrase-review/2", report["format"]
    # flagged row + 4 diff rows = 5; first issue is flagged
    assert len(report["issues"]) == 5, len(report["issues"])
    assert report["issues"][0]["flagged"]
    assert "diagnosis" in report
    assert "tokens" in report and "missingInTarget" in report["tokens"]
    assert "issueCount" in report
    for issue in report["issues"]:
        for side in ("source", "target"):
            field = issue[side]
            assert "".join(s["value"] for s in field["segments"]) == field["text"], \
                f"segment concat mismatch in {issue['key']} {side}"
        assert "diagnosis" in issue
        assert isinstance(issue.get("missing"), list)
        assert isinstance(issue.get("extra"), list)
        assert isinstance(issue.get("tags"), list) and len(issue["tags"]) == 2

    # --- regex change: all 6 rows now "matched" with 'xyz' ---
    page.fill("#regex", "xyz")
    ready(page)
    assert page.inner_text("#matched") == "匹配 6"
    page.click("[data-mode='oneSidedExtra']")
    assert "未找到" in page.inner_text("#list")
    page.click("[data-mode='oneSidedExtra']")

    # --- reload clears filter ---
    load(page, "new.txt", "xyz\tx\n")
    sel = page.query_selector("#filter")
    # filter is a chip group now; check no chip other than "all" is active
    active_modes = [b.get_attribute("data-mode") for b in page.locator(".chip.active").all()]
    assert active_modes == ["all"], active_modes
    assert page.inner_text("#oneSidedExtra") == "单侧多出 1"

    # --- invalid regex: stats disabled, no tags ---
    page.fill("#regex", "[")
    page.wait_for_selector("#engine.error", timeout=4000)
    assert page.is_disabled("#issues")
    assert "匹配 —" in page.inner_text("#matched")
    assert not page.locator(".tag").count()

    # --- recovery ---
    page.fill("#regex", "x")
    page.fill("#regex", "xyz")
    ready(page)
    assert page.inner_text("#oneSidedExtra") == "单侧多出 1"

    # --- column mapping ---
    for column, expected in [("1", "匹配 1"), ("2", "匹配 0")]:
        page.set_input_files("#file", {"name": "columns.txt", "mimeType": "text/plain",
                                       "buffer": b"xyz\txyz\tother"})
        page.select_option("#to", value=column)
        page.click("#apply")
        ready(page)
        assert page.inner_text("#matched") == expected, \
            f"col {column}: {page.inner_text('#matched')!r}"

    # --- pagination: 10000 rows → 60 per page ---
    load(page, "big.txt", "a\tb\n" * 10000)
    assert page.locator("section.row").count() == 60, page.locator("section.row").count()
    page.click("#next")
    assert page.locator(".meta b").first.text_content() == "61"


if __name__ == "__main__":
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser.new_page())
        browser.close()
    print("PASS reviewer browser regression")
