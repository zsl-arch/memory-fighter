from pydantic import BaseModel, Field


class ReviewAnswer(BaseModel):
    card_id: int
    quality: int = Field(ge=0, le=5)
