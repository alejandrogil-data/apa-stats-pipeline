"""Write APA 7 tables and result paragraphs into a Word document.

APA 7 table style: table number in bold, title in italic title case on the
next line, only horizontal rules (top, below header, bottom), no vertical
lines, a "Note." line in italics below the table, Times New Roman 12.
"""

from __future__ import annotations

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


def _set_cell_borders(cell, top=False, bottom=False):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        on = (edge == "top" and top) or (edge == "bottom" and bottom)
        el.set(qn("w:val"), "single" if on else "nil")
        if on:
            el.set(qn("w:sz"), "8")
            el.set(qn("w:color"), "000000")
        borders.append(el)
    tcPr.append(borders)


class Report:
    def __init__(self, title: str = "Results", font: str = "Times New Roman", size: int = 12):
        self.doc = Document()
        style = self.doc.styles["Normal"]
        style.font.name = font
        style.font.size = Pt(size)
        style.element.rPr.rFonts.set(qn("w:eastAsia"), font)
        self.n_tables = 0
        h = self.doc.add_paragraph()
        run = h.add_run(title)
        run.bold = True
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def paragraph(self, text: str):
        p = self.doc.add_paragraph(text)
        p.paragraph_format.first_line_indent = Pt(36)
        p.paragraph_format.line_spacing = 2
        return p

    def table(self, result: dict, number: int | None = None):
        """Add an APA 7 table from an analysis result dict."""
        self.n_tables += 1
        num = number or self.n_tables
        p = self.doc.add_paragraph()
        p.add_run(f"Table {num}").bold = True
        p.paragraph_format.space_after = Pt(0)
        p2 = self.doc.add_paragraph()
        p2.add_run(result["title"]).italic = True
        cols, rows = result["columns"], result["table"]
        t = self.doc.add_table(rows=len(rows) + 1, cols=len(cols))
        t.style = None
        for j, c in enumerate(cols):
            cell = t.cell(0, j)
            cell.text = str(c)
            cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT
            _set_cell_borders(cell, top=True, bottom=True)
        for i, r in enumerate(rows, start=1):
            for j, v in enumerate(r):
                cell = t.cell(i, j)
                cell.text = str(v)
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT
                _set_cell_borders(cell, bottom=(i == len(rows)))
        for row in t.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.space_after = Pt(0)
                    for run in par.runs:
                        run.font.size = Pt(11)
        note = self.doc.add_paragraph()
        note.add_run("Note. ").italic = True
        note.add_run(result.get("note", ""))
        self.doc.add_paragraph()
        return t

    def section(self, heading: str, result: dict):
        """Heading + APA table + the reporting paragraph."""
        h = self.doc.add_paragraph()
        h.add_run(heading).bold = True
        self.table(result)
        self.paragraph(result["text"].replace("{n}", str(self.n_tables)))

    def codebook(self, df: pd.DataFrame, descriptions: dict | None = None):
        """Variable, type, n valid, example values: the table a committee asks for."""
        rows = []
        for c in df.columns:
            s = df[c]
            kind = "numeric" if pd.api.types.is_numeric_dtype(s) else "categorical"
            ex = ", ".join(str(v) for v in s.dropna().unique()[:3])
            rows.append([c, kind, int(s.notna().sum()), (descriptions or {}).get(c, ""), ex])
        self.table({"title": "Codebook of Variables in the Analytic Dataset",
                    "columns": ["Variable", "Type", "n valid", "Description", "Example values"],
                    "table": rows, "note": f"N = {len(df)} cases."})

    def save(self, path: str):
        self.doc.save(path)
        return path
