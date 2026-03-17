"""
CLI interface for the AI Code Review Assistant.
Usage:
  python cli.py review --file mycode.py
  python cli.py review --code "def foo(): pass"
  python cli.py compare --file-a a.py --file-b b.py
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app.review import review_code, compare_code


def cmd_review(args):
    if args.file:
        with open(args.file) as f:
            code = f.read()
    else:
        code = args.code or sys.stdin.read()

    result = review_code(
        code=code,
        language_hint=args.language,
        include_beginner=args.beginner,
        use_ai=not args.no_ai,
    )

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print(f"\n{'='*60}")
    print(f"  Language : {result['language']}")
    print(f"  Summary  : {result['summary']}")
    print(f"{'='*60}")

    if result["syntax_errors"]:
        print("\n[SYNTAX ERRORS]")
        for e in result["syntax_errors"]:
            print(f"  ✗ {e}")

    if result["issues"]:
        print(f"\n[ISSUES — {len(result['issues'])} found]")
        for issue in result["issues"]:
            icon = {"error": "✗", "warning": "!", "info": "i"}.get(issue["severity"], "?")
            line = f"L{issue['line']}" if issue["line"] else "   "
            print(f"  {icon} {line:5} [{issue['category']}] {issue['message']}")
            print(f"       → {issue['suggestion']}")
    else:
        print("\n  ✓ No issues found.")

    if result.get("refactored_code") and result["refactored_code"] != code:
        print("\n[REFACTORED CODE]")
        print(result["refactored_code"])

    if result.get("beginner_explanation"):
        print("\n[BEGINNER EXPLANATION]")
        print(result["beginner_explanation"])


def cmd_compare(args):
    if args.file_a and args.file_b:
        with open(args.file_a) as f:
            snippet_a = f.read()
        with open(args.file_b) as f:
            snippet_b = f.read()
    else:
        print("Provide --file-a and --file-b")
        sys.exit(1)

    result = compare_code(
        snippet_a=snippet_a,
        snippet_b=snippet_b,
        language_hint=args.language,
        use_ai=not args.no_ai,
    )

    if args.json:
        print(json.dumps(result, indent=2))
        return

    print(f"\n{'='*60}")
    print(f"  Winner: {result['winner'].replace('_', ' ').upper()}")
    print(f"{'='*60}")
    print(result["reasoning"])


def main():
    parser = argparse.ArgumentParser(description="AI Code Review Assistant CLI")
    sub = parser.add_subparsers(dest="command")

    # review subcommand
    r = sub.add_parser("review", help="Review a code snippet")
    r.add_argument("--file", help="Path to source file")
    r.add_argument("--code", help="Inline code string")
    r.add_argument("--language", help="Language hint (python/javascript/typescript)")
    r.add_argument("--beginner", action="store_true", help="Include beginner explanation")
    r.add_argument("--no-ai", action="store_true", help="Disable OpenAI")
    r.add_argument("--json", action="store_true", help="Output raw JSON")

    # compare subcommand
    c = sub.add_parser("compare", help="Compare two code snippets")
    c.add_argument("--file-a", help="Path to first snippet")
    c.add_argument("--file-b", help="Path to second snippet")
    c.add_argument("--language", help="Language hint")
    c.add_argument("--no-ai", action="store_true", help="Disable OpenAI")
    c.add_argument("--json", action="store_true", help="Output raw JSON")

    args = parser.parse_args()

    if args.command == "review":
        cmd_review(args)
    elif args.command == "compare":
        cmd_compare(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
