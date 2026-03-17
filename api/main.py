"""
FastAPI backend for the AI Code Review Assistant.
Endpoints:
  POST /review        — analyze a single code snippet
  POST /compare       — compare two code snippets
  GET  /health        — health check
"""

from __future__ import annotations

import logging
import sys
import os

# Allow imports from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional

from app.review import review_code, compare_code
from app.ai_client import is_ai_enabled

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Code Review Assistant",
    description="Analyzes Python, JavaScript, and TypeScript code for issues and improvements.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response Models ──────────────────────────────────────────────────

class ReviewRequest(BaseModel):
    code: str = Field(..., description="Source code to review")
    language: Optional[str] = Field(None, description="Language hint: python, javascript, typescript")
    include_beginner_explanation: bool = Field(False, description="Include ELI5 explanation")
    use_ai: bool = Field(True, description="Use OpenAI if available")


class CompareRequest(BaseModel):
    snippet_a: str = Field(..., description="First code snippet")
    snippet_b: str = Field(..., description="Second code snippet")
    language: Optional[str] = Field(None, description="Language hint")
    use_ai: bool = Field(True, description="Use OpenAI if available")


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "ai_enabled": is_ai_enabled()}


@app.post("/review")
def review(req: ReviewRequest):
    """Analyze a single code snippet and return structured feedback."""
    if not req.code.strip():
        raise HTTPException(status_code=400, detail="Code cannot be empty.")
    try:
        result = review_code(
            code=req.code,
            language_hint=req.language,
            include_beginner=req.include_beginner_explanation,
            use_ai=req.use_ai,
        )
        return result
    except Exception as e:
        logger.exception("Review failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/compare")
def compare(req: CompareRequest):
    """Compare two code snippets and return a winner with reasoning."""
    if not req.snippet_a.strip() or not req.snippet_b.strip():
        raise HTTPException(status_code=400, detail="Both snippets must be non-empty.")
    try:
        result = compare_code(
            snippet_a=req.snippet_a,
            snippet_b=req.snippet_b,
            language_hint=req.language,
            use_ai=req.use_ai,
        )
        return result
    except Exception as e:
        logger.exception("Comparison failed")
        raise HTTPException(status_code=500, detail=str(e))
