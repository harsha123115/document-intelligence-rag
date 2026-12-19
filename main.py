import logging
import os
import secrets
from collections import OrderedDict
from threading import Lock
from fastapi import FastAPI, UploadFile, File, HTTPException, Header, Depends
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from core import extract, MAX_BYTES
load_dotenv()
app = FastAPI(title='Document Intelligence RAG')
indexes = OrderedDict()
lock = Lock()

def authorize(x_app_token: str = Header(default='')):
    expected = os.getenv('APP_TOKEN', '')
    if expected and not secrets.compare_digest(x_app_token, expected):
        raise HTTPException(401, 'Invalid application token.')

class Question(BaseModel):
    document_id: str = Field(min_length=20, max_length=100)
    question: str = Field(min_length=1, max_length=2000)

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.post('/documents', dependencies=[Depends(authorize)])
def upload(file: UploadFile = File(...)):
    try:
        pages = extract(file.filename or 'document', file.file.read(MAX_BYTES + 1))
    except Exception as exc:
        raise HTTPException(400, str(exc) if isinstance(exc, ValueError) else 'Unable to extract document. Check file format and integrity.') from exc
    finally:
        file.file.close()
    try:
        from rag import clients, index_document
        embeddings, _ = clients()
        index = index_document(file.filename, pages, embeddings)
    except Exception as exc:
        logging.exception('Indexing failed')
        raise HTTPException(502, 'Indexing failed. Check Gemini key, model and quota.') from exc
    token = secrets.token_urlsafe(32)
    with lock:
        indexes[token] = index
        while len(indexes) > 20:
            indexes.popitem(last=False)
    return {'document_id': token, 'sections': len(pages)}

@app.post('/questions', dependencies=[Depends(authorize)])
def ask(body: Question):
    if not body.question.strip():
        raise HTTPException(422, 'Question cannot be blank.')
    with lock:
        index = indexes.get(body.document_id)
    if index is None:
        raise HTTPException(404, 'Document expired. Upload again.')
    try:
        from rag import clients, answer
        _, model = clients()
        return answer(index, body.question, model)
    except Exception as exc:
        logging.exception('Answer failed')
        raise HTTPException(502, 'Answer failed. Check Gemini configuration and quota.') from exc

@app.delete('/documents/{document_id}', dependencies=[Depends(authorize)])
def delete(document_id: str):
    with lock:
        indexes.pop(document_id, None)
    return {'deleted': True}
