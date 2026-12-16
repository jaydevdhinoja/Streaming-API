from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request model for chat messages."""

    message: str = Field(
        min_length=1, max_length=2000, description="The chat message content."
    )
    temperature: float = Field(
        0.7, ge=0, le=2, description="The temperature for the chat response."
    )


class ChatResponse(BaseModel):
    """Response model for chat messages."""

    answer: str
    model: str
    cached: bool = False
