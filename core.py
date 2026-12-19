from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from docx import Document

MAX_BYTES = 10 * 1024 * 1024

def extract(name, data):
    if len(data) > MAX_BYTES:
        raise ValueError('Maximum document size is 10 MB.')
    ext = Path(name).suffix.lower()
    if ext == '.pdf':
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValueError('Encrypted PDFs are not supported.')
        pages = [(i, p.extract_text() or '') for i, p in enumerate(reader.pages, 1)]
    elif ext == '.docx':
        doc = Document(BytesIO(data))
        pages = [(1, '\n'.join([p.text for p in doc.paragraphs] + [' | '.join(c.text for c in r.cells) for t in doc.tables for r in t.rows]))]
    elif ext == '.txt':
        pages = [(1, data.decode('utf-8-sig'))]
    else:
        raise ValueError('Use PDF, DOCX or TXT.')
    pages = [(i, t.strip()) for i, t in pages if t.strip()]
    if not pages:
        raise ValueError('No extractable text. Scanned PDFs require OCR first.')
    if sum(len(t) for _, t in pages) > 500_000:
        raise ValueError('Document exceeds 500,000 extracted characters.')
    return pages
