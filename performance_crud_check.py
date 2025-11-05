import requests
import json
import sys

BASE_URL = "http://127.0.0.1:5001"


def login(email, password):
    url = f"{BASE_URL}/api/auth/login"
    try:
        resp = requests.post(url, json={"email": email, "password": password})
        if resp.status_code != 200:
            return None, f"Login failed {resp.status_code}: {resp.text}"
        data = resp.json()
        return data.get("token"), None
    except Exception as e:
        return None, f"Login exception: {e}"


def auth_headers(token):
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def get_employees(hr_token):
    url = f"{BASE_URL}/api/hr/employees"
    resp = requests.get(url, headers=auth_headers(hr_token))
    if resp.status_code != 200:
        raise RuntimeError(f"Employees GET failed {resp.status_code}: {resp.text}")
    js = resp.json()
    return js.get("data") or js.get("employees") or []


def create_evaluation(hr_token, employee_id):
    url = f"{BASE_URL}/api/hr/performance"
    payload = {
        "employee_id": employee_id,
        "period": "2025-10",
        "period_type": "monthly",
        "kpi_score": 8.5,
        "goals_achieved": 7.2,
        "behavior_rating": 8.0,
        # Let backend compute overall if needed
        "manager_email": "manager@company.com",
        "comments": "CRUD test create",
        "manager_comments": "",
        "hr_comments": "",
        "final_approver_comments": "",
        "key_points": [
            {"title": "Project Delivery", "detail": "Delivered sprint on time"},
            {"title": "Teamwork", "detail": "Supported peers effectively"},
        ],
    }
    resp = requests.post(url, headers=auth_headers(hr_token), json=payload)
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"Create failed {resp.status_code}: {resp.text}")
    js = resp.json()
    data = js.get("data", {})
    return data.get("evaluation_id"), data


def list_evaluations(hr_token, employee_id=None):
    url = f"{BASE_URL}/api/hr/performance"
    params = {"employee_id": employee_id} if employee_id else None
    resp = requests.get(url, headers=auth_headers(hr_token), params=params)
    if resp.status_code != 200:
        raise RuntimeError(f"List failed {resp.status_code}: {resp.text}")
    return resp.json()


def history(hr_token, employee_id):
    url = f"{BASE_URL}/api/hr/performance/history/{employee_id}"
    resp = requests.get(url, headers=auth_headers(hr_token))
    if resp.status_code != 200:
        raise RuntimeError(f"History failed {resp.status_code}: {resp.text}")
    return resp.json()


def update_evaluation(hr_token, evaluation_id):
    url = f"{BASE_URL}/api/hr/performance/{evaluation_id}"
    payload = {
        "comments": "CRUD test update",
        "hr_comments": "Reviewed in automated test",
    }
    resp = requests.put(url, headers=auth_headers(hr_token), json=payload)
    if resp.status_code != 200:
        raise RuntimeError(f"Update failed {resp.status_code}: {resp.text}")
    return resp.json()


def workflow(token, evaluation_id, role, op):
    url = f"{BASE_URL}/api/hr/performance/{evaluation_id}/workflow"
    payload = {"role": role, "op": op}
    resp = requests.patch(url, headers=auth_headers(token), json=payload)
    if resp.status_code != 200:
        raise RuntimeError(f"Workflow {role}:{op} failed {resp.status_code}: {resp.text}")
    return resp.json()


def delete_evaluation(hr_token, evaluation_id):
    url = f"{BASE_URL}/api/hr/performance/{evaluation_id}"
    resp = requests.delete(url, headers=auth_headers(hr_token))
    if resp.status_code != 200:
        raise RuntimeError(f"Delete failed {resp.status_code}: {resp.text}")
    return resp.json()


def employee_visible(employee_token):
    # Employees call list without employee_id; backend filters by email and visible_to_employee
    url = f"{BASE_URL}/api/hr/performance"
    resp = requests.get(url, headers=auth_headers(employee_token))
    if resp.status_code != 200:
        raise RuntimeError(f"Employee list failed {resp.status_code}: {resp.text}")
    return resp.json()


def main():
    results = {"ok": True, "steps": []}
    try:
        # Logins
        hr_token, err = login("hr@company.com", "hr123")
        if err: raise RuntimeError(err)
        mgr_token, err = login("manager@company.com", "mgr123")
        if err: raise RuntimeError(err)
        dir_token, err = login("director@company.com", "dir123")
        if err: raise RuntimeError(err)
        emp_token, err = login("employee@company.com", "emp123")
        if err:
            # Some setups may not have an employee user; mark as warning
            emp_token = None
            results["steps"].append({"step": "login_employee", "warning": err})
        results["steps"].append({"step": "login", "hr": bool(hr_token), "manager": bool(mgr_token), "director": bool(dir_token), "employee": bool(emp_token)})

        # Employees
        employees = get_employees(hr_token)
        if not employees:
            raise RuntimeError("No employees found")
        employee_id = employees[0].get("employee_id") or employees[0].get("id")
        results["steps"].append({"step": "employees", "count": len(employees), "employee_id": employee_id})

        # Create
        eval_id, created = create_evaluation(hr_token, employee_id)
        results["steps"].append({"step": "create", "evaluation_id": eval_id})

        # Read list + history
        lst = list_evaluations(hr_token, employee_id)
        hist = history(hr_token, employee_id)
        results["steps"].append({"step": "read", "list_count": lst.get("count", 0), "history_count": hist.get("count", 0)})

        # Update
        upd = update_evaluation(hr_token, eval_id)
        results["steps"].append({"step": "update", "ok": True})

        # Workflow
        workflow(mgr_token, eval_id, "manager", "review")
        workflow(mgr_token, eval_id, "manager", "approve")
        workflow(hr_token, eval_id, "hr", "review")
        workflow(hr_token, eval_id, "hr", "approve")
        workflow(dir_token, eval_id, "director", "approve")
        workflow(dir_token, eval_id, "director", "send_to_employee")
        results["steps"].append({"step": "workflow", "published": True})

        # Employee visibility
        if emp_token:
            emp_list = employee_visible(emp_token)
            results["steps"].append({"step": "employee_read", "count": emp_list.get("count", 0)})
        else:
            results["steps"].append({"step": "employee_read", "skipped": True})

        # Delete
        del_res = delete_evaluation(hr_token, eval_id)
        results["steps"].append({"step": "delete", "ok": True})

    except Exception as e:
        results["ok"] = False
        results["error"] = str(e)

    print(json.dumps(results, indent=2))
    return 0 if results.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())