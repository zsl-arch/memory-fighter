from pydantic import BaseModel


class CardCreate(BaseModel):
    front: str
    back: str


class CardUpdate(BaseModel):
    front: str | None = None
    back: str | None = None
