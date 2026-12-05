import duckdb

DB_PATH = r"C:\Users\Ravi teja\Innomatics\fleet_sense\fleetsense.duckdb"

def get_connection():
    return duckdb.connect(DB_PATH, read_only=True)