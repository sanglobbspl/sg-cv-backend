#!/usr/bin/env python3
"""
Debug script to test token validation
"""
import jwt
import os
from datetime import datetime, timedelta

# Test token generation and validation
def test_token_operations():
    print("=== Token Debug Test ===")
    
    # Use the same secret key as the app
    secret_key = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-this')
    print(f"Secret key: {secret_key}")
    
    # Create a test token
    test_payload = {
        'user_id': 'test_user',
        'email': 'admin@company.com',
        'role': 'admin',
        'name': 'Admin User',
        'exp': datetime.utcnow() + timedelta(hours=24)
    }
    
    # Generate token
    token = jwt.encode(test_payload, secret_key, algorithm='HS256')
    print(f"Generated token: {token[:50]}...")
    
    # Try to decode it
    try:
        decoded = jwt.decode(token, secret_key, algorithms=['HS256'])
        print("✅ Token validation successful!")
        print(f"Decoded payload: {decoded}")
    except jwt.ExpiredSignatureError:
        print("❌ Token has expired")
    except jwt.InvalidTokenError as e:
        print(f"❌ Token is invalid: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")

if __name__ == "__main__":
    test_token_operations()