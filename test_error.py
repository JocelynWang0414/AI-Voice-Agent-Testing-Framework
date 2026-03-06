import requests
import os
from dotenv import load_dotenv

load_dotenv()

CALL_ID = "019cbf41-579f-7776-9f5a-22e1a95cdc12" # The ID from your last run
url = f"https://api.vapi.ai/call/{CALL_ID}"
headers = {"Authorization": f"Bearer {os.getenv('VAPI_API_KEY')}"}

response = requests.get(url, headers=headers).json()

print(f"Status: {response.get('status')}")
print(f"Ended Reason: {response.get('endedReason')}") # THIS IS THE KEY FIELD
print(f"Messages: {response.get('messages', [])}") # Check for any 'error' type messages