import os
import requests
import streamlit as st
from dotenv import load_dotenv
load_dotenv()
BASE = os.getenv('BACKEND_URL', 'http://127.0.0.1:8000').rstrip('/')
HEADERS = {'X-App-Token': os.getenv('APP_TOKEN', '')}
st.set_page_config(page_title='Document Intelligence', page_icon='📚', layout='wide')
st.title('Document Intelligence')
st.caption('LangChain · Gemini · FAISS | Ask questions about your documents')
st.sidebar.info('Files are processed in memory; excerpts are sent to Gemini. Do not upload confidential information.')
file = st.file_uploader('Upload a document (max 10 MB)', type=['pdf','docx','txt'])
def call(method, path, **kwargs):
    r = requests.request(method, BASE + path, headers=HEADERS, timeout=180, **kwargs)
    if not r.ok:
        raise ValueError(r.json().get('detail', 'Request failed'))
    return r.json()
if st.button('Index document', disabled=file is None, type='primary'):
    try:
        with st.spinner('Extracting and embedding document…'):
            old = st.session_state.pop('doc', None)
            st.session_state.pop('result', None)
            if old: call('DELETE', '/documents/' + old)
            result = call('POST', '/documents', files={'file': (file.name, file.getvalue(), file.type)})
            st.session_state.doc = result['document_id']
            st.session_state.name = file.name
    except (requests.RequestException, ValueError) as exc:
        st.error(str(exc))
if 'doc' in st.session_state:
    st.success('Indexed: ' + st.session_state.name)
    with st.form('question'):
        q = st.text_area('Ask a question', max_chars=2000)
        submit = st.form_submit_button('Get answer')
    if submit and q.strip():
        st.session_state.pop('result', None)
        try:
            with st.spinner('Retrieving relevant passages…'):
                st.session_state.result = call('POST', '/questions', json={'document_id': st.session_state.doc, 'question': q})
        except (requests.RequestException, ValueError) as exc:
            st.error(str(exc))
    if 'result' in st.session_state:
        result = st.session_state.result
        st.subheader('Answer')
        st.markdown(result['answer'])
        for s in result['sources']:
            with st.expander(f"[{s['id']}] {s['file']} — page/section {s['page']}"):
                st.write(s['excerpt'])
        st.download_button('Download answer', result['answer'] + '\n\n' + '\n\n'.join(f"[{s['id']}] {s['file']} — {s['page']}\n{s['excerpt']}" for s in result['sources']), 'answer.md')
