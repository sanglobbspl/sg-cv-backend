import requests
import json

BASE_URL = "http://127.0.0.1:5001"

def login(email="admin@company.com", password="admin123"):
    resp = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password})
    print(f"Login status: {resp.status_code}")
    if resp.status_code != 200:
        print(resp.text)
        return None
    data = resp.json()
    if not data.get("success"):
        print(data)
        return None
    return data.get("token")

def convert_candidate(token, candidate_id):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "candidate_id": candidate_id,
        "department": "Engineering",
        "designation": "Software Engineer",
        "grade": "L2",
        "location": "Remote",
        "date_of_joining": "2025-11-01",
        "manager_id": "MGR001",
        "salary": {
            "basic": 50000,
            "hra": 20000,
            "special_allowance": 10000,
            "other_allowances": 5000,
            "deductions_other": 2000,
            "effective_date": "2025-11-01"
        },
        "compliance": {
            "pf_applicable": True,
            "esic_applicable": False,
            "pt_state": "KA",
            "pt_month": "Nov"
        }
    }
    resp = requests.post(f"{BASE_URL}/api/recruitment/convert-to-employee", headers=headers, json=payload)
    print(f"Convert status: {resp.status_code}")
    try:
        print("Response JSON:", json.dumps(resp.json(), indent=2))
    except Exception:
        print("Response Text:", resp.text)

if __name__ == "__main__":
    token = login()
    if not token:
        raise SystemExit(1)
    # Use a known candidate ID from tests
    convert_candidate(token, "CAND_CF03837D")