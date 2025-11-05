import pandas as pd
import re
import os
from typing import Dict, List, Tuple, Optional

class DuplicateValidator:
    """Class to handle duplicate validation and removal for candidate data"""
    
    def __init__(self, excel_file_path: str = 'assets/recruitment_candidates.xlsx'):
        self.excel_file_path = excel_file_path
        self.df = None
        self.load_data()
    
    def load_data(self):
        """Load candidate data from Excel file"""
        try:
            if os.path.exists(self.excel_file_path):
                self.df = pd.read_excel(self.excel_file_path)
                self.df = self.df.fillna('')  # Replace NaN with empty strings
            else:
                # Create empty DataFrame with required columns
                self.df = pd.DataFrame(columns=[
                    'candidate_id', 'name', 'email', 'phone', 'current_company',
                    'current_designation', 'current_location', 'preferred_location',
                    'total_experience', 'relevant_experience', 'skills', 'education',
                    'certifications', 'current_ctc', 'expected_ctc', 'notice_period',
                    'status', 'source', 'applied_date', 'last_updated', 'notes',
                    'cv_file_path', 'updated_by', 'updated_date'
                ])
        except Exception as e:
            print(f"Error loading data: {str(e)}")
            self.df = pd.DataFrame()
    
    def normalize_email(self, email: str) -> str:
        """Normalize email for comparison"""
        if not email or pd.isna(email):
            return ''
        return str(email).lower().strip()
    
    def normalize_phone(self, phone: str) -> str:
        """Normalize phone number for comparison"""
        if not phone or pd.isna(phone):
            return ''
        # Remove all non-digit characters except +
        phone_str = str(phone).strip()
        # Keep only digits and + sign
        normalized = re.sub(r'[^\d+]', '', phone_str)
        # Remove leading + and country codes for better matching
        if normalized.startswith('+91'):
            normalized = normalized[3:]
        elif normalized.startswith('91') and len(normalized) > 10:
            normalized = normalized[2:]
        elif normalized.startswith('+'):
            normalized = normalized[1:]
        return normalized
    
    def check_duplicate_email(self, email: str, exclude_id: str = None) -> Tuple[bool, List[Dict]]:
        """Check if email already exists in database"""
        if not email or self.df.empty:
            return False, []
        
        normalized_email = self.normalize_email(email)
        if not normalized_email:
            return False, []
        
        # Create normalized email column for comparison
        self.df['email_normalized'] = self.df['email'].apply(self.normalize_email)
        
        # Find duplicates
        duplicates = self.df[self.df['email_normalized'] == normalized_email]
        
        # Exclude the current record if updating
        if exclude_id:
            duplicates = duplicates[duplicates['candidate_id'] != exclude_id]
        
        # Clean up temporary column
        self.df.drop('email_normalized', axis=1, inplace=True)
        
        if not duplicates.empty:
            duplicate_records = duplicates[['candidate_id', 'name', 'email', 'phone']].to_dict('records')
            return True, duplicate_records
        
        return False, []
    
    def check_duplicate_phone(self, phone: str, exclude_id: str = None) -> Tuple[bool, List[Dict]]:
        """Check if phone number already exists in database"""
        if not phone or self.df.empty:
            return False, []
        
        normalized_phone = self.normalize_phone(phone)
        if not normalized_phone or len(normalized_phone) < 10:
            return False, []
        
        # Create normalized phone column for comparison
        self.df['phone_normalized'] = self.df['phone'].apply(self.normalize_phone)
        
        # Find duplicates
        duplicates = self.df[self.df['phone_normalized'] == normalized_phone]
        
        # Exclude the current record if updating
        if exclude_id:
            duplicates = duplicates[duplicates['candidate_id'] != exclude_id]
        
        # Clean up temporary column
        self.df.drop('phone_normalized', axis=1, inplace=True)
        
        if not duplicates.empty:
            duplicate_records = duplicates[['candidate_id', 'name', 'email', 'phone']].to_dict('records')
            return True, duplicate_records
        
        return False, []
    
    def validate_candidate(self, candidate_data, exclude_id=None):
        """
        Validate a candidate for duplicates
        Args:
            candidate_data: dict with candidate information
            exclude_id: candidate_id to exclude from duplicate check (for updates)
        Returns: dict with validation results
        """
        errors = []
        warnings = []
        
        email = str(candidate_data.get('email', '')).strip()
        phone = str(candidate_data.get('phone', '')).strip()
        
        if email:
            has_email_duplicate, email_duplicates = self.check_duplicate_email(email, exclude_id)
            if has_email_duplicate:
                errors.append(f"Email '{email}' already exists in the database")
        
        if phone:
            has_phone_duplicate, phone_duplicates = self.check_duplicate_phone(phone, exclude_id)
            if has_phone_duplicate:
                errors.append(f"Phone number '{phone}' already exists in the database")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    def remove_duplicates(self, strategy: str = 'keep_latest') -> Dict:
        """Remove duplicate entries from the database"""
        if self.df.empty:
            return {'removed_count': 0, 'remaining_count': 0, 'details': []}
        
        original_count = len(self.df)
        removed_details = []
        
        # Create normalized columns for comparison
        self.df['email_normalized'] = self.df['email'].apply(self.normalize_email)
        self.df['phone_normalized'] = self.df['phone'].apply(self.normalize_phone)
        
        # Find email duplicates
        email_duplicates = self.df[
            (self.df['email_normalized'] != '') & 
            self.df.duplicated(subset=['email_normalized'], keep=False)
        ]
        
        # Find phone duplicates
        phone_duplicates = self.df[
            (self.df['phone_normalized'] != '') & 
            self.df.duplicated(subset=['phone_normalized'], keep=False)
        ]
        
        # Process email duplicates
        if not email_duplicates.empty:
            for email in email_duplicates['email_normalized'].unique():
                email_group = self.df[self.df['email_normalized'] == email]
                if len(email_group) > 1:
                    if strategy == 'keep_latest':
                        # Keep the record with the latest updated_date
                        latest_idx = email_group['last_updated'].idxmax()
                        to_remove = email_group[email_group.index != latest_idx]
                    else:  # keep_first
                        to_remove = email_group.iloc[1:]
                    
                    for idx, row in to_remove.iterrows():
                        removed_details.append({
                            'reason': 'duplicate_email',
                            'email': row['email'],
                            'name': row['name'],
                            'candidate_id': row['candidate_id']
                        })
                    
                    self.df = self.df.drop(to_remove.index)
        
        # Process phone duplicates (for remaining records)
        phone_duplicates = self.df[
            (self.df['phone_normalized'] != '') & 
            self.df.duplicated(subset=['phone_normalized'], keep=False)
        ]
        
        if not phone_duplicates.empty:
            for phone in phone_duplicates['phone_normalized'].unique():
                phone_group = self.df[self.df['phone_normalized'] == phone]
                if len(phone_group) > 1:
                    if strategy == 'keep_latest':
                        latest_idx = phone_group['last_updated'].idxmax()
                        to_remove = phone_group[phone_group.index != latest_idx]
                    else:  # keep_first
                        to_remove = phone_group.iloc[1:]
                    
                    for idx, row in to_remove.iterrows():
                        removed_details.append({
                            'reason': 'duplicate_phone',
                            'phone': row['phone'],
                            'name': row['name'],
                            'candidate_id': row['candidate_id']
                        })
                    
                    self.df = self.df.drop(to_remove.index)
        
        # Clean up temporary columns
        self.df.drop(['email_normalized', 'phone_normalized'], axis=1, inplace=True)
        
        # Save the cleaned data
        self.save_data()
        
        final_count = len(self.df)
        removed_count = original_count - final_count
        
        return {
            'removed_count': removed_count,
            'remaining_count': final_count,
            'details': removed_details
        }
    
    def save_data(self):
        """Save the current DataFrame to Excel file"""
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.excel_file_path), exist_ok=True)
            self.df.to_excel(self.excel_file_path, index=False)
            return True
        except Exception as e:
            print(f"Error saving data: {str(e)}")
            return False
    
    def get_statistics(self) -> Dict:
        """Get statistics about the current database"""
        if self.df.empty:
            return {
                'total_records': 0,
                'unique_emails': 0,
                'unique_phones': 0,
                'records_with_email': 0,
                'records_with_phone': 0
            }
        
        # Create normalized columns for analysis
        self.df['email_normalized'] = self.df['email'].apply(self.normalize_email)
        self.df['phone_normalized'] = self.df['phone'].apply(self.normalize_phone)
        
        stats = {
            'total_records': len(self.df),
            'unique_emails': len(self.df[self.df['email_normalized'] != '']['email_normalized'].unique()),
            'unique_phones': len(self.df[self.df['phone_normalized'] != '']['phone_normalized'].unique()),
            'records_with_email': len(self.df[self.df['email_normalized'] != '']),
            'records_with_phone': len(self.df[self.df['phone_normalized'] != ''])
        }
        
        # Clean up temporary columns
        self.df.drop(['email_normalized', 'phone_normalized'], axis=1, inplace=True)
        
        return stats

# Utility functions for use in Flask app
def validate_new_candidate(candidate_data: Dict, exclude_id: str = None) -> Dict:
    """Validate a new candidate for duplicates"""
    validator = DuplicateValidator()
    return validator.validate_candidate(candidate_data, exclude_id)

def remove_all_duplicates(strategy: str = 'keep_latest') -> Dict:
    """Remove all duplicates from the database"""
    validator = DuplicateValidator()
    return validator.remove_duplicates(strategy)

def get_database_statistics() -> Dict:
    """Get database statistics"""
    validator = DuplicateValidator()
    return validator.get_statistics()

if __name__ == "__main__":
    # Test the validator
    import os
    
    validator = DuplicateValidator()
    
    print("=== DATABASE STATISTICS ===")
    stats = validator.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")
    
    print("\n=== TESTING DUPLICATE VALIDATION ===")
    
    # Test with sample data
    test_candidate = {
        'name': 'Test User',
        'email': 'test@example.com',
        'phone': '+91-9876543210'
    }
    
    result = validator.validate_candidate(test_candidate)
    print(f"Validation result: {result}")
    
    print("\n=== REMOVING DUPLICATES ===")
    removal_result = validator.remove_duplicates()
    print(f"Removal result: {removal_result}")