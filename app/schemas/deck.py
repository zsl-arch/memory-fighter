from pydantic import BaseModel


class DeckCreate(BaseModel):
    name: str
    description: str = ""
    color: str = "#f59e0b"


class DeckUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    color: str | None = None
