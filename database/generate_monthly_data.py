"""
Generate 1 Month of Historical Data
Creates sessions, ECG readings, and detections for the past month
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
import random
import json
import numpy as np
import os
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    """Get database connection"""
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'cardiac_monitoring'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'postgres'),
        port=os.getenv('DB_PORT', '5432')
    )

def generate_ecg_signal(heart_rate, arrhythmia_type='normal'):
    """Generate ECG signal based on heart rate and arrhythmia type"""
    signal = []
    samples = 100
    
    for i in range(samples):
        t = i / samples
        value = 0.0
        
        if arrhythmia_type == 'normal':
            # Normal sinus rhythm
            value = 0.5 * np.sin(2 * np.pi * heart_rate / 60 * t)
            # Add QRS complex
            if t % (60 / heart_rate) < 0.1:
                value += 0.5 * np.exp(-((t % (60 / heart_rate)) * 10) ** 2)
        elif arrhythmia_type == 'afib':
            # Atrial fibrillation - irregular pattern
            value = 0.5 * np.sin(2 * np.pi * (heart_rate + random.uniform(-10, 10)) / 60 * t)
            if t % (60 / (heart_rate + random.uniform(-5, 5))) < 0.1:
                value += 0.3 * np.exp(-((t % (60 / heart_rate)) * 10) ** 2)
        elif arrhythmia_type == 'tachycardia':
            # Tachycardia - high heart rate
            value = 0.5 * np.sin(2 * np.pi * heart_rate / 60 * t)
            if t % (60 / heart_rate) < 0.08:
                value += 0.4 * np.exp(-((t % (60 / heart_rate)) * 12) ** 2)
        elif arrhythmia_type == 'bradycardia':
            # Bradycardia - low heart rate
            value = 0.4 * np.sin(2 * np.pi * heart_rate / 60 * t)
            if t % (60 / heart_rate) < 0.12:
                value += 0.3 * np.exp(-((t % (60 / heart_rate)) * 8) ** 2)
        
        # Add noise
        value += random.uniform(-0.05, 0.05)
        signal.append(round(value, 4))
    
    return signal

def generate_monthly_data():
    """Generate 1 month of data for all users"""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    conn.autocommit = False
    
    try:
        print("="*60)
        print("GENERATING 3 MONTHS OF HISTORICAL DATA")
        print("="*60)
        
        # Get all patients
        cursor.execute("SELECT patient_id, user_id FROM patients ORDER BY patient_id")
        patients = cursor.fetchall()
        
        # Get all doctors
        cursor.execute("SELECT doctor_id FROM doctors ORDER BY doctor_id")
        doctors = [d['doctor_id'] for d in cursor.fetchall()]
        
        # Get all nurses
        cursor.execute("SELECT nurse_id FROM nurses ORDER BY nurse_id")
        nurses = [n['nurse_id'] for n in cursor.fetchall()]
        
        # Get active model version
        cursor.execute("SELECT model_version_id FROM ai_model_versions WHERE is_active = TRUE LIMIT 1")
        model_result = cursor.fetchone()
        model_version_id = model_result['model_version_id'] if model_result else None
        
        if not model_version_id:
            # Create a default model version if none exists
            cursor.execute("""
                INSERT INTO ai_model_versions (version_name, model_type, accuracy, is_active, description)
                VALUES ('v1.0', 'Rule-based', 85.0, TRUE, 'Default model')
                RETURNING model_version_id
            """)
            model_version_id = cursor.fetchone()['model_version_id']
        
        print(f"\nFound {len(patients)} patients, {len(doctors)} doctors, {len(nurses)} nurses")
        print(f"Using model version: {model_version_id}")
        
        # Generate data for each patient
        total_sessions = 0
        total_readings = 0
        total_detections = 0
        
        for patient in patients:
            patient_id = patient['patient_id']
            print(f"\nGenerating data for Patient {patient_id}...")
            
            # Get device for patient
            cursor.execute("SELECT device_id FROM wearable_devices WHERE patient_id = %s LIMIT 1", (patient_id,))
            device_result = cursor.fetchone()
            device_id = device_result['device_id'] if device_result else None
            
            # Generate sessions for the past 30 days
            # Each patient gets 2-4 sessions per week
            sessions_per_week = random.randint(2, 4)
            total_sessions_for_patient = sessions_per_week * 12  # 12 weeks (approx 3 months)
            
            for session_num in range(total_sessions_for_patient):
                # Random date in the past 3 months (90 days)
                days_ago = random.randint(0, 90)
                hours_ago = random.randint(0, 23)
                start_time = datetime.now() - timedelta(days=days_ago, hours=hours_ago)
                
                # Session duration: 30 minutes to 4 hours
                duration_minutes = random.randint(30, 240)
                end_time = start_time + timedelta(minutes=duration_minutes)
                
                # Heart rate stats
                avg_hr = random.randint(60, 100)
                min_hr = avg_hr - random.randint(5, 15)
                max_hr = avg_hr + random.randint(5, 20)
                
                # Create session
                cursor.execute("""
                    INSERT INTO patient_sessions 
                    (patient_id, device_id, session_start_time, session_end_time, duration_minutes,
                     average_heart_rate, min_heart_rate, max_heart_rate, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'completed')
                    RETURNING session_id
                """, (
                    patient_id, device_id, start_time, end_time, duration_minutes,
                    avg_hr, min_hr, max_hr
                ))
                session_id = cursor.fetchone()['session_id']
                total_sessions += 1
                
                # Generate readings for this session (every 5 minutes)
                readings_count = duration_minutes // 5
                readings_count = min(readings_count, 20)  # Max 20 readings per session
                
                arrhythmia_types = ['normal', 'normal', 'normal', 'normal', 'normal', 
                                  'afib', 'tachycardia', 'bradycardia']  # Mostly normal
                
                for reading_num in range(readings_count):
                    reading_time = start_time + timedelta(minutes=reading_num * 5)
                    
                    # Determine arrhythmia type (mostly normal)
                    arr_type = random.choice(arrhythmia_types)
                    
                    # Adjust heart rate based on arrhythmia
                    if arr_type == 'tachycardia':
                        heart_rate = random.randint(100, 150)
                    elif arr_type == 'bradycardia':
                        heart_rate = random.randint(40, 60)
                    elif arr_type == 'afib':
                        heart_rate = random.randint(80, 120)
                    else:
                        heart_rate = random.randint(60, 100)
                    
                    # Generate ECG signal
                    ecg_signal = generate_ecg_signal(heart_rate, arr_type)
                    
                    # Insert reading
                    cursor.execute("""
                        INSERT INTO ecg_readings 
                        (session_id, timestamp, heart_rate, ecg_signal_data, rr_interval_ms, signal_quality)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING reading_id
                    """, (
                        session_id, reading_time, heart_rate,
                        json.dumps(ecg_signal),
                        int(60000 / heart_rate),
                        random.uniform(90, 100)
                    ))
                    reading_id = cursor.fetchone()['reading_id']
                    total_readings += 1
                    
                    # Create detection if arrhythmia
                    if arr_type != 'normal':
                        # Map to detection type
                        detection_type_map = {
                            'afib': 'Atrial Fibrillation (AFib)',
                            'tachycardia': 'Tachycardia',
                            'bradycardia': 'Bradycardia'
                        }
                        arrhythmia_type = detection_type_map.get(arr_type, 'Normal Sinus Rhythm')
                        confidence = random.uniform(75, 95)
                        # Randomize severity
                        severities = ['low', 'medium', 'high', 'critical']
                        if arr_type == 'afib':
                            severity = random.choices(severities, weights=[10, 30, 40, 20])[0]
                        elif arr_type == 'tachycardia':
                            severity = random.choices(severities, weights=[20, 50, 20, 10])[0]
                        else:
                            severity = random.choices(severities, weights=[30, 40, 20, 10])[0]
                        
                        cursor.execute("""
                            INSERT INTO arrhythmia_detections
                            (reading_id, session_id, model_version_id, arrhythmia_type, 
                             confidence_score, severity, detected_at)
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                            RETURNING detection_id
                        """, (
                            reading_id, session_id, model_version_id,
                            arrhythmia_type, confidence, severity, reading_time
                        ))
                        detection_id = cursor.fetchone()['detection_id']
                        total_detections += 1
                        
                        # Create alert for ALL severities
                        cursor.execute("""
                            INSERT INTO alerts (patient_id, detection_id, alert_type, severity, message)
                            VALUES (%s, %s, %s, %s, %s)
                        """, (
                            patient_id, detection_id, 'Arrhythmia Detected', severity,
                            f"Detected: {arrhythmia_type} ({severity}) with {confidence:.1f}% confidence"
                        ))
                
                # Commit every 10 sessions to avoid large transactions
                if session_num % 10 == 0:
                    conn.commit()
            
            print(f"  ✓ Generated {total_sessions_for_patient} sessions for patient {patient_id}")
        
        conn.commit()
        
        print("\n" + "="*60)
        print("DATA GENERATION COMPLETE!")
        print("="*60)
        print(f"Total Sessions: {total_sessions}")
        print(f"Total Readings: {total_readings}")
        print(f"Total Detections: {total_detections}")
        print("="*60)
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error generating data: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    generate_monthly_data()

