# CareerPilot — AI Job Match & Interview Coach

A FastAPI application for resume-to-job-description matching and Gemini-powered interview practice.

## Features

- Resume text extraction from PDF, DOCX and TXT files.
- Skill keyword detection and TF-IDF/cosine-similarity comparison.
- Gemini-generated interview questions based on role, category and optional job description.
- Session-level question history sent to Gemini to reduce repeated questions.
- Gemini feedback on candidate answers.
- Responsive HTML/CSS/JavaScript frontend.

> Resume match results are prototype indicators, not hiring decisions or validated ATS scores.

## Project structure

```text
AI-Job-Match-Interview-Coach/
├── app/
│   ├── main.py                  # FastAPI app and static-file setup
│   ├── routers/
│   │   ├── pages.py             # Website and health page
│   │   ├── resume.py            # Resume-analysis endpoint
│   │   └── interview.py         # Gemini questions and answer evaluation
│   ├── schemas/
│   │   └── interview.py         # Pydantic request models
│   ├── services/
│   │   ├── resume_service.py    # PDF/DOCX/TXT text extraction
│   │   ├── matching_service.py  # Skill detection and TF-IDF matching
│   │   ├── gemini_service.py    # Gemini API client wrapper
│   │   └── interview_service.py  # Interview prompts and response parsing
│   ├── templates/
│   │   └── index.html           # Frontend HTML
│   └── static/
│       ├── css/styles.css       # Frontend styling
│       └── js/app.js            # Frontend interactions and API calls
├── api/index.py                 # Backward-compatible entry point
├── requirements.txt
├── pyproject.toml               # Vercel Python entrypoint
├── vercel.json
├── .env.example
├── .gitignore
└── README.md
```

## Run locally on Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Configure the Gemini key in the current PowerShell session. The key is hidden while you paste it:

```powershell
$secureKey = Read-Host "Enter your Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secureKey).Password
$env:GEMINI_MODEL = "gemini-3.5-flash-lite"
```

Start the app on port 8001:

```powershell
python -m uvicorn app.main:app --reload --port 8001
```

Open <http://127.0.0.1:8001/>.

The older command `python -m uvicorn api.index:app --reload --port 8001` is also supported by the compatibility entry point.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Serves the CareerPilot website |
| GET | `/health` | Health check |
| POST | `/api/analyze` | Extracts resume text and compares it with a job description |
| POST | `/api/questions` | Generates role/category-specific questions with Gemini |
| GET | `/api/questions` | Backward-compatible Gemini question generation route |
| POST | `/api/evaluate-answer` | Evaluates a candidate's answer with Gemini |

## Deploy to Vercel

1. Push the project to GitHub.
2. Import the GitHub repository into Vercel.
3. Use the repository root as the project root.
4. Vercel uses `pyproject.toml` (`app.main:app`) as the FastAPI entrypoint and installs packages from `requirements.txt`.
5. In Vercel → Settings → Environment Variables, add:
   - `GEMINI_API_KEY` = your secret Gemini API key
   - `GEMINI_MODEL` = `gemini-3.5-flash-lite`
6. Redeploy after adding or changing environment variables.

Do not store a real Gemini key in Python files, frontend JavaScript, `.env` committed to Git, or README content.
