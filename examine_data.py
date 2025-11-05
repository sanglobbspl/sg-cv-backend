import pandas as pd
import numpy as np

# Load the actual candidates data
df = pd.read_excel('assets/recruitment_candidates.xlsx')
print('=== ALL CANDIDATES DATA ===')
print(f'Total candidates: {len(df)}')
print()

for i, row in df.iterrows():
    print(f'--- Candidate {i+1} ---')
    print(f'ID: {row["candidate_id"]}')
    print(f'Name: {row["name"]}')
    print(f'Email: {row["email"]}')
    print(f'Phone: {row["phone"]}')
    print(f'Company: {row["current_company"]}')
    print(f'Designation: {row["current_designation"]}')
    print(f'Experience: {row["total_experience"]} years')
    print(f'Skills: {row["skills"]}')
    print(f'Location: {row["current_location"]}')
    print(f'Status: {row["status"]}')
    print(f'Current CTC: {row["current_ctc"]}')
    print(f'Expected CTC: {row["expected_ctc"]}')
    print()