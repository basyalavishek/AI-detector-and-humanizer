from pydantic import BaseModel


class HumanizeRequest(BaseModel):
    text: str
    flagged_indices: list[int] | None = None


class SentenceResult(BaseModel):
    index: int
    text: str
    start: int
    end: int
    d1_score: float


class DetectResponse(BaseModel):
    sentences: list[SentenceResult]


class HumanizeResponse(BaseModel):
    final_output: str
    sentences: list[SentenceResult]
