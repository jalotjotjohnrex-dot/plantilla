from database import get_db_connection

conn = get_db_connection()
if conn:
    cursor = conn.cursor()
    
    # Check if column exists
    cursor.execute("SHOW COLUMNS FROM job_orders WHERE Field = 'is_active'")
    result = cursor.fetchone()
    
    if result:
        print("✓ is_active column exists")
        # Check all records
        cursor.execute("SELECT id, name, is_active FROM job_orders ORDER BY id DESC")
        records = cursor.fetchall()
        print(f"\nAll records:")
        for r in records:
            print(f"  ID {r[0]}: {r[1]} - is_active: {r[2]}")
    else:
        print("✗ is_active column missing - adding now...")
        cursor.execute("ALTER TABLE job_orders ADD COLUMN is_active TINYINT DEFAULT 1")
        conn.commit()
        print("✓ Column added with DEFAULT 1")
    
    conn.close()
else:
    print("No DB connection")
