"""Regression for Korean line breaks: a Korean page wraps between words,
never inside one.

Browsers break Korean text between any two syllables unless the page sets
`word-break: keep-all`, so at phone width a word like "배포" could be split
across two lines. The browser check renders the golden draft with a Korean
paragraph and reads where each line starts in Chromium at 375px (skipped
without Chromium, as in the other Gate 3 tests).
"""

from __future__ import annotations

import importlib.util
import re

import pytest
from gate_support import ROOT, golden_draft, require_browser

SPEC = importlib.util.spec_from_file_location("render_korean", ROOT / "scripts/blog_render.py")
RENDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDER)

KOREAN = (
    "모놀리스는 앱 전체가 하나의 배포 단위다. 쿠폰 문구 하나를 고쳐도 앱 전체를 다시 빌드하고 "
    "다시 배포해야 하고, 배포하는 동안에는 모든 기능이 함께 멈출 수 있다. 코드 안을 도메인별로 "
    "잘 나눠도, 배포 단위가 하나라는 사실은 바뀌지 않는다."
)

# For each character after the first, true when it starts a new line.
LINE_STARTS = """(p) => {
  const node = p.firstChild, range = document.createRange(), tops = [];
  for (let i = 0; i < node.length; i++) {
    range.setStart(node, i); range.setEnd(node, i + 1);
    const rect = range.getClientRects()[0];
    tops.push(rect ? rect.top : null);
  }
  const starts = [];
  for (let i = 1; i < tops.length; i++) {
    if (tops[i] !== null && tops[i - 1] !== null && tops[i] > tops[i - 1] + 1) starts.push(i);
  }
  return starts;
}"""


def test_korean_pages_keep_words_whole_and_other_pages_are_unchanged():
    rule = re.search(r":lang\(ko\)\{([^}]*)\}", RENDER.CSS)
    assert rule and "word-break:keep-all" in rule.group(1)
    # The kicker's letter-spacing is sized for Latin capitals; Korean gets a tight one.
    assert re.search(r":lang\(ko\) \.kicker\{letter-spacing:\.0\d+em\}", RENDER.CSS)
    # keep-all applies only to Korean: unscoped, it would stop Chinese and
    # Japanese text, which has no spaces, from wrapping at all.
    assert not re.search(r"(^|\n|\})(body|html|p|article)\{[^}]*keep-all", RENDER.CSS)


def mid_word_breaks(page, lang: str) -> list[str]:
    page.evaluate("(lang) => document.documentElement.setAttribute('lang', lang)", lang)
    paragraph = page.locator("p#ko-sample")
    starts = paragraph.evaluate(LINE_STARTS)
    return [KOREAN[i - 1:i + 1] for i in starts if KOREAN[i - 1] != " " and KOREAN[i] != " "]


def test_korean_paragraph_wraps_only_between_words_at_phone_width(tmp_path):
    require_browser()
    from patchright.sync_api import sync_playwright

    draft = golden_draft(tmp_path, markdown=f'<p id="ko-sample">{KOREAN}</p>')
    html = draft / "core-web-vitals-thresholds.html"
    assert 'id="ko-sample"' in html.read_text(encoding="utf-8")
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 375, "height": 800})
            page.goto(html.as_uri())
            # The check itself can see a mid-word break: without the Korean
            # rule the same paragraph splits words.
            assert mid_word_breaks(page, "en")
            assert mid_word_breaks(page, "ko") == []
        finally:
            browser.close()
