#!/usr/bin/env python3
"""
AI Code Reviewer — LLM-based code analysis tool.
Analyzes Python/JS/etc code for bugs, improvements, and best practices.

Usage:
  python code_reviewer.py --file path/to/file.py
  python code_reviewer.py --snippet "code here"
  python code_reviewer.py --examples  # Run 3 demo reviews

Environment:
  LLM_API: "groq" (default) or "gemini" or "openai"
  GROQ_KEY: Your Groq API key (free tier available)
  GEMINI_KEY: Your Gemini API key
  OPENAI_KEY: Your OpenAI API key
"""

import os
import sys
import json
import argparse
from typing import Optional
from dataclasses import dataclass


@dataclass
class ReviewIssue:
    """Single issue in code review."""
    category: str  # bug, inefficiency, style, security, best-practice
    severity: str  # critical, high, medium, low
    line: Optional[str]  # code snippet or line description
    issue: str  # what's wrong
    suggestion: str  # how to fix


def get_llm_client():
    """Initialize LLM client based on LLM_API env var."""
    api_choice = os.getenv("LLM_API", "groq").lower()

    if api_choice == "groq":
        try:
            from openai import OpenAI
            key = os.getenv("GROQ_KEY")
            if not key:
                raise ValueError("GROQ_KEY env var not set")
            # Groq uses OpenAI-compatible API
            return OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1"), "groq"
        except ImportError:
            print("Error: openai package not installed. pip install openai")
            sys.exit(1)

    elif api_choice == "openai":
        try:
            from openai import OpenAI
            key = os.getenv("OPENAI_KEY")
            if not key:
                raise ValueError("OPENAI_KEY env var not set")
            return OpenAI(api_key=key), "openai"
        except ImportError:
            print("Error: openai package not installed. pip install openai")
            sys.exit(1)
    else:  # gemini
        try:
            import google.generativeai as genai
            key = os.getenv("GEMINI_KEY")
            if not key:
                raise ValueError("GEMINI_KEY env var not set")
            genai.configure(api_key=key)
            return genai, "gemini"
        except ImportError:
            print("Error: google-generativeai package not installed.")
            print("pip install google-generativeai")
            sys.exit(1)


def review_code(code_snippet: str) -> list[ReviewIssue]:
    """Send code to LLM, get structured review."""
    client, api_type = get_llm_client()

    prompt = f"""Review this code snippet. Identify:
1. Bugs (logic errors, crashes, undefined behavior)
2. Performance issues
3. Security vulnerabilities
4. Style/readability problems
5. Best-practice violations

Return JSON array of issues with this schema:
[{{"category": "bug|inefficiency|style|security|best-practice",
  "severity": "critical|high|medium|low",
  "line": "code snippet or description",
  "issue": "what's wrong",
  "suggestion": "how to fix"}}]

Only return valid JSON array, no markdown, no explanation.

Code:
```
{code_snippet}
```"""

    try:
        if api_type in ("openai", "groq"):
            if api_type == "groq":
                # Fallback models in case of decommission
                models = [
                    "llama-3.3-70b-versatile",
                    "llama-3.2-90b-vision-preview",
                    "mixtral-8x7b-32768",
                ]
            else:
                models = ["gpt-4o-mini"]

            # Try primary model, fall back if decommissioned
            response = None
            last_error = None
            for model in models:
                try:
                    response = client.chat.completions.create(
                        model=model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.2,
                    )
                    break
                except Exception as e:
                    last_error = e
                    if "decommissioned" in str(e).lower():
                        continue
                    raise

            if not response:
                raise last_error or Exception("No model available")
            text = response.choices[0].message.content
        else:  # gemini
            model = client.GenerativeModel("gemini-2.0-flash")
            response = model.generate_content(prompt)
            text = response.text

        # Parse JSON response
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]

        data = json.loads(text)
        return [ReviewIssue(**item) for item in data]

    except json.JSONDecodeError as e:
        print(f"Error parsing LLM response: {e}")
        print(f"Raw response: {text[:200]}")
        return []
    except Exception as e:
        print(f"LLM API error: {e}")
        sys.exit(1)


