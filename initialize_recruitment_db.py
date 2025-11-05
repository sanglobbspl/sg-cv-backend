import pandas as pd
import os
from datetime import datetime
from models import recruitment_db

def create_sample_data():
    """Create sample data for testing"""
    
    # Sample candidates
    sample_candidates = [
        {
            'candidate_id': 'CAND001',
            'name': 'John Doe',
            'email': 'john.doe@email.com',
            'phone': '+1234567890',
            'current_location': 'New York',
            'preferred_location': 'New York, San Francisco',
            'current_company': 'Tech Corp',
            'current_designation': 'Senior Developer',
            'total_experience': 5,
            'relevant_experience': 4,
            'current_ctc': 80000,
            'expected_ctc': 95000,
            'notice_period': '30 days',
            'skills': 'Python, React, Node.js, AWS',
            'education': 'B.Tech Computer Science',
            'certifications': 'AWS Certified Developer',
            'cv_file_path': 'uploads/john_doe_cv.pdf',
            'parsed_cv_data': '{"skills": ["Python", "React"], "experience": 5}',
            'status': 'applied',
            'source': 'job_portal',
            'recruiter_id': 'hr@company.com',
            'applied_date': datetime.now().isoformat(),
            'last_updated': datetime.now().isoformat(),
            'notes': 'Strong technical background'
        },
        {
            'candidate_id': 'CAND002',
            'name': 'Jane Smith',
            'email': 'jane.smith@email.com',
            'phone': '+1234567891',
            'current_location': 'San Francisco',
            'preferred_location': 'San Francisco, Seattle',
            'current_company': 'StartupXYZ',
            'current_designation': 'Full Stack Developer',
            'total_experience': 3,
            'relevant_experience': 3,
            'current_ctc': 70000,
            'expected_ctc': 85000,
            'notice_period': '15 days',
            'skills': 'JavaScript, Vue.js, Python, Docker',
            'education': 'M.S. Computer Science',
            'certifications': 'Google Cloud Professional',
            'cv_file_path': 'uploads/jane_smith_cv.pdf',
            'parsed_cv_data': '{"skills": ["JavaScript", "Vue.js"], "experience": 3}',
            'status': 'shortlisted',
            'source': 'referral',
            'recruiter_id': 'hr@company.com',
            'applied_date': datetime.now().isoformat(),
            'last_updated': datetime.now().isoformat(),
            'notes': 'Excellent communication skills'
        }
    ]
    
    # Sample interviews
    sample_interviews = [
        {
            'interview_id': 'INT001',
            'candidate_id': 'CAND002',
            'stage': 'hr_screening',
            'interviewer_name': 'HR Manager',
            'interviewer_email': 'hr@company.com',
            'scheduled_date': '2024-01-15',
            'scheduled_time': '10:00',
            'duration_minutes': 45,
            'meeting_link': 'https://meet.google.com/abc-def-ghi',
            'location': 'Virtual',
            'status': 'scheduled',
            'feedback': '',
            'technical_score': 0,
            'communication_score': 0,
            'overall_score': 0,
            'recommendation': '',
            'created_date': datetime.now().isoformat(),
            'updated_date': datetime.now().isoformat(),
            'notes': 'Initial screening interview'
        }
    ]
    
    # Sample approvals
    sample_approvals = [
        {
            'approval_id': 'APP001',
            'candidate_id': 'CAND002',
            'approver_role': 'hr',
            'approver_name': 'HR Manager',
            'approver_email': 'hr@company.com',
            'decision': 'approved',
            'comments': 'Good candidate for technical round',
            'approved_ctc': 85000,
            'approved_designation': 'Full Stack Developer',
            'approval_date': datetime.now().isoformat(),
            'created_date': datetime.now().isoformat(),
            'hierarchy_level': 1,
            'next_approver': 'manager@company.com'
        }
    ]
    
    # Save sample data
    for candidate in sample_candidates:
        recruitment_db.add_record('candidates', candidate)
    
    for interview in sample_interviews:
        recruitment_db.add_record('interviews', interview)
    
    for approval in sample_approvals:
        recruitment_db.add_record('approvals', approval)
    
    print("Sample data created successfully!")

if __name__ == "__main__":
    print("Initializing recruitment database...")
    
    # Initialize Excel files
    recruitment_db.initialize_excel_files()
    
    # Create sample data
    create_sample_data()
    
    print("Recruitment database initialization completed!")
    print("\nCreated Excel files:")
    for file_type, file_path in recruitment_db.excel_files.items():
        print(f"- {file_type}: {file_path}")