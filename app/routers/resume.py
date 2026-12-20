"""Resume analysis API routes."""

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi import Form

from app.services.matching_service import analyze_resume_text
from app.services.resume_service import extract_resume

router = APIRouter(prefix="/api", tags=["Resume analysis"])


@router.post("/analyze")
async def analyze_resume(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
) -> dict:
    filename = resume.filename or "resume"
    try:
        file_bytes = await resume.read()
        resume_text = extract_resume(file_bytes, filename)
        return analyze_resume_text(resume_text, job_description)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Could not analyze this resume: {str(error)[:300]}",
        ) from error
    finally:
        await resume.close()
