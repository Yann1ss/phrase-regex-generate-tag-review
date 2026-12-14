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
    page.wait_for_selector("#issues:enabled")


def load(page, name, text):
    page.set_input_files("#file", {"name": name, "mimeType": "text/plain", "buffer": text.encode()})
    page.click("#apply")
    ready(page)


def check(page):
    page.set_default_timeout(5000)
    page.set_content((ROOT / "assets/tag-reviewer.html").read_text(encoding="utf8"))
    ready(page)
    load(page, "pairs.txt", CASES)
    assert page.inner_text("#matched") == "匹配 2"
    assert page.inner_text("#oneSidedExtra") == "单侧多出 4"
    page.click("#matched")
    assert page.locator(".meta b").all_text_contents() == ["1", "2"]
    assert page.get_attribute("#matched", "aria-pressed") == "true"
    page.click("#oneSidedExtra")
    assert page.locator(".meta b").all_text_contents() == ["3", "4", "5", "6"]
    assert page.locator("section").last.locator(".diff").count() == 4
    page.click("#oneSidedExtra")
    assert page.locator("section").count() == 6
    for theme in range(3):
        page.select_option("#theme", index=theme)
        tag = page.locator(".tag").first
        page.mouse.move(0, 0)
        page.wait_for_timeout(230)
        style = "(t) => [getComputedStyle(t).boxShadow, getComputedStyle(t).transform]"
        normal = tag.evaluate(style)
        tag.hover()
        page.wait_for_timeout(230)
        shadow, transform = tag.evaluate(style)
        assert shadow not in ("none", normal[0]) and transform != "none"
        assert "正则已匹配" in page.inner_text("#tip")
        page.mouse.move(0, 0)
        page.locator("section").nth(1).locator("button").last.focus()
        page.keyboard.press("Tab")
        assert tag.evaluate("t=>t.matches(':focus-visible')")
        page.wait_for_timeout(230)
        assert tag.evaluate(style)[0] != "none"
        page.keyboard.press("Tab")
    page.click("#matched")
    page.get_by_text("标记问题", exact=True).first.click()
    with page.expect_download() as download:
        page.click("#issues")
    report = json.loads(download.value.path().read_text(encoding="utf8"))
    assert len(report["issues"]) == 5 and report["issues"][0]["flagged"]
    for issue in report["issues"]:
        for side in ("source", "target"):
            field = issue[side]
            assert "".join(s["value"] for s in field["segments"]) == field["text"]
    page.fill("#regex", "xyz")
    ready(page)
    assert page.inner_text("#matched") == "匹配 6"
    page.click("#oneSidedExtra")
    assert "未找到" in page.inner_text("#list")
    load(page, "new.txt", "xyz\tx\n")
    assert page.input_value("#filter") == "全部句对"
    assert page.inner_text("#oneSidedExtra") == "单侧多出 1"
    page.fill("#regex", "[")
    page.wait_for_selector("#engine.error")
    assert page.is_disabled("#issues") and page.is_disabled("#matched")
    assert page.inner_text("#matched") == "匹配 —" and not page.locator(".tag").count()
    page.fill("#regex", "x")
    page.fill("#regex", "xyz")
    ready(page)
    assert page.inner_text("#oneSidedExtra") == "单侧多出 1"
    for column, expected in [("1", "匹配 1"), ("2", "匹配 0")]:
        page.set_input_files("#file", {"name": "columns.txt", "mimeType": "text/plain",
                                       "buffer": b"xyz\txyz\tother"})
        page.select_option("#to", value=column)
        page.click("#apply")
        ready(page)
        assert page.inner_text("#matched") == expected
    load(page, "big.txt", "a\tb\n" * 10000)
    assert page.locator("section").count() == 40
    page.click("#next")
    assert page.locator(".meta b").first.text_content() == "41"


if __name__ == "__main__":
    with sync_playwright() as api:
        browser = api.chromium.launch(executable_path=shutil.which("chromium"))
        check(browser.new_page())
        browser.close()
    print("PASS reviewer browser regression")
