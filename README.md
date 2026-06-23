# AI Detector & Humanizer

Detect AI-written text and humanize it — sentence by sentence — using an adversarial feedback loop.

## How It Works

```
Input Text ──► Tokenize ──► Detect AI ──► Router ──► Humanize ──► Detect ──► Compile
                                           │                       │
                                           └────── loop (up to 3x) ┘
```

1. **Tokenize** — Splits input into sentences using NLTK
2. **Detect** — Classifies each sentence via a DistilBERT model trained to detect AI writing
3. **Router** — If any sentence is flagged and loops remain → humanizer. If all clear or max loops → compile.
4. **Surgical Humanize** — Only flagged sentences are sent one-by-one to an LLM for rewriting. Everything else stays untouched.
5. **Re-detect** — Checks if the rewrite passed. Loops up to 3 times if needed.
6. **Compile** — Stitches rewritten sentences back with original whitespace. Falls back to the best-scoring version of each sentence if the loop limit is reached.

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- Either: **Ollama** (local) or a **Groq API key** (free cloud)

### Setup

```bash
./setup.sh
```

### Configure

Edit `.env`:

```
# Option A: Local Ollama (default)
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen2.5:3b

# Option B: Groq Cloud (free, no GPU needed)
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_key_here
GROQ_MODEL=llama3-70b-8192
```

### Run

```bash
./start.sh
```

Opens at **http://localhost:3000**.

### API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/detect` | POST | Tokenize + detect AI per sentence |
| `/humanize` | POST | Detect + humanize only flagged sentences + re-detect |

## Project Structure

```
backend/
  src/ai_detector_and_humanizer/
    main.py              LangGraph pipeline builder + CLI
    state.py             TypedDict state definitions
    router.py            Conditional routing (rewrite or compile?)
    ollama_client.py     LLM provider (Ollama / Groq)
    nodes/
      initialize.py      NLTK sentence tokenization
      detector1.py       DistilBERT AI classification
      humanizer.py       Surgical sentence rewriting
      compile.py         Text reassembly + fallback
    api/
      server.py          FastAPI server
      schemas.py         Pydantic request/response models
frontend/
  src/app/page.tsx       UI
```

## CLI Usage

```bash
uv run ai-detector-and-humanizer "Your text here"
cat file.txt | uv run ai-detector-and-humanizer
```

## Limitations

- **Detection is accurate, humanization is the bottleneck** — The DistilBERT classifier reliably spots AI patterns, but rewriting them to pass third-party detectors (ZeroGPT, Turnitin) depends heavily on the LLM. A small model (3B) struggles to follow the prompt consistently. Larger models (70B via Groq) perform significantly better.
- **Internal detector mismatch** — The feedback loop optimizes text against our DistilBERT model, not against external detectors. A sentence scoring 0% AI on our detector may still score high on ZeroGPT.
- **API is single-pass** — The web UI path sends flagged sentences to the LLM once and re-detects. The multi-loop adversarial pipeline (up to 3 iterations) only runs via the CLI.
- **No streaming** — The full response returns as a single JSON. No progressive per-sentence output.
- **Sentence boundary issues** — NLTK's tokenizer can split informal or unusual text incorrectly, affecting reassembly.
- **No data persistence** — All text exists only in memory during request processing. Nothing is stored to disk or a database.
