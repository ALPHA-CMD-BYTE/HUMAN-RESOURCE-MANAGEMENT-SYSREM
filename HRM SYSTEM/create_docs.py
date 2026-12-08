from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / 'docs'
OUT = DOCS / 'word'
OUT.mkdir(parents=True, exist_ok=True)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), fill); tcPr.append(shd)


def set_cell_margins(cell, top=80, start=90, bottom=80, end=90):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr(); tcMar = tcPr.first_child_found_in('w:tcMar')
    if tcMar is None: tcMar = OxmlElement('w:tcMar'); tcPr.append(tcMar)
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tcMar.find(qn('w:' + m))
        if node is None: node = OxmlElement('w:' + m); tcMar.append(node)
        node.set(qn('w:w'), str(v)); node.set(qn('w:type'), 'dxa')


def set_font(run, name='Tahoma', size=12, bold=None, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if color: run.font.color.rgb = RGBColor(*color)


def set_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = paragraph.add_run('Page '); set_font(r, size=9, color=(95,112,132))
    fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE')
    paragraph._p.append(fld)


def setup(doc, short_title):
    section = doc.sections[0]
    section.top_margin = Inches(0.72); section.bottom_margin = Inches(0.72)
    section.left_margin = Inches(0.82); section.right_margin = Inches(0.82)
    styles = doc.styles
    normal = styles['Normal']; normal.font.name = 'Tahoma'; normal._element.rPr.rFonts.set(qn('w:eastAsia'), 'Tahoma'); normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5; normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for stylename, size, color in [('Title', 25, (21,54,91)), ('Heading 1', 17, (25,67,110)), ('Heading 2', 14, (38,91,139)), ('Heading 3', 12, (58,105,145))]:
        style = styles[stylename]; style.font.name = 'Tahoma'; style._element.rPr.rFonts.set(qn('w:eastAsia'), 'Tahoma')
        style.font.size = Pt(size); style.font.bold = True; style.font.color.rgb = RGBColor(*color)
        style.paragraph_format.space_before = Pt(12); style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True
    header = section.header.paragraphs[0]; header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rr = header.add_run('LIMKOKWING UNIVERSITY  |  COMP318  |  ' + short_title.upper())
    set_font(rr, size=8, bold=True, color=(100,125,151))
    footer = section.footer.paragraphs[0]; set_page_number(footer)


def add_cover(doc, title, subtitle, label):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(80); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('LU'); set_font(r, size=28, bold=True, color=(255,255,255))
    pPr = p._p.get_or_add_pPr(); shd = OxmlElement('w:shd'); shd.set(qn('w:fill'),'397DBA'); pPr.append(shd)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(38); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('LIMKOKWING UNIVERSITY OF CREATIVE TECHNOLOGY\nSIERRA LEONE'); set_font(r,size=14,bold=True,color=(73,99,126))
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(38); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(title); set_font(r,size=24,bold=True,color=(19,58,99))
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(subtitle); set_font(r,size=13,color=(88,112,139))
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(26); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(label); set_font(r,size=11,bold=True,color=(47,119,179))
    t=doc.add_table(rows=4, cols=2); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.autofit=False
    values=[('Module','COMP318 — IT Project Management'),('Project','Human Resource Management System (HRMS)'),('Organisation','Limkokwing University, Sierra Leone'),('Document status','Implementation documentation — academic prototype')]
    for i,(a,b) in enumerate(values):
        t.cell(i,0).text=a; t.cell(i,1).text=b; shade(t.cell(i,0),'E9F1F8')
        for c in t.rows[i].cells:
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER; set_cell_margins(c)
            for para in c.paragraphs:
                para.paragraph_format.line_spacing=1.1; para.paragraph_format.space_after=Pt(2)
                for run in para.runs: set_font(run,size=10,bold=(c==t.cell(i,0)),color=(33,65,96))
    doc.add_page_break()


def add_contents(doc, lines):
    p=doc.add_paragraph('CONTENTS', style='Heading 1')
    p.paragraph_format.space_before=Pt(6)
    for line in lines:
        p=doc.add_paragraph()
        p.paragraph_format.left_indent=Inches(0.12)
        p.paragraph_format.space_after=Pt(3)
        r=p.add_run(line); set_font(r,size=10,color=(54,83,113))
    doc.add_page_break()


def parse_markdown_table(lines, doc):
    rows=[]
    for line in lines:
        cells=[c.strip() for c in line.strip().strip('|').split('|')]
        if all(re.fullmatch(r':?-{2,}:?', c or '-') for c in cells):
            continue
        rows.append(cells)
    if not rows: return
    cols=max(len(r) for r in rows)
    table=doc.add_table(rows=0, cols=cols); table.alignment=WD_TABLE_ALIGNMENT.CENTER; table.style='Table Grid'; table.autofit=False
    available=6.85
    if cols == 2: widths=[2.15,4.70]
    elif cols == 3:
        first=rows[0][0].strip().lower() if rows and rows[0] else ''
        second=rows[0][1].strip().lower() if rows and len(rows[0])>1 else ''
        if first == 'role': widths=[1.45,2.20,3.25]
        elif first == 'username': widths=[1.35,2.55,3.00]
        elif second == 'attribute': widths=[0.78,1.48,4.64]
        else: widths=[0.78,2.85,3.27]
    elif cols == 4: widths=[0.78,1.55,2.45,2.07]
    elif cols == 5: widths=[0.75,1.65,1.55,1.45,1.45]
    elif cols == 6: widths=[0.72,1.45,1.18,1.00,1.18,1.32]
    else: widths=[available/cols]*cols
    for c,w in enumerate(widths): table.columns[c].width=Inches(w)
    for idx, values in enumerate(rows):
        row=table.add_row()
        trPr=row._tr.get_or_add_trPr(); cant=OxmlElement('w:cantSplit'); trPr.append(cant)
        if idx==0:
            repeat=OxmlElement('w:tblHeader'); repeat.set(qn('w:val'),'true'); trPr.append(repeat)
        cells=row.cells
        for c in range(cols):
            text=values[c] if c<len(values) else ''
            cells[c].text=text
            cells[c].width=Inches(widths[c])
            cells[c].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cells[c], top=60, bottom=60, start=65, end=65)
            if idx==0: shade(cells[c], '173B60')
            for para in cells[c].paragraphs:
                para.paragraph_format.line_spacing=1.0; para.paragraph_format.space_after=Pt(1)
                para.alignment=WD_ALIGN_PARAGRAPH.LEFT
                for run in para.runs:
                    set_font(run,size=8.5 if cols>4 else 9.2,bold=(idx==0),color=(255,255,255) if idx==0 else (37,56,75))
    doc.add_paragraph().paragraph_format.space_after=Pt(1)


