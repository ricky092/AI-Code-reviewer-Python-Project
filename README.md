# AI Code Review Assistant

A production-ready tool that analyzes Python, JavaScript, and TypeScript code for syntax issues, logical errors, inefficiencies, and provides refactored versions — with optional OpenAI-powered deep analysis.

---

## Project Structure

```
ai-code-review/
├── app/
│   ├── parser/         # Language detection & AST parsing
│   ├── analyzer/       # Issue detection (unused vars, naming, loops, etc.)
│   ├── suggestions/    # Report builder & comparison engine
│   ├── ai_client.py    # OpenAI integration (optional)
│   └── review.py       # Main orchestrator
├── api/
│   └── main.py         # FastAPI REST API
├── ui/
│   └── streamlit_app.py # Streamlit web UI
├── cli.py              # Command-line interface
├── requirements.txt
└── .env.example
```

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment (optional — for AI features)

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

---

## Usage

### Streamlit Web UI (recommended)

```bash
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501 in your browser.

### FastAPI Backend

```bash
uvicorn api.main:app --reload
```

API docs available at http://localhost:8000/docs

#### Example API call

```bash
curl -X POST http://localhost:8000/review \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def foo(x = []):\n    x.append(1)\n    return x",
    "language": "python",
    "include_beginner_explanation": true
  }'
```

### CLI

```bash
# Review a file
python cli.py review --file mycode.py

# Review inline code
python cli.py review --code "for i in range(len(items)): print(items[i])"

# Compare two files
python cli.py compare --file-a v1.py --file-b v2.py

# Output raw JSON
python cli.py review --file mycode.py --json

# Include beginner explanation
python cli.py review --file mycode.py --beginner
```

---

## Features

| Feature | Rule-based | With OpenAI |
|---|---|---|
| Syntax error detection | ✅ | ✅ |
| Unused variable detection | ✅ (Python) | ✅ |
| Naming convention checks | ✅ | ✅ |
| Inefficient loop detection | ✅ | ✅ |
| Mutable default arguments | ✅ (Python) | ✅ |
| Bare except detection | ✅ (Python) | ✅ |
| `var` / `==` JS checks | ✅ | ✅ |
| Refactored code output | Basic | Deep |
| Compare two snippets | ✅ | ✅ |
| Explain like a beginner | Basic | Rich |

---

## Deployment

### Streamlit Cloud

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Set main file to `ui/streamlit_app.py`
4. Add `OPENAI_API_KEY` in Secrets settings

### Render (FastAPI backend)

1. Create a new Web Service on [render.com](https://render.com)
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
4. Add `OPENAI_API_KEY` as an environment variable

---

## Example Output

```json
{
  "language": "python",
  "syntax_errors": [],
  "issues": [
    {
      "category": "logical_error",
      "severity": "error",
      "line": 1,
      "message": "Mutable default argument in function 'foo'.",
      "suggestion": "Use None as default and initialize inside the function body."
    }
  ],
  "summary": "Found: 1 logical error(s).",
  "refactored_code": "def foo(x=None):\n    if x is None:\n        x = []\n    x.append(1)\n    return x"
}
```
