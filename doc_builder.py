"""
doc_builder.py — assembles the executor's section output into a polished,
industry-ready .docx file using python-docx.

Formatting features:
  - Cover / title page with document title, type, and date
  - Consistent professional typography (Calibri body, Calibri Light headings)
  - Numbered sections (1. Overview, 2. Background, ...)
  - Mixed body rendering: numbered lists, bullet lists, and paragraphs detected automatically
  - Header on every page (document title)
  - Footer on every page with page number
  - Proper spacing, margins, and paragraph indentation
  - Horizontal rule after the title page separator
"""

from __future__ import annotations

import logging
import os
import re
import time
import uuid
from datetime import datetime

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

logger = logging.getLogger("doc_builder")

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

# ── Colour palette ──────────────────────────────────────────────────────────
COLOR_TITLE   = RGBColor(0x1F, 0x39, 0x64)   # Deep navy  — document title
COLOR_HEADING = RGBColor(0x2E, 0x53, 0x9E)   # Corporate blue — section headings
COLOR_DIVIDER = RGBColor(0xBF, 0xBF, 0xBF)   # Light grey — horizontal rule
COLOR_BODY    = RGBColor(0x26, 0x26, 0x26)   # Near-black — body text
COLOR_META    = RGBColor(0x60, 0x60, 0x60)   # Medium grey — date / subtitle


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug[:50] or "document"


# ── XML helpers for header/footer/page numbers ───────────────────────────────

def _add_page_number(paragraph) -> None:
    """Inserts 'Page X of Y' into the given paragraph using Word field codes."""
    run = paragraph.add_run("Page ")
    run.font.size = Pt(9)
    run.font.color.rgb = COLOR_META

    fld_begin  = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText"); instr_text.set(qn("xml:space"), "preserve"); instr_text.text = "PAGE"
    fld_sep    = OxmlElement("w:fldChar"); fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end    = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")

    run2 = paragraph.add_run()
    for elem in (fld_begin, instr_text, fld_sep, fld_end):
        run2._r.append(elem)

    run3 = paragraph.add_run(" of ")
    run3.font.size = Pt(9); run3.font.color.rgb = COLOR_META

    fld_begin2  = OxmlElement("w:fldChar"); fld_begin2.set(qn("w:fldCharType"), "begin")
    instr_text2 = OxmlElement("w:instrText"); instr_text2.set(qn("xml:space"), "preserve"); instr_text2.text = "NUMPAGES"
    fld_sep2    = OxmlElement("w:fldChar"); fld_sep2.set(qn("w:fldCharType"), "separate")
    fld_end2    = OxmlElement("w:fldChar"); fld_end2.set(qn("w:fldCharType"), "end")

    run4 = paragraph.add_run()
    for elem in (fld_begin2, instr_text2, fld_sep2, fld_end2):
        run4._r.append(elem)


def _set_header(document: Document, title: str) -> None:
    """Adds a header to every page: document title (left) | thin rule underneath."""
    section = document.sections[0]
    section.different_first_page_header_footer = True   # blank header on cover page
    header = section.header
    header.paragraphs[0].clear()
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(title)
    run.font.name  = "Calibri Light"
    run.font.size  = Pt(9)
    run.font.color.rgb = COLOR_META
    run.font.italic = True

    # Thin border below the header paragraph
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "BFBFBF")
    pBdr.append(bottom)
    pPr.append(pBdr)


def _set_footer(document: Document, doc_type: str) -> None:
    """Adds a footer: doc_type label (left) | Page X of Y (right)."""
    section = document.sections[0]
    footer = section.footer
    footer.paragraphs[0].clear()
    p = footer.paragraphs[0]

    # Left: document type label
    run_left = p.add_run(f"Confidential  |  {doc_type}")
    run_left.font.size  = Pt(9)
    run_left.font.color.rgb = COLOR_META

    # Tab to right-align the page number
    p.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_ALIGN_PARAGRAPH.RIGHT)
    p.add_run("\t")

    _add_page_number(p)

    # Thin border above the footer
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    top = OxmlElement("w:top")
    top.set(qn("w:val"), "single")
    top.set(qn("w:sz"), "4")
    top.set(qn("w:space"), "1")
    top.set(qn("w:color"), "BFBFBF")
    pBdr.append(top)
    pPr.append(pBdr)


