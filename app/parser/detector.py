"""
Language detection and code parsing utilities.
Supports Python, JavaScript, and TypeScript.
"""

import ast
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ParseResult:
    language: str
    is_valid: bool
    syntax_errors: list[str]
    tree: Optional[object]  # AST tree for Python; None for JS/TS
    raw_code: str


def detect_language(code: str, hint: Optional[str] = None) -> str:
    """
    Detect programming language from code or user-provided hint.
    Returns: 'python', 'javascript', or 'typescript'
    """
    if hint and hint.lower() in ("python", "javascript", "typescript", "js", "ts", "py"):
        mapping = {"py": "python", "js": "javascript", "ts": "typescript"}
        return mapping.get(hint.lower(), hint.lower())

    # Heuristic detection
    ts_patterns = [r":\s*(string|number|boolean|any|void)\b", r"interface\s+\w+", r"<\w+>"]
    js_patterns = [r"\bconst\b", r"\blet\b", r"\bvar\b", r"=>\s*{", r"function\s*\("]
    py_patterns = [r"\bdef\s+\w+", r"\bimport\s+\w+", r"\bprint\s*\(", r":\s*$"]

    ts_score = sum(1 for p in ts_patterns if re.search(p, code))
    js_score = sum(1 for p in js_patterns if re.search(p, code))
    py_score = sum(1 for p in py_patterns if re.search(p, code, re.MULTILINE))

    if ts_score >= 2:
        return "typescript"
    if js_score > py_score:
        return "javascript"
    return "python"


def parse_code(code: str, language: str) -> ParseResult:
    """
    Parse code and extract syntax errors.
    For Python, uses the built-in `ast` module.
    For JS/TS, performs regex-based structural checks.
    """
    if language == "python":
        return _parse_python(code)
    return _parse_js_ts(code, language)


def _parse_python(code: str) -> ParseResult:
    """Parse Python code using the ast module."""
    errors = []
    tree = None
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        errors.append(f"SyntaxError at line {e.lineno}: {e.msg}")
    except Exception as e:
        errors.append(f"Parse error: {str(e)}")

    return ParseResult(
        language="python",
        is_valid=len(errors) == 0,
        syntax_errors=errors,
        tree=tree,
        raw_code=code,
    )


def _parse_js_ts(code: str, language: str) -> ParseResult:
    """Basic structural validation for JS/TS via brace/bracket matching."""
    errors = []

    # Check balanced braces
    stack = []
    pairs = {")": "(", "}": "{", "]": "["}
    openers = set("({[")
    for i, ch in enumerate(code):
        if ch in openers:
            stack.append((ch, i))
        elif ch in pairs:
            if not stack or stack[-1][0] != pairs[ch]:
                errors.append(f"Unmatched '{ch}' near position {i}")
                break
            stack.pop()
    for ch, pos in stack:
        errors.append(f"Unclosed '{ch}' near position {pos}")

    return ParseResult(
        language=language,
        is_valid=len(errors) == 0,
        syntax_errors=errors,
        tree=None,
        raw_code=code,
    )
