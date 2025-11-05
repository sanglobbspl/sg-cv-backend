#!/usr/bin/env python3
"""
Comprehensive test script to verify the complete login flow
"""

import requests
import json

def test_complete_login_flow():
    base_url = "http://127.0.0.1:5000"
    
    print("Testing Complete Login Flow")
    print("=" * 50)
    
    # Step 1: Test login
    print("\n1. Testing Login...")
    login_url = f"{base_url}/api/auth/login"
    login_data = {
        "email": "admin@company.com",
        "password": "admin123"
    }
    
    try:
        login_response = requests.post(login_url, json=login_data)
        print(f"Login Status Code: {login_response.status_code}")
        
        if login_response.status_code == 200:
            login_result = login_response.json()
            print(f"✅ Login Success: {login_result.get('success')}")
            print(f"User: {login_result.get('user', {}).get('name')} ({login_result.get('user', {}).get('role')})")
            
            # Extract token for subsequent requests
            token = login_result.get('token')
            if token:
                print(f"✅ JWT Token received (length: {len(token)})")
                
                # Step 2: Test dashboard access with token
                print("\n2. Testing Dashboard Access...")
                dashboard_url = f"{base_url}/api/dashboard"
                headers = {
                    'Authorization': f'Bearer {token}',
                    'Content-Type': 'application/json'
                }
                
                dashboard_response = requests.get(dashboard_url, headers=headers)
                print(f"Dashboard Status Code: {dashboard_response.status_code}")
                
                if dashboard_response.status_code == 200:
                    dashboard_result = dashboard_response.json()
                    print(f"✅ Dashboard Success: {dashboard_result.get('success')}")
                    
                    data = dashboard_result.get('data', {})
                    print(f"Total Candidates: {data.get('total_candidates', 0)}")
                    print(f"Status Distribution: {data.get('status_distribution', {})}")
                    print(f"Active Candidates: {data.get('metrics', {}).get('active_candidates', 0)}")
                    
                else:
                    dashboard_result = dashboard_response.json()
                    print(f"❌ Dashboard Failed: {dashboard_result.get('error')}")
                
                # Step 3: Test protected endpoint without token
                print("\n3. Testing Protected Endpoint Without Token...")
                no_token_response = requests.get(dashboard_url)
                print(f"No Token Status Code: {no_token_response.status_code}")
                
                if no_token_response.status_code == 401:
                    print("✅ Correctly rejected request without token")
                else:
                    print("❌ Should have rejected request without token")
                
                # Step 4: Test with invalid token
                print("\n4. Testing With Invalid Token...")
                invalid_headers = {
                    'Authorization': 'Bearer invalid_token_here',
                    'Content-Type': 'application/json'
                }
                
                invalid_response = requests.get(dashboard_url, headers=invalid_headers)
                print(f"Invalid Token Status Code: {invalid_response.status_code}")
                
                if invalid_response.status_code == 401:
                    print("✅ Correctly rejected invalid token")
                else:
                    print("❌ Should have rejected invalid token")
                    
            else:
                print("❌ No token received in login response")
        else:
            login_result = login_response.json()
            print(f"❌ Login Failed: {login_result.get('error')}")
            
    except Exception as e:
        print(f"❌ Test Error: {e}")
    
    print("\n" + "=" * 50)
    print("Login flow test completed!")

def test_all_user_roles():
    print("\n\nTesting All User Roles")
    print("=" * 50)
    
    base_url = "http://127.0.0.1:5000"
    login_url = f"{base_url}/api/auth/login"
    dashboard_url = f"{base_url}/api/dashboard"
    
    test_users = [
        {"email": "admin@company.com", "password": "admin123", "expected_role": "admin"},
        {"email": "hr@company.com", "password": "hr123", "expected_role": "hr"},
        {"email": "manager@company.com", "password": "mgr123", "expected_role": "manager"},
        {"email": "director@company.com", "password": "dir123", "expected_role": "director"}
    ]
    
    for user in test_users:
        print(f"\nTesting {user['email']}...")
        
        try:
            # Login
            login_response = requests.post(login_url, json={
                "email": user["email"],
                "password": user["password"]
            })
            
            if login_response.status_code == 200:
                login_result = login_response.json()
                token = login_result.get('token')
                role = login_result.get('user', {}).get('role')
                
                print(f"✅ Login successful - Role: {role}")
                
                # Test dashboard access
                headers = {'Authorization': f'Bearer {token}'}
                dashboard_response = requests.get(dashboard_url, headers=headers)
                
                if dashboard_response.status_code == 200:
                    print(f"✅ Dashboard access successful")
                else:
                    print(f"❌ Dashboard access failed: {dashboard_response.status_code}")
            else:
                print(f"❌ Login failed: {login_response.status_code}")
                
        except Exception as e:
            print(f"❌ Error testing {user['email']}: {e}")

if __name__ == "__main__":
    test_complete_login_flow()
    test_all_user_roles()