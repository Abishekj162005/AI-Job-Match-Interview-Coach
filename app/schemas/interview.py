"""Validated request models for the Gemini interview coach."""

from pydantic import BaseModel, Field


class InterviewQuestionRequest(BaseModel):
    role: str = Field(default="AI Engineer", max_length=100)
    category: str = Field(default="mixed", max_length=30)
    count: int = Field(default=8, ge=3, le=12)
    job_description: str = Field(default="", max_length=8000)
    previous_questions: list[str] = Field(default_factory=list, max_length=60)


class AnswerEvaluationRequest(BaseModel):
    role: str = Field(default="AI Engineer", max_length=100)
    question: str = Field(min_length=3, max_length=1200)
    answer: str = Field(min_length=2, max_length=8000)
    job_description: str = Field(default="", max_length=8000)
