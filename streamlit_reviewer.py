#!/usr/bin/env python3
"""Streamlit UI for AI Code Reviewer."""

import streamlit as st
import os
import json
from code_reviewer import review_code, ReviewIssue, format_review


def severity_color(sev: str) -> str:
    """Map severity to color."""
    colors = {
        "critical": "🔴",
        "high": "🟠",
        "medium": "🟡",
        "low": "🟢",
    }
    return colors.get(sev, "⚪")


st.set_page_config(page_title="AI Code Reviewer", layout="wide")
st.title("🔍 AI Code Reviewer")
st.markdown("Powered by Groq LLM • Find bugs, improvements & best practices")

# Sidebar: settings & examples
with st.sidebar:
    st.header("Settings")
    api_choice = st.selectbox(
        "LLM API",
        ["Groq (Free)", "OpenAI", "Gemini"],
        help="Groq is free and fast",
    )

    if "Groq" in api_choice:
        key_env = "GROQ_KEY"
        key_placeholder = "gsk_..."
    elif "OpenAI" in api_choice:
        key_env = "OPENAI_KEY"
        key_placeholder = "sk-..."
    else:
        key_env = "GEMINI_KEY"
        key_placeholder = "AIza..."

    api_key = st.text_input(
        f"{key_env}",
        type="password",
        placeholder=key_placeholder,
        help="Your API key (not stored)",
    )

    # Set env var for code_reviewer
    if api_key:
        os.environ[key_env] = api_key
        if "Groq" in api_choice:
            os.environ["LLM_API"] = "groq"
        elif "OpenAI" in api_choice:
            os.environ["LLM_API"] = "openai"
        else:
            os.environ["LLM_API"] = "gemini"

    st.markdown("---")
    st.subheader("Example Snippets")

    examples = {
        "1. Division by Zero": '''def calculate_average(numbers):
    """Calculate average of list."""
    total = sum(numbers)
    return total / len(numbers)

result = calculate_average([])
print(result)''',
        "2. Exception Handling": '''import requests
import time

def fetch_data(url, retries=3):
    for i in range(retries):
        try:
            response = requests.get(url, timeout=5)
            data = json.loads(response.text)
            return data
        except:
            time.sleep(1)
    return None

cache = {}
def get_cached(key):
    if key in cache:
        return cache[key]
    return cache.setdefault(key, {})''',
        "3. SQL Injection": '''def validate_email(email):
    if "@" in email and "." in email:
        return True
    return False

def process_user(user_dict):
    name = user_dict["name"]
    email = user_dict["email"]
    age = user_dict.get("age", 0)

    if validate_email(email):
        print(f"User {name} age {age}")
        return {"status": "ok"}
    else:
        return {"status": "error", "message": "invalid email"}

query = f"SELECT * FROM users WHERE id={user_id}"''',
    }

    for name, code in examples.items():
        if st.button(f"Load {name}", key=f"btn_{name}"):
            st.session_state.code = code
            st.rerun()

# Main tabs
tab1, tab2 = st.tabs(["📝 Review Code", "📊 Results"])

with tab1:
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("Code Input")
        code = st.text_area(
            "Paste your code here",
            value=st.session_state.get("code", ""),
            height=300,
            key="code",
            placeholder="def hello():\n    return 'world'",
        )

    with col2:
        st.subheader("Actions")
        review_btn = st.button("🚀 Review Code", use_container_width=True, type="primary")

        if not api_key:
            st.warning("⚠️ Enter API key in sidebar")
            review_btn = False

        if review_btn and code.strip():
            with st.spinner("Analyzing code..."):
                try:
                    issues = review_code(code)

                    if issues:
                        st.session_state.issues = issues
                        st.session_state.code_reviewed = code
                        st.success(f"✓ Found {len(issues)} issue(s)")
                    else:
                        st.info("No issues found or API error")
                except Exception as e:
                    st.error(f"Error: {str(e)[:200]}")
        elif review_btn:
            st.warning("Enter code first")

with tab2:
    if "issues" in st.session_state and st.session_state.issues:
        issues = st.session_state.issues

        # Summary
        by_sev = {"critical": [], "high": [], "medium": [], "low": []}
        for issue in issues:
            by_sev[issue.severity].append(issue)

        cols = st.columns(4)
        for i, (sev, sev_issues) in enumerate(
            [("critical", by_sev["critical"]), ("high", by_sev["high"]),
             ("medium", by_sev["medium"]), ("low", by_sev["low"])]
        ):
            with cols[i]:
                st.metric(f"{severity_color(sev)} {sev.title()}", len(sev_issues))

        st.markdown("---")

        # Issues grouped by severity
        for sev in ["critical", "high", "medium", "low"]:
            sev_issues = by_sev[sev]
            if sev_issues:
                st.subheader(f"{severity_color(sev)} {sev.upper()} ({len(sev_issues)})")

                for i, issue in enumerate(sev_issues, 1):
                    with st.expander(f"{i}. {issue.category.upper()} — {issue.issue[:60]}..."):
                        st.markdown(f"**Category:** `{issue.category}`")
                        st.markdown(f"**Line:** `{issue.line}`")
                        st.markdown(f"**Issue:** {issue.issue}")
                        st.markdown(f"**Fix:** {issue.suggestion}")

        # Raw text export
        st.markdown("---")
        st.subheader("Text Export")
        text_export = format_review(issues)
        st.text_area(
            "Copy this for your report:",
            value=text_export,
            height=200,
            disabled=True,
        )

    else:
        st.info("Review code to see results here")

st.markdown("---")
st.caption("Built with Streamlit • LLM Code Reviewer")
