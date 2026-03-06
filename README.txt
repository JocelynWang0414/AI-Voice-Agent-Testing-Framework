How to setup:

1. Create .env to set up APIs, Vapi phone number ID, 
VAPI_API_KEY=
VAPI_PHONE_NUMBER_ID=
TARGET_PHONE_NUMBER=+18054398008

2. Run the command (x means let the agent use system prompt file prompts/prompt_x.txt)
python test_agent.py x

3. Run the two commands to get all analysis and transcripts stored in folders transcripts/ and analysis/
python export_analysis.py
python export_transcript.py

P.S. This analysis is automated by Vapi.

4. Run dedicated AI Transcript Analysis
export OPENROUTER_API_KEY="your_key_here"
python analyze_transcripts.py ./transcripts
