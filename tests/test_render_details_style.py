"""Regression for foldable blocks (`<details>`/`<summary>`) in post bodies.

Posts use them for self-check quizzes. The sanitizer already keeps both tags;
this checks the page CSS gives them a visible box and a summary line, so a
quiz does not render as bare text run together with the next block.
"""

from __future__ import annotations

import importlib.util
import re

from gate_support import ROOT, golden_draft

SPEC = importlib.util.spec_from_file_location("render_details", ROOT / "scripts/blog_render.py")
RENDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDER)


def rule(selector: str) -> str:
    match = re.search(r"(?:^|\n|\})" + re.escape(selector) + r"\{([^}]*)\}", RENDER.CSS)
    assert match, f"no CSS rule for {selector}"
    return match.group(1)


def test_details_blocks_get_a_box_and_a_bold_summary():
    box = rule("details")
    assert "border:" in box and "border-radius:" in box and "padding:" in box
    assert "font-weight:600" in rule("summary")
    assert "border-bottom:" in rule("details[open]>summary")


def test_quiz_markup_survives_rendering(tmp_path):
    quiz = "<details>\n<summary>1. 질문?</summary>\n<p>답.</p>\n</details>"
    draft = golden_draft(tmp_path, markdown=quiz)
    page = (draft / "core-web-vitals-thresholds.html").read_text(encoding="utf-8")
    assert "<details>\n<summary>1. 질문?</summary>\n<p>답.</p>\n</details>" in page
