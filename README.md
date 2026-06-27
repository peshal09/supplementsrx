# SupplementsRx AI — Retrieval-Augmented Generation for Verifiable Supplement Information

> A RAG chatbot that answers questions about dietary supplements, herbal medicines, and natural products — grounding every answer in retrieved sources with citations to reduce hallucination.

![Architecture](Architecture.png)

## ✨ Overview

SupplementsRx AI combines **hybrid retrieval** (dense semantic search + sparse keyword search) with a **locally hosted LLM** to produce accurate, source-cited answers over a 30,000+ document corpus, instead of relying on an LLM's frozen, hallucination-prone knowledge.

**Highlights**
- 🔎 **Hybrid retrieval:** FAISS dense vector search (`all-MiniLM-L6-v2` embeddings) + BM25 keyword search
- 🧠 **LLM:** Mistral served locally via Ollama, with streaming responses
- 🕸️ **Knowledge-graph path:** LLM-extracted Subject–Predicate–Object triples (evaluated; see findings)
- 💬 **Frontend:** React 19 + Vite chat UI with session history and real-time streaming
- 📊 **Evaluated** on a 50-question set across benefits, safety, interactions, dosing, and off-topic robustness

## 📈 Key Result

On a 50-question evaluation, the **hybrid (vector + BM25)** approach scored highest — Retrieval **9.7/10**, Response Accuracy **9.5/10** — outperforming either method alone. Adding knowledge-graph context *reduced* answer quality, so the recommended configuration is **hybrid retrieval without KG injection**.

| Method | Retrieval | Response Accuracy | Interpretability |
|---|---|---|---|
| Vector (FAISS) | 9.0 | 9.2 | 8.7 |
| BM25 | 6.8 | 6.5 | 6.8 |
| **Hybrid** | **9.7** | **9.5** | 8.3 |

## 🏗️ Architecture

A user query runs through three parallel paths — dense vector retrieval (FAISS), BM25 keyword retrieval, and a knowledge-graph query — whose results are aggregated into a context base and passed to the LLM for a streamed, cited response. See `Architecture.png`.

## 🧰 Tech Stack

| Layer | Tech |
|---|---|
| Frontend | React 19, Vite |
| Backend | Flask (Python), streaming REST |
| Dense retrieval | Sentence-Transformers (`all-MiniLM-L6-v2`) + FAISS |
| Sparse retrieval | BM25 (`rank_bm25`) |
| Knowledge graph | LLM-extracted S-P-O triples (Neo4j) |
| LLM | Mistral via Ollama (local) |

## 📁 Repository Structure

```
Code/
  web_scraper.py            # NatMedPro scraper (credentials via env vars — see below)
  reddit_data.py            # Reddit data collection
  natmedcorpus.py           # corpus assembly + chunking
  BM25_corpus.py            # BM25 index build
  create_kg.py              # knowledge-graph extraction
  llm_flask.py              # Flask streaming API + retrieval orchestration
  query_phi.py / test_*.py  # retrieval + response tests
  WebApp/my-react-app/      # React 19 + Vite frontend
Evaluation/                 # eval questions + recorded responses for each method
Data/
  RedditData/               # team-collected Reddit discussions
  KnowledgeGraphData/       # sample extracted KG relationships
```

## ⚙️ Setup

```bash
# Backend
python -m venv .venv && source .venv/bin/activate
pip install flask faiss-cpu sentence-transformers rank_bm25 neo4j requests
# LLM (local)
# install Ollama, then: ollama pull mistral

# Frontend
cd Code/WebApp/my-react-app
npm install
npm run dev
```

### 🌱 Build the corpus from OPEN data (recommended)
This repo ships a builder that creates the document corpus from **freely redistributable** sources — Wikipedia (CC BY-SA) and PubMed abstracts (public domain) — so the project is fully reproducible without any paid database:

```bash
pip install sentence-transformers faiss-cpu rank_bm25
cd Code

# Quick build (small corpus):
python build_open_corpus.py

# Full 30,000+ document corpus (auto-expands the herb list from Wikipedia
# categories and pulls more PubMed abstracts per supplement):
export NCBI_API_KEY=your_key          # recommended — raises PubMed rate limit
python build_open_corpus.py --expand --pubmed-per 60 --target 30000
```
This writes `Data/CorpusData/documents.json` (committed) and regenerable `corpus.faiss` / `bm25_index.pkl` indexes. Flags: `--expand` (scale the herb list), `--target N` (stop at N chunks), `--pubmed-per N`, `--no-pubmed`, `--no-index`.

### 🔐 Credentials
The legacy scrapers (`web_scraper.py`, `create_kg.py`) read any credentials from **environment variables** — never hardcode them:
```bash
export NEO4J_PASS="your_neo4j_password"   # only if using the knowledge-graph path
```

## 📦 Data & Licensing Notice
The original project used the **Natural Medicines (NatMedPro)** database, which is **proprietary** and is **intentionally excluded** from this repository. The public version of this project instead builds its corpus from **open sources** via `build_open_corpus.py`:
- **Wikipedia** content — licensed **CC BY-SA 4.0** (see `ATTRIBUTION.md`).
- **PubMed** abstracts — U.S. National Library of Medicine, public domain.

Team-collected Reddit discussions and sample KG relationships are also included.

## 👥 About
A retrieval-augmented generation system spanning the full stack — hybrid retrieval (FAISS + BM25), a Flask streaming API with LLM integration, knowledge-graph extraction and evaluation, and a React 19 + Vite frontend with session management.

## 📝 License
Code released under MIT (see `LICENSE`). Proprietary third-party data is excluded per the notice above.
