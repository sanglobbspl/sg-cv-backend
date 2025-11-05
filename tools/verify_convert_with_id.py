#!/usr/bin/env python3
import json
import sys
from datetime import date, timedelta

import requests


BASE_URL = "http://127.0.0.1:5001"


def login(email: str, password: str) -> str:
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password})
    if r.status_code != 200:
        raise SystemExit(f"Login failed: {r.status_code} {r.text}")
    d = r.json()
    if not d.get("success"):
        raise SystemExit(f"Login error: {d}")
    return d.get("token")


def main():
    try:
        token = login("admin@company.com", "admin123")
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

        # Fetch approved candidates
        r = requests.get(f"{BASE_URL}/api/candidates/list", params={"status": "approved"}, headers=headers)
        if r.status_code != 200:
            raise SystemExit(f"List candidates failed: {r.status_code} {r.text}")
        data = r.json()
        cand_list = data.get("data") or data.get("candidates") or []
        if not cand_list:
            print("No approved candidates found to convert.")
            sys.exit(0)

        cand = cand_list[0]
        cand_id = cand.get("id") or cand.get("candidate_id")
        if not cand_id:
            raise SystemExit("First candidate has no id/candidate_id field")

        print(f"Using candidate id for conversion: {cand_id}")

        today = date.today()
        payload = {
            "candidate_id": cand_id,
            "department": "Engineering",
            "designation": "Software Engineer",
            "grade": "L2",
            "location": "Remote",
            "date_of_joining": (today + timedelta(days=7)).isoformat(),
            "manager_id": "MGR001",
            "salary": {
                "basic": 50000,
                "hra": 20000,
                "special_allowance": 10000,
                "other_allowances": 5000,
                "deductions_other": 2000,
                "effective_date": today.isoformat()
            },
            "compliance": {
                "pf_applicable": True,
                "esic_applicable": False,
                "pt_state": "KA",
                "pt_month": "Nov"
            }
        }

        resp = requests.post(f"{BASE_URL}/api/recruitment/convert-to-employee", headers=headers, json=payload)
        print("Status:", resp.status_code)
        try:
            print(json.dumps(resp.json(), indent=2))
        except Exception:
            print(resp.text)

    except Exception as e:
        print("ERROR:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()