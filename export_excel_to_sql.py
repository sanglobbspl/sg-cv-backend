import os
import re
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

from models import RecruitmentDataManager
from customer_models import CustomerDataManager


def sql_identifier(name: str) -> str:
    # Only allow alphanumerics and underscore
    clean = re.sub(r"[^a-zA-Z0-9_]+", "_", name)
    return clean.lower()


def mysql_type_for_series(s: pd.Series) -> str:
    dt = str(s.dtype)
    if dt.startswith('int'):
        return 'INT'
    if dt.startswith('float'):
        return 'DOUBLE'
    # Try date-like
    if s.name and any(k in s.name.lower() for k in ['date', 'time']):
        return 'VARCHAR(64)'
    # Default to variable length text
    max_len = s.astype(str).map(len).max() if len(s) else 0
    if max_len and max_len < 255:
        return 'VARCHAR(255)'
    return 'TEXT'


def escape(val):
    if pd.isna(val):
        return 'NULL'
    s = str(val)
    # Escape single quotes
    s = s.replace("'", "''")
    return f"'{s}'"


def generate_table_sql(name: str, df: pd.DataFrame) -> str:
    table = sql_identifier(name)
    lines = [f"DROP TABLE IF EXISTS `{table}`;\n"]
    # Columns
    cols = []
    for col in df.columns:
        col_name = sql_identifier(col)
        col_type = mysql_type_for_series(df[col])
        cols.append(f"  `{col_name}` {col_type}")
    if not cols:
        cols.append("  `id` INT")
    create = "CREATE TABLE IF NOT EXISTS `{}` (\n{}\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;\n\n".format(
        table, ",\n".join(cols)
    )
    lines.append(create)

    # Inserts
    if not df.empty:
        col_idents = [f"`{sql_identifier(c)}`" for c in df.columns]
        lines.append(f"INSERT INTO `{table}` ({', '.join(col_idents)}) VALUES\n")
        values = []
        for _, row in df.iterrows():
            vals = [escape(row[c]) for c in df.columns]
            values.append(f"({', '.join(vals)})")
        lines.append(",\n".join(values) + ";\n\n")
    return "".join(lines)


def main():
    out_dir = os.path.join(os.path.dirname(__file__), 'sql')
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, 'excel_to_mysql.sql')

    recruitment = RecruitmentDataManager()
    customer = CustomerDataManager()

    sections = []
    # Recruitment tables
    for name, path in recruitment.excel_files.items():
        df = recruitment.load_data(name)
        sections.append(f"-- Table: {name}\n")
        sections.append(generate_table_sql(name, df))

    # Unified candidates if present
    unified_path = os.path.join(os.path.dirname(__file__), 'assets', 'unified_candidates.xlsx')
    if os.path.exists(unified_path):
        df = pd.read_excel(unified_path)
        sections.append("-- Table: unified_candidates\n")
        sections.append(generate_table_sql('unified_candidates', df))

    # Customer tables
    for name, path in customer.excel_files.items():
        df = customer.load_data(name)
        sections.append(f"-- Table: {name}\n")
        sections.append(generate_table_sql(name, df))

    with open(out_file, 'w', encoding='utf-8') as f:
        f.write("".join(sections))

    print(f"SQL export written to {out_file}")
    print("Import this file into MySQL (phpMyAdmin or mysql client) for database 'u422319652_sgportal'.")


if __name__ == '__main__':
    main()