"""
Issue detection engine.
Analyzes parsed code for:
- Unused variables
- Bad naming conventions
- Inefficient loops
- Logical errors
- General code smells
"""

import ast
import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Issue:
    category: str          # e.g. "unused_variable", "naming", "inefficiency"
    severity: str          # "error" | "warning" | "info"
    line: Optional[int]
    message: str
    suggestion: str


def analyze_python(code: str, tree: ast.AST) -> list[Issue]:
    """Run all Python-specific checks and return a list of issues."""
    issues: list[Issue] = []
    issues.extend(_check_unused_variables(tree))
    issues.extend(_check_naming_conventions(tree))
    issues.extend(_check_inefficient_loops(tree))
    issues.extend(_check_bare_except(tree))
    issues.extend(_check_mutable_defaults(tree))
    issues.extend(_check_print_statements(tree))
    return issues


def analyze_js_ts(code: str, language: str) -> list[Issue]:
    """Regex-based checks for JavaScript/TypeScript."""
    issues: list[Issue] = []
    issues.extend(_js_check_var_usage(code))
    issues.extend(_js_check_naming(code))
    issues.extend(_js_check_console_log(code))
    issues.extend(_js_check_triple_equals(code))
    issues.extend(_js_check_inefficient_loops(code))
    return issues


# ── Python Checks ──────────────────────────────────────────────────────────────

class _UnusedVarVisitor(ast.NodeVisitor):
    def __init__(self):
        self.assigned: dict[str, int] = {}   # name -> line
        self.used: set[str] = set()

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name):
                self.assigned[target.id] = node.lineno
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        if isinstance(node.target, ast.Name):
            self.used.add(node.target.id)
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.used.add(node.id)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        for arg in node.args.args:
            self.used.add(arg.arg)  # treat params as used
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef


def _check_unused_variables(tree: ast.AST) -> list[Issue]:
    visitor = _UnusedVarVisitor()
    visitor.visit(tree)
    issues = []
    for name, line in visitor.assigned.items():
        if name not in visitor.used and not name.startswith("_"):
            issues.append(Issue(
                category="unused_variable",
                severity="warning",
                line=line,
                message=f"Variable '{name}' is assigned but never used.",
                suggestion=f"Remove '{name}' or prefix with '_' if intentionally unused.",
            ))
    return issues


def _check_naming_conventions(tree: ast.AST) -> list[Issue]:
    issues = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not re.match(r"^[a-z_][a-z0-9_]*$", node.name):
                issues.append(Issue(
                    category="naming_convention",
                    severity="warning",
                    line=node.lineno,
                    message=f"Function '{node.name}' does not follow snake_case convention.",
                    suggestion=f"Rename to '{_to_snake_case(node.name)}'.",
                ))
        elif isinstance(node, ast.ClassDef):
            if not re.match(r"^[A-Z][a-zA-Z0-9]*$", node.name):
                issues.append(Issue(
                    category="naming_convention",
                    severity="warning",
                    line=node.lineno,
                    message=f"Class '{node.name}' does not follow PascalCase convention.",
                    suggestion=f"Rename to '{_to_pascal_case(node.name)}'.",
                ))
    return issues


def _check_inefficient_loops(tree: ast.AST) -> list[Issue]:
    """Detect patterns like `for i in range(len(lst))` which can use enumerate."""
    issues = []
    for node in ast.walk(tree):
        if isinstance(node, ast.For):
            iter_ = node.iter
            # range(len(...)) pattern
            if (
                isinstance(iter_, ast.Call)
                and isinstance(iter_.func, ast.Name)
                and iter_.func.id == "range"
                and len(iter_.args) == 1
                and isinstance(iter_.args[0], ast.Call)
                and isinstance(iter_.args[0].func, ast.Name)
                and iter_.args[0].func.id == "len"
            ):
                issues.append(Issue(
                    category="inefficient_loop",
                    severity="info",
                    line=node.lineno,
                    message="Using `range(len(...))` is less Pythonic.",
                    suggestion="Use `enumerate(iterable)` instead for index+value access.",
                ))
    return issues


