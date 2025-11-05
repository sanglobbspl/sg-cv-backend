"""
Demonstration: How the Candidate Form Saves to unified_candidates.xlsx

This script shows the flow when a user submits the candidate form:
1. Form data is received by the /api/candidates endpoint
2. The save_candidate_to_excel() function is called
3. UnifiedCandidateManager.add_new_candidate() saves to unified_candidates.xlsx
"""

from merge_candidate_data import UnifiedCandidateManager
import pandas as pd
import os

def demonstrate_candidate_form_flow():
    print("=== CANDIDATE FORM TO UNIFIED_CANDIDATES.XLSX DEMO ===\n")
    
    # Show current database state
    print("1. Current Database State:")
    if os.path.exists('assets/unified_candidates.xlsx'):
        df = pd.read_excel('assets/unified_candidates.xlsx')
        print(f"   📊 Total candidates: {len(df)}")
        print(f"   📁 Data sources: {df['data_source'].value_counts().to_dict()}")
    else:
        print("   ❌ No unified database found")
        return
    
    # Simulate candidate form submission
    print("\n2. Simulating Candidate Form Submission:")
    print("   📝 Form Data:")
    print("      - Name: Demo User")
    print("      - Email: demo.user@example.com")
    print("      - Phone: 9876543210")
    print("      - Skills: Python, React, SQL")
    print("      - Experience: 3 years")
    
    # Create manager instance
    manager = UnifiedCandidateManager()
    
    # Prepare candidate data (same format as the form)
    candidate_data = {
        'name': 'Demo User',
        'email': 'demo.user@example.com',
        'phone': '9876543210',
        'skills': 'Python, React, SQL',
        'total_experience': '3 years',
        'cv_file_path': 'candidate_uploads/demo_resume.pdf',
        'application_date': '2025-09-18 12:00:00',
        'data_source': 'Application Form',
        'status': 'Applied',
        'source': 'Web Application'
    }
    
    print("\n3. Adding to Unified Database:")
    print("   🔄 Calling UnifiedCandidateManager.add_new_candidate()...")
    
    # Add the candidate
    success = manager.add_new_candidate(candidate_data)
    
    if success:
        print("   ✅ Successfully added to unified_candidates.xlsx!")
        
        # Show updated database state
        print("\n4. Updated Database State:")
        df_after = pd.read_excel('assets/unified_candidates.xlsx')
        print(f"   📊 Total candidates: {len(df_after)}")
        print(f"   📁 Data sources: {df_after['data_source'].value_counts().to_dict()}")
        
        # Find the new candidate
        new_candidate = df_after[df_after['email'] == 'demo.user@example.com']
        if not new_candidate.empty:
            print(f"   🆔 New candidate ID: {new_candidate.iloc[0]['candidate_id']}")
            print(f"   📧 Email: {new_candidate.iloc[0]['email']}")
            print(f"   📱 Phone: {new_candidate.iloc[0]['phone']}")
    else:
        print("   ❌ Failed to add candidate (possibly duplicate)")
    
    print("\n=== DEMO COMPLETED ===")
    print("\n📋 Summary:")
    print("   • Candidate form submissions go to /api/candidates endpoint")
    print("   • Backend calls save_candidate_to_excel() function")
    print("   • This uses UnifiedCandidateManager.add_new_candidate()")
    print("   • All data is saved to assets/unified_candidates.xlsx")
    print("   • Duplicate detection prevents duplicate entries")

if __name__ == "__main__":
    demonstrate_candidate_form_flow()