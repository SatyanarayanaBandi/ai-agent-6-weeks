from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        description="User question"
    )


class Chunk(BaseModel):
    text: str
    source_id: str


class RetrieveRequest(BaseModel):
    question: str = Field(
        min_length=1,
        description="Question used for retrieval"
    )


class RetrieveResponse(BaseModel):
    chunks: list[Chunk]


class AskResponse(BaseModel):
    answer: str
    sources: list[str]
    answered: bool

    latency_ms: float
    input_tokens_est: int
    output_tokens_est: int
    total_tokens_est: int
    estimated_cost_usd: float