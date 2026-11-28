
import sqlite3
import database

print("Database path:", database.DB_PATH)

conn = sqlite3.connect(database.DB_PATH)

# Check database tables
tables = conn.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
""").fetchall()

print("\nTables:")
for table in tables:
    print(table[0])

# Display sample jobs
jobs = conn.execute("""
    SELECT id, title, company, location, skills
    FROM jobs
""").fetchall()

print("\nAvailable Jobs:")
for job in jobs:
    print(job)

conn.close()

print("\nDatabase verification completed!")
