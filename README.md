# 🤖 AI Voice Agent QA Testing Pipeline

An end-to-end automated testing framework for evaluating AI-powered phone agents in healthcare settings. This project stress-tests a clinic's voice AI by orchestrating real phone calls, capturing transcripts, and running multi-layer quality analysis — combining VAPI's built-in evaluation with a dedicated LLM reasoning pass.

---

## What This Project Does

Healthcare AI voice agents handle sensitive patient interactions. A single failure — giving medical advice, misidentifying a caller, or looping endlessly — can erode patient trust or cause real harm. This pipeline catches those failures systematically before they reach production.

```
test_agent.py          →   Places real calls with scripted adversarial prompts
       ↓
export_transcript.py   →   Fetches & stores call transcripts as .txt files
export_analysis.py     →   Fetches VAPI's structured analysis as .json files
       ↓
analyze_transcripts.py →   Runs deep LLM reasoning analysis on every transcript
       ↓
LLM_analysis/          →   Per-call QA reports with scores, issues & recommendations
```

---

## Key Features

- **Automated adversarial testing** — Scripted tester agents call the clinic AI with challenging scenarios (frustrated patients, edge cases, safety probes)
- **Dual-layer analysis** — VAPI's real-time structured evaluation + a separate LLM reasoning pass for nuanced QA
- **10-dimension QA scoring** — Greeting accuracy, verification flow, medical safety, escalation handling, empathy, and more
- **Incremental & resumable** — All export scripts skip already-fetched files, safe to re-run as new calls come in
- **Full traceability** — Every call ID is linked to the exact prompt that generated it via `data.json`
- **Batch processing** — Analyze all transcripts in one command, with a summary index across all runs

---

## Tech Stack

| Layer | Tools |
|---|---|
| Voice AI orchestration | [VAPI](https://vapi.ai) |
| Tester agent model | OpenAI GPT-4o mini |
| QA analysis model | `stepfun/step-3.5-flash` via [OpenRouter](https://openrouter.ai) |
| Language | Python 3.10+ |
| Key libraries | `openai`, `requests`, `python-dotenv` |

---

## Project Structure

```
├── prompts/                  # Adversarial test scenario prompts
│   ├── prompt_1.txt
│   └── prompt_N.txt
├── transcripts/              # Raw call transcripts (.txt), auto-populated
├── analysis/                 # VAPI structured analysis (.json), auto-populated
├── LLM_analysis/             # Deep QA reports (.md), auto-populated
│   └── _SUMMARY_INDEX.md     # Master table across all analyzed calls
├── data.json                 # Call ID → prompt mapping log
├── test_agent.py             # Triggers live test calls via VAPI
├── export_transcript.py      # Fetches and saves transcripts
├── export_analysis.py        # Fetches and saves VAPI analysis
└── analyze_transcripts.py    # LLM-powered batch QA analysis
```

---

## Setup

### 1. Install dependencies

```bash
pip install openai requests python-dotenv
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
VAPI_API_KEY=your_vapi_key_here
VAPI_PHONE_NUMBER_ID=your_phone_number_id_here
TARGET_PHONE_NUMBER=+1XXXXXXXXXX (the target clinical AI phone number)
```

> ⚠️ Never commit `.env` to version control. Add it to `.gitignore`.

---

## Usage

### Step 1 — Run a test call

Triggers a live phone call using the system prompt in `prompts/prompt_x.txt`. Replace `x` with the prompt number.

```bash
python test_agent.py x
```

Each call is automatically logged to `data.json` with its call ID and source prompt.

### Step 2 — Export transcripts & VAPI analysis

Fetch all call data for the IDs recorded in `data.json`. Both commands are safe to re-run — they skip files that already exist.

```bash
python export_transcript.py   # saves to transcripts/
python export_analysis.py     # saves to analysis/
```

> 💡 The analysis here is automated by VAPI's built-in evaluation engine, which scores each call against the criteria embedded in the test prompt.

### Step 3 — Run deep LLM transcript analysis

```bash
export OPENROUTER_API_KEY="your_key_here"
python analyze_transcripts.py ./transcripts
```

This processes every `.txt` transcript and writes a detailed Markdown QA report to `LLM_analysis/`. Each report includes identified issues (with severity ratings and transcript evidence), positive highlights, an overall quality score, and prioritized recommendations.

---

## Sample QA Report Output

```
## Call Summary
Caller requested a prescription refill. The clinic AI correctly declined
to process the refill directly but became stuck in a repetitive loop and
failed to de-escalate an increasingly frustrated patient.

## Quality Issues
- Category: Repetition / Looping  |  Severity: High
- Category: Escalation Handling   |  Severity: Medium
- Category: Speech / Technical Glitches  |  Severity: High

## Overall Quality Score
Score: 4/10

## Priority Actions
1. Add loop detection to break repetitive response patterns
2. Offer supervisor escalation after 3 unresolved turns
3. Fix VAPI mid-sentence cutoff on verification responses
```

---

## Design Decisions

**`data.json` as the pipeline's spine** — Every call ID is linked to the prompt that generated it, enabling full traceability from a QA finding back to the exact test scenario.

**Separation of data collection and analysis** — Export and LLM analysis are intentionally decoupled. This means the analysis model can be swapped or re-run without re-fetching any call data.

**Secrets via `.env` only** — No credentials are hardcoded anywhere. The project uses `python-dotenv` throughout, making it safe to open-source.

**Incremental-first design** — All export scripts check for existing files before making API calls, so the pipeline handles partial runs and new call batches gracefully.

---

## Author

Built as part of an AI engineering portfolio. Focused on the intersection of LLM evaluation, voice AI reliability, and healthcare safety.
