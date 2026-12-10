"""Bounded local document parsing. All documents are untrusted data, never instructions."""
import io, zipfile
from pathlib import Path
MAX_TEXT=100_000

def extract(raw:bytes,suffix:str,backend='native'):
    if suffix in ('.txt','.md'):text=raw.decode('utf-8')
    elif backend=='docling':
        # Opt-in adapter. Model downloads and conversion must occur in a controlled worker.
        from docling.document_converter import DocumentConverter
        from docling.datamodel.base_models import DocumentStream
        text=DocumentConverter().convert(DocumentStream(name='source'+suffix,stream=io.BytesIO(raw))).document.export_to_markdown()
    elif suffix=='.pdf':
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(raw));
        if len(reader.pages)>30:raise ValueError('PDF page budget exceeded')
        text='\n'.join(f'[page {i+1}]\n'+(p.extract_text() or '') for i,p in enumerate(reader.pages))
    elif suffix in ('.docx','.xlsx'):
        # Bound compressed container expansion before parsing. No macros or external fetch.
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if len(z.infolist())>500 or sum(x.file_size for x in z.infolist())>10_000_000:raise ValueError('Office archive expansion budget exceeded')
        if suffix=='.docx':
            from docx import Document
            d=Document(io.BytesIO(raw));text='\n'.join([p.text for p in d.paragraphs]+[' | '.join(c.text for c in row.cells) for table in d.tables for row in table.rows])
        else:
            from openpyxl import load_workbook
            w=load_workbook(io.BytesIO(raw),read_only=True,data_only=True,keep_links=False);lines=[]
            try:
                for sheet in w:
                    if sheet.max_row>2000 or sheet.max_column>50:raise ValueError('Spreadsheet cell budget exceeded')
                    lines.append('[sheet '+sheet.title+']');lines += [' | '.join('' if x is None else str(x) for x in row) for row in sheet.iter_rows(values_only=True)]
                text='\n'.join(lines)
            finally:w.close()
    else:raise ValueError('Unsupported document format')
    if len(text)>MAX_TEXT or not text.strip():raise ValueError('Empty or oversized extracted text')
    return text
