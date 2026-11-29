#!/usr/bin/env python3
"""Build the branded Volume III PDF from the approved manuscript."""

from pathlib import Path
import re
import subprocess
from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/Users/alanmotley/Downloads/Norynthe_Papers_Volume_III_Expanded_Review_Manuscript.docx')
TEMPLATE = Path('/Users/alanmotley/Documents/The Norynthe Papers/The Norynthe Papers - Volume I - On Trust, Inference, and Intelligence - First Editorial Edition.docx')
DOCX_OUT = ROOT / 'tmp' / 'the-norynthe-papers-volume-iii-branded.docx'
PDF_OUT = ROOT / 'downloads' / 'the-norynthe-papers-volume-iii.pdf'


def delete_paragraph(paragraph):
    element = paragraph._element
    element.getparent().remove(element)


def add_page_break(document):
    p = document.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def copy_text(target, source):
    runs = target.runs
    if not runs:
        target.add_run(source)
        return
    runs[0].text = source
    for run in runs[1:]:
        run.text = ''


def main():
    source = Document(SOURCE)
    template = Document(TEMPLATE)

    # Preserve the branded cover, section settings, header, footer, and styles.
    cover = template.paragraphs
    copy_text(cover[1], 'THE NORYNTHE PAPERS')
    copy_text(cover[2], 'VOLUME III')
    copy_text(cover[3], 'ON NARRATIVE AUTHORITY, SYNTHETIC CONSENSUS,\nAND THE GOVERNANCE OF INTELLIGENCE')
    copy_text(cover[4], 'A Treatise on Machine-Mediated Interpretation')
    copy_text(cover[5], 'NORYNTHE')
    copy_text(cover[6], 'First Editorial Edition, December 1, 2026')

    # Remove the template's original epigraph and contents body.
    for p in list(template.paragraphs[8:]):
        delete_paragraph(p)
    anchor = template.paragraphs[7]
    contents_break = anchor.insert_paragraph_before()
    contents_break.add_run().add_break(WD_BREAK.PAGE)
    # Add the contents heading before the entries so the heading stays with the outline.
    heading = anchor.insert_paragraph_before(style='Norynthe Book')
    heading.paragraph_format.page_break_before = False
    heading.add_run('CONTENTS')
    toc = source.paragraphs[17:63]
    for item in toc:
        text = item.text.strip()
        if not text or text == 'Contents continued':
            continue
        if '\t' in text:
            label, page = text.rsplit('\t', 1)
        else:
            label, page = text, ''
        style = 'Norynthe TOC Chapter' if re.match(r'^\d+\.\s', label) else 'Norynthe TOC Part'
        p = anchor.insert_paragraph_before(style=style)
        p.add_run(label + (f'\t{page}' if page else ''))
    # Remove everything after the contents anchor and append the manuscript body.
    paragraphs = template.paragraphs
    anchor_index = next(i for i, paragraph in enumerate(paragraphs) if paragraph._p is anchor._p)
    for p in list(paragraphs[anchor_index + 1:]):
        delete_paragraph(p)

    selected = source.paragraphs[64:]
    for p in selected:
        text = p.text.strip()
        if not text:
            continue
        style = p.style.name
        if style == 'Heading 1':
            if text == 'Epigraph' or text in {'Founder’s Note', "Founder's Note", 'Preface'}:
                out_style = 'Norynthe Front'
            elif text.startswith('Book ') or text in {'Preamble', 'Conclusion', 'Articles of Narrative Accountability', 'Glossary of Interpretive and Epistemic Terms', 'Notes on Intellectual Lineage and Research Foundations', 'References', 'Colophon'}:
                out_style = 'Norynthe Book'
            else:
                out_style = 'Heading 1'
            if text != 'Epigraph':
                add_page_break(template)
            out = template.add_paragraph(style=out_style)
            out.add_run(text)
        elif style == 'Heading 2':
            out = template.add_paragraph(style='Heading 2')
            out.add_run(text)
        elif style == 'Heading 3':
            out = template.add_paragraph(style='Heading 3')
            out.add_run(text)
        elif style == 'Norynthe Quote':
            out = template.add_paragraph(style='Norynthe Quote')
            out.add_run(text)
        elif style in {'List Bullet', 'List Number'}:
            out = template.add_paragraph(style=style)
            out.add_run(text)
        else:
            out = template.add_paragraph(style='Normal')
            out.add_run(text)

    for section in template.sections:
        for paragraph in section.header.paragraphs:
            if paragraph.text.strip():
                paragraph.text = 'THE NORYNTHE PAPERS  ·  VOLUME III'

    DOCX_OUT.parent.mkdir(parents=True, exist_ok=True)
    template.save(DOCX_OUT)
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', str(PDF_OUT.parent), str(DOCX_OUT)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    generated = PDF_OUT.parent / (DOCX_OUT.stem + '.pdf')
    generated.replace(PDF_OUT)
    reader = PdfReader(PDF_OUT)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    writer.add_metadata({
        '/Title': 'The Norynthe Papers, Volume III: On Narrative Authority, Synthetic Consensus, and the Governance of Intelligence',
        '/Author': 'Alan Motley',
        '/Subject': 'First Editorial Edition prepared for publication',
    })
    with PDF_OUT.open('wb') as stream:
        writer.write(stream)
    print(PDF_OUT)


if __name__ == '__main__':
    main()
