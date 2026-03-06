import requests
import os
import json
from dotenv import load_dotenv

load_dotenv()

def save_transcript_to_txt(call_id):
    # Define directory and filename
    output_dir = "./transcripts"
    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.join(output_dir, f"transcript_{call_id}.txt")
    
    # --- THE CHECK ---
    if os.path.exists(filename):
        return

    url = f"https://api.vapi.ai/call/{call_id}"
    headers = {"Authorization": f"Bearer {os.getenv('VAPI_API_KEY')}"}
    
    try:
        response = requests.get(url, headers=headers).json()
        messages = response.get('messages', [])
        
        # Only create the file if we actually got a response
        with open(filename, "w") as f:
            f.write(f"VAPI CALL TRANSCRIPT\nID: {call_id}\n")
            f.write("="*30 + "\n\n")
            
            for msg in messages:
                role = msg.get('role')
                # 'bot' is your Tester Agent, 'user' is your Clinic System
                label = "TESTER (Arthur)" if role == "bot" else "CLINIC AI"
                
                if role in ['bot', 'user']:
                    content = msg.get('message', '')
                    f.write(f"{label}: {content}\n\n")
                    
        print(f"✅ Transcript saved to {filename}")
    except Exception as e:
        print(f"❌ Error fetching transcript for {call_id}: {e}")

if __name__ == "__main__":
    # Load the JSON data
    try:
        with open('data.json', 'r') as file:
            data = json.load(file)
    except FileNotFoundError:
        print("❌ Error: 'data.json' not found.")
        exit()

    # Extract only the call_id from each dictionary in the list
    call_ids = [item['call_id'] for item in data]
    
    print(f"📝 Processing {len(call_ids)} call IDs...")
    for CALL_ID in call_ids:
        save_transcript_to_txt(CALL_ID)

    print("\n🏁 All transcripts checked and updated.")