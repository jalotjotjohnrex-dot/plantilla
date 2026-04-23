import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database import get_db_connection # type: ignore

conn = get_db_connection()
if conn:
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as job_order_count FROM job_orders")
    result = cursor.fetchone()
    print("COUNT result:", result)
    
    cursor.execute("SELECT * FROM job_orders")
    all_jobs = cursor.fetchall()
    print("ALL JOBS length:", len(all_jobs))
    
    conn.close()
else:
    print("No DB connection")