def _set_margins(document: Document) -> None:
    """Sets standard A4 margins: 2.54 cm top/bottom, 2.54 cm left/right."""
    for section in document.sections:
        section.top_margin    = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin   = Cm(2.54)
        section.right_margin  = Cm(2.54)


# ── Cover page ───────────────────────────────────────────────────────────────

def _add_cover_page(document: Document, doc_title: str, doc_type: str) -> None:
    """Renders a professional cover page: title + metadata + separator line."""
    # Large top spacer
    for _ in range(6):
        sp = document.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)

    # Document title
    title_p = document.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title_run = title_p.add_run(doc_title)
    title_run.font.name  = "Calibri Light"
    title_run.font.size  = Pt(28)
    title_run.font.color.rgb = COLOR_TITLE
    title_run.font.bold  = False
    title_p.paragraph_format.space_after = Pt(6)

    # Horizontal rule — a paragraph with a bottom border acts as a divider
    rule_p = document.add_paragraph()
    pPr = rule_p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "2E539E")   # corporate blue
    pBdr.append(bottom)
    pPr.append(pBdr)
    rule_p.paragraph_format.space_after = Pt(12)

    # Document type
    type_p = document.add_paragraph()
    type_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    type_run = type_p.add_run(doc_type.upper())
    type_run.font.name  = "Calibri"
    type_run.font.size  = Pt(11)
    type_run.font.color.rgb = COLOR_META
    type_run.font.bold  = True
    type_run.font.italic = False
    type_p.paragraph_format.space_after = Pt(4)

    # Date
    date_p = document.add_paragraph()
    date_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    date_str = datetime.now().strftime("%B %d, %Y")
    date_run = date_p.add_run(f"Prepared: {date_str}")
    date_run.font.name  = "Calibri"
    date_run.font.size  = Pt(10)
    date_run.font.color.rgb = COLOR_META
    date_p.paragraph_format.space_after = Pt(0)

    # Page break to push content onto the next page
    document.add_page_break()


# ── Body content rendering ───────────────────────────────────────────────────

def _is_numbered_list(lines: list[str]) -> bool:
    """True if the majority of non-empty lines start with 'N.' or 'N)'."""
    non_empty = [l.strip() for l in lines if l.strip()]
    if not non_empty:
        return False
    hits = sum(1 for l in non_empty if re.match(r"^\d+[\.\)]\s", l))
    return hits >= len(non_empty) * 0.7


def _is_bullet_list(lines: list[str]) -> bool:
    """True if the majority of non-empty lines start with '-' or '•'."""
    non_empty = [l.strip() for l in lines if l.strip()]
    if not non_empty:
        return False
    hits = sum(1 for l in non_empty if l.startswith("-") or l.startswith("•"))
    return hits >= len(non_empty) * 0.7


def _add_runs_with_bold(paragraph, text: str, font_name: str = "Calibri",
                        font_size_pt: int = 11, color: RGBColor = COLOR_BODY) -> None:
    """
    Parses **bold** markdown in `text` and adds runs to `paragraph`,
    applying bold formatting where ** markers are found.
    Plain text segments get normal weight; **enclosed** segments get bold.
    """
    # Split on ** markers; odd-indexed segments are bold
    parts = re.split(r"\*\*", text)
    for i, part in enumerate(parts):
        if not part:
            continue
        run = paragraph.add_run(part)
        run.font.name = font_name
        run.font.size = Pt(font_size_pt)
        run.font.color.rgb = color
        run.bold = (i % 2 == 1)  # odd segments are between ** pairs → bold


