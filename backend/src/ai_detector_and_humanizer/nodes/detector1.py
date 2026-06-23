import os
import logging

import torch
from transformers import pipeline

from ai_detector_and_humanizer.state import SystemGraphState

logger = logging.getLogger(__name__)

_MODEL_NAME = "ahmediqbal/ai-text-detector-model"
_AI_LABELS = {"AI", "LABEL_1", "FAKE"}
_BASELINE_CALIBRATION = 0.03

_pipe = None


def _get_pipeline():
    global _pipe
    if _pipe is not None:
        return _pipe
    device = 0 if torch.cuda.is_available() else -1
    logger.info("Loading Detector 1 (%s) on device=%d ...", _MODEL_NAME, device)
    _pipe = pipeline(
        "text-classification",
        model=_MODEL_NAME,
        device=device,
    )
    return _pipe


def detector_1_node(state: SystemGraphState) -> dict:
    pipe = _get_pipeline()
    sentences = state.get("sentences", [])
    updated = []

    for sent in sentences:
        text = sent["text"]
        result = pipe(text)[0]
        label = result["label"]
        score = result["score"] if label.upper() in _AI_LABELS else 1.0 - result["score"]
        score = max(0.0, score - _BASELINE_CALIBRATION)

        d1 = round(score, 6)
        lowest = sent.get("lowest_combined_score", 1.0)
        best = sent.get("best_text_so_far", text)

        if d1 < lowest:
            lowest = d1
            best = text

        sent["d1_score"] = d1
        sent["lowest_combined_score"] = lowest
        sent["best_text_so_far"] = best
        updated.append(sent)

    logger.info(
        "Detector 1 complete (calibrated) — flagged sentences: %s",
        [s["index"] for s in updated if s["d1_score"] > 0.03],
    )
    return {"sentences": updated}
