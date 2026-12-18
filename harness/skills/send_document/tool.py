"""The document tool: a PDF written from a title and a text, in the company's file tree. The text may use a small part of
Markdown, so a document is laid out and not just printed line by line:

    # Heading, ## Subheading        a heading
    | a | b |   (consecutive lines)  a table; the first line is its header, a |---| line is skipped
    Label: value  (two or more lines) two columns, the label in grey
    - item                           a list item
    **bold**                         bold, anywhere
    ---                              a rule
    an empty line                    a new paragraph

Numbers in a table are aligned right. The mail that sends it is the mail skill's `send_mail` (this skill uses it)."""
import json
import os
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK, GREY, LINE, BAND = colors.HexColor("#1f2933"), colors.HexColor("#616e7c"), colors.HexColor("#cbd2d9"), colors.HexColor("#f0f4f8")
ACCENT = colors.HexColor("#243b53")
NUMBER = re.compile(r"^[-+]?[€$£]?\s?[\d.,'\s]*\d[\d.,']*\s?(%|€|EUR|USD|GBP|h|pz|ore)?$", re.I)
KV = re.compile(r"^\s*([^:|#*\-][^:|]{0,38}):\s+(\S.*)$")


def real(root, path):
    return os.path.join(str(root), os.path.normpath("/" + str(path).lstrip("/")).lstrip("/"))


def _styles():
    st = getSampleStyleSheet()
    base = dict(fontName="Helvetica", textColor=INK)
    return {
        "title": ParagraphStyle("t", parent=st["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, alignment=0,
                                textColor=ACCENT, spaceAfter=2),
        "h1": ParagraphStyle("h1", parent=st["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=ACCENT,
                             spaceBefore=10, spaceAfter=4),
        "h2": ParagraphStyle("h2", parent=st["Heading3"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=ACCENT,
                             spaceBefore=8, spaceAfter=3),
        "p": ParagraphStyle("p", parent=st["BodyText"], fontSize=9.5, leading=13, spaceAfter=4, **base),
        "li": ParagraphStyle("li", parent=st["BodyText"], fontSize=9.5, leading=13, leftIndent=10, bulletIndent=0, **base),
        "cell": ParagraphStyle("c", fontSize=9, leading=11.5, **base),
        "num": ParagraphStyle("n", fontSize=9, leading=11.5, alignment=TA_RIGHT, **base),
        "head": ParagraphStyle("hd", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white),
        "headnum": ParagraphStyle("hn", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white, alignment=TA_RIGHT),
        "label": ParagraphStyle("l", fontSize=9, leading=12, textColor=GREY, fontName="Helvetica"),
        "value": ParagraphStyle("v", fontSize=9.5, leading=12, **base),
    }


def _inline(text):
    t = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


def _cells(line):
    line = line.strip()
    return [c.strip() for c in line.strip("|").split("|")]


def _is_rule_row(cells):
    return all(re.fullmatch(r":?-{2,}:?", c or "--") for c in cells)


def _widths(rows, width, pad=12):
    """Column widths: each column as wide as its longest cell when they all fit; else at least its longest word (a date or
    an amount never breaks), and the room left shared by how much more each column would want."""
    def w(text, bold=False):
        return stringWidth(re.sub(r"\*\*", "", text), "Helvetica-Bold" if bold else "Helvetica", 9) + pad
    n = len(rows[0])
    natural = [max(w(r[i], k == 0) for k, r in enumerate(rows)) for i in range(n)]
    least = [max(max((w(x, k == 0) for x in re.sub(r"\*\*", "", r[i]).split()), default=pad) for k, r in enumerate(rows)) for i in range(n)]
    if sum(natural) <= width:
        extra = width - sum(natural)
        return [x + extra * x / sum(natural) for x in natural]
    if sum(least) >= width:
        return [width * x / sum(least) for x in least]
    room, want = width - sum(least), [a - b for a, b in zip(natural, least)]
    return [b + room * x / (sum(want) or 1) for b, x in zip(least, want)]


def _table(rows, st, width):
    head, body = rows[0], [r for r in rows[1:] if not _is_rule_row(r)]
    n = max(len(r) for r in [head] + body)
    head, body = head + [""] * (n - len(head)), [r + [""] * (n - len(r)) for r in body]
    numeric = [bool(body) and all(NUMBER.match(r[i].replace("**", "")) or not r[i] for r in body) for i in range(n)]
    data = [[Paragraph(_inline(c), st["headnum" if numeric[i] else "head"]) for i, c in enumerate(head)]]
    data += [[Paragraph(_inline(c), st["num" if numeric[i] else "cell"]) for i, c in enumerate(r)] for r in body]
    widths = _widths([head] + body, width)
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACCENT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINE), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 5),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                           *[("BACKGROUND", (0, i), (-1, i), BAND) for i in range(2, len(data), 2)]]))
    return t


def _pairs(rows, st, width):
    data = [[Paragraph(_inline(k), st["label"]), Paragraph(_inline(v), st["value"])] for k, v in rows]
    t = Table(data, colWidths=[width * 0.3, width * 0.7], hAlign="LEFT")
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    return t


def layout(title, text, width):
    """The flowables of the document: the title under a band, then the text read as the small Markdown above."""
    st = _styles()
    out = [Paragraph(_inline(title), st["title"]), HRFlowable(width="100%", thickness=1.5, color=ACCENT, spaceAfter=8)]
    lines, i = str(text).replace("\r\n", "\n").split("\n"), 0
    para = []

    def flush():
        if para:
            out.append(Paragraph("<br/>".join(_inline(x) for x in para), st["p"]))
            para.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        s = line.strip()
        if not s:
            flush()
            i += 1
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            out += [Spacer(1, 3), _table(rows, st, width), Spacer(1, 6)]
        elif s.startswith("#"):
            flush()
            level = len(s) - len(s.lstrip("#"))
            out.append(Paragraph(_inline(s.lstrip("#").strip()), st["h1" if level <= 1 else "h2"]))
            i += 1
        elif re.fullmatch(r"-{3,}|_{3,}|\*{3,}", s):
            flush()
            out.append(HRFlowable(width="100%", thickness=0.6, color=LINE, spaceBefore=4, spaceAfter=6))
            i += 1
        elif re.match(r"^[-*•]\s+", s):
            flush()
            out.append(Paragraph(_inline(re.sub(r"^[-*•]\s+", "", s)), st["li"], bulletText="•"))
            i += 1
        elif KV.match(s) and i + 1 < len(lines) and KV.match(lines[i + 1].strip()):   # two or more lines in a row
            flush()
            rows = []
            while i < len(lines) and KV.match(lines[i].strip()):
                m = KV.match(lines[i].strip())
                rows.append((m.group(1).strip(), m.group(2).strip()))
                i += 1
            out += [KeepTogether(_pairs(rows, st, width)), Spacer(1, 6)]
        else:
            para.append(s)
            i += 1
    flush()
    return out


def write_pdf(root, path, title, text):
    target = real(root, path)
    if os.path.exists(target):
        raise ValueError(f"a file already exists at {path}: choose another name")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    doc = SimpleDocTemplate(target, pagesize=A4, title=title, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=16 * mm)

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawString(d.leftMargin, 9 * mm, title[:110])
        canvas.drawRightString(A4[0] - d.rightMargin, 9 * mm, str(canvas.getPageNumber()))
        canvas.restoreState()

    doc.build(layout(title, text, doc.width), onFirstPage=footer, onLaterPages=footer)
    return json.dumps({"path": os.path.normpath("/" + str(path).lstrip("/")), "bytes": os.path.getsize(target)})
