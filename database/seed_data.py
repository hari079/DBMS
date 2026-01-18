"""
Database seeding script - Add sample data for testing
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta
import random
import json
import os
from dotenv import load_dotenv

load_dotenv()

bcrypt = Bcrypt()

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'cardiac_monitoring'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'postgres'),
        port=os.getenv('DB_PORT', '5432')
    )

def seed_sample_data():
    """Seed database with sample data"""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        # Create sample users
        print("Creating sample users...")
        
        # Sample patient
        password_hash = bcrypt.generate_password_hash('patient123').decode('utf-8')
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, user_type)
            VALUES ('patient1', 'patient1@example.com', %s, 'patient')
            ON CONFLICT (username) DO NOTHING
            RETURNING user_id
        """, (password_hash,))
        result = cursor.fetchone()
        patient_user_id = result['user_id'] if result else None
        
        if patient_user_id:
            cursor.execute("""
                INSERT INTO patients (user_id, first_name, last_name, date_of_birth, gender, phone)
                VALUES (%s, 'John', 'Doe', '1980-01-15', 'Male', '555-0101')
                ON CONFLICT DO NOTHING
                RETURNING patient_id
            """, (patient_user_id,))
            patient_result = cursor.fetchone()
            patient_id = patient_result['patient_id'] if patient_result else None
        else:
            cursor.execute("SELECT patient_id FROM patients LIMIT 1")
            patient_result = cursor.fetchone()
            patient_id = patient_result['patient_id'] if patient_result else None
        
        # Sample doctor
        password_hash = bcrypt.generate_password_hash('doctor123').decode('utf-8')
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, user_type)
            VALUES ('doctor1', 'doctor1@example.com', %s, 'doctor')
            ON CONFLICT (username) DO NOTHING
            RETURNING user_id
        """, (password_hash,))
        result = cursor.fetchone()
        doctor_user_id = result['user_id'] if result else None
        
        if doctor_user_id:
            cursor.execute("""
                INSERT INTO doctors (user_id, first_name, last_name, license_number, specialization)
                VALUES (%s, 'Dr. Jane', 'Smith', 'MD12345', 'Cardiology')
                ON CONFLICT DO NOTHING
                RETURNING doctor_id
            """, (doctor_user_id,))
            doctor_result = cursor.fetchone()
            doctor_id = doctor_result['doctor_id'] if doctor_result else None
        else:
            cursor.execute("SELECT doctor_id FROM doctors LIMIT 1")
            doctor_result = cursor.fetchone()
            doctor_id = doctor_result['doctor_id'] if doctor_result else None
        
        if patient_id and doctor_id:
            # Assign doctor to patient
            cursor.execute("""
                INSERT INTO doctor_patient_assignments (doctor_id, patient_id)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
            """, (doctor_id, patient_id))
        
        # Create sample device
        if patient_id:
            cursor.execute("""
                INSERT INTO wearable_devices (patient_id, device_serial_number, device_type, manufacturer, model, battery_level)
                VALUES (%s, 'DEV001', 'ECG Monitor', 'CardioTech', 'CT-2024', 85)
                ON CONFLICT (device_serial_number) DO NOTHING
                RETURNING device_id
            """, (patient_id,))
            device_result = cursor.fetchone()
            device_id = device_result['device_id'] if device_result else None
        else:
            device_id = None
        
        # Create sample sessions
        if patient_id:
            print("Creating sample sessions...")
            for i in range(3):
                start_time = datetime.now() - timedelta(days=i, hours=random.randint(0, 23))
                end_time = start_time + timedelta(hours=random.randint(1, 4))
                duration = int((end_time - start_time).total_seconds() / 60)
                
                cursor.execute("""
                    INSERT INTO patient_sessions 
                    (patient_id, device_id, session_start_time, session_end_time, duration_minutes, 
                     average_heart_rate, min_heart_rate, max_heart_rate, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'completed')
                    RETURNING session_id
                """, (
                    patient_id, device_id, start_time, end_time, duration,
                    random.randint(65, 85), random.randint(60, 70), random.randint(80, 100)
                ))
                session_result = cursor.fetchone()
                session_id = session_result['session_id'] if session_result else None
                
                # Create sample ECG readings
                if session_id:
                    print(f"Creating sample readings for session {session_id}...")
                    for j in range(10):
                        reading_time = start_time + timedelta(minutes=j*5)
                        heart_rate = random.randint(60, 100)
                        
                        # Generate sample ECG signal
                        ecg_signal = []
                        for k in range(100):
                            t = k / 100.0
                            value = 0.5 * np.sin(2 * np.PI * heart_rate / 60 * t)
                            if t % (60 / heart_rate) < 0.1:
                                value += 0.3 * np.exp(-((t % (60 / heart_rate)) * 10) ** 2)
                            value += random.uniform(-0.05, 0.05)
                            ecg_signal.append(value)
                        
                        cursor.execute("""
                            INSERT INTO ecg_readings 
                            (session_id, timestamp, heart_rate, ecg_signal_data, rr_interval_ms, signal_quality)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            RETURNING reading_id
                        """, (
                            session_id, reading_time, heart_rate,
                            json.dumps(ecg_signal),
                            int(60000 / heart_rate),
                            95.0
                        ))
                        reading_result = cursor.fetchone()
                        reading_id = reading_result['reading_id'] if reading_result else None
                        
                        # Create sample detections (occasionally)
                        if reading_id and random.random() < 0.3:
                            arrhythmia_types = [
                                'Normal Sinus Rhythm',
                                'Atrial Fibrillation (AFib)',
                                'Bradycardia',
                                'Tachycardia'
                            ]
                            arrhythmia_type = random.choice(arrhythmia_types)
                            
                            cursor.execute("""
                                SELECT model_version_id FROM ai_model_versions WHERE is_active = TRUE LIMIT 1
                            """)
                            model_result = cursor.fetchone()
                            model_version_id = model_result['model_version_id'] if model_result else None
                            
                            severity = 'high' if 'Fibrillation' in arrhythmia_type else 'low'
                            
                            cursor.execute("""
                                INSERT INTO arrhythmia_detections
                                (reading_id, session_id, model_version_id, arrhythmia_type, 
                                 confidence_score, severity, detected_at)
                                VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """, (
                                reading_id, session_id, model_version_id,
                                arrhythmia_type, random.uniform(70, 95),
                                severity, reading_time
                            ))
                            
                            # Create alert for critical detections
                            if severity == 'high':
                                cursor.execute("""
                                    INSERT INTO alerts (patient_id, detection_id, alert_type, severity, message)
                                    VALUES (%s, (SELECT detection_id FROM arrhythmia_detections WHERE reading_id = %s), 
                                            %s, %s, %s)
                                """, (
                                    patient_id, reading_id,
                                    'Arrhythmia Detected', severity,
                                    f"Detected: {arrhythmia_type}"
                                ))
        
        conn.commit()
        print("Sample data seeded successfully!")
        print("\nTest Accounts:")
        print("Patient: username='patient1', password='patient123'")
        print("Doctor: username='doctor1', password='doctor123'")
        
    except Exception as e:
        conn.rollback()
        print(f"Error seeding data: {e}")
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    import numpy as np
    seed_sample_data()



