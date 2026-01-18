"""
Generate Sample Data with Login Credentials
Creates sample patients, doctors, and nurses with known login credentials
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from flask_bcrypt import Bcrypt
from datetime import datetime, timedelta
import random
import json
import numpy as np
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

def generate_sample_data():
    """Generate sample data with credentials"""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    credentials = {
        'patients': [],
        'doctors': [],
        'nurses': []
    }
    
    try:
        print("Generating sample data...")
        
        # ==================== PATIENTS ====================
        print("\n1. Creating Patients...")
        patients_data = [
            {'username': 'patient1', 'email': 'patient1@example.com', 'password': 'patient123', 
             'first_name': 'John', 'last_name': 'Doe', 'dob': '1985-03-15', 'gender': 'Male', 'phone': '555-0101'},
            {'username': 'patient2', 'email': 'patient2@example.com', 'password': 'patient123',
             'first_name': 'Sarah', 'last_name': 'Smith', 'dob': '1990-07-22', 'gender': 'Female', 'phone': '555-0102'},
            {'username': 'patient3', 'email': 'patient3@example.com', 'password': 'patient123',
             'first_name': 'Michael', 'last_name': 'Johnson', 'dob': '1978-11-08', 'gender': 'Male', 'phone': '555-0103'},
            {'username': 'patient4', 'email': 'patient4@example.com', 'password': 'patient123',
             'first_name': 'Emily', 'last_name': 'Williams', 'dob': '1992-05-30', 'gender': 'Female', 'phone': '555-0104'},
        ]
        
        for p_data in patients_data:
            password_hash = bcrypt.generate_password_hash(p_data['password']).decode('utf-8')
            
            # Check if user exists
            cursor.execute("SELECT user_id FROM users WHERE username = %s", (p_data['username'],))
            existing = cursor.fetchone()
            
            if existing:
                print(f"  - {p_data['username']} already exists, skipping...")
                # Get patient_id for existing user
                cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (existing['user_id'],))
                patient_result = cursor.fetchone()
                credentials['patients'].append({
                    'username': p_data['username'],
                    'password': p_data['password'],
                    'email': p_data['email'],
                    'patient_id': patient_result['patient_id'] if patient_result else None
                })
                continue
            
            # Insert user
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, user_type)
                VALUES (%s, %s, %s, 'patient')
                RETURNING user_id
            """, (p_data['username'], p_data['email'], password_hash))
            user_id = cursor.fetchone()['user_id']
            
            # Insert patient
            cursor.execute("""
                INSERT INTO patients (user_id, first_name, last_name, date_of_birth, gender, phone, medical_history)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING patient_id
            """, (
                user_id, p_data['first_name'], p_data['last_name'], 
                p_data['dob'], p_data['gender'], p_data['phone'],
                'Hypertension, Regular monitoring required'
            ))
            patient_id = cursor.fetchone()['patient_id']
            
            credentials['patients'].append({
                'username': p_data['username'],
                'password': p_data['password'],
                'email': p_data['email'],
                'patient_id': patient_id
            })
            print(f"  ✓ Created patient: {p_data['username']} (ID: {patient_id})")
        
        # ==================== DOCTORS ====================
        print("\n2. Creating Doctors...")
        doctors_data = [
            {'username': 'doctor1', 'email': 'doctor1@example.com', 'password': 'doctor123',
             'first_name': 'Dr. Jane', 'last_name': 'Smith', 'license': 'MD12345', 
             'specialization': 'Cardiology', 'phone': '555-0201'},
            {'username': 'doctor2', 'email': 'doctor2@example.com', 'password': 'doctor123',
             'first_name': 'Dr. Robert', 'last_name': 'Anderson', 'license': 'MD12346',
             'specialization': 'Cardiac Electrophysiology', 'phone': '555-0202'},
            {'username': 'doctor3', 'email': 'doctor3@example.com', 'password': 'doctor123',
             'first_name': 'Dr. Lisa', 'last_name': 'Martinez', 'license': 'MD12347',
             'specialization': 'Cardiology', 'phone': '555-0203'},
        ]
        
        for d_data in doctors_data:
            password_hash = bcrypt.generate_password_hash(d_data['password']).decode('utf-8')
            
            # Check if user exists
            cursor.execute("SELECT user_id FROM users WHERE username = %s", (d_data['username'],))
            existing = cursor.fetchone()
            
            if existing:
                print(f"  - {d_data['username']} already exists, skipping...")
                # Get doctor_id for existing user
                cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (existing['user_id'],))
                doctor_result = cursor.fetchone()
                credentials['doctors'].append({
                    'username': d_data['username'],
                    'password': d_data['password'],
                    'email': d_data['email'],
                    'doctor_id': doctor_result['doctor_id'] if doctor_result else None
                })
                continue
            
            # Insert user
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, user_type)
                VALUES (%s, %s, %s, 'doctor')
                RETURNING user_id
            """, (d_data['username'], d_data['email'], password_hash))
            user_id = cursor.fetchone()['user_id']
            
            # Insert doctor
            cursor.execute("""
                INSERT INTO doctors (user_id, first_name, last_name, license_number, specialization, phone, hospital_name)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING doctor_id
            """, (
                user_id, d_data['first_name'], d_data['last_name'],
                d_data['license'], d_data['specialization'], d_data['phone'],
                'RV Medical Center'
            ))
            doctor_id = cursor.fetchone()['doctor_id']
            
            credentials['doctors'].append({
                'username': d_data['username'],
                'password': d_data['password'],
                'email': d_data['email'],
                'doctor_id': doctor_id
            })
            print(f"  ✓ Created doctor: {d_data['username']} (ID: {doctor_id})")
        
        # ==================== NURSES ====================
        print("\n3. Creating Nurses...")
        nurses_data = [
            {'username': 'nurse1', 'email': 'nurse1@example.com', 'password': 'nurse123',
             'first_name': 'Mary', 'last_name': 'Johnson', 'license': 'RN12345',
             'department': 'Cardiac Care Unit', 'phone': '555-0301'},
            {'username': 'nurse2', 'email': 'nurse2@example.com', 'password': 'nurse123',
             'first_name': 'James', 'last_name': 'Wilson', 'license': 'RN12346',
             'department': 'Emergency Department', 'phone': '555-0302'},
            {'username': 'nurse3', 'email': 'nurse3@example.com', 'password': 'nurse123',
             'first_name': 'Patricia', 'last_name': 'Davis', 'license': 'RN12347',
             'department': 'Cardiac Care Unit', 'phone': '555-0303'},
        ]
        
        for n_data in nurses_data:
            password_hash = bcrypt.generate_password_hash(n_data['password']).decode('utf-8')
            
            # Check if user exists
            cursor.execute("SELECT user_id FROM users WHERE username = %s", (n_data['username'],))
            existing = cursor.fetchone()
            
            if existing:
                print(f"  - {n_data['username']} already exists, skipping...")
                # Get nurse_id for existing user
                cursor.execute("SELECT nurse_id FROM nurses WHERE user_id = %s", (existing['user_id'],))
                nurse_result = cursor.fetchone()
                credentials['nurses'].append({
                    'username': n_data['username'],
                    'password': n_data['password'],
                    'email': n_data['email'],
                    'nurse_id': nurse_result['nurse_id'] if nurse_result else None
                })
                continue
            
            # Insert user
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, user_type)
                VALUES (%s, %s, %s, 'nurse')
                RETURNING user_id
            """, (n_data['username'], n_data['email'], password_hash))
            user_id = cursor.fetchone()['user_id']
            
            # Insert nurse
            cursor.execute("""
                INSERT INTO nurses (user_id, first_name, last_name, license_number, department, phone, hospital_name)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING nurse_id
            """, (
                user_id, n_data['first_name'], n_data['last_name'],
                n_data['license'], n_data['department'], n_data['phone'],
                'RV Medical Center'
            ))
            nurse_id = cursor.fetchone()['nurse_id']
            
            credentials['nurses'].append({
                'username': n_data['username'],
                'password': n_data['password'],
                'email': n_data['email'],
                'nurse_id': nurse_id
            })
            print(f"  ✓ Created nurse: {n_data['username']} (ID: {nurse_id})")
        
        # ==================== ASSIGN PATIENTS TO DOCTORS ====================
        print("\n4. Assigning patients to doctors...")
        # Use patient_ids from credentials if available, otherwise query
        all_patients = [p.get('patient_id') for p in credentials['patients'] if p.get('patient_id')]
        if not all_patients:
            cursor.execute("SELECT patient_id FROM patients ORDER BY patient_id")
            all_patients = [p['patient_id'] for p in cursor.fetchall()]
        
        all_doctors = [d.get('doctor_id') for d in credentials['doctors'] if d.get('doctor_id')]
        if not all_doctors:
            cursor.execute("SELECT doctor_id FROM doctors ORDER BY doctor_id")
            all_doctors = [d['doctor_id'] for d in cursor.fetchall()]
        
        for i, patient_id in enumerate(all_patients):
            if not patient_id:
                continue
            doctor_id = all_doctors[i % len(all_doctors)] if all_doctors else None
            if not doctor_id:
                continue
            try:
                cursor.execute("""
                    INSERT INTO doctor_patient_assignments (doctor_id, patient_id, assigned_date, status)
                    VALUES (%s, %s, %s, 'active')
                    ON CONFLICT (doctor_id, patient_id) DO NOTHING
                """, (doctor_id, patient_id, datetime.now().date()))
                if cursor.rowcount > 0:
                    print(f"  ✓ Assigned patient {patient_id} to doctor {doctor_id}")
                else:
                    print(f"  - Patient {patient_id} already assigned to doctor {doctor_id}")
            except Exception as e:
                conn.rollback()
                print(f"  - Error assigning patient {patient_id} to doctor {doctor_id}: {e}")
        
        # ==================== ASSIGN NURSES TO DOCTORS ====================
        print("\n5. Assigning nurses to doctors...")
        all_nurses = [n.get('nurse_id') for n in credentials['nurses'] if n.get('nurse_id')]
        if not all_nurses:
            cursor.execute("SELECT nurse_id FROM nurses ORDER BY nurse_id")
            all_nurses = [n['nurse_id'] for n in cursor.fetchall()]
        
        for i, nurse_id in enumerate(all_nurses):
            if not nurse_id:
                continue
            doctor_id = all_doctors[i % len(all_doctors)] if all_doctors else None
            if not doctor_id:
                continue
            try:
                cursor.execute("""
                    INSERT INTO doctor_nurse_assignments (doctor_id, nurse_id, assigned_date, status)
                    VALUES (%s, %s, %s, 'active')
                    ON CONFLICT (doctor_id, nurse_id) DO NOTHING
                """, (doctor_id, nurse_id, datetime.now().date()))
                if cursor.rowcount > 0:
                    print(f"  ✓ Assigned nurse {nurse_id} to doctor {doctor_id}")
                else:
                    print(f"  - Nurse {nurse_id} already assigned to doctor {doctor_id}")
            except Exception as e:
                conn.rollback()
                print(f"  - Error assigning nurse {nurse_id} to doctor {doctor_id}: {e}")
        
        # ==================== ASSIGN NURSES TO PATIENTS ====================
        print("\n6. Assigning nurses to patients...")
        # Assign each nurse to 1-2 patients
        for i, nurse_id in enumerate(all_nurses):
            if not nurse_id:
                continue
            # Each nurse gets 2 patients (round-robin)
            start_idx = i * 2
            for j in range(2):
                if start_idx + j < len(all_patients):
                    patient_id = all_patients[start_idx + j]
                    if not patient_id:
                        continue
                    try:
                        cursor.execute("""
                            INSERT INTO nurse_patient_assignments (nurse_id, patient_id, assigned_date, status)
                            VALUES (%s, %s, %s, 'active')
                            ON CONFLICT (nurse_id, patient_id) DO NOTHING
                        """, (nurse_id, patient_id, datetime.now().date()))
                        if cursor.rowcount > 0:
                            print(f"  ✓ Assigned nurse {nurse_id} to patient {patient_id}")
                        else:
                            print(f"  - Nurse {nurse_id} already assigned to patient {patient_id}")
                    except Exception as e:
                        conn.rollback()
                        print(f"  - Error assigning nurse {nurse_id} to patient {patient_id}: {e}")
        
        # ==================== CREATE DEVICES ====================
        print("\n7. Creating wearable devices...")
        cursor.execute("SELECT patient_id FROM patients ORDER BY patient_id LIMIT 3")
        patients_with_devices = [p['patient_id'] for p in cursor.fetchall()]
        
        for i, patient_id in enumerate(patients_with_devices):
            device_serial = f'DEV{str(i+1).zfill(3)}'
            try:
                cursor.execute("""
                    INSERT INTO wearable_devices (patient_id, device_serial_number, device_type, 
                                                   manufacturer, model, battery_level, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING device_id
                """, (
                    patient_id, device_serial, 'ECG Monitor',
                    'CardioTech', 'CT-2024', random.randint(70, 100), True
                ))
                device_id = cursor.fetchone()['device_id']
                print(f"  ✓ Created device {device_serial} for patient {patient_id}")
            except psycopg2.IntegrityError:
                conn.rollback()
                print(f"  - Device {device_serial} already exists")
        
        # ==================== CREATE SAMPLE SESSIONS ====================
        print("\n8. Creating sample monitoring sessions...")
        cursor.execute("SELECT patient_id FROM patients ORDER BY patient_id LIMIT 2")
        patients_for_sessions = [p['patient_id'] for p in cursor.fetchall()]
        
        cursor.execute("SELECT device_id FROM wearable_devices ORDER BY device_id LIMIT 2")
        devices = [d['device_id'] for d in cursor.fetchall()]
        
        for i, patient_id in enumerate(patients_for_sessions):
            device_id = devices[i] if i < len(devices) else None
            start_time = datetime.now() - timedelta(days=random.randint(1, 7), hours=random.randint(0, 23))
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
            session_id = cursor.fetchone()['session_id']
            print(f"  ✓ Created session {session_id} for patient {patient_id}")
        
        conn.commit()
        
        # ==================== PRINT RELATIONSHIPS ====================
        print("\n9. Relationship Summary:")
        cursor.execute("""
            SELECT d.doctor_id, d.first_name || ' ' || d.last_name as doctor_name,
                   COUNT(DISTINCT dpa.patient_id) as patient_count,
                   COUNT(DISTINCT dna.nurse_id) as nurse_count
            FROM doctors d
            LEFT JOIN doctor_patient_assignments dpa ON d.doctor_id = dpa.doctor_id AND dpa.status = 'active'
            LEFT JOIN doctor_nurse_assignments dna ON d.doctor_id = dna.doctor_id AND dna.status = 'active'
            GROUP BY d.doctor_id, d.first_name, d.last_name
        """)
        relationships = cursor.fetchall()
        for rel in relationships:
            print(f"  Doctor {rel['doctor_name']} (ID: {rel['doctor_id']}): {rel['patient_count']} patients, {rel['nurse_count']} nurses")
        
        cursor.execute("""
            SELECT n.nurse_id, n.first_name || ' ' || n.last_name as nurse_name,
                   COUNT(DISTINCT npa.patient_id) as patient_count
            FROM nurses n
            LEFT JOIN nurse_patient_assignments npa ON n.nurse_id = npa.nurse_id AND npa.status = 'active'
            GROUP BY n.nurse_id, n.first_name, n.last_name
        """)
        nurse_rels = cursor.fetchall()
        for rel in nurse_rels:
            print(f"  Nurse {rel['nurse_name']} (ID: {rel['nurse_id']}): {rel['patient_count']} patients")
        
        # ==================== PRINT CREDENTIALS ====================
        print("\n" + "="*60)
        print("SAMPLE DATA GENERATED SUCCESSFULLY!")
        print("="*60)
        print("\n📋 LOGIN CREDENTIALS:")
        print("\n👤 PATIENTS:")
        for p in credentials['patients']:
            print(f"   Username: {p['username']:<15} Password: {p['password']:<15} Email: {p['email']}")
        
        print("\n👨‍⚕️ DOCTORS:")
        for d in credentials['doctors']:
            print(f"   Username: {d['username']:<15} Password: {d['password']:<15} Email: {d['email']}")
        
        print("\n👩‍⚕️ NURSES:")
        for n in credentials['nurses']:
            print(f"   Username: {n['username']:<15} Password: {n['password']:<15} Email: {n['email']}")
        
        print("\n" + "="*60)
        print("All passwords are: patient123, doctor123, or nurse123")
        print("="*60)
        
        # Save credentials to file
        with open('sample_credentials.txt', 'w') as f:
            f.write("="*60 + "\n")
            f.write("SAMPLE LOGIN CREDENTIALS\n")
            f.write("="*60 + "\n\n")
            f.write("PATIENTS:\n")
            for p in credentials['patients']:
                f.write(f"  Username: {p['username']:<15} Password: {p['password']:<15} Email: {p['email']}\n")
            f.write("\nDOCTORS:\n")
            for d in credentials['doctors']:
                f.write(f"  Username: {d['username']:<15} Password: {d['password']:<15} Email: {d['email']}\n")
            f.write("\nNURSES:\n")
            for n in credentials['nurses']:
                f.write(f"  Username: {n['username']:<15} Password: {n['password']:<15} Email: {n['email']}\n")
        
        print("\n✓ Credentials saved to 'sample_credentials.txt'")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error generating sample data: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    generate_sample_data()

