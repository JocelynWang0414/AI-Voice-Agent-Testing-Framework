import requests
import os
import json
from dotenv import load_dotenv

load_dotenv()

# Ensure the directory exists
output_dir = "analysis"
os.makedirs(output_dir, exist_ok=True)

# Load the JSON data
with open('data.json', 'r') as file:
    data = json.load(file)

# Extract call_ids
call_ids = [item['call_id'] for item in data]

for CALL_ID in call_ids:
    file_name = f"analysis_{CALL_ID}.json"
    file_path = os.path.join(output_dir, file_name)

    # --- THE CHECK ---
    if os.path.exists(file_path):
        continue
    
    # Only runs if the file doesn't exist
    # print(f"🛰️ Fetching: {CALL_ID}...")
    
    url = f"https://api.vapi.ai/call/{CALL_ID}"
    headers = {"Authorization": f"Bearer {os.getenv('VAPI_API_KEY')}"}
    
    try:
        response = requests.get(url, headers=headers).json()
        analysis = response.get('analysis', {})

        # Export individual analysis to its own file
        with open(file_path, 'w') as f:
            json.dump(analysis, f, indent=4)
        
        print(f"💾 Saved: {file_path}")
    except Exception as e:
        print(f"❌ Error fetching {CALL_ID}: {e}")

print("\n✅ Process complete.")