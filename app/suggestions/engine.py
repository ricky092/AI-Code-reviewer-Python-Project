"""
Suggestion engine: builds structured review output and comparison reports.
Works standalone (rule-based) or enhanced with OpenAI when an API key is set.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from typing import Optional

from app.analyzer.issues import Issue


@dataclass
class ReviewReport:
    language: str
    syntax_errors: list[str]
    issues: list[Issue]
    summary: str
    refactored_code: Optional[str] = None
    beginner_explanation: Optional[str] = None


@dataclass
class ComparisonReport:
    winner: str          # "snippet_a", "snippet_b", or "tie"
    reasoning: str
    scores: dict         # {"snippet_a": {...}, "snippet_b": {...}}


def build_review_report(
    language: str,
    syntax_errors: list[str],
    issues: list[Issue],
    raw_code: str,
    include_refactor: bool = True,
    include_beginner: bool = False,
) -> ReviewReport:
    """Assemble a ReviewReport from parsed + analyzed data."""
    summary = _build_summary(syntax_errors, issues)
    refactored = _rule_based_refactor(raw_code, language, issues) if include_refactor else None
    beginner = _beginner_explanation(raw_code, language, issues) if include_beginner else None

    return ReviewReport(
        language=language,
        syntax_errors=syntax_errors,
        issues=issues,
        summary=summary,
        refactored_code=refactored,
        beginner_explanation=beginner,
    )


def compare_snippets(
    snippet_a: str,
    snippet_b: str,
    issues_a: list[Issue],
    issues_b: list[Issue],
    syntax_errors_a: list[str],
    syntax_errors_b: list[str],
) -> ComparisonReport:
    """
    Rule-based comparison of two code snippets.
    Scores each on: correctness, issue count, and line count (brevity).
    """
    score_a = _score_snippet(snippet_a, issues_a, syntax_errors_a)
    score_b = _score_snippet(snippet_b, issues_b, syntax_errors_b)

    total_a = sum(score_a.values())
    total_b = sum(score_b.values())

    if total_a > total_b:
        winner = "snippet_a"
        reason = "Snippet A has fewer issues and better overall code quality."
    elif total_b > total_a:
        winner = "snippet_b"
        reason = "Snippet B has fewer issues and better overall code quality."
    else:
        winner = "tie"
        reason = "Both snippets are roughly equivalent in quality."

    reasoning = textwrap.dedent(f"""
        Comparison Result: {winner.replace('_', ' ').title()}

        Snippet A — Score: {total_a}/10
          • Correctness : {score_a['correctness']}/4
          • Readability : {score_a['readability']}/3
          • Efficiency  : {score_a['efficiency']}/3

        Snippet B — Score: {total_b}/10
          • Correctness : {score_b['correctness']}/4
          • Readability : {score_b['readability']}/3
          • Efficiency  : {score_b['efficiency']}/3

        Verdict: {reason}
    """).strip()

    return ComparisonReport(
        winner=winner,
        reasoning=reasoning,
        scores={"snippet_a": score_a, "snippet_b": score_b},
    )


# ── Internal helpers ───────────────────────────────────────────────────────────

def _score_snippet(code: str, issues: list[Issue], syntax_errors: list[str]) -> dict:
    """Produce a simple numeric score for a snippet."""
    error_count = len([i for i in issues if i.severity == "error"]) + len(syntax_errors)
    warning_count = len([i for i in issues if i.severity == "warning"])
    info_count = len([i for i in issues if i.severity == "info"])
    line_count = len(code.splitlines())

    correctness = max(0, 4 - error_count * 2 - warning_count)
    readability = max(0, 3 - info_count)
    efficiency = max(0, 3 - len([i for i in issues if i.category == "inefficient_loop"]))

    return {
        "correctness": min(correctness, 4),
        "readability": min(readability, 3),
        "efficiency": min(efficiency, 3),
        "line_count": line_count,
        "issue_count": len(issues) + len(syntax_errors),
    }


def _build_summary(syntax_errors: list[str], issues: list[Issue]) -> str:
    if not syntax_errors and not issues:
        return "No issues detected. Code looks clean."

    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]
    infos = [i for i in issues if i.severity == "info"]

    parts = []
    if syntax_errors:
        parts.append(f"{len(syntax_errors)} syntax error(s)")
    if errors:
        parts.append(f"{len(errors)} logical error(s)")
    if warnings:
        parts.append(f"{len(warnings)} warning(s)")
    if infos:
        parts.append(f"{len(infos)} suggestion(s)")

    return "Found: " + ", ".join(parts) + "."


def _rule_based_refactor(code: str, language: str, issues: list[Issue]) -> str:
    """
    Apply simple rule-based transformations to produce a cleaner version.
    For deeper refactoring, the AI client is used when available.
    """
    if language == "python":
        # Replace range(len(x)) with enumerate hint comment
        import re
        refactored = re.sub(
            r"for (\w+) in range\(len\((\w+)\)\):",
            r"for \1, item in enumerate(\2):  # refactored",
            code,
        )
        return refactored
    elif language in ("javascript", "typescript"):
        import re
        refactored = re.sub(r"\bvar\b", "let", code)
        return refactored
    return code


def _beginner_explanation(code: str, language: str, issues: list[Issue]) -> str:
    """Generate a plain-English explanation of what the code does and its issues."""
    lines = code.strip().splitlines()
    line_count = len(lines)
    issue_count = len(issues)

    explanation = textwrap.dedent(f"""
        This is a {language} program with {line_count} line(s) of code.

        What it does:
        - The code defines logic that a computer will execute step by step.
        - Each line is an instruction telling the computer what to do.

        Issues found ({issue_count} total):
    """).strip()

    if not issues:
        explanation += "\n  - None! Great job keeping the code clean."
    else:
        for issue in issues[:5]:  # limit to top 5 for readability
            explanation += f"\n  - Line {issue.line or '?'}: {issue.message}"
            explanation += f"\n    Fix: {issue.suggestion}"

    explanation += "\n\nTip: Fix errors first (red), then warnings (yellow), then suggestions (blue)."
    return explanation
