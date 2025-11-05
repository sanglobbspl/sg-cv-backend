#!/usr/bin/env python3
"""
Unified Candidate Data Management System
Merges all candidate Excel files into a single comprehensive database
"""

import pandas as pd
import numpy as np
from datetime import datetime
import os
import hashlib

class UnifiedCandidateManager:
    def __init__(self, base_path="assets"):
        self.base_path = base_path
        self.unified_file = os.path.join(base_path, 'unified_candidates.xlsx')
        
        # Source files
        self.source_files = {
            'applications': os.path.join(base_path, 'candidate_applications.xlsx'),
            'resume_details': os.path.join(base_path, 'candidates_resume_details.xlsx'),
            'recruitment': os.path.join(base_path, 'recruitment_candidates.xlsx')
        }
        
        # Define unified schema
        self.unified_schema = {
            'candidate_id': 'str',
            'name': 'str',
            'email': 'str',
            'phone': 'str',
            'current_company': 'str',
            'current_designation': 'str',
            'role_applied_for': 'str',
            'current_location': 'str',
            'preferred_location': 'str',
            'address': 'str',
            'total_experience': 'float',
            'relevant_experience': 'float',
            'skills': 'str',
            'education': 'str',
            'certifications': 'str',
            'current_ctc': 'float',
            'expected_ctc': 'float',
            'notice_period': 'str',
            'status': 'str',
            'source': 'str',
            'recruiter_id': 'str',
            'applied_date': 'str',
            'application_date': 'str',
            'last_updated': 'str',
            'notes': 'str',
            'cv_file_path': 'str',
            'resume_upload_link': 'str',
            'updated_by': 'str',
            'updated_date': 'str',
            'data_source': 'str'
        }

    def generate_candidate_id(self, name, email):
        """Generate unique candidate ID based on name and email"""
        if pd.isna(name) or pd.isna(email):
            return f"CAND_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Create hash from name and email
        hash_input = f"{str(name).lower().strip()}_{str(email).lower().strip()}"
        hash_obj = hashlib.md5(hash_input.encode())
        hash_hex = hash_obj.hexdigest()[:8].upper()
        return f"CAND_{hash_hex}"
    
    def _generate_candidate_id(self):
        """Generate unique candidate ID with timestamp"""
        return f"CAND_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    def normalize_phone(self, phone):
        """Normalize phone number format"""
        if pd.isna(phone):
            return ""
        phone_str = str(phone).strip()
        # Remove common prefixes and formatting
        phone_str = phone_str.replace('+91', '').replace('-', '').replace(' ', '').replace('(', '').replace(')', '')
        return phone_str
    
    def _normalize_phone(self, phone):
        """Normalize phone number format (private method)"""
        return self.normalize_phone(phone)
    
    def _create_backup(self):
        """Create backup of existing unified file"""
        if os.path.exists(self.unified_file):
            backup_file = self.unified_file.replace('.xlsx', f'_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx')
            import shutil
            shutil.copy2(self.unified_file, backup_file)
            print(f"Created backup: {backup_file}")

    def parse_ctc(self, ctc_str):
        """Parse CTC string to float (in LPA)"""
        if pd.isna(ctc_str):
            return 0.0
        
        ctc_str = str(ctc_str).upper().strip()
        if 'LPA' in ctc_str:
            try:
                return float(ctc_str.replace('LPA', '').strip())
            except:
                return 0.0
        elif 'LAKHS' in ctc_str:
            try:
                return float(ctc_str.replace('LAKHS', '').strip())
            except:
                return 0.0
        else:
            try:
                return float(ctc_str)
            except:
                return 0.0

    def load_and_normalize_applications(self):
        """Load and normalize candidate applications data"""
        if not os.path.exists(self.source_files['applications']):
            return pd.DataFrame()
        
        df = pd.read_excel(self.source_files['applications'])
        normalized_data = []
        
        for _, row in df.iterrows():
            candidate = {
                'candidate_id': self.generate_candidate_id(row.get('Name'), row.get('Email')),
                'name': row.get('Name', ''),
                'email': row.get('Email', ''),
                'phone': self.normalize_phone(row.get('Phone')),
                'skills': row.get('Skills', ''),
                'total_experience': row.get('Experience', 0),
                'cv_file_path': row.get('Resume File Path', ''),
                'application_date': row.get('Application Date', ''),
                'status': 'Applied',
                'source': 'Application Form',
                'data_source': 'candidate_applications.xlsx',
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'updated_by': 'System',
                'updated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            normalized_data.append(candidate)
        
        return pd.DataFrame(normalized_data)

    def load_and_normalize_resume_details(self):
        """Load and normalize resume details data"""
        if not os.path.exists(self.source_files['resume_details']):
            return pd.DataFrame()
        
        df = pd.read_excel(self.source_files['resume_details'])
        normalized_data = []
        
        for _, row in df.iterrows():
            candidate = {
                'candidate_id': row.get('Resume ID', self.generate_candidate_id(row.get('Name'), row.get('Email'))),
                'name': row.get('Name', ''),
                'email': row.get('Email', ''),
                'phone': self.normalize_phone(row.get('Phone')),
                'role_applied_for': row.get('Role Applied For', ''),
                'current_location': row.get('Location', ''),
                'preferred_location': row.get('Location', ''),
                'address': row.get('Address', ''),
                'total_experience': row.get('Experience (Years)', 0),
                'relevant_experience': row.get('Experience (Years)', 0),
                'skills': row.get('Skills', ''),
                'current_ctc': self.parse_ctc(row.get('Current CTC')),
                'expected_ctc': self.parse_ctc(row.get('Expected CTC')),
                'notice_period': row.get('Notice Period', ''),
                'resume_upload_link': row.get('Resume Upload Link', ''),
                'status': 'Applied',
                'source': 'Resume Database',
                'data_source': 'candidates_resume_details.xlsx',
                'applied_date': datetime.now().strftime('%Y-%m-%d'),
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'updated_by': 'System',
                'updated_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            normalized_data.append(candidate)
        
        return pd.DataFrame(normalized_data)

    def load_and_normalize_recruitment(self):
        """Load and normalize recruitment candidates data"""
        if not os.path.exists(self.source_files['recruitment']):
            return pd.DataFrame()
        
        df = pd.read_excel(self.source_files['recruitment'])
        # This data is already in good format, just ensure consistency
        df['phone'] = df['phone'].apply(self.normalize_phone)
        df['data_source'] = 'recruitment_candidates.xlsx'
        df['updated_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return df

    def merge_candidate_data(self):
        """Merge all candidate data sources"""
        print("=== MERGING CANDIDATE DATA ===")
        
        # Load all data sources
        apps_df = self.load_and_normalize_applications()
        resume_df = self.load_and_normalize_resume_details()
        recruit_df = self.load_and_normalize_recruitment()
        
        print(f"Loaded {len(apps_df)} records from applications")
        print(f"Loaded {len(resume_df)} records from resume details")
        print(f"Loaded {len(recruit_df)} records from recruitment")
        
        # Combine all dataframes
        all_dfs = [df for df in [apps_df, resume_df, recruit_df] if len(df) > 0]
        
        if not all_dfs:
            print("No data found in any source files")
            return pd.DataFrame()
        
        # Concatenate all data
        combined_df = pd.concat(all_dfs, ignore_index=True, sort=False)
        
        # Fill missing columns with empty values
        for col in self.unified_schema.keys():
            if col not in combined_df.columns:
                combined_df[col] = ''
        
        # Reorder columns according to schema
        combined_df = combined_df[list(self.unified_schema.keys())]
        
        # Remove duplicates based on email (keep the most recent)
        combined_df['last_updated'] = pd.to_datetime(combined_df['last_updated'], errors='coerce')
        combined_df = combined_df.sort_values('last_updated', ascending=False)
        combined_df = combined_df.drop_duplicates(subset=['email'], keep='first')
        
        # Convert back to string format
        combined_df['last_updated'] = combined_df['last_updated'].dt.strftime('%Y-%m-%d %H:%M:%S')
        
        print(f"Merged data: {len(combined_df)} unique candidates")
        
        return combined_df

    def save_unified_data(self, df):
        """Save unified data to Excel file"""
        if len(df) == 0:
            print("No data to save")
            return False
        
        try:
            # Create backup of existing file if it exists
            if os.path.exists(self.unified_file):
                backup_file = self.unified_file.replace('.xlsx', f'_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx')
                os.rename(self.unified_file, backup_file)
                print(f"Created backup: {backup_file}")
            
            # Save new unified file
            df.to_excel(self.unified_file, index=False)
            print(f"Saved unified data to: {self.unified_file}")
            
            # Generate summary report
            self.generate_summary_report(df)
            
            return True
        except Exception as e:
            print(f"Error saving unified data: {e}")
            return False

    def generate_summary_report(self, df):
        """Generate summary report of merged data"""
        print("\n=== UNIFIED CANDIDATE DATABASE SUMMARY ===")
        print(f"Total Candidates: {len(df)}")
        print(f"Data Sources: {df['data_source'].value_counts().to_dict()}")
        print(f"Status Distribution: {df['status'].value_counts().to_dict()}")
        print(f"Source Distribution: {df['source'].value_counts().to_dict()}")
        
        # Experience distribution
        try:
            df['total_experience'] = pd.to_numeric(df['total_experience'], errors='coerce').fillna(0)
            exp_stats = df['total_experience'].describe()
            print(f"\nExperience Statistics:")
            print(f"  Average: {exp_stats['mean']:.1f} years")
            print(f"  Range: {exp_stats['min']:.0f} - {exp_stats['max']:.0f} years")
        except Exception as e:
            print(f"\nExperience Statistics: Unable to calculate ({e})")
        
        # Location distribution
        locations = df['current_location'].value_counts().head(5)
        print(f"\nTop Locations: {locations.to_dict()}")

    def add_new_candidate(self, candidate_data):
        """Add a new candidate to the unified database"""
        try:
            # Load existing unified data
            if os.path.exists(self.unified_file):
                df = pd.read_excel(self.unified_file)
            else:
                # Create empty DataFrame with unified schema
                df = pd.DataFrame(columns=self.unified_schema.keys())
            
            # Generate unique candidate ID
            candidate_id = self._generate_candidate_id()
            
            # Prepare new candidate record with all required fields
            new_candidate = {}
            for field in self.unified_schema.keys():
                if field == 'candidate_id':
                    new_candidate[field] = candidate_id
                elif field == 'last_updated':
                    new_candidate[field] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                elif field == 'updated_date':
                    new_candidate[field] = datetime.now().strftime('%Y-%m-%d')
                elif field in candidate_data:
                    new_candidate[field] = candidate_data[field]
                else:
                    # Set default values for missing fields
                    new_candidate[field] = ''
            
            # Normalize phone number
            if new_candidate.get('phone'):
                new_candidate['phone'] = self._normalize_phone(new_candidate['phone'])
            
            # Check for duplicates based on email or phone
            if not df.empty:
                email_exists = df['email'].str.lower() == new_candidate['email'].lower() if new_candidate['email'] else False
                phone_exists = df['phone'] == new_candidate['phone'] if new_candidate['phone'] else False
                
                if email_exists.any() or phone_exists.any():
                    print(f"⚠️ Candidate with email {new_candidate['email']} or phone {new_candidate['phone']} already exists")
                    return False
            
            # Add new candidate to DataFrame
            new_df = pd.DataFrame([new_candidate])
            df = pd.concat([df, new_df], ignore_index=True)
            
            # Save updated data
            df.to_excel(self.unified_file, index=False)
            
            print(f"✅ Added new candidate: {new_candidate['name']} (ID: {candidate_id})")
            return True
            
        except Exception as e:
            print(f"❌ Error adding new candidate: {e}")
            return False

def main():
    """Main function to merge all candidate data"""
    manager = UnifiedCandidateManager()
    
    # Merge all existing data
    merged_df = manager.merge_candidate_data()
    
    if len(merged_df) > 0:
        # Save unified data
        success = manager.save_unified_data(merged_df)
        if success:
            print("\n✅ Successfully created unified candidate database!")
            print(f"📁 File location: {manager.unified_file}")
        else:
            print("\n❌ Failed to save unified database")
    else:
        print("\n⚠️ No candidate data found to merge")

if __name__ == "__main__":
    main()