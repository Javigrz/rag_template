from pydantic import BaseModel


class QueryRequest(BaseModel):
    query: str
    domain: str | None = None


class QueryResponse(BaseModel):
    answer: str
    citations: list[str] = []