def format_review(issues: list[ReviewIssue]) -> str:
    """Format review as readable text."""
    if not issues:
        return "✓ No issues found!\n"

    by_severity = {"critical": [], "high": [], "medium": [], "low": []}
    for issue in issues:
        by_severity[issue.severity].append(issue)

    output = []
    severity_order = ["critical", "high", "medium", "low"]

    for sev in severity_order:
        if by_severity[sev]:
            output.append(f"\n{'='*60}")
            output.append(f"{sev.upper()} SEVERITY ({len(by_severity[sev])})")
            output.append(f"{'='*60}")

            for i, issue in enumerate(by_severity[sev], 1):
                output.append(f"\n{i}. [{issue.category.upper()}] {issue.issue}")
                output.append(f"   Line: {issue.line}")
                output.append(f"   Fix: {issue.suggestion}")

    return "\n".join(output)


# ============================================================================
# EXAMPLE SNIPPETS — Known issues for demonstration
# ============================================================================

EXAMPLE_1 = '''def calculate_average(numbers):
    """Calculate average of list."""
    total = sum(numbers)
    return total / len(numbers)  # Division by zero if empty!

result = calculate_average([])
print(result)
'''

EXAMPLE_2 = '''import requests
import time

def fetch_data(url, retries=3):
    """Fetch URL with retries."""
    for i in range(retries):
        try:
            response = requests.get(url, timeout=5)  # No verify=False!
            data = json.loads(response.text)
            return data
        except:  # Bare except — catches KeyboardInterrupt too
            time.sleep(1)
    return None

# Globals! Bad for testing and thread safety
cache = {}
def get_cached(key):
    if key in cache:
        return cache[key]
    return cache.setdefault(key, {})
'''

EXAMPLE_3 = '''def validate_email(email):
    """Check if email is valid."""
    if "@" in email and "." in email:
        return True
    return False

def process_user(user_dict):
    """Process user data."""
    name = user_dict["name"]
    email = user_dict["email"]
    age = user_dict.get("age", 0)

    if validate_email(email):
        print(f"User {name} age {age}")
        return {"status": "ok"}
    else:
        return {"status": "error", "message": "invalid email"}

# SQL-like string concatenation — beware injection
query = f"SELECT * FROM users WHERE id={user_id}"
'''


def main():
    parser = argparse.ArgumentParser(
        description="AI Code Reviewer using LLM (Groq, OpenAI, or Gemini)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples (Groq — free & fast):
  export GROQ_KEY="gsk_..."
  python code_reviewer.py --examples

  python code_reviewer.py --snippet "def foo(): return 1 / 0"
  python code_reviewer.py --file app.py

Other APIs:
  LLM_API=openai OPENAI_KEY=sk-... python code_reviewer.py --examples
  LLM_API=gemini GEMINI_KEY=... python code_reviewer.py --examples""",
    )
    parser.add_argument(
        "--examples", action="store_true", help="Run 3 example code reviews"
    )
    parser.add_argument("--snippet", type=str, help="Code snippet to review")
    parser.add_argument("--file", type=str, help="Python/JS file to review")

    args = parser.parse_args()

    if not (args.examples or args.snippet or args.file):
        parser.print_help()
        sys.exit(1)

    # Run examples
    if args.examples:
        examples = [
            ("Division by Zero + Empty List", EXAMPLE_1),
            ("Exception Handling + Global State + Requests", EXAMPLE_2),
            ("Weak Email Validation + SQL Injection Risk", EXAMPLE_3),
        ]

        for title, code in examples:
            print(f"\n{'#'*70}")
            print(f"# {title}")
            print(f"{'#'*70}\n")
            print("CODE:")
            print("-" * 70)
            print(code)
            print("-" * 70)
            print("\nREVIEW:")
            issues = review_code(code)
            print(format_review(issues))

    # Review single snippet
    elif args.snippet:
        issues = review_code(args.snippet)
        print(format_review(issues))

    # Review file
    elif args.file:
        if not os.path.exists(args.file):
            print(f"Error: file not found: {args.file}")
            sys.exit(1)
        with open(args.file) as f:
            code = f.read()
        issues = review_code(code)
        print(f"\nReview of {args.file}:")
        print(format_review(issues))


if __name__ == "__main__":
    main()
