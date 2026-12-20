"""Resume/job-description skill extraction and text matching."""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = [
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "SQL",
    "MySQL", "PostgreSQL", "MongoDB", "Machine Learning", "Deep Learning",
    "Natural Language Processing", "NLP", "Generative AI", "LLM", "RAG",
    "Prompt Engineering", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas",
    "NumPy", "OpenCV", "Computer Vision", "Data Analysis", "Data Visualization",
    "Power BI", "Tableau", "FastAPI", "Flask", "Django", "REST API",
    "Docker", "Kubernetes", "Git", "GitHub", "AWS", "Azure", "Google Cloud",
    "React", "Node.js", "HTML", "CSS", "Excel", "Statistics",
    "Data Structures", "Algorithms", "MLOps", "Vector Database", "LangChain",
    "Hugging Face", "Transformers", "Keras", "PySpark", "Linux", "Agile",
]


def find_skills(text: str) -> list[str]:
    """Find skills from a curated keyword list using word boundaries."""
    found = []
    for skill in SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"
        if re.search(pattern, text, flags=re.IGNORECASE):
            found.append(skill)
    return found


def analyze_resume_text(resume_text: str, job_description: str) -> dict:
    """Compare resume text with a job description and return a report."""
    if not resume_text.strip():
        raise ValueError("Could not extract readable text. Try a text-based PDF or DOCX resume.")
    if not job_description.strip():
        raise ValueError("Please provide a job description.")

    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform([resume_text, job_description])
        text_similarity = round(
            float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0]) * 100,
            1,
        )
    except ValueError:
        text_similarity = 0.0

    resume_skills = find_skills(resume_text)
    job_skills = find_skills(job_description)
    matched = [skill for skill in job_skills if skill in resume_skills]
    missing = [skill for skill in job_skills if skill not in resume_skills]

    skill_match_score = round((len(matched) / len(job_skills)) * 100) if job_skills else 0
    match_score = (
        round((skill_match_score * 0.75) + (text_similarity * 0.25))
        if job_skills
        else round(text_similarity)
    )

    recommendations = []
    if missing:
        recommendations.append(
            "Review the missing job skills and build evidence for them through coursework or projects. "
            "Only list a skill if you can support it with real experience."
        )
        recommendations.append(
            "Where you genuinely have relevant experience, add a clear project or work example "
            "showing how you used the matched skills."
        )
    else:
        recommendations.append(
            "The detected skills overlap with the job description. Make that evidence easy to find "
            "in your summary, skills and project sections."
        )

    if text_similarity < 20:
        recommendations.append(
            "Use relevant wording from the job description where it accurately describes your "
            "experience; include specific responsibilities and project outcomes."
        )

    recommendations.append(
        "Review the extracted skill list manually. This prototype may miss synonyms, context "
        "and skills written in an unusual format."
    )

    return {
        "match_score": match_score,
        "skill_match_score": skill_match_score,
        "text_similarity": text_similarity,
        "resume_skills": resume_skills,
        "job_skills": job_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "recommendations": recommendations,
        "note": (
            "Prototype estimate based on TF-IDF text similarity and a predefined skill keyword list. "
            "It is not a hiring decision or validated ATS score."
        ),
    }
