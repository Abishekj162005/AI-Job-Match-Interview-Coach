# AI Job Match & Interview Coach

A beginner-friendly AI Engineer portfolio prototype.

## Features
- Upload resume as PDF, DOCX, or TXT
- Paste a job description
- TF-IDF cosine similarity between resume and job description
- Keyword-based skill extraction, matching, and potential skill-gap list
- Role-based AI Engineer interview practice questions
- FastAPI backend and simple HTML frontend
- Vercel deployment configuration

## Run locally
```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
uvicorn api.index:app --reload
```
Open http://127.0.0.1:8000

## Deploy to Vercel
1. Push this folder to a GitHub repository.
2. Import the repository into Vercel.
3. Deploy using the included `vercel.json`.
4. Open the deployment URL.

## Important
This MVP uses TF-IDF text similarity and a fixed skill keyword list. It does not use a trained ML model or an LLM yet, and its match percentage is not a hiring probability. Interview questions are template-based. Extend with an LLM API and more robust skill ontology in a later version.
