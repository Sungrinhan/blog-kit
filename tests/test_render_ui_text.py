"""Regression for fixed page text by frontmatter `lang`.

English pages keep the upstream text byte for byte ("By", "min read",
"words", "Published at", "Updated", table label "Table"). Korean pages get
Korean text, and the byline keeps the author name alone before the first
"·" so Gate 5's author check still matches the JSON-LD author.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from gate_support import FIXTURE, ROOT, SLUG

TABLE = "\n| a | b |\n|---|---|\n| 1 | 2 |\n"


def render(tmp_path: Path, lang: str, extra: str = "") -> str:
    draft = tmp_path / lang
    shutil.copytree(FIXTURE, draft)
    source = draft / f"{SLUG}.md"
    text = source.read_bytes().decode("utf-8").replace("\nlang: en\n", f"\nlang: {lang}\n{extra}", 1)
    source.write_bytes((text + TABLE).encode("utf-8"))
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/blog_render.py"), "--md", str(source),
         "--out-dir", str(draft), "--pdf-engine", "none"],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0, result.stderr
    return (draft / f"{SLUG}.html").read_text(encoding="utf-8")


def test_english_page_keeps_the_upstream_text(tmp_path):
    page = render(tmp_path, "en", "dateModified: 2026-10-20\n")
    assert '<p class="byline"><strong>By Alex Rivera</strong> &middot; 2026-10-10 &middot; ' in page
    assert " min read &middot; " in page and " words</p>" in page
    assert ">Updated <time" in page
    assert "<span>Published at <a " in page
    assert 'aria-label="Table"' in page


@pytest.mark.parametrize("lang", ["ko", "ko-KR"])
def test_korean_page_gets_korean_text(tmp_path, lang):
    page = render(tmp_path, lang, "dateModified: 2026-10-20\n")
    byline = page.split('<p class="byline">', 1)[1].split("</p>", 1)[0]
    # Gate 5 compares the text before the first "·" with the JSON-LD author.
    assert byline.startswith("<strong>Alex Rivera</strong> &middot; 2026-10-10 &middot; 읽는 데 ")
    assert byline.endswith("분")
    assert "By " not in byline and "min read" not in byline and "words" not in byline
    assert ">수정 <time" in page
    assert "</a>에 게시</span>" in page and "Published at" not in page
    assert 'aria-label="표"' in page and 'aria-label="Table"' not in page


def test_unknown_language_falls_back_to_english(tmp_path):
    page = render(tmp_path, "de")
    assert "<strong>By Alex Rivera</strong>" in page and "Published at" in page
