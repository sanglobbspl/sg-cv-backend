import pandas as pd

df = pd.read_excel('assets/unified_candidates.xlsx')
print('=== UNIFIED CANDIDATE DATABASE FINAL STATUS ===')
print(f'Total candidates: {len(df)}')
print(f'Data sources: {df["data_source"].value_counts().to_dict()}')
print(f'Status distribution: {df["status"].value_counts().to_dict()}')
print(f'Source distribution: {df["source"].value_counts().to_dict()}')
print('\nRecent additions (last 3):')
print(df[['candidate_id', 'name', 'email', 'data_source', 'application_date']].tail(3).to_string())