import requests
import time
import os

def get_complete_analysis(call_id):
    url = f"https://api.vapi.ai/call/{call_id}"
    headers = {"Authorization": f"Bearer {os.getenv('VAPI_API_KEY')}"}
    
    for i in range(5):  # Try 5 times
        response = requests.get(url, headers=headers).json()
        status = response.get('status')
        analysis = response.get('analysis')
        
        if analysis and 'summary' in analysis:
            print("✅ Analysis Complete:")
            print(f"Summary: {analysis.get('summary')}")
            print(f"Success: {analysis.get('successEvaluation')}")
            return
        
        print(f"⏳ Analysis still processing (Attempt {i+1}/5)...")
        time.sleep(5) # Wait 5 seconds between checks

# Use the ID from your logs
get_complete_analysis("019cbf0a-a5e2-7aa7-b517-fa3697a3cb42")