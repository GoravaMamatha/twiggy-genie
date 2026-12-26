import sqlite3

conn = sqlite3.connect("twiggy_genie.db")
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(users)")
columns = [row[1] for row in cursor.fetchall()]

if "lat" not in columns:
    cursor.execute("ALTER TABLE users ADD COLUMN lat FLOAT")
    print("Added lat column")

if "lng" not in columns:
    cursor.execute("ALTER TABLE users ADD COLUMN lng FLOAT")
    print("Added lng column")

conn.commit()
conn.close()

print("User coordinates database update completed!")