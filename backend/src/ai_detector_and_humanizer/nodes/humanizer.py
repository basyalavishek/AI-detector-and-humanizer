import logging

from ai_detector_and_humanizer.state import SystemGraphState
from ai_detector_and_humanizer.ollama_client import humanize_sentence

logger = logging.getLogger(__name__)

MAX_LOOPS = 3
DETECTION_THRESHOLD = 0.03


def surgical_humanizer_node(state: SystemGraphState) -> dict:
    sentences = state.get("sentences", [])
    loop_count = state.get("loop_count", 0)

    if loop_count >= MAX_LOOPS:
        for s in sentences:
            if s["d1_score"] > DETECTION_THRESHOLD:
                old = s["text"]
                s["text"] = s["best_text_so_far"]
                logger.info(
                    "  [FALLBACK] sent#%d rolled back to best_text_so_far | "
                    "old=%.60s... new=%.60s...",
                    s["index"], old, s["text"],
                )
        return {"sentences": sentences, "loop_count": loop_count + 1}

    flagged = [s for s in sentences if s["d1_score"] > DETECTION_THRESHOLD]

    for s in flagged:
        new_text = humanize_sentence(s["text"])
        if new_text and new_text != s["text"]:
            logger.info(
                "  [REWRITE] sent#%d d1=%.4f | "
                "old=%.60s... new=%.60s...",
                s["index"], s["d1_score"], s["text"], new_text,
            )
            s["text"] = new_text
        else:
            logger.info(
                "  [SKIP]   sent#%d — rewrite returned empty or unchanged", s["index"]
            )
        s["d1_score"] = 0.0

    loop_count += 1
    logger.info("Loop %d complete — %d sentence(s) rewritten.", loop_count, len(flagged))
    return {"sentences": sentences, "loop_count": loop_count}
