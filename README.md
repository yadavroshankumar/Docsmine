# Docsmine
Simply upload a document and ask questions about its content. Get accurate answers with proper citations, and experiment with different RAG approaches to compare their performance and identify which one delivers the best results.

# DocMine

Upload a document, ask questions, get answers with page-accurate citations.
DocMine is also a RAG experimentation platform: it compares many retrieval
strategies on real usage and uses an LLM to analyze which performs best.

## Features (planned)
- PDF ingestion with chunking, embeddings and page metadata
- 14 pluggable RAG strategies (vector, hybrid, HyDE, parent-child, RAPTOR, GraphRAG, agentic and more)
- Chat with citations (book, PDF page, printed page)
- Event logging, feedback and LLM-as-judge evaluation
- Monitoring and CI/CD deployment

## Tech stack
Python 3.11, FastAPI, PostgreSQL + pgvector, Docker, GitHub Actions

## Getting started

```bash
git clone https://github.com/<your-username>/docmine.git
cd docmine
cp .env.example .env
docker compose up --build
```

Check it works: `curl localhost:8000/health`

### Local development without Docker
```bash
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
PYTHONPATH=. pytest -q
uvicorn app.main:app --reload
```

## Roadmap
See the project board / issues for steps 1 to 12.

## Contributing
One branch per step, Pull Request into `main`, CI must pass. Commit prefixes: `feat:`, `fix:`, `chore:`, `docs:`.