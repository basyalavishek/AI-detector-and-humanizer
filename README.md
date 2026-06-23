# AI Detector & Humanizer

Detect AI-written text and humanize it — sentence by sentence — using an adversarial feedback loop.

## How It Works

```
Input Text ──► Tokenize ──► Detect AI ──► Router ──► Humanize ──► Detect ──► Compile
                    │            │            │           │           │
                    │            │            └── loop ───┘           │
                    │            │          (up to 3x)                │
                    ▼            ▼                                    ▼
             Sentences    Scores per       Only flagged           Final output
                          sentence         sentences              reassembled
                                           rewritten
```

1. **Tokenize** — Splits input into sentences using NLTK
2. **Detect** — Classifies each sentence via a DistilBERT model trained to detect AI writing
3. **Surgical Humanize** — Only flagged sentences are sent to an LLM for rewriting. Everything else stays untouched.
4. **Re-detect** — Checks if the rewrite passed. Loops up to 3 times if needed.
5. **Compile** — Stitches the rewritten sentences back with original whitespace. Tracks the best version of each sentence and falls back to it if the loop limit is reached.

The LLM prompt targets the specific statistical patterns that detectors measure: **perplexity** (word predictability), **burstiness** (sentence length uniformity), **symmetry** (structural polish), and **over-perfection** (flawless grammar).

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

# Option B: Groq Cloud (free, no GPU needed — recommended)
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_key_here
GROQ_MODEL=llama3-70b-8192
```

To use Groq, sign up at https://console.groq.com (free, no credit card) and generate an API key.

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
# Direct input
uv run ai-detector-and-humanizer "Your text here"

# Pipe input
cat file.txt | uv run ai-detector-and-humanizer
```
