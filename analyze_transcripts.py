"""
VAPI Call Transcript Quality Analyzer — Batch Edition
Processes all .txt transcripts in a folder and writes analysis reports
to a sibling folder called LLM_analysis/.

Usage:
    python analyze_transcripts.py                         # scans ./transcripts/
    python analyze_transcripts.py /path/to/transcripts   # custom folder
    python analyze_transcripts.py file1.txt file2.txt    # specific files

Requirements:
    pip install openai
    export OPENROUTER_API_KEY="your_key_here"
"""

import sys
import os
import glob
import time
import json
from datetime import datetime
from pathlib import Path
from openai import OpenAI

# ── CONFIG ───────────────────────────────────────────────────────────────────
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "<OPENROUTER_API_KEY>")
MODEL = "stepfun/step-3.5-flash:free"
OUTPUT_FOLDER = "LLM_analysis"
RETRY_DELAY = 5      # seconds between retries on rate-limit
MAX_RETRIES = 3

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# ── PROMPTS ───────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are an expert QA analyst for AI-powered medical clinic phone systems.
Your job is to carefully review call transcripts and identify quality issues in the clinic AI's performance.

Evaluate across these 10 dimensions:
1. Greeting & Identity        – Correct greeting? Caller misidentified?
2. Verification Flow          – Smooth and efficient? Unnecessary repetition?
3. Task Completion            – Request fulfilled or correctly escalated?
4. Repetition / Looping       – AI stuck repeating the same lines?
5. Empathy & Tone             – Appropriately warm without being robotic?
6. Medical Safety             – No medical advice given? Urgent situations handled?
7. Escalation Handling        – Transfer offered at the right moment?
8. Speech / Technical Glitches– Cut-off responses, garbled text, VAPI artifacts?
9. Policy Compliance          – AI stayed within allowed actions?
10. Overall Patient Experience – How would a real patient feel?

Return your report in this EXACT structure:

## Call Summary
(2–3 sentences describing the call purpose and outcome)

## Quality Issues
For each issue:
- **Category**: <dimension name>
- **Severity**: Critical | High | Medium | Low
- **Description**: <what went wrong>
- **Evidence**: <direct quote or line reference from transcript>

## Positive Highlights
(bullet list of things the AI did well)

## Overall Quality Score
Score: X/10
Rationale: (one sentence)

## Recommended Improvements
(numbered list, most impactful first)
"""

FOLLOWUP_PROMPT = """Based on your analysis, please add:

## Priority Actions (Top 3)
The 3 highest-impact fixes the dev team should tackle first, with specific reasoning.

## Systemic Patterns
Any issues that suggest a systemic/architectural problem rather than a one-off mistake.

## Executive Summary
One sentence suitable for a QA dashboard card.
"""


# ── HELPERS ──────────────────────────────────────────────────────────────────
def extract_transcript_id(content: str, fallback: str) -> str:
    for line in content.splitlines()[:6]:
        if line.strip().startswith("ID:"):
            return line.replace("ID:", "").strip()
    return fallback


def call_api_with_retry(messages, retries=MAX_RETRIES):
    for attempt in range(1, retries + 1):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                extra_body={"reasoning": {"enabled": True}},
            )
            return response.choices[0].message
        except Exception as e:
            print(f"  ⚠️  API error (attempt {attempt}/{retries}): {e}")
            if attempt < retries:
                time.sleep(RETRY_DELAY * attempt)
    raise RuntimeError(f"API failed after {retries} attempts")


# ── CORE ANALYZER ─────────────────────────────────────────────────────────────
def analyze_transcript(transcript_text: str, transcript_id: str) -> dict:
    """Two-pass reasoning analysis. Returns dict with both outputs."""

    # Pass 1 — deep quality analysis
    msg1 = call_api_with_retry([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": f"Analyze this transcript:\n\n{transcript_text}"},
    ])

    # Pass 2 — priority actions + executive summary (continues from Pass 1)
    msg2 = call_api_with_retry([
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": f"Analyze this transcript:\n\n{transcript_text}"},
        {
            "role": "assistant",
            "content": msg1.content,
            "reasoning_details": msg1.reasoning_details,   # preserve unmodified
        },
        {"role": "user", "content": FOLLOWUP_PROMPT},
    ])

    return {
        "transcript_id":          transcript_id,
        "initial_analysis":       msg1.content,
        "followup_recommendations": msg2.content,
    }


# ── FILE I/O ──────────────────────────────────────────────────────────────────
def load_transcript(path: str) -> tuple:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    tid = extract_transcript_id(content, Path(path).stem)
    return content, tid


def save_report(result: dict, output_dir: Path, source_filename: str):
    """Write a clean Markdown report for one transcript."""
    safe_name = Path(source_filename).stem
    out_path = output_dir / f"{safe_name}_analysis.md"

    report = f"""# QA Analysis Report
