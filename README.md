# PDF RAG Assistant

Ask questions about any PDF and get answers grounded in its text, with the source passages shown next to each answer. Built as a Retrieval-Augmented Generation (RAG) pipeline so the LLM answers from the document instead of from memory, and says "I don't know" when the answer isn't there.

**Stack:** Mistral-Nemo-Instruct-2407 · Sentence-Transformers · FAISS · FastAPI · Streamlit · ngrok · Kaggle GPU

<!-- Add a demo screenshot or GIF here: ![Demo](docs/demo.png) -->

## How it works

```
 Streamlit client (local)                 Kaggle GPU notebook
┌────────────────────────┐   HTTPS    ┌──────────────────────────────────────────┐
│ upload PDF / ask       │──ngrok───▶ │ FastAPI  /upload_pdf   /ask              │
│ shows answer + sources │◀────────── │   │                                      │
└────────────────────────┘ Bearer key │   ├─ pypdf: extract text                 │
                                      │   ├─ chunk (150 words, 30 overlap)       │
                                      │   ├─ all-MiniLM-L6-v2 embeddings ─▶ FAISS │
                                      │   └─ top-5 chunks ─▶ Mistral-Nemo ─▶ answer│
                                      └──────────────────────────────────────────┘
```

1. **Ingest:** the PDF's text is extracted and split into overlapping 150-word chunks so context isn't cut mid-thought.
2. **Index:** each chunk is embedded with `all-MiniLM-L6-v2` and stored in a FAISS L2 index.
3. **Retrieve:** the question is embedded the same way and the 5 nearest chunks are pulled.
4. **Generate:** Mistral-Nemo answers using only those chunks; the chunks are returned as sources so answers can be checked.

The model runs on Kaggle's free GPU, and ngrok exposes the API so a lightweight client can run anywhere.

## Running it

### 1. Start the API on Kaggle

1. Import `notebooks/rag_api_server_kaggle.ipynb` into Kaggle and enable a GPU accelerator.
2. Under **Add-ons > Secrets**, add and attach:
   - `NGROK_AUTH_TOKEN`: your ngrok authtoken
   - `RAG_API_KEY`: any long random string (clients must send it)
3. Run all cells. The last setup cell prints the public URL.

### 2. Run the client

```bash
git clone https://github.com/OmarAhmed318/pdf-rag-assistant.git
cd pdf-rag-assistant
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # fill in URL + key
streamlit run app.py
```

You can also paste the URL and key into the app's sidebar instead of using `secrets.toml`.

## API

All endpoints require `Authorization: Bearer <RAG_API_KEY>`.

| Method | Path | Body | Returns |
|---|---|---|---|
| `POST` | `/upload_pdf` | multipart `file` (PDF) | `{"status": "ok", "num_chunks": 42}` |
| `POST` | `/ask` | `{"question": "..."}` | `{"answer": "...", "sources": ["chunk", ...]}` |

```bash
curl -X POST "$URL/ask" -H "Authorization: Bearer $KEY" \
     -H "Content-Type: application/json" -d '{"question": "What is the main conclusion?"}'
```

## Security notes

- Secrets (ngrok token, API key) are read from Kaggle Secrets / Streamlit secrets and are never stored in the repo.
- The API key is checked with a constant-time comparison (`secrets.compare_digest`).
- The ngrok URL changes on every Kaggle restart, so this is a demo deployment, not a production one.

## Limitations and next steps

- One document at a time, held in memory (lost when the notebook stops).
- Scanned/image-only PDFs have no extractable text; OCR would be needed.
- Next: multi-document support, persisting the FAISS index, streaming responses, a Docker deployment.

## License

[MIT](LICENSE)
