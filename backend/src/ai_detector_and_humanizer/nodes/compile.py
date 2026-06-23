import logging

from ai_detector_and_humanizer.state import SystemGraphState

logger = logging.getLogger(__name__)

MAX_LOOPS = 3


def compile_output_node(state: SystemGraphState) -> dict:
    raw = state.get("raw_input", "")
    sentences = state.get("sentences", [])
    loop_count = state.get("loop_count", 0)

    if not sentences:
        return {"final_output": raw}

    use_best = loop_count >= MAX_LOOPS

    parts = []
    cursor = 0
    for s in sentences:
        text = s["best_text_so_far"] if use_best else s["text"]
        if s["start"] > cursor:
            parts.append(raw[cursor:s["start"]])
        parts.append(text)
        cursor = s["end"]
    if cursor < len(raw):
        parts.append(raw[cursor:])

    final = "".join(parts)
    logger.info(
        "Compiled final output (%d chars, %s best_text_so_far).",
        len(final), "using" if use_best else "not using",
    )
    return {"final_output": final}