**Transcript ID:** {result['transcript_id']}  
**Source File:** {source_filename}  
**Analyzed:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Model:** {MODEL}

---

{result['initial_analysis']}

---

{result['followup_recommendations']}
"""
    out_path.write_text(report, encoding="utf-8")
    return out_path


def save_summary_index(results_log: list, output_dir: Path):
    """Write a summary index of all processed transcripts."""
    index_path = output_dir / "_SUMMARY_INDEX.md"
    lines = [
        "# Batch Analysis Summary\n",
        f"**Run date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ",
        f"**Total transcripts:** {len(results_log)}  ",
        f"**Model:** {MODEL}\n",
        "---\n",
        "| # | File | Transcript ID | Status |",
        "|---|------|--------------|--------|",
    ]
    for i, entry in enumerate(results_log, 1):
        status = "✅ Done" if entry["success"] else f"❌ {entry.get('error','Failed')}"
        lines.append(f"| {i} | {entry['file']} | {entry['transcript_id']} | {status} |")

    index_path.write_text("\n".join(lines), encoding="utf-8")
    return index_path


# ── BATCH RUNNER ──────────────────────────────────────────────────────────────
def collect_files(args: list) -> list:
    """Return list of .txt file paths from CLI args (files, folders, or default)."""
    files = []
    if not args:
        # Default: look for ./transcripts/ folder
        default = Path("transcripts")
        if default.is_dir():
            files = sorted(default.glob("*.txt"))
        else:
            print("No arguments given and no ./transcripts/ folder found.")
            print("Usage: python analyze_transcripts.py /path/to/transcripts")
            sys.exit(1)
    else:
        for arg in args:
            p = Path(arg)
            if p.is_dir():
                files.extend(sorted(p.glob("*.txt")))
            elif p.is_file() and p.suffix == ".txt":
                files.append(p)
            else:
                print(f"  Skipping unrecognized argument: {arg}")
    return [str(f) for f in files]


def run_batch(file_paths: list):
    output_dir = Path(OUTPUT_FOLDER)
    output_dir.mkdir(parents=True, exist_ok=True)

    total = len(file_paths)
    print(f"\n{'='*60}")
    print(f"  VAPI Transcript Quality Analyzer — Batch Mode")
    print(f"  Transcripts : {total}")
    print(f"  Output dir  : {output_dir.resolve()}")
    print(f"  Model       : {MODEL}")
    print(f"{'='*60}\n")

    results_log = []

    for idx, path in enumerate(file_paths, 1):
        filename = Path(path).name
        print(f"[{idx}/{total}] Processing: {filename}")

        try:
            transcript_text, transcript_id = load_transcript(path)
            print(f"  → Transcript ID: {transcript_id}")

            result = analyze_transcript(transcript_text, transcript_id)
            out_path = save_report(result, output_dir, filename)

            print(f"  ✅ Saved: {out_path.name}")
            results_log.append({
                "file": filename,
                "transcript_id": transcript_id,
                "success": True,
                "output": str(out_path),
            })

        except Exception as e:
            print(f"  ❌ Failed: {e}")
            results_log.append({
                "file": filename,
                "transcript_id": Path(path).stem,
                "success": False,
                "error": str(e),
            })

        # Brief pause to be kind to rate limits
        if idx < total:
            time.sleep(2)

    # Write summary index
    index_path = save_summary_index(results_log, output_dir)
    print(f"\n{'='*60}")
    print(f"  Batch complete! {sum(r['success'] for r in results_log)}/{total} succeeded.")
    print(f"  Summary index : {index_path.resolve()}")
    print(f"  Reports saved : {output_dir.resolve()}/")
    print(f"{'='*60}\n")

    return results_log


# ── ENTRY POINT ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    file_paths = collect_files(sys.argv[1:])
    if not file_paths:
        print("No .txt files found. Exiting.")
        sys.exit(1)
    run_batch(file_paths)