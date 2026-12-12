from __future__ import annotations

from app.rendering.ui_blocks import brief_body_html, esc, pagebar_html, pct, rich


def test_rich_escapes_before_bolding():
    assert esc("<b>") == "&lt;b&gt;"
    assert rich("**69** <script>") == "<strong>69</strong> &lt;script&gt;"


def test_pct_rounds_to_whole_numbers():
    assert pct(0.4928) == "49%"
    assert pct(None) == "0%"


def test_pagebar_escapes_crumbs_and_status():
    markup = pagebar_html(["Workspace", "<script>"], status="<b>")
    assert "<script>" not in markup
    assert "&lt;script&gt;" in markup
    assert "&lt;b&gt;" in markup


def test_brief_escapes_run_content():
    brief = {
        "role": "Data Analyst",
        "location": "London",
        "summary": "<script>alert(1)</script> **69** postings.",
        "demand": {},
        "compensation": {},
        "skills": [],
        "insights": [],
        "recommendations": {},
        "hiring_outlook": {},
        "run_notes": {},
    }
    markup = brief_body_html(brief)
    assert "<script>" not in markup
    assert "&lt;script&gt;" in markup
    assert "<strong>69</strong>" in markup
