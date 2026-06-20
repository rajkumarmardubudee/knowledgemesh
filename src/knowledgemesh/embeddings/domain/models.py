from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmbeddingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    texts: list[str] = Field(min_length=1, max_length=2048)
    model: str | None = None
    dimensions: int | None = Field(default=None, ge=1, le=32768)
    normalize: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("texts")
    @classmethod
    def texts_must_not_be_blank(cls, value: list[str]) -> list[str]:
        cleaned = [text.strip() for text in value]
        if any(not text for text in cleaned):
            raise ValueError("texts must not contain blank values")
        return cleaned


class EmbeddingVector(BaseModel):
    model_config = ConfigDict(extra="forbid")

    index: int
    text: str
    vector: list[float]
    cached: bool = False


class EmbeddingResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    dimensions: int
    embeddings: list[EmbeddingVector]
