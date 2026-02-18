
import os
import seed
from database import Base, engine

# Force delete database file
# 数据库存储在 backend/data/inspection_v2.db
data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
db_path = os.path.join(data_dir, "inspection_v2.db")

if os.path.exists(db_path):
    try:
        os.remove(db_path)
        print(f"Removed database at: {db_path}")
    except Exception as e:
        print(f"Error removing database: {e}")

# Re-create tables
print("Creating tables...")
Base.metadata.create_all(bind=engine)

# Seed data
print("Seeding data...")
seed.init_db()

print("Database rebuild complete.")
