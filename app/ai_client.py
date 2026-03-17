"""
OpenAI integration for deeper code analysis and refactoring.
Falls back gracefully when OPENAI_API_KEY is not set.
"""

from __future__ import annotations

import os
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

_OPENAI_AVAILABLE = False
try:
    from openai import OpenAI
    _OPENAI_AVAILABLE = True
except ImportError:
    pass


def is_ai_enabled() -> bool:
    return _OPENAI_AVAILABLE and bool(os.getenv("OPENAI_API_KEY"))


def ai_review(code: str, language: str) -> Optional[dict]:
    """
    Send code to OpenAI for a structured review.
    Returns a dict with keys: issues, refactored_code, summary
    Returns None if AI is not available.
    """
    if not is_ai_enabled():
        return None

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    prompt = f"""You are an expert code reviewer. Analyze the following {language} code and return a JSON object with:
- "issues": list of objects with fields: category, severity (error/warning/info), line, message, suggestion
- "refactored_code": improved version of the code as a string
- "summary": one-sentence summary of overall code quality

Code:
```{language}
{code}
```

Respond ONLY with valid JSON."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=2000,
        )
        content = response.choices[0].message.content.strip()
        # Strip markdown code fences if present
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        return json.loads(content)
    except Exception as e:
        logger.warning(f"OpenAI request failed: {e}")
        return None


def ai_explain_beginner(code: str, language: str) -> Optional[str]:
    """Ask OpenAI to explain the code in simple terms."""
    if not is_ai_enabled():
        return None

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    prompt = f"""Explain the following {language} code to a complete beginner.
Use simple language, no jargon. Describe what each part does in plain English.

Code:
```{language}
{code}
```"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=800,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.warning(f"OpenAI beginner explain failed: {e}")
        return None


def ai_compare(snippet_a: str, snippet_b: str, language: str) -> Optional[str]:
    """Ask OpenAI to compare two code snippets."""
    if not is_ai_enabled():
        return None

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    prompt = f"""Compare these two {language} code snippets. Evaluate which is better in terms of:
1. Performance
2. Readability
3. Scalability
4. Best practices

Snippet A:
```{language}
{snippet_a}
```

Snippet B:
```{language}
{snippet_b}
```

Give a clear verdict and explain your reasoning."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=800,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.warning(f"OpenAI compare failed: {e}")
        return None
