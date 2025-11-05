import pandas as pd
import numpy as np
from collections import Counter

def analyze_duplicates():
    """Analyze the current database for duplicate entries"""
    
    # Load the current database
    try:
        df = pd.read_excel('assets/recruitment_candidates.xlsx')
        print(f"Total records in database: {len(df)}")
        print(f"Columns: {list(df.columns)}")
        print("\n" + "="*50)
        
        # Clean and normalize data for analysis
        df['email_clean'] = df['email'].astype(str).str.lower().str.strip()
        df['mobile_clean'] = df['phone'].astype(str).str.strip()
        
        # Remove NaN and empty values for analysis
        df_email = df[df['email_clean'].notna() & (df['email_clean'] != 'nan') & (df['email_clean'] != '')]
        df_mobile = df[df['mobile_clean'].notna() & (df['mobile_clean'] != 'nan') & (df['mobile_clean'] != '')]
        
        print(f"Records with valid emails: {len(df_email)}")
        print(f"Records with valid mobile numbers: {len(df_mobile)}")
        print("\n" + "="*50)
        
        # Check for email duplicates
        email_counts = Counter(df_email['email_clean'])
        email_duplicates = {email: count for email, count in email_counts.items() if count > 1}
        
        print(f"DUPLICATE EMAILS FOUND: {len(email_duplicates)}")
        if email_duplicates:
            print("Duplicate emails:")
            for email, count in email_duplicates.items():
                print(f"  - {email}: {count} occurrences")
                # Show the duplicate records
                duplicate_records = df_email[df_email['email_clean'] == email][['name', 'email', 'phone', 'current_designation']]
                print(f"    Records:")
                for idx, row in duplicate_records.iterrows():
                    print(f"      {idx}: {row['name']} | {row['email']} | {row['phone']} | {row['current_designation']}")
                print()
        
        print("\n" + "="*50)
        
        # Check for mobile number duplicates
        mobile_counts = Counter(df_mobile['mobile_clean'])
        mobile_duplicates = {mobile: count for mobile, count in mobile_counts.items() if count > 1}
        
        print(f"DUPLICATE MOBILE NUMBERS FOUND: {len(mobile_duplicates)}")
        if mobile_duplicates:
            print("Duplicate mobile numbers:")
            for mobile, count in mobile_duplicates.items():
                print(f"  - {mobile}: {count} occurrences")
                # Show the duplicate records
                duplicate_records = df_mobile[df_mobile['mobile_clean'] == mobile][['name', 'email', 'phone', 'current_designation']]
                print(f"    Records:")
                for idx, row in duplicate_records.iterrows():
                    print(f"      {idx}: {row['name']} | {row['email']} | {row['phone']} | {row['current_designation']}")
                print()
        
        print("\n" + "="*50)
        
        # Check for records that are duplicates based on both email AND mobile
        print("ANALYZING COMPLETE DUPLICATES (same email AND mobile):")
        complete_duplicates = []
        
        for idx, row in df.iterrows():
            email = row['email_clean'] if pd.notna(row['email_clean']) and row['email_clean'] != 'nan' else None
            mobile = row['mobile_clean'] if pd.notna(row['mobile_clean']) and row['mobile_clean'] != 'nan' else None
            
            if email and mobile:
                # Find other records with same email or mobile
                matches = df[
                    ((df['email_clean'] == email) | (df['mobile_clean'] == mobile)) & 
                    (df.index != idx)
                ]
                if len(matches) > 0:
                    complete_duplicates.append({
                    'index': idx,
                    'name': row['name'],
                    'email': email,
                    'mobile': mobile,
                    'matches': len(matches)
                })
        
        if complete_duplicates:
            print(f"Found {len(complete_duplicates)} records with potential duplicates")
            for dup in complete_duplicates[:10]:  # Show first 10
                print(f"  - Index {dup['index']}: {dup['name']} ({dup['email']}, {dup['mobile']}) - {dup['matches']} matches")
        else:
            print("No complete duplicates found")
        
        print("\n" + "="*50)
        print("SUMMARY:")
        print(f"- Total records: {len(df)}")
        print(f"- Email duplicates: {len(email_duplicates)}")
        print(f"- Mobile duplicates: {len(mobile_duplicates)}")
        print(f"- Records needing review: {len(complete_duplicates)}")
        
        return {
            'total_records': len(df),
            'email_duplicates': email_duplicates,
            'mobile_duplicates': mobile_duplicates,
            'complete_duplicates': complete_duplicates
        }
        
    except Exception as e:
        print(f"Error analyzing duplicates: {str(e)}")
        return None

if __name__ == "__main__":
    result = analyze_duplicates()