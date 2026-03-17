"""
Streamlit UI for the AI Code Review Assistant.
Run with: streamlit run ui/streamlit_app.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import streamlit as st
from app.review import review_code, compare_code
from app.ai_client import is_ai_enabled

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Code Review Assistant",
    page_icon="🔍",
    layout="wide",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .issue-error   { background:#ffeaea; border-left:4px solid #e53e3e; padding:8px 12px; border-radius:4px; margin:4px 0; }
    .issue-warning { background:#fffbea; border-left:4px solid #d69e2e; padding:8px 12px; border-radius:4px; margin:4px 0; }
    .issue-info    { background:#ebf8ff; border-left:4px solid #3182ce; padding:8px 12px; border-radius:4px; margin:4px 0; }
    .winner-badge  { background:#c6f6d5; color:#276749; padding:4px 12px; border-radius:20px; font-weight:bold; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Settings")
    language = st.selectbox("Language", ["Auto-detect", "Python", "JavaScript", "TypeScript"])
    use_ai = st.toggle("Use AI (OpenAI)", value=True, disabled=not is_ai_enabled())
    if not is_ai_enabled():
        st.caption("Set OPENAI_API_KEY to enable AI features.")
    st.divider()
    st.caption("AI Code Review Assistant v1.0")

lang_hint = None if language == "Auto-detect" else language.lower()

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_review, tab_compare = st.tabs(["🔍 Code Review", "⚖️ Compare Snippets"])


# ── Tab 1: Single Review ───────────────────────────────────────────────────────
with tab_review:
    st.header("Code Review")
    st.caption("Paste your code below to get instant feedback.")

    code_input = st.text_area(
        "Your Code",
        height=280,
        placeholder="# Paste your Python, JavaScript, or TypeScript code here...",
        key="review_code",
    )

    col1, col2 = st.columns([1, 1])
    with col1:
        include_beginner = st.checkbox("Explain like I'm a beginner (ELI5)")
    with col2:
        analyze_btn = st.button("Analyze Code", type="primary", use_container_width=True)

    if analyze_btn:
        if not code_input.strip():
            st.warning("Please paste some code first.")
        else:
            with st.spinner("Analyzing..."):
                result = review_code(
                    code=code_input,
                    language_hint=lang_hint,
                    include_beginner=include_beginner,
                    use_ai=use_ai,
                )

            # ── Summary ──
            st.subheader(f"Language detected: `{result['language']}`")
            st.info(result["summary"])

            # ── Syntax Errors ──
            if result["syntax_errors"]:
                st.error("Syntax Errors")
                for err in result["syntax_errors"]:
                    st.markdown(f'<div class="issue-error">🚫 {err}</div>', unsafe_allow_html=True)

            # ── Issues ──
            if result["issues"]:
                st.subheader(f"Issues Found ({len(result['issues'])})")
                for issue in result["issues"]:
                    line_label = f"Line {issue['line']}" if issue['line'] else "General"
                    css_class = f"issue-{issue['severity']}"
                    icon = {"error": "🔴", "warning": "🟡", "info": "🔵"}.get(issue["severity"], "⚪")
                    html = (
                        f'<div class="{css_class}">'
                        f'<strong>{icon} [{issue["category"]}] {line_label}</strong><br>'
                        f'{issue["message"]}<br>'
                        f'<em>💡 {issue["suggestion"]}</em>'
                        f'</div>'
                    )
                    st.markdown(html, unsafe_allow_html=True)
            else:
                st.success("No issues detected.")

            # ── Refactored Code ──
            if result.get("refactored_code") and result["refactored_code"] != code_input:
                with st.expander("✨ Refactored Code", expanded=True):
                    st.code(result["refactored_code"], language=result["language"])

            # ── Beginner Explanation ──
            if result.get("beginner_explanation"):
                with st.expander("📖 Beginner Explanation"):
                    st.markdown(result["beginner_explanation"])


# ── Tab 2: Compare ─────────────────────────────────────────────────────────────
with tab_compare:
    st.header("Compare Two Snippets")
    st.caption("Paste two versions of code to see which is better.")

    col_a, col_b = st.columns(2)
    with col_a:
        snippet_a = st.text_area("Snippet A", height=260, key="cmp_a",
                                  placeholder="# First version...")
    with col_b:
        snippet_b = st.text_area("Snippet B", height=260, key="cmp_b",
                                  placeholder="# Second version...")

    compare_btn = st.button("Compare", type="primary", use_container_width=True)

    if compare_btn:
        if not snippet_a.strip() or not snippet_b.strip():
            st.warning("Please fill in both snippets.")
        else:
            with st.spinner("Comparing..."):
                result = compare_code(
                    snippet_a=snippet_a,
                    snippet_b=snippet_b,
                    language_hint=lang_hint,
                    use_ai=use_ai,
                )

            winner_label = result["winner"].replace("_", " ").title()
            st.markdown(f'### Winner: <span class="winner-badge">{winner_label}</span>', unsafe_allow_html=True)

            st.subheader("Analysis")
            st.text(result["reasoning"])

            # Score cards
            scores = result.get("scores", {})
            if scores:
                st.subheader("Scores")
                sc1, sc2 = st.columns(2)
                with sc1:
                    st.markdown("**Snippet A**")
                    sa = scores.get("snippet_a", {})
                    st.metric("Correctness", f"{sa.get('correctness', 0)}/4")
                    st.metric("Readability", f"{sa.get('readability', 0)}/3")
                    st.metric("Efficiency",  f"{sa.get('efficiency', 0)}/3")
                    st.metric("Issues",      sa.get("issue_count", 0))
                with sc2:
                    st.markdown("**Snippet B**")
                    sb = scores.get("snippet_b", {})
                    st.metric("Correctness", f"{sb.get('correctness', 0)}/4")
                    st.metric("Readability", f"{sb.get('readability', 0)}/3")
                    st.metric("Efficiency",  f"{sb.get('efficiency', 0)}/3")
                    st.metric("Issues",      sb.get("issue_count", 0))
