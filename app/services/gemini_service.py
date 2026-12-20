"""Small, secure wrapper around Google's Gemini Generate Content API."""

import os

from fastapi import HTTPException

try:
    from google import genai
except ImportError:  # Keep non-AI routes available if the optional SDK is missing.
    genai = None


def gemini_text(prompt: str, max_output_tokens: int = 1800) -> str:
    """Send a prompt to Gemini; the API key stays on the server."""
    if genai is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini SDK is missing. Install it with: python -m pip install google-genai",
        )

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured. Set GEMINI_API_KEY in the server environment.",
        )

    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    if not model_name:
        model_name = "gemini-3.5-flash-lite"

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config={"max_output_tokens": max_output_tokens},
        )
        result = (response.text or "").strip()
        if not result:
            raise HTTPException(
                status_code=502,
                detail="Gemini returned an empty response. Please try again.",
            )
        return result
    except HTTPException:
        raise
    except Exception as error:
        message = str(error)
        if "429" in message or "RESOURCE_EXHAUSTED" in message:
            raise HTTPException(
                status_code=429,
                detail="Gemini free-tier quota or rate limit reached. Check your AI Studio limits and try again later.",
            )
        if "403" in message or "PERMISSION_DENIED" in message:
            raise HTTPException(
                status_code=403,
                detail="Gemini access was denied for this key or model. Check your AI Studio project and model access.",
            )
        if "404" in message or "NOT_FOUND" in message:
            raise HTTPException(
                status_code=404,
                detail=f"Gemini model '{model_name}' was not found or is unavailable to this project.",
            )
        # Do not include the API key or request headers in the returned error.
        raise HTTPException(
            status_code=502,
            detail=f"Gemini request failed: {message[:400]}",
        ) from error
