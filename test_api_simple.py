import requests
import json

# Test the update candidate API
url = "http://localhost:5000/api/recruitment/candidates/CAND_CF03837D"
headers = {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer test-token'  # Simple token for testing
}

# Test data to update
data = {
    'name': 'Updated Test Name',
    'email': 'updated@test.com',
    'status': 'interview_scheduled'
}

print("Making API call to update candidate...")
print(f"URL: {url}")
print(f"Data: {json.dumps(data, indent=2)}")

try:
    response = requests.put(url, json=data, headers=headers)
    print(f"Response Status: {response.status_code}")
    print(f"Response Text: {response.text}")
    
    if response.status_code == 200:
        print("✅ API call successful!")
    else:
        print(f"❌ API call failed with status {response.status_code}")
        
except Exception as e:
    print(f"❌ Error making API call: {e}")