import os
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from dotenv import load_dotenv

# Load .env from backend directory explicitly to avoid CWD issues
_ENV_PATH = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=_ENV_PATH, override=True)

def get_db_url() -> str:
    user = os.getenv('DB_USER', '')
    password = os.getenv('DB_PASSWORD', '')
    host = os.getenv('DB_HOST', 'localhost')
    name = os.getenv('DB_NAME', '')
    # Use PyMySQL driver for pure-Python compatibility
    return f"mysql+pymysql://{user}:{password}@{host}/{name}"

_engine: Engine | None = None

def get_engine() -> Engine:
    global _engine
    if _engine is None:
        db_url = get_db_url()
        # pool_pre_ping to avoid stale connections in shared hosting
        _engine = create_engine(db_url, pool_pre_ping=True, future=True)
    return _engine