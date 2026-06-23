from typing import TypedDict, List


class SentenceItem(TypedDict):
    index: int
    text: str
    start: int
    end: int
    d1_score: float
    best_text_so_far: str
    lowest_combined_score: float


class SystemGraphState(TypedDict):
    raw_input: str
    sentences: List[SentenceItem]
    loop_count: int
    final_output: str
