# AI Code Reviewer

LLM-powered code analysis tool. Finds bugs, performance issues, security vulnerabilities, and best-practice violations. Two interfaces: CLI & Streamlit web UI.

## Setup

```bash
pip install openai streamlit
```

Get free API key: https://console.groq.com/keys

## Usage

### Option 1: Streamlit Web UI (Recommended for Presentations)

```bash
export GROQ_KEY="your_groq_key_here"
streamlit run streamlit_reviewer.py
```

Browser opens to http://localhost:8501 with:
- Code paste area
- 3 preloaded examples (click to load)
- Real-time review with severity breakdown
- Copy-to-clipboard text export

### Option 2: CLI Script

```bash
export GROQ_KEY="your_groq_key_here"
python code_reviewer.py --examples
python code_reviewer.py --snippet "def foo(): return 1/0"
python code_reviewer.py --file app.py
```

## LLM Options

### Groq (Free, Fast) — Recommended
```bash
export GROQ_KEY="gsk_..."
# Default, uses llama-3.3-70b-versatile
```

### OpenAI
```bash
export LLM_API=openai
export OPENAI_KEY="sk-..."
# Uses gpt-4o-mini
```

### Gemini
```bash
export LLM_API=gemini
export GEMINI_KEY="AIza..."
# Uses gemini-2.0-flash
```

## Output Format

Issues grouped by severity:

```
CRITICAL SEVERITY (1)
1. [BUG] Division by zero when input list is empty
   Line: return total / len(numbers)
   Fix: Add a check for empty list before calculating average

MEDIUM SEVERITY (2)
1. [BEST-PRACTICE] No input validation for non-numeric values
   Line: total = sum(numbers)
   Fix: Add a check to ensure all elements in the list are numbers

...
```

## Example Code Snippets

Script includes 3 hardcoded examples with known issues:

1. **Division by Zero** — Empty list handling
2. **Exception Handling** — Bare except, missing imports, global state
3. **SQL Injection** — String concatenation in queries, weak email validation

Load in Streamlit: click buttons in sidebar  
Load in CLI: `python code_reviewer.py --examples`

## Files

- `code_reviewer.py` — Core CLI tool (single file, ~200 lines)
- `streamlit_reviewer.py` — Web UI (~250 lines)
- `README.md` — This file

## For Presentations

1. **Screenshot CLI output:**
   ```bash
   python code_reviewer.py --examples > output.txt
   ```

2. **Live demo with Streamlit:**
   ```bash
   streamlit run streamlit_reviewer.py
   ```
   Paste code, show real-time review with colors & severity badges

3. **Custom code:**
   ```bash
   python code_reviewer.py --snippet "your code here"
   ```

## Notes

- Groq API is free with rate limits (varies by model)
- OpenAI costs ~$0.01 per review
- Response time: ~2-5 seconds per review
- Supports any language (Python, JS, Go, etc.)
- JSON-first parsing ensures clean structured output
