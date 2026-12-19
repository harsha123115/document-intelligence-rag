import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake import FakeListLLM
from rag import index_document, answer

def test_retrieval_chain():
    index = index_document('sample.txt', [(1, 'The refund period is 30 days.')], DeterministicFakeEmbedding(size=16))
    result = answer(index, 'What is the refund period?', FakeListLLM(responses=['30 days [1]']))
    assert result['answer'] == '30 days [1]'
    assert result['sources'][0]['file'] == 'sample.txt'
