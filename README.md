# AI-Powered Document Intelligence (RAG)

Upload a PDF, DOCX or TXT file, index its text with Gemini embeddings and FAISS, and ask questions using a LangChain retrieval and generation pipeline. Answers include numbered references and retrieved excerpts. Scanned PDFs need OCR before upload.

## Local setup (Python 3.11, Windows PowerShell)

Clone the repository or extract its ZIP and open the folder in VS Code.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Get a Gemini API key from https://aistudio.google.com/apikey and set `GOOGLE_API_KEY` in `.env`. Set `GEMINI_MODEL` and `EMBEDDING_MODEL` to models available to your account if the defaults are unavailable. Never commit `.env`.

Terminal 1:
```powershell
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```
Terminal 2:
```powershell
.venv\Scripts\python.exe -m streamlit run app.py --server.maxUploadSize=10
```

Open http://localhost:8501. API documentation: http://127.0.0.1:8000/docs. On Linux/macOS use `python3 -m venv .venv`, `.venv/bin/python` and `cp .env.example .env` instead.

## Architecture

```mermaid
flowchart TD
 UI[Streamlit] --> API[FastAPI]
 API --> Extract[Document extraction]
 Extract --> Split[LangChain recursive splitter]
 Split --> Embed[Gemini embeddings]
 Embed --> Store[FAISS in memory]
 API --> Retrieve[LangChain retriever]
 Store --> Retrieve
 Retrieve --> Chain[LangChain prompt and Gemini chat]
 Chain --> UI
```

## Docker deployment

Install Docker with Compose, configure `.env` and run `docker compose up --build`. Open http://localhost:8501. The API is internal to the Compose network. The UI binds to loopback by default. For a remote deployment, put the UI behind an authenticated HTTPS reverse proxy, configure a strong APP_TOKEN, and enforce upload limits, request rate limits and budget controls. APP_TOKEN authenticates the UI to the API, not end users. Do not expose this prototype directly to the public internet. Use one API worker: indexes are in memory, limited to 20 documents, and disappear on restart. Persistent storage and multi-worker support require a shared vector store. Docker configuration is supplied but has not been built or deployed in the test environment.

## Tests

Run `python -m pytest -q` in the virtual environment. API tests use a mocked RAG engine. CI treats missing integration dependencies as a failure rather than skipping them. Full dependency installation, live Gemini requests, browser UI and Docker execution have not been verified. CI configuration runs tests after dependencies are installed. To smoke test, upload `sample.txt`, ask “What is the refund period?” and check the answer cites the 30-day policy. Ask an unrelated question and verify the model acknowledges insufficient evidence. Model citations are not guaranteed accurate; inspect the excerpts.

## Privacy and limitations

Documents and questions are sent to Gemini for embeddings and generation. Avoid sensitive files. No OCR, persistent storage, or end-user authentication is provided. DOCX/TXT references use section 1 rather than physical page numbers. Maximum upload is 10 MB and extracted text is limited to 500,000 characters.
