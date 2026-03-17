"""
Main review orchestrator.
Ties together parser → analyzer → suggestion engine → AI client.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Optional

from app.parser.detector import detect_language, parse_code
from app.analyzer.issues import analyze_python, analyze_js_ts, Issue
from app.suggestions.engine import build_review_report, compare_snippets, ReviewReport, ComparisonReport
from app import ai_client


def review_code(
    code: str,
    language_hint: Optional[str] = None,
    include_beginner: bool = False,
    use_ai: bool = True,
) -> dict:
    """
    Full review pipeline for a single code snippet.
    Returns a JSON-serializable dict.
    """
    language = detect_language(code, hint=language_hint)
    parse_result = parse_code(code, language)

    # Static analysis
    if language == "python" and parse_result.tree:
        issues = analyze_python(code, parse_result.tree)
    else:
        issues = analyze_js_ts(code, language)

    # AI enhancement (if available and requested)
    ai_result = None
    if use_ai and ai_client.is_ai_enabled():
        ai_result = ai_client.ai_review(code, language)

    # Merge AI issues with static issues
    if ai_result and "issues" in ai_result:
        for raw in ai_result["issues"]:
            issues.append(Issue(
                category=raw.get("category", "ai_detected"),
                severity=raw.get("severity", "info"),
                line=raw.get("line"),
                message=raw.get("message", ""),
                suggestion=raw.get("suggestion", ""),
            ))

    # Beginner explanation
    beginner_text = None
    if include_beginner:
        if use_ai and ai_client.is_ai_enabled():
            beginner_text = ai_client.ai_explain_beginner(code, language)
        if not beginner_text:
            from app.suggestions.engine import _beginner_explanation
            beginner_text = _beginner_explanation(code, language, issues)

    report = build_review_report(
        language=language,
        syntax_errors=parse_result.syntax_errors,
        issues=issues,
        raw_code=code,
        include_refactor=True,
        include_beginner=include_beginner,
    )

    if beginner_text:
        report.beginner_explanation = beginner_text
    if ai_result and "refactored_code" in ai_result:
        report.refactored_code = ai_result["refactored_code"]

    return _report_to_dict(report)


def compare_code(
    snippet_a: str,
    snippet_b: str,
    language_hint: Optional[str] = None,
    use_ai: bool = True,
) -> dict:
    """
    Compare two code snippets and return a structured comparison report.
    """
    lang_a = detect_language(snippet_a, hint=language_hint)
    lang_b = detect_language(snippet_b, hint=language_hint)

    parse_a = parse_code(snippet_a, lang_a)
    parse_b = parse_code(snippet_b, lang_b)

    issues_a = analyze_python(snippet_a, parse_a.tree) if lang_a == "python" and parse_a.tree else analyze_js_ts(snippet_a, lang_a)
    issues_b = analyze_python(snippet_b, parse_b.tree) if lang_b == "python" and parse_b.tree else analyze_js_ts(snippet_b, lang_b)

    report = compare_snippets(
        snippet_a, snippet_b,
        issues_a, issues_b,
        parse_a.syntax_errors, parse_b.syntax_errors,
    )

    # AI-enhanced comparison
    ai_reasoning = None
    if use_ai and ai_client.is_ai_enabled():
        ai_reasoning = ai_client.ai_compare(snippet_a, snippet_b, lang_a)

    return {
        "winner": report.winner,
        "reasoning": ai_reasoning or report.reasoning,
        "scores": report.scores,
        "snippet_a": {
            "language": lang_a,
            "syntax_errors": parse_a.syntax_errors,
            "issue_count": len(issues_a),
        },
        "snippet_b": {
            "language": lang_b,
            "syntax_errors": parse_b.syntax_errors,
            "issue_count": len(issues_b),
        },
    }


def _report_to_dict(report: ReviewReport) -> dict:
    return {
        "language": report.language,
        "syntax_errors": report.syntax_errors,
        "issues": [asdict(i) for i in report.issues],
        "summary": report.summary,
        "refactored_code": report.refactored_code,
        "beginner_explanation": report.beginner_explanation,
    }
