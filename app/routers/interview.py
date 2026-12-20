"""Gemini-powered interview question and answer routes."""

from fastapi import APIRouter, HTTPException, Query

from app.schemas.interview import AnswerEvaluationRequest, InterviewQuestionRequest
from app.services.interview_service import (
    evaluate_interview_answer,
    generate_interview_questions,
)

router = APIRouter(prefix="/api", tags=["AI interview coach"])


@router.post("/questions")
def generate_questions(request: InterviewQuestionRequest) -> dict:
    return generate_interview_questions(request)


@router.get("/questions")
def generate_questions_compat(
    role: str = Query(default="AI Engineer", max_length=100),
    category: str = Query(default="mixed", max_length=30),
    count: int = Query(default=8, ge=3, le=12),
) -> dict:
    """Backward-compatible GET route; it also generates live Gemini questions."""
    request = InterviewQuestionRequest(role=role, category=category, count=count)
    return generate_interview_questions(request)


@router.post("/evaluate-answer")
def evaluate_answer(request: AnswerEvaluationRequest) -> dict:
    return evaluate_interview_answer(request)
