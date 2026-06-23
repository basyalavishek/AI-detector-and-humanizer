import logging

from ai_detector_and_humanizer.state import SystemGraphState

logger = logging.getLogger(__name__)

MAX_LOOPS = 3
DETECTION_THRESHOLD = 0.03


def router(state: SystemGraphState) -> str:
    loop_count = state.get("loop_count", 0)
    sentences = state.get("sentences", [])

    if loop_count >= MAX_LOOPS:
        logger.info("Router → compile (loop limit reached)")
        return "compile_output_node"

    for s in sentences:
        score = s["d1_score"]
        if score > DETECTION_THRESHOLD:
            logger.info(
                "Router → humanizer (sent#%d d1=%.4f)",
                s["index"], score,
            )
            return "surgical_humanizer_node"

    logger.info("Router → compile (all clear)")
    return "compile_output_node"
