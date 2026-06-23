import logging
import nltk
import nltk.data
from nltk.tokenize.punkt import PunktSentenceTokenizer

from ai_detector_and_humanizer.state import SystemGraphState, SentenceItem

logger = logging.getLogger(__name__)


def _ensure_nltk_data() -> None:
    try:
        nltk.data.find("tokenizers/punkt")
    except LookupError:
        nltk.download("punkt", quiet=True)


def initialize_and_tokenize_node(state: SystemGraphState) -> dict:
    _ensure_nltk_data()
    raw = state.get("raw_input", "")
    if not raw:
        return {"sentences": [], "loop_count": 0, "final_output": ""}

    tokenizer = PunktSentenceTokenizer()
    spans = list(tokenizer.span_tokenize(raw))
    sentences: list[SentenceItem] = []
    for i, (start, end) in enumerate(spans):
        text = raw[start:end]
        sentences.append(
            SentenceItem(
                index=i,
                text=text,
                start=start,
                end=end,
                d1_score=0.0,
                best_text_so_far=text,
                lowest_combined_score=1.0,
            )
        )

    logger.info("Tokenized %d sentences from input.", len(sentences))
    return {"sentences": sentences, "loop_count": 0, "final_output": ""}
