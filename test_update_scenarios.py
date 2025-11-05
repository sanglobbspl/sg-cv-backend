#!/usr/bin/env python3
"""
Test script to verify candidate update functionality works correctly
"""

import requests
import json

# Test configuration
BASE_URL = "http://localhost:5000"
TEST_TOKEN = "test-token-123"

def test_candidate_update():
    """Test updating a candidate with various scenarios"""
    
    # Test 1: Valid update
    print("=== Test 1: Valid candidate update ===")
    candidate_id = "CAND_CF03837D"
    update_data = {
        "name": "John Doe Updated",
        "email": "john.updated@example.com",
        "phone": "+1234567890",
        "status": "interview_scheduled",
        "notes": "Updated via API test"
    }
    
    response = requests.put(
        f"{BASE_URL}/api/recruitment/candidates/{candidate_id}",
        json=update_data,
        headers={
            "Authorization": f"Bearer {TEST_TOKEN}",
            "Content-Type": "application/json"
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    print()
    
    # Test 2: Update with invalid candidate ID
    print("=== Test 2: Invalid candidate ID ===")
    invalid_id = "INVALID_ID_123"
    
    response = requests.put(
        f"{BASE_URL}/api/recruitment/candidates/{invalid_id}",
        json={"name": "Test Update"},
        headers={
            "Authorization": f"Bearer {TEST_TOKEN}",
            "Content-Type": "application/json"
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    print()
    
    # Test 3: Update with empty data
    print("=== Test 3: Empty update data ===")
    
    response = requests.put(
        f"{BASE_URL}/api/recruitment/candidates/{candidate_id}",
        json={},
        headers={
            "Authorization": f"Bearer {TEST_TOKEN}",
            "Content-Type": "application/json"
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    print()
    
    # Test 4: Update with malformed JSON
    print("=== Test 4: Malformed request ===")
    
    response = requests.put(
        f"{BASE_URL}/api/recruitment/candidates/{candidate_id}",
        data="invalid json",
        headers={
            "Authorization": f"Bearer {TEST_TOKEN}",
            "Content-Type": "application/json"
        }
    )
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    print()

if __name__ == "__main__":
    print("Testing candidate update functionality...")
    print("=" * 50)
    test_candidate_update()
    print("=" * 50)
    print("Testing completed!")