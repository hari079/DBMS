
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv
import sys

# Add backend directory to path to find .env if needed, or just load directly
# Assuming running from database/ dir
load_dotenv()

def get_db_connection():
    try:
        return psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
    except Exception as e:
        print(f"Connection Error: {e}")
        return None

def inspect():
    conn = get_db_connection()
    if not conn:
        return

    cursor = conn.cursor(cursor_factory=RealDictCursor)

    print("--- User: patient1 ---")
    cursor.execute("SELECT user_id, username, email FROM users WHERE username = 'patient1'")
    user = cursor.fetchone()
    if not user:
        print("User 'patient1' not found!")
        return
    print(f"User Found: {user}")

    print("\n--- Patient Profile ---")
    cursor.execute("SELECT * FROM patients WHERE user_id = %s", (user['user_id'],))
    patient = cursor.fetchone()
    if not patient:
        print("Patient profile not found!")
        return
    print(f"Patient Profile: {patient}")
    patient_id = patient['patient_id']

    print(f"\n--- Data for Patient {patient_id} ---")
    
    # Check sessions
    cursor.execute("SELECT count(*) as count FROM patient_sessions WHERE patient_id = %s", (patient_id,))
    sessions = cursor.fetchone()['count']
    print(f"Total Sessions: {sessions}")

    # Check detections
    cursor.execute("""
        SELECT count(*) as count 
        FROM arrhythmia_detections d
        JOIN patient_sessions s ON d.session_id = s.session_id
        WHERE s.patient_id = %s
    """, (patient_id,))
    detections = cursor.fetchone()['count']
    print(f"Total Detections: {detections}")

    # Check device
    cursor.execute("SELECT * FROM wearable_devices WHERE patient_id = %s", (patient_id,))
    device = cursor.fetchone()
    print(f"Assigned Device: {device}")

    # Check recent sessions
    cursor.execute("SELECT * FROM patient_sessions WHERE patient_id = %s ORDER BY session_start_time DESC LIMIT 5", (patient_id,))
    recent = cursor.fetchall()
    print("\n--- Recent Sessions ---")
    for r in recent:
        print(f"ID: {r['session_id']}, Start: {r['session_start_time']}, Status: {r['status']}")

    conn.close()

if __name__ == "__main__":
    inspect()
