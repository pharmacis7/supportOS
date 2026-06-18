# SupportOS

An AI-powered customer-support operator. It reads incoming tickets, decides
whether it can safely auto-resolve them with a tiered LLM escalation ladder
(Gemini) grounded in a knowledge base (RAG), and escalates anything risky or
low-confidence to a human — tracking cost, accuracy, and ROI in real time.

See [`PROJECT_DEEP_DIVE.md`](PROJECT_DEEP_DIVE.md) for the full architecture walkthrough.

## Stack

- **Python + FastAPI** — backend API and orchestration
- **Google Gemini** — three model tiers (`flash-lite` → `flash` → `pro`)
- **ChromaDB** — embedded vector store (KB + ticket cache)
- **sentence-transformers** — `all-MiniLM-L6-v2` local embeddings
- **SQLite** — append-only event log for metrics
- **Next.js** — live ROI dashboard (`dashboard/`)

## Quickstart

```bash
# 1. Configure
cp .env.example .env          # then set GEMINI_API_KEY

# 2. Install deps
pip install -r requirements.txt

# 3. Ingest the knowledge base + ticket cache into ChromaDB
python -m backend.ingest

# 4. Start the API (port 8000)
uvicorn backend.app:app --reload --port 8000

# 5. Start the dashboard (port 3000)
cd dashboard && npm install && npm run dev
```

Test a ticket:

```bash
curl -X POST http://localhost:8000/resolve \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I connect my domain to my Wix site?"}'
```

Run the evaluation:

```bash
python -m eval.run_eval
```
