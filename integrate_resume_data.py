#!/usr/bin/env python3
"""
Script to integrate candidates_resume_details.xlsx with existing candidate data
"""

import pandas as pd
import numpy as np
from datetime import datetime
import os

def integrate_resume_data():
    """Integrate resume details with existing candidate data"""
    
    print("=== INTEGRATING RESUME DETAILS DATA ===")
    
    # Load existing candidates data
    try:
        existing_df = pd.read_excel('assets/recruitment_candidates.xlsx')
        print(f"Loaded existing candidates: {len(existing_df)} records")
    except FileNotFoundError:
        print("No existing candidates file found, creating new one")
        existing_df = pd.DataFrame()
    
    # Load resume details data
    resume_df = pd.read_excel('assets/candidates_resume_details.xlsx')
    print(f"Loaded resume details: {len(resume_df)} records")
    
    # Create a mapping from resume details to candidate format
    integrated_candidates = []
    
    for idx, row in resume_df.iterrows():
        candidate = {
            'candidate_id': row.get('Resume ID', f'CAND{idx+1:03d}'),
            'name': row.get('Name', ''),
            'email': row.get('Email', ''),
            'phone': str(row.get('Phone', '')),
            'current_company': '',  # Not in resume details
            'current_designation': row.get('Role Applied For', ''),
            'current_location': row.get('Location', ''),
            'preferred_location': row.get('Location', ''),
            'total_experience': row.get('Experience (Years)', 0),
            'relevant_experience': row.get('Experience (Years)', 0),
            'skills': row.get('Skills', ''),
            'education': '',  # Not in resume details
            'certifications': '',  # Not in resume details
            'current_ctc': self._parse_ctc(row.get('Current CTC', '')),
            'expected_ctc': self._parse_ctc(row.get('Expected CTC', '')),
            'notice_period': row.get('Notice Period', ''),
            'status': 'Applied',
            'source': 'Resume Database',
            'applied_date': datetime.now().strftime('%Y-%m-%d'),
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'notes': f"Address: {row.get('Address', '')}",
            'cv_file_path': row.get('Resume Upload Link', ''),
            'updated_by': 'System',
            'updated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        integrated_candidates.append(candidate)
    
    # Convert to DataFrame
    new_df = pd.DataFrame(integrated_candidates)
    
    # If existing data exists, merge intelligently
    if not existing_df.empty:
        # Check for existing candidates by email to avoid duplicates
        existing_emails = set(existing_df['email'].dropna().str.lower())
        new_candidates = []
        
        for candidate in integrated_candidates:
            if candidate['email'].lower() not in existing_emails:
                new_candidates.append(candidate)
            else:
                print(f"Skipping duplicate candidate: {candidate['name']} ({candidate['email']})")
        
        if new_candidates:
            new_candidates_df = pd.DataFrame(new_candidates)
            combined_df = pd.concat([existing_df, new_candidates_df], ignore_index=True)
            print(f"Added {len(new_candidates)} new candidates")
        else:
            combined_df = existing_df
            print("No new candidates to add (all already exist)")
    else:
        combined_df = new_df
        print(f"Created new database with {len(combined_df)} candidates")
    
    # Save the integrated data
    output_file = 'assets/recruitment_candidates.xlsx'
    combined_df.to_excel(output_file, index=False)
    print(f"Saved integrated data to {output_file}")
    
    # Display summary
    print(f"\n=== INTEGRATION SUMMARY ===")
    print(f"Total candidates in database: {len(combined_df)}")
    print(f"Columns: {list(combined_df.columns)}")
    
    return combined_df

def _parse_ctc(ctc_str):
    """Parse CTC string to numeric value"""
    if pd.isna(ctc_str) or ctc_str == '':
        return 0
    
    ctc_str = str(ctc_str).upper().replace('₹', '').replace(',', '').strip()
    
    if 'LPA' in ctc_str:
        try:
            return float(ctc_str.replace('LPA', '').strip())
        except:
            return 0
    elif 'CTC' in ctc_str:
        try:
            return float(ctc_str.replace('CTC', '').strip())
        except:
            return 0
    else:
        try:
            return float(ctc_str)
        except:
            return 0

if __name__ == "__main__":
    # Fix the method reference issue
    def parse_ctc(ctc_str):
        """Parse CTC string to numeric value"""
        if pd.isna(ctc_str) or ctc_str == '':
            return 0
        
        ctc_str = str(ctc_str).upper().replace('₹', '').replace(',', '').strip()
        
        if 'LPA' in ctc_str:
            try:
                return float(ctc_str.replace('LPA', '').strip())
            except:
                return 0
        elif 'CTC' in ctc_str:
            try:
                return float(ctc_str.replace('CTC', '').strip())
            except:
                return 0
        else:
            try:
                return float(ctc_str)
            except:
                return 0
    
    # Load resume details data
    resume_df = pd.read_excel('assets/candidates_resume_details.xlsx')
    print(f"Loaded resume details: {len(resume_df)} records")
    
    # Create integrated candidates
    integrated_candidates = []
    
    for idx, row in resume_df.iterrows():
        candidate = {
            'candidate_id': row.get('Resume ID', f'CAND{idx+1:03d}'),
            'name': row.get('Name', ''),
            'email': row.get('Email', ''),
            'phone': str(row.get('Phone', '')),
            'current_company': '',
            'current_designation': row.get('Role Applied For', ''),
            'current_location': row.get('Location', ''),
            'preferred_location': row.get('Location', ''),
            'total_experience': row.get('Experience (Years)', 0),
            'relevant_experience': row.get('Experience (Years)', 0),
            'skills': row.get('Skills', ''),
            'education': '',
            'certifications': '',
            'current_ctc': parse_ctc(row.get('Current CTC', '')),
            'expected_ctc': parse_ctc(row.get('Expected CTC', '')),
            'notice_period': row.get('Notice Period', ''),
            'status': 'Applied',
            'source': 'Resume Database',
            'applied_date': datetime.now().strftime('%Y-%m-%d'),
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'notes': f"Address: {row.get('Address', '')}",
            'cv_file_path': row.get('Resume Upload Link', ''),
            'updated_by': 'System',
            'updated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        integrated_candidates.append(candidate)
    
    # Convert to DataFrame and save
    new_df = pd.DataFrame(integrated_candidates)
    output_file = 'assets/recruitment_candidates.xlsx'
    new_df.to_excel(output_file, index=False)
    print(f"Created integrated database with {len(new_df)} candidates")
    print(f"Saved to {output_file}")