#!/usr/bin/env python3
"""
Test script to verify duplicate validation functionality
"""

from duplicate_validation import validate_new_candidate, get_database_statistics
import pandas as pd
import os

def test_duplicate_email():
    """Test validation with duplicate email"""
    print("🧪 Testing duplicate email validation...")
    
    # Get an existing email from the database
    try:
        df = pd.read_excel('assets/recruitment_candidates.xlsx')
        existing_email = df['email'].iloc[0]
        print(f"Testing with existing email: {existing_email}")
        
        candidate_data = {
            "name": "Test User",
            "email": existing_email,  # This email already exists
            "phone": "9999999999"
        }
        
        result = validate_new_candidate(candidate_data)
        print(f"Validation result: {result}")
        
        if not result['is_valid'] and any('Email' in error for error in result['errors']):
            print("✅ Duplicate email validation working correctly!")
            return True
        else:
            print("❌ Duplicate email validation failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error testing duplicate email: {e}")
        return False

def test_duplicate_phone():
    """Test validation with duplicate phone"""
    print("\n🧪 Testing duplicate phone validation...")
    
    try:
        df = pd.read_excel('assets/recruitment_candidates.xlsx')
        existing_phone = str(df['phone'].iloc[0])
        print(f"Testing with existing phone: {existing_phone}")
        
        candidate_data = {
            "name": "Test User Phone",
            "email": "test_phone_user@example.com",
            "phone": existing_phone  # This phone already exists
        }
        
        result = validate_new_candidate(candidate_data)
        print(f"Validation result: {result}")
        
        if not result['is_valid'] and any('Phone' in error for error in result['errors']):
            print("✅ Duplicate phone validation working correctly!")
            return True
        else:
            print("❌ Duplicate phone validation failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error testing duplicate phone: {e}")
        return False

def test_valid_candidate():
    """Test validation with valid candidate (should pass)"""
    print("\n🧪 Testing valid candidate validation...")
    
    candidate_data = {
        "name": "Valid Test User",
        "email": "valid_test_user_unique@example.com",
        "phone": "8888888888"
    }
    
    try:
        result = validate_new_candidate(candidate_data)
        print(f"Validation result: {result}")
        
        if result['is_valid'] and len(result['errors']) == 0:
            print("✅ Valid candidate validation working correctly!")
            return True
        else:
            print("❌ Valid candidate validation failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error testing valid candidate: {e}")
        return False

def test_exclude_id_functionality():
    """Test validation with exclude_id (for updates)"""
    print("\n🧪 Testing exclude_id functionality for updates...")
    
    try:
        df = pd.read_excel('assets/recruitment_candidates.xlsx')
        existing_email = df['email'].iloc[0]
        existing_candidate_id = df['candidate_id'].iloc[0]
        print(f"Testing update for candidate {existing_candidate_id} with email: {existing_email}")
        
        candidate_data = {
            "name": "Updated Test User",
            "email": existing_email,  # Same email as existing
            "phone": "9999999999"
        }
        
        # Test without exclude_id (should fail)
        result_without_exclude = validate_new_candidate(candidate_data)
        print(f"Validation without exclude_id: {result_without_exclude}")
        
        # Test with exclude_id (should pass)
        result_with_exclude = validate_new_candidate(candidate_data, exclude_id=existing_candidate_id)
        print(f"Validation with exclude_id: {result_with_exclude}")
        
        if (not result_without_exclude['is_valid'] and 
            result_with_exclude['is_valid']):
            print("✅ Exclude_id functionality working correctly!")
            return True
        else:
            print("❌ Exclude_id functionality failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error testing exclude_id functionality: {e}")
        return False

def show_database_stats():
    """Show current database statistics"""
    print("\n📊 Current Database Statistics:")
    try:
        stats = get_database_statistics()
        for key, value in stats.items():
            print(f"  {key}: {value}")
    except Exception as e:
        print(f"❌ Error getting database stats: {e}")

if __name__ == "__main__":
    print("🚀 Starting Duplicate Validation Tests")
    print("=" * 50)
    
    # Show database stats first
    show_database_stats()
    
    # Test duplicate email
    email_test = test_duplicate_email()
    
    # Test duplicate phone  
    phone_test = test_duplicate_phone()
    
    # Test valid candidate
    valid_test = test_valid_candidate()
    
    # Test exclude_id functionality
    exclude_test = test_exclude_id_functionality()
    
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    print(f"Duplicate Email Test: {'✅ PASS' if email_test else '❌ FAIL'}")
    print(f"Duplicate Phone Test: {'✅ PASS' if phone_test else '❌ FAIL'}")
    print(f"Valid Candidate Test: {'✅ PASS' if valid_test else '❌ FAIL'}")
    print(f"Exclude ID Test: {'✅ PASS' if exclude_test else '❌ FAIL'}")
    
    if email_test and phone_test and valid_test and exclude_test:
        print("\n🎉 All duplicate validation tests passed!")
    else:
        print("\n⚠️  Some tests failed. Please check the implementation.")