def _check_bare_except(tree: ast.AST) -> list[Issue]:
    issues = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(Issue(
                category="error_handling",
                severity="warning",
                line=node.lineno,
                message="Bare `except:` clause catches all exceptions including SystemExit.",
                suggestion="Catch specific exceptions, e.g. `except ValueError:`.",
            ))
    return issues


def _check_mutable_defaults(tree: ast.AST) -> list[Issue]:
    issues = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in node.args.defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    issues.append(Issue(
                        category="logical_error",
                        severity="error",
                        line=node.lineno,
                        message=f"Mutable default argument in function '{node.name}'.",
                        suggestion="Use `None` as default and initialize inside the function body.",
                    ))
    return issues


def _check_print_statements(tree: ast.AST) -> list[Issue]:
    issues = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name)
            and node.value.func.id == "print"
        ):
            issues.append(Issue(
                category="code_quality",
                severity="info",
                line=node.lineno,
                message="Found `print()` statement — may be debug code.",
                suggestion="Use the `logging` module for production output.",
            ))
    return issues


# ── JS/TS Checks ───────────────────────────────────────────────────────────────

def _js_check_var_usage(code: str) -> list[Issue]:
    issues = []
    for i, line in enumerate(code.splitlines(), 1):
        if re.search(r"\bvar\b", line):
            issues.append(Issue(
                category="code_quality",
                severity="warning",
                line=i,
                message="`var` is function-scoped and can cause hoisting bugs.",
                suggestion="Replace `var` with `const` or `let`.",
            ))
    return issues


def _js_check_naming(code: str) -> list[Issue]:
    issues = []
    # Detect PascalCase function names (should be camelCase for functions)
    for i, line in enumerate(code.splitlines(), 1):
        match = re.search(r"\bfunction\s+([A-Z][a-zA-Z0-9]*)\s*\(", line)
        if match and not re.match(r"[A-Z][a-zA-Z0-9]*Component", match.group(1)):
            issues.append(Issue(
                category="naming_convention",
                severity="info",
                line=i,
                message=f"Function '{match.group(1)}' uses PascalCase — typically reserved for classes/constructors.",
                suggestion="Use camelCase for regular functions.",
            ))
    return issues


def _js_check_console_log(code: str) -> list[Issue]:
    issues = []
    for i, line in enumerate(code.splitlines(), 1):
        if re.search(r"console\.log\(", line):
            issues.append(Issue(
                category="code_quality",
                severity="info",
                line=i,
                message="`console.log()` found — likely debug code.",
                suggestion="Remove or replace with a proper logging library before production.",
            ))
    return issues


def _js_check_triple_equals(code: str) -> list[Issue]:
    issues = []
    for i, line in enumerate(code.splitlines(), 1):
        # Match == but not === or !==
        if re.search(r"(?<![=!])={2}(?!=)", line):
            issues.append(Issue(
                category="logical_error",
                severity="warning",
                line=i,
                message="Using `==` performs type coercion and can cause unexpected results.",
                suggestion="Use `===` for strict equality comparison.",
            ))
    return issues


def _js_check_inefficient_loops(code: str) -> list[Issue]:
    issues = []
    for i, line in enumerate(code.splitlines(), 1):
        if re.search(r"for\s*\(.*\.length", line):
            issues.append(Issue(
                category="inefficient_loop",
                severity="info",
                line=i,
                message="Accessing `.length` in loop condition recalculates on each iteration.",
                suggestion="Cache the length: `const len = arr.length; for (let i = 0; i < len; i++)`",
            ))
    return issues


# ── Helpers ────────────────────────────────────────────────────────────────────

def _to_snake_case(name: str) -> str:
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z\d])([A-Z])", r"\1_\2", s).lower()


def _to_pascal_case(name: str) -> str:
    return "".join(word.capitalize() for word in re.split(r"[_\s]+", name))
