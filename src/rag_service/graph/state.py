from pydantic import BaseModel


class State(BaseModel):
    query: str | None = None
    domain: str | None = None
    docs: list = []
