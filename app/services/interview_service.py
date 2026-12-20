"""Prompt construction and response parsing for AI interview practice."""

import json
import re

from fastapi import HTTPException

from app.schemas.interview import AnswerEvaluationRequest, InterviewQuestionRequest
from app.services.gemini_service import gemini_text

CATEGORY_NAMES = {
    "mixed": "a balanced mix of role-specific knowledge, HR, behavioral and work/project questions",
    "technical": "role-specific professional or technical knowledge and practical problem-solving",
    "hr": "HR, communication, motivation and role-fit screening",
    "behavioral": "behavioral questions about real workplace situations in this occupation",
    "project": "relevant work, projects, responsibilities, challenges and personal contribution",
}

CATEGORY_LABELS = {
    "mixed": "Mixed AI interview practice",
    "technical": "Technical interview",
    "hr": "HR and introduction",
    "behavioral": "Behavioral interview",
    "project": "Project explanation",
}


def normalize_target_role(raw_role: str) -> str:
    """Correct a few common role-entry typos without changing valid role names."""
    role = (raw_role or "").strip()[:100] or "AI Engineer"
    typo_map = {
        "cheif": "Chef",
        "cheff": "Chef",
        "chief cook": "Chef",
    }
    return typo_map.get(role.casefold(), role)


def _role_specific_guidance(role: str) -> str:
    normalized = role.casefold()
    if any(term in normalized for term in ("chef", "cook", "commis", "sous chef")):
        return """SPECIAL ROLE RULES FOR CHEF / COOK:
- This is a hospitality and food-service job, NOT an IT or software job.
- Suitable topics include food preparation, cooking methods, kitchen hygiene, food safety, knife and equipment safety, ingredient quality, menu planning, portion control, food cost, teamwork, kitchen organisation, busy service, dietary requirements and customer satisfaction.
- For Behavioral questions, ask about real kitchen workplace situations.
- NEVER ask about HTML, CSS, JavaScript, Python, databases, software development, debugging code, APIs or machine learning unless the job description explicitly makes those skills relevant.
"""
    return ""


def _parse_question_list(raw_text: str, count: int) -> list[str]:
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw_text, flags=re.IGNORECASE)
    questions: list[str] = []

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict) and isinstance(parsed.get("questions"), list):
            questions = [str(item).strip() for item in parsed["questions"]]
    except json.JSONDecodeError:
        # Fallback for a model response that contains a numbered/plain-text list.
        questions = [
            re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
            for line in cleaned.splitlines()
        ]

    questions = [item for item in questions if item and "{" not in item and "}" not in item]
    # Remove exact duplicates while preserving the generated order.
    unique_questions = list(dict.fromkeys(questions))
    return unique_questions[:count]


def generate_interview_questions(request: InterviewQuestionRequest) -> dict:
    role = normalize_target_role(request.role)
    category = request.category.lower().strip()
    if category not in CATEGORY_NAMES:
        raise HTTPException(status_code=400, detail="Choose a valid interview question category.")

    job_context = request.job_description.strip()[:6000]
    previous_questions = [q.strip() for q in request.previous_questions if q.strip()]
    previous_context = "\n".join(f"- {question[:400]}" for question in previous_questions[-60:])
    if not previous_context:
        previous_context = "No previous questions in this browser practice session."

    prompt = f"""You are an experienced and supportive interview coach for jobs in ALL industries and occupations.
You are NOT automatically a software or IT interviewer. First identify the exact target occupation,
then write questions only about that occupation.

Target role: {role}
Question category: {CATEGORY_NAMES[category]}
Number of questions: exactly {request.count}
Candidate level: student / fresher unless the job description indicates otherwise.
Job description (may be empty):
{job_context or 'Not provided. Base every question on the target role itself.'}

{_role_specific_guidance(role)}
PREVIOUSLY ASKED QUESTIONS — DO NOT REPEAT OR PARAPHRASE THESE:
{previous_context}

STRICT RELEVANCE AND VARIETY RULES:
1. Every question must clearly fit the target role: {role}.
2. Respect the selected category. For Behavioral, ask about past or hypothetical workplace situations, not technical trivia or coding exercises.
3. Do not default to programming, computers, databases, software, or AI. Include these only when the target role or supplied job description genuinely requires them.
4. If the role name contains a common typo, infer the likely occupation. In particular, "cheif" means "Chef".
5. If a job description is supplied, use it as additional context without letting unrelated terms override the target occupation.
6. Use simple, clear English suitable for a student or fresher. Make questions realistic, distinct and answerable in an interview.
7. Generate exactly {request.count} NEW questions. Do not repeat or lightly reword any previous question.
8. Vary the aspects of the role being assessed. Avoid asking several questions about the same narrow topic.
9. Return only a valid JSON object in this exact format:
{{"questions": ["First question?", "Second question?"]}}

Before returning, check each question: would an interviewer hiring a {role} reasonably ask it in this interview category? If not, replace it.
"""

    raw = gemini_text(prompt, max_output_tokens=1800)
    questions = _parse_question_list(raw, request.count)
    if not questions:
        raise HTTPException(status_code=502, detail="Gemini did not return usable questions. Please try again.")

    # If the model accidentally repeats an earlier question, the caller receives only
    # non-repeated results when possible. Similar paraphrases are discouraged in prompt.
    previous_normalized = {re.sub(r"\W+", " ", q).strip().casefold() for q in previous_questions}
    fresh_questions = [
        q for q in questions
        if re.sub(r"\W+", " ", q).strip().casefold() not in previous_normalized
    ]
    if fresh_questions:
        questions = fresh_questions

    return {
        "role": role,
        "category": category,
        "category_label": CATEGORY_LABELS[category],
        "questions": questions,
        "source": "Gemini AI",
    }


def evaluate_interview_answer(request: AnswerEvaluationRequest) -> dict:
    role = normalize_target_role(request.role)
    prompt = f"""You are a supportive, honest interview coach helping a student or fresher prepare for the {role} role.

Interview question:
{request.question.strip()}

Candidate's answer:
{request.answer.strip()}

Job description (optional context):
{request.job_description.strip()[:5000] or 'Not provided.'}

Evaluate only what the candidate actually wrote. Do not invent experience, projects, skills or achievements for them. Give feedback in simple, encouraging English using this exact structure:

Overall assessment: (one or two sentences)

What was good:
- (two specific points, when supported by the answer)

What to improve:
- (two practical improvements; be kind but honest)

Suggested stronger answer:
(Provide a short example answer based only on the facts in the candidate's answer. Use [add your real example] placeholders where details are missing. Do not fabricate personal experience.)

Interview tip:
(One actionable tip for answering this type of question.)

Keep the feedback concise and useful for a beginner. Do not claim the evaluation is an objective hiring score.
"""
    return {"feedback": gemini_text(prompt, max_output_tokens=1400), "source": "Gemini AI"}
