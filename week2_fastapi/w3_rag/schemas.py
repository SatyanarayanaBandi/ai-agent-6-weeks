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
