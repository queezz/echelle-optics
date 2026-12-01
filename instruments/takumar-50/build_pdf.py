"""Print the Takumar design guide. Requires ReportLab, lxml, Pandoc and Inkscape."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

from lxml import html
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DESIGN = Path(__file__).resolve().parent
GUIDE = DESIGN / "README.md"
HERMES = DESIGN / "references/takumar-50-hermes.png"
WIDTH = A4[0] - 96
INK, TEAL, MUTED = "#193342", "#096A70", "#4D626B"
PAGES = [
    (
        "Takumar 50 mm home spectrometer",
        ["takumar-50-mm-home-spectrometer", "detector-mapping-and-resolution"],
    ),
    ("Hardware at scale", ["hardware-at-scale"]),
    ("Mechanical clearance and focus", ["mechanical-clearance-and-focus"]),
    ("Grating selection", ["which-grating-earns-the-sensor-width"]),
    ("Optical layout and light budget", ["optical-layout-and-light-budget"]),
    ("Calculation and bench measurements", ["reproduce-the-design", "first-bench-measurements"]),
    ("Original Hermes layout", ["what-came-from-the-home-build"]),
]


def register_fonts():
    for folder, names in [
        (Path("C:/Windows/Fonts"), ["calibri", "calibrib", "calibrii", "calibriz"]),
        (
            Path("/usr/share/fonts/truetype/dejavu"),
            ["DejaVuSans", "DejaVuSans-Bold", "DejaVuSans-Oblique", "DejaVuSans-BoldOblique"],
        ),
    ]:
        if all((folder / f"{name}.ttf").is_file() for name in names):
            for name in names:
                pdfmetrics.registerFont(TTFont(name, str(folder / f"{name}.ttf")))
            pdfmetrics.registerFontFamily(names[0], *names)
            return names[:2]
    raise RuntimeError("Install Calibri or DejaVu Sans with bold and italic variants.")


def inline(node):
    parts = [escape(node.text or "")]
    for child in node:
        value = inline(child)
        tag = {"strong": "b", "em": "i", "sub": "sub", "sup": "super"}.get(child.tag)
        if tag:
            value = f"<{tag}>{value}</{tag}>"
        elif child.tag == "a":
            href = child.get("href")
            if href.endswith(HERMES.name):
                href = "#hermes"
            value = f'<link href="{escape(href, quote=True)}" color="{TEAL}">{value}</link>'
        elif child.tag == "code":
            value = f'<font name="Courier" size="9">{value}</font>'
        parts.extend([value, escape(child.tail or "")])
    return "".join(parts)


def read_sections():
    result = subprocess.check_output(
        [
            "pandoc",
            str(GUIDE),
            "-f",
            "markdown+tex_math_single_backslash",
            "-t",
            "html5",
            "--wrap=none",
            "--syntax-highlighting=none",
        ]
    )
    sections = {}
    for node in html.fragment_fromstring(result.decode(), create_parent="body"):
        if node.tag in ("h1", "h2"):
            section = sections[node.get("id")] = [node]
        elif not node.xpath(".//a[starts-with(@href, '../../releases/')]"):
            section.append(node)
    return sections


def table(node, cell, colhead):
    rows = node.xpath(".//tr")
    count = len(rows[0])
    widths = {
        7: [0.14, 0.12, 0.095, 0.155, 0.175, 0.15, 0.165],
        5: [0.10, 0.215, 0.27, 0.19, 0.225],
        4: [0.21, 0.25, 0.26, 0.28],
        3: [0.34, 0.25, 0.41],
    }[count]
    data = [
        [Paragraph(inline(td), colhead if i == 0 else cell) for td in row]
        for i, row in enumerate(rows)
    ]
    t = Table(data, colWidths=[x * WIDTH for x in widths], repeatRows=1, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#294C59")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.HexColor("#F0F4F4"), colors.white],
                ),
                ("LINEBELOW", (0, 1), (-1, -1), 0.5, colors.HexColor("#D3DFDF")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                *[
                    ("BACKGROUND", (0, i), (-1, i), colors.HexColor("#D7ECE6"))
                    for i, row in enumerate(rows)
                    if row.xpath(".//strong")
                ],
            ]
        )
    )
    return t


def picture(path, max_height):
    img = Image(str(path))
    img._restrictSize(WIDTH, max_height)
    return img


def render_blocks(nodes, graphics, body, bold, note, cell, colhead, code):
    story = []
    for node in nodes:
        if node.tag == "p":
            style = note if len(node) == 1 and node[0].tag == "em" else body
            story.append(Paragraph(inline(node), style))
        elif node.tag == "table":
            story.extend([table(node, cell, colhead), Spacer(1, 9)])
        elif node.tag == "pre":
            story.append(Preformatted(node.text_content(), code))
        elif node.tag == "figure":
            source = node.find(".//img").get("src")
            height = {"takumar-50-hardware.svg": 295, "takumar-50-elevation.svg": 151}.get(
                Path(source).name, 238
            )
            story.extend([picture(graphics[source], height), Spacer(1, 5)])
        elif node.tag == "ol":
            for num, item in enumerate(node, 1):
                story.append(
                    Paragraph(
                        inline(item),
                        ParagraphStyle(
                            "item",
                            parent=body,
                            leftIndent=18,
                            bulletFontName=bold,
                            bulletColor=colors.HexColor(TEAL),
                        ),
                        bulletText=f"{num}.",
                    )
                )
    return story


def render_figures(sections, temp):
    sources = {
        node.find(".//img").get("src")
        for nodes in sections.values()
        for node in nodes
        if node.tag == "figure"
    }
    graphics = {}
    for source in sorted(sources):
        svg = GUIDE.parent / source
        target = temp / (svg.stem + ".png")
        subprocess.run(
            [
                shutil.which("inkscape.com") or "inkscape",
                str(svg),
                "--export-width=3100",
                f"--export-filename={target}",
            ],
            check=True,
        )
        graphics[source] = target
    return graphics


def build(output):
    normal, bold = register_fonts()
    body = ParagraphStyle(
        "body",
        fontName=normal,
        fontSize=11.8,
        leading=15.3,
        spaceAfter=8,
        textColor=colors.HexColor(INK),
    )
    title = ParagraphStyle(
        "title", parent=body, fontName=bold, fontSize=28, leading=32, spaceAfter=12
    )
    heading = ParagraphStyle(
        "heading", parent=body, fontName=bold, fontSize=16, leading=19, spaceBefore=7, spaceAfter=5
    )
    note = ParagraphStyle(
        "note", parent=body, fontSize=9.4, leading=12, textColor=colors.HexColor(MUTED)
    )
    cell = ParagraphStyle("cell", parent=body, fontSize=10.4, leading=12.2, spaceAfter=0)
    colhead = ParagraphStyle(
        "colhead", parent=cell, fontName=bold, fontSize=9.4, leading=10.8, textColor=colors.white
    )
    code = ParagraphStyle(
        "code", fontName="Courier", fontSize=8.4, leading=10.8, leftIndent=6, spaceAfter=7
    )
    sections = read_sections()

    def decorate(canvas, document):
        n = document.page
        label = PAGES[n - 1][0]
        anchor = "hermes" if n == len(PAGES) else f"page{n}"
        canvas.bookmarkPage(anchor)
        canvas.addOutlineEntry(label, anchor)
        canvas.setFont(normal, 9.5)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(42, A4[1] - 36, "Spectrometer designs  /  Home instruments")
        canvas.drawRightString(A4[0] - 42, A4[1] - 36, "1 December 2026")
        canvas.setStrokeColor(colors.HexColor("#B5CACA"))
        canvas.line(42, A4[1] - 43, A4[0] - 42, A4[1] - 43)
        canvas.drawString(42, 26, "Takumar 50 mm  /  Visible survey design")
        canvas.drawRightString(A4[0] - 42, 26, f"{n} / {len(PAGES)}")

    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        graphics = render_figures(sections, temp)
        story = []
        for page, (label, keys) in enumerate(PAGES):
            if page:
                story.append(PageBreak())
            story.append(Paragraph(label, title))
            for j, key in enumerate(keys):
                section_nodes = sections[key]
                if j:
                    story.append(Paragraph(inline(section_nodes[0]), heading))
                story.extend(
                    render_blocks(
                        section_nodes[1:], graphics, body, bold, note, cell, colhead, code
                    )
                )
            if page == len(PAGES) - 1:
                story.extend([Spacer(1, 2), picture(HERMES, 440)])
        draft = temp / "report.pdf"
        doc = SimpleDocTemplate(
            str(draft),
            pagesize=A4,
            leftMargin=42,
            rightMargin=42,
            topMargin=52,
            bottomMargin=40,
            title=PAGES[0][0],
            subject="Optical and mechanical design, grating selection and bench measurements",
            author="Spectrometer designs and optics",
        )
        doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(draft, output)
        print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Destination PDF path")
    build(parser.parse_args().output)
