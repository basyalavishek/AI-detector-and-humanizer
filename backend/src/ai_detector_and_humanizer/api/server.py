import asyncio
import logging
import sys
import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from ai_detector_and_humanizer.api.schemas import (
    HumanizeRequest,
    HumanizeResponse,
    DetectResponse,
    SentenceResult,
)
from ai_detector_and_humanizer.nodes.initialize import initialize_and_tokenize_node
from ai_detector_and_humanizer.nodes.detector1 import detector_1_node, _get_pipeline
from ai_detector_and_humanizer.ollama_client import humanize_sentence

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)


def _warmup_models():
    logger.info("Warming up Detector 1 (DistilBERT)...")
    t0 = time.time()
    _get_pipeline()
    logger.info("Detector 1 ready in %.1fs.", time.time() - t0)

    from ai_detector_and_humanizer.ollama_client import OLLAMA_BASE_URL, OLLAMA_MODEL
    logger.info("Warming up Ollama (%s)...", OLLAMA_MODEL)
    t0 = time.time()
    try:
        humanize_sentence("hello world")
        logger.info("Ollama ready in %.1fs.", time.time() - t0)
    except Exception as e:
        logger.warning("Ollama warmup failed (will retry on first request): %s", e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _warmup_models()
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="AI Detector & Humanizer API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _tokenize_and_detect(text: str) -> list[dict]:
    init_result = initialize_and_tokenize_node({"raw_input": text})
    sentences = init_result.get("sentences", [])
    if sentences:
        detect_result = detector_1_node({"sentences": sentences})
        sentences = detect_result.get("sentences", [])
    return sentences


def _sentences_to_results(sentences: list[dict]) -> list[SentenceResult]:
    return [
        SentenceResult(
            index=s["index"],
            text=s["text"],
            start=s["start"],
            end=s["end"],
            d1_score=s["d1_score"],
        )
        for s in sentences
    ]


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/detect", response_model=DetectResponse)
async def detect(req: HumanizeRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    try:
        loop = asyncio.get_event_loop()
        sentences = await loop.run_in_executor(None, _tokenize_and_detect, req.text)
    except Exception as e:
        logger.exception("Detection failed")
        raise HTTPException(status_code=500, detail=str(e))

    return DetectResponse(sentences=_sentences_to_results(sentences))


@app.post("/humanize", response_model=HumanizeResponse)
async def humanize(req: HumanizeRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")

    try:
        loop = asyncio.get_event_loop()
        sentences = await loop.run_in_executor(None, _tokenize_and_detect, req.text)
    except Exception as e:
        logger.exception("Tokenization failed")
        raise HTTPException(status_code=500, detail=str(e))

    flagged_set = (
        set(req.flagged_indices)
        if req.flagged_indices
        else {s["index"] for s in sentences if s["d1_score"] > 0.03}
    )

    def _humanize_sentences(sents: list[dict]) -> list[dict]:
        for s in sents:
            if s["index"] in flagged_set:
                rewritten = humanize_sentence(s["text"])
                if rewritten:
                    s["text"] = rewritten
        return sents

    try:
        sentences = await loop.run_in_executor(None, _humanize_sentences, sentences)
    except Exception as e:
        logger.exception("Humanization failed")
        raise HTTPException(status_code=500, detail=str(e))

    raw = req.text
    parts: list[str] = []
    cursor = 0
    for s in sentences:
        if s["start"] > cursor:
            parts.append(raw[cursor : s["start"]])
        parts.append(s["text"])
        cursor = s["end"]
    if cursor < len(raw):
        parts.append(raw[cursor:])
    final_output = "".join(parts)

    # Re-detect the humanized output for updated scores
    new_sentences = list(_tokenize_and_detect(final_output))

    return HumanizeResponse(
        final_output=final_output,
        sentences=_sentences_to_results(new_sentences),
    )


def main():
    uvicorn.run(
        "ai_detector_and_humanizer.api.server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        timeout_keep_alive=300,
    )


if __name__ == "__main__":
    main()
