import pytest
from core import extract, MAX_BYTES
from main import health, Question

def test_text():
    assert extract('a.txt', b'Hello world') == [(1, 'Hello world')]

def test_empty():
    with pytest.raises(ValueError): extract('a.txt', b'  ')

def test_unsupported():
    with pytest.raises(ValueError): extract('a.exe', b'abc')

def test_size():
    with pytest.raises(ValueError): extract('a.txt', b'x' * (MAX_BYTES + 1))

def test_health():
    assert health() == {'status': 'ok'}

def test_docx():
    from docx import Document
    from io import BytesIO
    doc = Document(); doc.add_paragraph('Sample policy'); out = BytesIO(); doc.save(out)
    assert extract('policy.docx', out.getvalue()) == [(1, 'Sample policy')]
