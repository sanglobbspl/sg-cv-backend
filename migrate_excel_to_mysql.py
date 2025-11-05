import os
import sys
import pandas as pd
from dotenv import load_dotenv

# Ensure relative imports work when called from project root
sys.path.append(os.path.dirname(__file__))

load_dotenv()

from db import get_engine
from models import RecruitmentDataManager


def migrate_table(name: str, df: pd.DataFrame, engine) -> bool:
    try:
        if df is None:
            df = pd.DataFrame()
        # Normalize types a bit to avoid object columns with mixed types
        for col in df.columns:
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str)
        df.to_sql(name, engine, if_exists='replace', index=False)
        print(f"Migrated '{name}' ({len(df)} rows)")
        return True
    except Exception as e:
        print(f"Error migrating '{name}': {e}")
        return False


def main():
    if os.getenv('DATA_BACKEND', '').lower() != 'mysql':
        print("DATA_BACKEND is not 'mysql'. Set in backend/.env before migrating.")
        return 1

    try:
        engine = get_engine()
    except Exception as e:
        print(f"Failed to create DB engine: {e}")
        return 1

    mgr = RecruitmentDataManager()

    # Excel-managed tables in RecruitmentDataManager
    tables = list(mgr.excel_files.keys())
    # Include unified candidates if present
    unified_path = os.path.join(os.path.dirname(__file__), 'assets', 'unified_candidates.xlsx')
    if os.path.exists(unified_path):
        tables.append('unified_candidates')

    success = True
    for name in tables:
        if name == 'unified_candidates':
            try:
                df = pd.read_excel(unified_path)
            except Exception:
                df = pd.DataFrame()
        else:
            df = mgr.load_data(name)
        ok = migrate_table(name, df, engine)
        success = success and ok

    # Optional: create minimal indexes via SQL for common lookup columns
    try:
        with engine.begin() as conn:
            # Example indexes if columns exist
            for name, col in [('recruitment_candidates', 'candidate_id'),
                              ('employees', 'employee_id'),
                              ('lifecycle_events', 'candidate_id')]:
                conn.exec_driver_sql(
                    f"CREATE INDEX IF NOT EXISTS idx_{name}_{col} ON {name} ({col})"
                )
    except Exception:
        # Not all MySQL versions support IF NOT EXISTS for indexes; ignore errors
        pass

    print("Migration completed" if success else "Migration completed with errors")
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())