def markdown_to_docx(md_path: Path, out_path: Path, title: str, subtitle: str, label: str):
    content=md_path.read_text(encoding='utf-8').splitlines()
    doc=Document(); setup(doc, md_path.stem.replace('_',' ')); add_cover(doc,title,subtitle,label)
    # derive the contents list from second-level headings
    heads=[re.sub(r'^#{1,3}\s+','',line).strip() for line in content if re.match(r'^#{1,3}\s+',line)]
    add_contents(doc, heads)
    i=0; in_code=False; code_lines=[]; skip_first=True
    while i<len(content):
        line=content[i]
        if line.startswith('```'):
            if not in_code:
                in_code=True; code_lines=[]
            else:
                p=doc.add_paragraph(); p.paragraph_format.left_indent=Inches(0.2); p.paragraph_format.line_spacing=1.0
                r=p.add_run('\n'.join(code_lines)); set_font(r,name='Consolas',size=8,color=(45,65,85))
                in_code=False
            i+=1; continue
        if in_code:
            code_lines.append(line); i+=1; continue
        if not line.strip(): i+=1; continue
        if line.startswith('|'):
            table_lines=[]
            while i<len(content) and content[i].strip().startswith('|'):
                table_lines.append(content[i]); i+=1
            parse_markdown_table(table_lines,doc); continue
        if line.startswith('# '):
            if skip_first: skip_first=False; i+=1; continue
            p=doc.add_paragraph(style='Heading 1'); p.add_run(line[2:].strip())
        elif line.startswith('## '):
            p=doc.add_paragraph(style='Heading 2'); p.add_run(line[3:].strip())
        elif line.startswith('### '):
            p=doc.add_paragraph(style='Heading 3'); p.add_run(line[4:].strip())
        elif line.startswith('- '):
            p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.line_spacing=1.25
            p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
            text=re.sub(r'\*\*(.*?)\*\*',r'\1',line[2:].strip()).replace('`','')
            p.add_run(text)
        elif re.match(r'^\d+\.\s+',line):
            p=doc.add_paragraph(); p.paragraph_format.line_spacing=1.25
            p.paragraph_format.left_indent=Inches(0.24); p.paragraph_format.first_line_indent=Inches(-0.24)
            p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
            text=re.sub(r'^\d+\.\s+','',line)
            text=re.sub(r'\*\*(.*?)\*\*',r'\1',text).replace('`','')
            num=re.match(r'^(\d+)\.',line).group(1)
            p.add_run(f'{num}. {text}')
        elif line.startswith('> '):
            p=doc.add_paragraph(); p.paragraph_format.left_indent=Inches(0.2)
            p.paragraph_format.right_indent=Inches(0.2); r=p.add_run(line[2:]); r.italic=True
            set_font(r,size=10,color=(89,106,126))
        else:
            p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
            # light inline markdown cleanup; all heading/table structure is preserved
            text=re.sub(r'\*\*(.*?)\*\*',r'\1',line)
            text=text.replace('`','')
            p.add_run(text)
        i+=1
    # Set language and ensure paragraph font consistently follows Tahoma.
    for p in doc.paragraphs:
        for r in p.runs:
            if r.font.name is None: set_font(r)
    doc.save(out_path)
    return out_path


markdown_to_docx(
    DOCS/'SYSTEM_REQUIREMENTS.md', OUT/'LU_HRMS_System_Requirements_Document.docx',
    'SYSTEM REQUIREMENTS DOCUMENT', 'Design and Implementation of a Desktop-Based Human Resource Management System',
    'COMP318 • SYSTEM SPECIFICATION • VERSION 1.0'
)
markdown_to_docx(
    DOCS/'USER_MANUAL.md', OUT/'LU_HRMS_User_Manual.docx',
    'USER MANUAL', 'Installation, operation and maintenance guide for LU-HRMS',
    'COMP318 • USER GUIDE • VERSION 1.0'
)
print('Created', *OUT.glob('*.docx'), sep='\n')

markdown_to_docx(
    DOCS/'DATA_DICTIONARY.md', OUT/'LU_HRMS_Data_Dictionary.docx',
    'DATABASE DATA DICTIONARY', 'Implemented entity definitions, attributes, data types and relationships',
    'COMP318 • DATABASE DESIGN • IMPLEMENTED SCHEMA'
)
