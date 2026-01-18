
import sys
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

# Replicate app.py path setup
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Replicate load_dotenv call from app.py
# In app.py line 23: load_dotenv()
load_dotenv() 

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
        return conn
    except Exception as e:
        print(f"Connection Error: {e}")
        return None

def test_patient_stats():
    print("--- Testing Backend Logic for Patient1 ---")
    conn = get_db_connection()
    if not conn:
        print("Could not connect to DB")
        return

    cursor = conn.cursor(cursor_factory=RealDictCursor)

    # 1. Get User
    cursor.execute("SELECT user_id, username FROM users WHERE username = 'patient1'")
    user = cursor.fetchone()
    if not user:
        print("User patient1 not found")
        return
    print(f"User: {user}")
    user_id = user['user_id']

    # 2. Get Patient
    cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
    patient = cursor.fetchone()
    if not patient:
        print("Patient profile not found")
        return
    patient_id = patient['patient_id']
    print(f"Patient ID: {patient_id}")

    # 3. Get Stats (Same query as app.py)
    cursor.execute("""
        SELECT COUNT(*) as total_sessions FROM patient_sessions WHERE patient_id = %s
    """, (patient_id,))
    total = cursor.fetchone()
    print(f"Total Sessions (API Query): {total['total_sessions']}")

    # 4. Check date filter logic
    from datetime import datetime, timedelta
    one_month_ago = datetime.now() - timedelta(days=30)
    cursor.execute("""
        SELECT COUNT(*) as last_month_sessions 
        FROM patient_sessions 
        WHERE patient_id = %s AND session_start_time >= %s
    """, (patient_id, one_month_ago))
    monthly = cursor.fetchone()
    print(f"Last Month Sessions (API Query): {monthly['last_month_sessions']}")
    
    conn.close()

if __name__ == "__main__":
    test_patient_stats()
