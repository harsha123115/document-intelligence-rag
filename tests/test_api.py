import sys
from types import SimpleNamespace
from fastapi.testclient import TestClient
from main import app, indexes
import pytest

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv('APP_TOKEN', 'test-token')
    monkeypatch.setitem(sys.modules, 'rag', SimpleNamespace(clients=lambda: (None,None), index_document=lambda name,pages,embeddings: pages, answer=lambda index,q,model: {'answer': index[0][1], 'sources': []}))
    indexes.clear()
    yield TestClient(app, headers={'X-App-Token':'test-token'})
    indexes.clear()

def test_health_http(client):
    assert client.get('/health').json() == {'status':'ok'}

def test_auth(client):
    assert client.post('/documents', headers={'X-App-Token':'wrong'}, files={'file':('a.txt',b'hello')}).status_code == 401

def test_document_lifecycle(client):
    r=client.post('/documents', files={'file':('a.txt',b'Refund period: 30 days')})
    assert r.status_code == 200
    token=r.json()['document_id']
    body={'document_id':token,'question':'Refund period?'}
    assert client.post('/questions',json=body).json()['answer']=='Refund period: 30 days'
    assert client.post('/questions',json={**body,'question':'   '}).status_code==422
    assert client.delete('/documents/'+token).status_code==200
    assert client.post('/questions',json=body).status_code==404

@pytest.mark.parametrize('name,data',[('a.exe',b'bad'),('a.txt',b' '),('a.pdf',b'bad'),('a.txt',b'\xff')])
def test_bad_upload(client,name,data):
    assert client.post('/documents',files={'file':(name,data)}).status_code==400

def test_index_failure(client,monkeypatch):
    def fail(*args): raise RuntimeError('test failure')
    monkeypatch.setattr(sys.modules['rag'],'index_document',fail)
    assert client.post('/documents',files={'file':('a.txt',b'hello')}).status_code==502
