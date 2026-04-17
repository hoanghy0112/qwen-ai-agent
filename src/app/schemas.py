from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class AvatarContext(BaseModel):
    """Context from Flow 2 or Flow 3 calling Flow 4."""
    product_id: str | None = Field(default=None, max_length=50)


class AvatarRequest(BaseModel):
    """Input from Flow 2/3 to Flow 4 for script polishing and media generation."""
    script_text: str = Field(min_length=1, max_length=500)
    context: AvatarContext = Field(default_factory=AvatarContext)


class AvatarResponse(BaseModel):
    """Output from Flow 4 back to Flow 2/3."""
    polished_script: str  # Flow 2/3 need this to return to frontend


class FAQContext(BaseModel):
    """Context for FAQ follow-up questions."""
    flow_type: Literal["recommend", "invest"]
    last_script: str | None = Field(default=None, max_length=1000)
    product_id: str | None = Field(default=None, max_length=50)
    product_name: str | None = Field(default=None, max_length=200)
    product_description: str | None = Field(default=None, max_length=2000)
    product_content: str | None = Field(default=None, max_length=5000)
    product_condition: str | None = Field(default=None, max_length=2000)
    product_attributes: Any | None = None
    allocation: dict[str, Any] | None = None


class FAQRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1, max_length=1000)
    context: FAQContext

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be empty")
        return value


class FAQResponse(BaseModel):
    answer: str
    disclaimer: str
    confidence: Literal["high", "medium", "low"]
    suggested_next_action: str | None = None


class PolishScriptOutput(BaseModel):
    polished_script: str = Field(min_length=1, max_length=500)


class FAQModelOutput(BaseModel):
    answer: str
    disclaimer: str
    confidence: Literal["high", "medium", "low"]
    suggested_next_action: str | None = None
