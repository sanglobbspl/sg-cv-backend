#!/usr/bin/env python3
"""
Test script to verify login functionality with default credentials
"""

import requests
import json

# Test login endpoint
def test_login():
    url = "http://127.0.0.1:5001/api/auth/login"
    
    # Test cases with default credentials
    test_cases = [
        {"email": "admin@company.com", "password": "admin123", "expected_role": "admin"},
        {"email": "hr@company.com", "password": "hr123", "expected_role": "hr"},
        {"email": "manager@company.com", "password": "mgr123", "expected_role": "manager"},
        {"email": "director@company.com", "password": "dir123", "expected_role": "director"},
        {"email": "invalid@company.com", "password": "wrong", "expected_role": None}  # Should fail
    ]
    
    print("Testing login endpoint...")
    print("=" * 50)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test_case['email']}")
        
        try:
            response = requests.post(url, json={
                "email": test_case["email"],
                "password": test_case["password"]
            })
            
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Success: {data.get('success')}")
                print(f"User Role: {data.get('user', {}).get('role')}")
                print(f"User Name: {data.get('user', {}).get('name')}")
                print(f"Token Present: {'token' in data}")
                
                if test_case["expected_role"]:
                    if data.get('user', {}).get('role') == test_case["expected_role"]:
                        print("✅ PASS - Correct role returned")
                    else:
                        print("❌ FAIL - Wrong role returned")
                else:
                    print("❌ UNEXPECTED SUCCESS - Should have failed")
            else:
                data = response.json()
                print(f"Error: {data.get('error')}")
                if test_case["expected_role"] is None:
                    print("✅ PASS - Correctly rejected invalid credentials")
                else:
                    print("❌ FAIL - Valid credentials rejected")
                    
        except Exception as e:
            print(f"❌ ERROR: {e}")
    
    print("\n" + "=" * 50)
    print("Login endpoint test completed!")

if __name__ == "__main__":
    test_login()