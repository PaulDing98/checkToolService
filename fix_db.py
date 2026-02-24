import sqlite3
import os

db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "inspection_v2.db")

def add_column(cursor, table, col, type):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {type}")
        print(f"Added column {col} to {table}")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e).lower():
            print(f"Column {col} already exists in {table}")
        else:
            print(f"Error adding column {col}: {e}")

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # inspection_results
    add_column(cursor, "inspection_results", "venue_type", "TEXT DEFAULT ''")
    add_column(cursor, "inspection_results", "remarks", "TEXT DEFAULT ''")
    add_column(cursor, "inspection_results", "result", "TEXT DEFAULT '合格'")
    add_column(cursor, "inspection_results", "contact_name", "TEXT DEFAULT ''")
    add_column(cursor, "inspection_results", "contact_phone", "TEXT DEFAULT ''")
    
    conn.commit()
    conn.close()
    print("Database migration complete.")
else:
    print(f"Database not found at {db_path}")