def _render_body(document: Document, body: str) -> None:
    """
    Intelligently renders body text:
      - Numbered list  → Word 'List Number' style
      - Bullet list    → Word 'List Bullet' style
      - Mixed / prose  → normal paragraph(s), one per non-empty line-group
    **bold** markdown is converted to actual bold runs in all cases.
    """
    lines = body.splitlines()
    non_empty = [l for l in lines if l.strip()]

    if not non_empty:
        p = document.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        return

    if _is_numbered_list(lines):
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            # Remove leading "N." or "N)" prefix — Word adds its own numbering
            clean = re.sub(r"^\d+[\.\)]\s*", "", stripped).strip()
            p = document.add_paragraph(style="List Number")
            p.paragraph_format.space_after = Pt(2)
            _add_runs_with_bold(p, clean)
        # Spacing after list block
        spacer = document.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        return

    if _is_bullet_list(lines):
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            clean = stripped.lstrip("-").lstrip("•").strip()
            p = document.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            _add_runs_with_bold(p, clean)
        spacer = document.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        return

    # Prose / mixed — collect consecutive non-empty lines as paragraphs,
    # blank lines become paragraph breaks.
    current_block: list[str] = []

    def _flush_block(block: list[str]) -> None:
        if not block:
            return
        text = " ".join(block)
        p = document.add_paragraph()
        _add_runs_with_bold(p, text)
        p.paragraph_format.space_after   = Pt(8)
        p.paragraph_format.space_before  = Pt(0)
        p.paragraph_format.first_line_indent = Pt(0)

    for line in lines:
        if line.strip():
            current_block.append(line.strip())
        else:
            _flush_block(current_block)
            current_block = []
    _flush_block(current_block)


# ── Main public API ──────────────────────────────────────────────────────────

def build_docx(
    doc_title: str,
    sections: list[dict],
    doc_type: str = "Document",
    custom_filename: str | None = None,
) -> str:
    """
    Assembles a professional .docx from the planned sections.

    Args:
        doc_title:       Full document title (used on cover and header).
        sections:        List of {"heading": str, "body": str, ...} dicts.
        doc_type:        Short document type label (used on cover and footer).
        custom_filename: Optional explicit filename; falls back to slug+timestamp.

    Returns:
        Absolute path to the saved .docx file.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    document = Document()

    # Page margins
    _set_margins(document)

    # Default font for the whole document
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)

    # ── Cover page ──────────────────────────────────────────────────────────
    _add_cover_page(document, doc_title, doc_type)

    # ── Header & footer (applied to all non-first pages) ───────────────────
    _set_header(document, doc_title)
    _set_footer(document, doc_type)

    # ── Section content ─────────────────────────────────────────────────────
    for idx, section in enumerate(sections, start=1):
        heading_text = section.get("heading", "Section")
        body_text    = section.get("body", "").strip()

        # Section heading: "1. Overview", "2. Background", …
        h = document.add_heading(f"{idx}. {heading_text}", level=1)
        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after  = Pt(6)
        for run in h.runs:
            run.font.name  = "Calibri Light"
            run.font.size  = Pt(14)
            run.font.color.rgb = COLOR_HEADING
            run.font.bold  = True

        # Body
        _render_body(document, body_text)

    # ── Save ─────────────────────────────────────────────────────────────────
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    base_slug = _slugify(doc_title)

    candidates: list[str] = []
    if custom_filename:
        if not os.path.isabs(custom_filename) and "/" not in custom_filename:
            candidates.append(os.path.join(OUTPUT_DIR, custom_filename))
        else:
            candidates.append(custom_filename)
    candidates.append(os.path.join(OUTPUT_DIR, f"{base_slug}_{timestamp}.docx"))
    candidates.append(os.path.join(OUTPUT_DIR, f"{base_slug}_{timestamp}-{uuid.uuid4().hex[:6]}.docx"))
    candidates.append(os.path.join(OUTPUT_DIR, f"fallback_{uuid.uuid4().hex[:12]}.docx"))

    last_error: Exception | None = None
    for attempt_path in candidates:
        filepath = attempt_path if os.path.isabs(attempt_path) else os.path.join(OUTPUT_DIR, attempt_path)
        try:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            document.save(filepath)
            logger.info("Saved document → %s", filepath)
            return filepath
        except (OSError, PermissionError) as exc:
            last_error = exc
            logger.warning("Save failed for %s: %r — trying next candidate", filepath, exc)

    raise OSError(f"Failed to save .docx after all candidates. Last error: {last_error}")
