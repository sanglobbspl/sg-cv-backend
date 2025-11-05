import os
from sqlalchemy import text
import traceback

try:
    from db import get_engine
except Exception as e:
    print('Failed to import db.get_engine:', e)
    traceback.print_exc()
    raise

print('=== DB ENV ===')
print('DB_USER:', os.getenv('DB_USER'))
print('DB_HOST:', os.getenv('DB_HOST'))
print('DB_NAME:', os.getenv('DB_NAME'))
print('DATA_BACKEND:', os.getenv('DATA_BACKEND'))

print('\n=== Connectivity Test ===')
try:
    engine = get_engine()
    with engine.connect() as conn:
        version = conn.execute(text('SELECT VERSION()')).scalar()
        current_db = conn.execute(text('SELECT DATABASE()')).scalar()
        ping = conn.execute(text('SELECT 1')).scalar()
        print('Connected OK')
        print('Version:', version)
        print('Database:', current_db)
        print('SELECT 1:', ping)
        tables = conn.execute(text('SHOW TABLES')).fetchall()
        print('Tables count:', len(tables))
        sample = [row[0] for row in tables[:10]]
        print('Sample tables:', sample)
except Exception as e:
    print('Connection failed:', e)
    traceback.print_exc()