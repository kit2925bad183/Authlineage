"""
Compile AUTHLINEAGE_RESEARCH_MANUSCRIPT.md into:
1. publication/AUTHLINEAGE_RESEARCH_MANUSCRIPT.docx (via python-docx)
2. publication/AUTHLINEAGE_RESEARCH_MANUSCRIPT.pdf (via reportlab)
"""
import os
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image

def compile_docx(md_path, docx_path):
    doc = Document()
    
    # Page setup: 1-inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    in_table = False
    table_lines = []

    for line in lines:
        stripped = line.strip()
        
        # Handle Table
        if stripped.startswith('|') and stripped.endswith('|'):
            in_table = True
            table_lines.append(stripped)
            continue
        elif in_table:
            # End of table, process it
            in_table = False
            # parse table_lines
            rows = []
            for t_line in table_lines:
                if '---' in t_line:
                    continue # header separator
                cells = [c.strip() for c in t_line.split('|')[1:-1]]
                rows.append(cells)
            
            if rows:
                table = doc.add_table(rows=len(rows), cols=len(rows[0]))
                table.alignment = WD_TABLE_ALIGNMENT.CENTER
                for r_idx, row in enumerate(rows):
                    for c_idx, cell_text in enumerate(row):
                        cell = table.cell(r_idx, c_idx)
                        cell.text = cell_text
                        # Bold header
                        if r_idx == 0:
                            for p in cell.paragraphs:
                                for run in p.runs:
                                    run.bold = True
                doc.add_paragraph() # spacing
            table_lines = []

        if not stripped:
            continue

        # Headings
        if stripped.startswith('# '):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(stripped[2:])
            run.font.size = Pt(18)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0, 51, 102)
        elif stripped.startswith('## '):
            p = doc.add_paragraph()
            run = p.add_run(stripped[3:])
            run.font.size = Pt(14)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0, 51, 102)
        elif stripped.startswith('### '):
            p = doc.add_paragraph()
            run = p.add_run(stripped[4:])
            run.font.size = Pt(12)
            run.font.bold = True
        elif stripped.startswith('#### '):
            p = doc.add_paragraph()
            run = p.add_run(stripped[5:])
            run.font.size = Pt(11)
            run.font.bold = True
            run.font.italic = True
        elif stripped.startswith('```'):
            # Skip code block fences or add monospaced text
            continue
        elif stripped.startswith('- '):
            doc.add_paragraph(stripped[2:], style='List Bullet')
        elif stripped.startswith('*Table') or stripped.startswith('*Figure'):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(stripped)
            run.italic = True
            run.font.size = Pt(9.5)
        else:
            doc.add_paragraph(stripped)

    doc.save(docx_path)
    print(f"Successfully generated DOCX: {docx_path}")

def compile_pdf(md_path, pdf_path):
    pdf = SimpleDocTemplate(pdf_path, pagesize=letter,
                            rightMargin=54, leftMargin=54,
                            topMargin=54, bottomMargin=54)
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Title'],
        fontName='Helvetica-Bold', fontSize=16, leading=20,
        textColor=colors.HexColor('#003366'), alignment=1, spaceAfter=14
    )
    h1_style = ParagraphStyle(
        'DocH1', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=12, leading=16,
        textColor=colors.HexColor('#003366'), spaceBefore=12, spaceAfter=6
    )
    h2_style = ParagraphStyle(
        'DocH2', parent=styles['Heading2'],
        fontName='Helvetica-Bold', fontSize=10.5, leading=14,
        textColor=colors.HexColor('#1A237E'), spaceBefore=8, spaceAfter=4
    )
    body_style = ParagraphStyle(
        'DocBody', parent=styles['BodyText'],
        fontName='Helvetica', fontSize=9, leading=12, spaceAfter=6
    )
    caption_style = ParagraphStyle(
        'DocCaption', parent=styles['Italic'],
        fontName='Helvetica-Oblique', fontSize=8, leading=10, alignment=1, spaceAfter=8
    )

    story = []

    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    in_table = False
    table_lines = []

    for line in lines:
        stripped = line.strip()
        
        # Table handling
        if stripped.startswith('|') and stripped.endswith('|'):
            in_table = True
            table_lines.append(stripped)
            continue
        elif in_table:
            in_table = False
            rows = []
            for t_line in table_lines:
                if '---' in t_line:
                    continue
                cells = [Paragraph(c.strip(), body_style) for c in t_line.split('|')[1:-1]]
                rows.append(cells)
            if rows:
                t = Table(rows)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8EAF6')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1A237E')),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, -1), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CCCCCC')),
                ]))
                story.append(t)
                story.append(Spacer(1, 8))
            table_lines = []

        if not stripped:
            continue

        if stripped.startswith('# '):
            story.append(Paragraph(stripped[2:], title_style))
        elif stripped.startswith('## '):
            story.append(Paragraph(stripped[3:], h1_style))
        elif stripped.startswith('### '):
            story.append(Paragraph(stripped[4:], h2_style))
        elif stripped.startswith('#### '):
            story.append(Paragraph(stripped[5:], h2_style))
        elif stripped.startswith('```'):
            continue
        elif stripped.startswith('- '):
            story.append(Paragraph(f"&bull; {stripped[2:]}", body_style))
        elif stripped.startswith('*Table') or stripped.startswith('*Figure'):
            story.append(Paragraph(stripped, caption_style))
        else:
            # Clean markdown formatting for reportlab (e.g., **bold**)
            cleaned = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', stripped)
            cleaned = re.sub(r'\*(.*?)\*', r'<i>\1</i>', cleaned)
            cleaned = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', cleaned)
            cleaned = cleaned.replace('&', '&amp;')
            story.append(Paragraph(cleaned, body_style))

    # Add Pipeline Architecture figure if exists
    fig_path = 'publication/figures/pipeline_architecture.png'
    if os.path.exists(fig_path):
        story.append(Spacer(1, 10))
        story.append(Image(fig_path, width=450, height=270))
        story.append(Paragraph("Figure 1: Complete AuthLineage End-to-End Pipeline Architecture.", caption_style))

    pdf.build(story)
    print(f"Successfully generated PDF: {pdf_path}")

if __name__ == '__main__':
    md = 'publication/AUTHLINEAGE_RESEARCH_MANUSCRIPT.md'
    docx = 'publication/AUTHLINEAGE_RESEARCH_MANUSCRIPT.docx'
    pdf = 'publication/AUTHLINEAGE_RESEARCH_MANUSCRIPT.pdf'
    
    compile_docx(md, docx)
    compile_pdf(md, pdf)

