import re
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def add_horizontal_line(paragraph):
    """
    Adds a horizontal line below the paragraph
    """
    p = paragraph._p
    pPr = p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')  # thickness
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), 'AAAAAA')
    pBdr.append(bottom)
    pPr.append(pBdr)

def add_runs_from_md(p, text):
    """
    Parses inline Markdown for **bold** and *italic* and adds runs to a paragraph.
    """
    pattern = re.compile(r'(\*\*.*?\*\*|\*.*?\*)')
    pos = 0
    for match in pattern.finditer(text):
        start, end = match.span()
        if start > pos:
            p.add_run(text[pos:start])
        md_text = match.group()
        run_text = md_text.strip('*')
        run = p.add_run(run_text)
        if md_text.startswith('**'):
            run.bold = True
        elif md_text.startswith('*'):
            run.italic = True
        pos = end
    if pos < len(text):
        p.add_run(text[pos:])

def md_to_docx(md_text: str, output_path: str):
    """
    Converts Markdown string to DOCX resume.
    Handles headings, bullets, and sub-bullets properly.
    """
    doc = Document()

    # Default font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(11)

    lines = [line.rstrip() for line in md_text.split("\n")]
    bullet_indent = 0  # track nested bullet level

    for line in lines:
        if not line.strip():
            bullet_indent = 0
            continue

        # Headings
        if line.startswith("#### "):
            heading_text = line[5:].strip()
            p = doc.add_paragraph()
            add_runs_from_md(p, heading_text)
            p.runs[0].bold = True
            p.runs[0].font.size = Pt(11)
            add_horizontal_line(p)

        elif line.startswith("### "):
            heading_text = line[4:].strip()
            p = doc.add_paragraph()
            add_runs_from_md(p, heading_text)
            p.runs[0].bold = True
            p.runs[0].font.size = Pt(12)
            add_horizontal_line(p)

        elif line.startswith("## "):
            heading_text = line[3:].strip()
            p = doc.add_paragraph()
            add_runs_from_md(p, heading_text)
            p.runs[0].bold = True
            p.runs[0].font.size = Pt(14)
            add_horizontal_line(p)
        elif line.startswith("+ "):
            bullet_text = line[2:].strip()
            bullet_indent += 1
            p = doc.add_paragraph(f'○ {bullet_text}')
            p.paragraph_format.left_indent = Pt(18 * bullet_indent)
            add_runs_from_md(p, bullet_text)  # keeps bold/italic inside text


        # Bullets
        elif line.startswith("* "):
            bullet_text = line[2:].strip()
            bullet_indent = 0
            p = doc.add_paragraph(style='List Bullet')
            add_runs_from_md(p, bullet_text)

        elif line.startswith("+ "):
            bullet_text = line[2:].strip()
            bullet_indent += 1
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.left_indent = Pt(18 * bullet_indent)
            add_runs_from_md(p, bullet_text)

        else:
            p = doc.add_paragraph()
            add_runs_from_md(p, line)
            bullet_indent = 0

    doc.save(output_path)
    return output_path
