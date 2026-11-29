#!/usr/bin/env python3
"""Build the Volume III reader from the supplied manuscript DOCX."""

from pathlib import Path
import importlib.util
import html
import re

from docx import Document

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("/Users/alanmotley/Downloads/Norynthe_Papers_Volume_III_Expanded_Review_Manuscript.docx")
OUTPUT = ROOT / "volume-iii" / "index.html"

spec = importlib.util.spec_from_file_location("volume_i_builder", ROOT / "tools" / "build_reader.py")
builder = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(builder)

TITLE = "On Narrative Authority, Synthetic Consensus, and the Governance of Intelligence"
PUBLICATION = f"The Norynthe Papers: Volume III — {TITLE}"
DECK = "A Treatise on Machine-Mediated Interpretation, Epistemic Asymmetry, and the Authority to Define Human Experience"
DESCRIPTION = "Volume III examines machine-mediated interpretation, narrative authority, synthetic consensus, epistemic asymmetry, and the governance of intelligence."
PDF_PATH = "/downloads/the-norynthe-papers-volume-iii.pdf"
PDF_URL = "https://papers.norynthe.com" + PDF_PATH
DOWNLOAD_URL = PDF_PATH


def build_content(document):
    selected = document.paragraphs[64:]
    seen = {}
    toc = []
    content = []
    list_type = None
    epigraph_pending = False

    def close_list():
        nonlocal list_type
        if list_type:
            content.append(f"</{list_type}>")
            list_type = None

    for paragraph in selected:
        text = paragraph.text.strip()
        if not text:
            close_list()
            continue
        style = paragraph.style.name
        inline = builder.paragraph_html(document, paragraph)
        if epigraph_pending:
            content.append(f'<blockquote>{inline}</blockquote>')
            epigraph_pending = False
            continue
        if style in {"List Bullet", "List Number"}:
            required = "ul" if style == "List Bullet" else "ol"
            if list_type != required:
                close_list()
                content.append(f"<{required}>")
                list_type = required
            content.append(f"<li>{inline}</li>")
            continue
        close_list()
        if style == "Heading 1" and text == "Epigraph":
            identifier = builder.heading_id(text, seen)
            content.append(f'<h2 class="front-heading" id="{identifier}">{inline}</h2>')
            toc.append(("front", identifier, text))
            epigraph_pending = True
        elif style == "Heading 1" and text in {"Founder’s Note", "Founder's Note", "Preface"}:
            identifier = builder.heading_id(text, seen)
            content.append(f'<h2 class="front-heading" id="{identifier}">{inline}</h2>')
            toc.append(("front", identifier, text))
        elif style == "Heading 1" and (text.startswith("Book ") or text in {"Preamble", "Conclusion", "Articles of Narrative Accountability", "Glossary of Interpretive and Epistemic Terms", "Notes on Intellectual Lineage and Research Foundations", "References", "Colophon"}):
            identifier = builder.heading_id(text, seen)
            content.append(f'<h2 class="book-heading" id="{identifier}">{inline}</h2>')
            toc.append(("book", identifier, text))
        elif style == "Heading 1":
            identifier = builder.heading_id(text, seen)
            content.append(f'<h2 class="chapter-heading" id="{identifier}">{inline}</h2>')
            toc.append(("chapter", identifier, text))
        elif style == "Heading 2":
            identifier = builder.heading_id(text, seen)
            content.append(f'<h3 id="{identifier}">{inline}</h3>')
            if re.match(r"^\d+\.\s", text):
                toc.append(("chapter", identifier, text))
        elif style == "Heading 3":
            identifier = builder.heading_id(text, seen)
            content.append(f'<h4 id="{identifier}">{inline}</h4>')
            if re.match(r"^\d+\.\s", text):
                toc.append(("chapter", identifier, text))
        elif style == "Norynthe Quote":
            content.append(f'<blockquote>{inline}</blockquote>')
        elif style == "Norynthe Article":
            content.append(f'<p class="article-text">{inline}</p>')
        elif style == "Norynthe Source":
            content.append(f'<p class="source-text">{inline}</p>')
        else:
            content.append(f"<p>{inline}</p>")
    close_list()
    toc_items = "\n".join(
        f'<li class="toc-{kind}"><a href="#{identifier}">{html.escape(label)}</a></li>'
        for kind, identifier, label in toc
    )
    return "\n".join(content), toc_items


def main():
    if not SOURCE.exists():
        raise SystemExit(f"Missing manuscript: {SOURCE}")
    document = Document(SOURCE)
    content, toc = build_content(document)
    builder.PDF_CANONICAL_PATH = PDF_PATH
    builder.PDF_CANONICAL_URL = PDF_URL
    builder.PDF_DOWNLOAD_URL = DOWNLOAD_URL
    builder.PUBLICATION_TITLE = PUBLICATION
    page = builder.build_page(content, toc)
    replacements = {
        "Volume I — On Trust, Inference, and Intelligence": "__V3_FULL__",
        "On Trust, Inference, and Intelligence": "__V3_TITLE__",
        "A founding treatise on trustworthy inference as an object of science.": "__V3_DECK__",
        "The founding treatise of Norynthe and the science of trustworthy inference.": "__V3_DESC__",
        "Volume I": "__V3_NUMBER__",
        "volume-i": "__V3_SLUG__",
        "the-norynthe-papers-volume-i.pdf": "__V3_PDF__",
        "papers-volume-i": "__V3_ROUTE__",
        "2026-08-02": "__V3_DATE__",
    }
    for old, new in replacements.items():
        page = page.replace(old, new)
    for marker, value in {
        "__V3_FULL__": f"Volume III — {TITLE}",
        "__V3_TITLE__": TITLE,
        "__V3_DECK__": DECK,
        "__V3_DESC__": DESCRIPTION,
        "__V3_NUMBER__": "Volume III",
        "__V3_SLUG__": "volume-iii",
        "__V3_PDF__": "the-norynthe-papers-volume-iii.pdf",
        "__V3_ROUTE__": "papers-volume-iii",
        "__V3_DATE__": "2026-12-01",
    }.items():
        page = page.replace(marker, value)
    page = page.replace("Volume IIIII", "Volume III").replace("Volume IIII", "Volume II")
    page = page.replace("volume-iiiii", "volume-iii").replace("volume-iiii", "volume-ii")
    page = page.replace("the-norynthe-papers-volume-iiiii.pdf", "the-norynthe-papers-volume-iii.pdf")
    page = page.replace("papers-volume-iiiii", "papers-volume-iii")
    page = page.replace('"datePublished": "2026"', '"datePublished": "2026-12-01"')
    page = page.replace('"citation_publication_date" content="2026"', '"citation_publication_date" content="2026-12-01"')
    page = page.replace('"article:published_time" content="2026"', '"article:published_time" content="2026-12-01"')
    page = page.replace('First Editorial Edition · December 1, 2026', 'First Editorial Edition')
    page = page.replace("First Editorial Edition", "First Editorial Edition · December 1, 2026")
    page = page.replace("Norynthe · 2026", "Norynthe · December 1, 2026")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUTPUT} ({len(page):,} characters)")


if __name__ == "__main__":
    main()
