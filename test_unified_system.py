#!/usr/bin/env python3
"""
Test script to verify the unified candidate management system
"""

import pandas as pd
from merge_candidate_data import UnifiedCandidateManager
from datetime import datetime

def test_unified_system():
    """Test the unified candidate management system"""
    print("=== TESTING UNIFIED CANDIDATE SYSTEM ===\n")
    
    # Initialize manager
    manager = UnifiedCandidateManager()
    
    # Check current state
    print("1. Current Database State:")
    import os
    if os.path.exists(manager.unified_file):
        df = pd.read_excel(manager.unified_file)
        print(f"   Total candidates: {len(df)}")
        print(f"   Data sources: {df['data_source'].value_counts().to_dict()}")
    else:
        print("   No unified database found")
    
    # Test adding a new candidate
    print("\n2. Testing New Candidate Addition:")
    test_candidate = {
        'name': 'Test User',
        'email': 'test.user@example.com',
        'phone': '+91 9876543210',
        'skills': 'Python, Flask, React, Testing',
        'total_experience': '3',
        'current_designation': 'Software Developer',
        'current_location': 'Mumbai',
        'cv_file_path': 'uploads/test_user_resume.pdf',
        'data_source': 'Application Form',
        'status': 'Applied',
        'source': 'Web Application'
    }
    
    # Add the test candidate
    success = manager.add_new_candidate(test_candidate)
    
    if success:
        print("   ✅ Test candidate added successfully!")
        
        # Verify the addition
        df_after = pd.read_excel(manager.unified_file)
        new_count = len(df_after)
        print(f"   📊 Database now contains: {new_count} candidates")
        
        # Find the new candidate
        new_candidate = df_after[df_after['email'] == test_candidate['email']]
        if not new_candidate.empty:
            print(f"   🆔 New candidate ID: {new_candidate.iloc[0]['candidate_id']}")
            print(f"   📧 Email: {new_candidate.iloc[0]['email']}")
            print(f"   📱 Phone: {new_candidate.iloc[0]['phone']}")
        
    else:
        print("   ❌ Failed to add test candidate")
    
    # Test duplicate detection
    print("\n3. Testing Duplicate Detection:")
    duplicate_result = manager.add_new_candidate(test_candidate)
    if not duplicate_result:
        print("   ✅ Duplicate detection working correctly!")
    else:
        print("   ❌ Duplicate detection failed!")
    
    print("\n=== TEST COMPLETED ===")

if __name__ == "__main__":
    test_unified_system()