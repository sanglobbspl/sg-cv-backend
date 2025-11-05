import os
import glob

ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')

EXCEL_PATTERNS = [
    'recruitment_*.xlsx',
    'employees.xlsx',
    'employee_*.xlsx',
    'unified_candidates.xlsx',
    'candidate_applications.xlsx',
    'candidates_resume_details.xlsx',
    'customers.xlsx',
    'customer_*.xlsx'
]

def remove_files():
    if not os.path.isdir(ASSETS_DIR):
        print(f"Assets directory not found: {ASSETS_DIR}")
        return 1

    removed = []
    for pattern in EXCEL_PATTERNS:
        for path in glob.glob(os.path.join(ASSETS_DIR, pattern)):
            try:
                os.remove(path)
                removed.append(path)
            except Exception as e:
                print(f"Failed to remove {path}: {e}")

    if removed:
        print("Removed Excel files:")
        for p in removed:
            print(f" - {p}")
    else:
        print("No matching Excel files found to remove.")
    return 0

if __name__ == '__main__':
    raise SystemExit(remove_files())