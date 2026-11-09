#!/usr/bin/env python3
"""Build the branded BTS-Synthetic proposal docx from a JSON spec (no cloud needed).

    uv run python scripts/build_docx.py SPEC.json outputs/proposal-response.docx

SPEC.json: {"customer", "title"?, "date"?, "highlight"?, "sections": [{"heading",
"paragraphs"?: [...], "bullets"?: [...], "table"?: {"headers": [...], "rows": [[...]]}}]}
Used by the Claude Code Deal Desk (/deal-desk).
"""

import json
import sys
from datetime import date
from pathlib import Path


def render_docx(args: dict, out: Path) -> None:
    """Brand and write the proposal as a Word document (replaces the cloud docx skill)."""
    from docx import Document
    from docx.shared import Pt, RGBColor

    petrol, ink, copper = (RGBColor.from_string(h) for h in ("146B64", "1C2023", "B04A1A"))
    company = "BTS-Synthetic"
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name, normal.font.size, normal.font.color.rgb = "Calibri", Pt(11), ink
    for level, size in ((1, 18), (2, 14)):
        style = doc.styles[f"Heading {level}"]
        style.font.name, style.font.size, style.font.color.rgb = "Calibri", Pt(size), petrol
    doc.sections[0].header.paragraphs[0].text = company

    title = doc.add_paragraph()
    title.paragraph_format.space_before = Pt(160)
    run = title.add_run(args.get("title") or f"Proposal response for {args['customer']}")
    run.font.size, run.font.color.rgb, run.bold = Pt(30), petrol, True
    sub = doc.add_paragraph()
    sub.add_run(f"Prepared for {args['customer']}").font.size = Pt(16)
    doc.add_paragraph(args.get("date") or date.today().strftime("%d %B %Y"))
    doc.add_paragraph(company)
    if args.get("highlight"):
        key = doc.add_paragraph()
        run = key.add_run(args["highlight"])
        run.font.size, run.font.color.rgb, run.bold = Pt(20), copper, True
    doc.add_page_break()

    for section in args["sections"]:
        doc.add_heading(section["heading"], level=1)
        for text in section.get("paragraphs") or []:
            doc.add_paragraph(text)
        for text in section.get("bullets") or []:
            doc.add_paragraph(text, style="List Bullet")
        table = section.get("table")
        if table and table.get("headers"):
            grid = doc.add_table(rows=1, cols=len(table["headers"]))
            grid.style = "Light Grid Accent 1"
            for cell, head in zip(grid.rows[0].cells, table["headers"]):
                cell.text = str(head)
            for row in table.get("rows") or []:
                cells = grid.add_row().cells
                for cell, value in zip(cells, row):
                    cell.text = str(value)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    spec = json.loads(Path(sys.argv[1]).read_text())
    for key in ("customer", "sections"):
        if key not in spec:
            raise SystemExit(f"spec is missing '{key}'")
    render_docx(spec, Path(sys.argv[2]))
    print(f"saved {sys.argv[2]} ({len(spec['sections'])} sections)")


if __name__ == "__main__":
    main()
