"""
Generate Report Cards
Generates Markdown reports for Doctors, Nurses, and Patients based on 3 months of data.
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'cardiac_monitoring'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'postgres'),
        port=os.getenv('DB_PORT', '5432')
    )

def generate_reports():
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    reports_dir = "generated_reports"
    if not os.path.exists(reports_dir):
        os.makedirs(reports_dir)
        
    print(f"Generating reports in '{reports_dir}'...")

    try:
        # ==================== DOCTOR REPORTS ====================
        cursor.execute("SELECT * FROM doctors")
        doctors = cursor.fetchall()

        for doctor in doctors:
            doc_id = doctor['doctor_id']
            doc_name = f"{doctor['first_name']} {doctor['last_name']}"
            filename = f"{reports_dir}/Doctor_{doc_id}_{doctor['last_name']}_Report.md"
            
            # Get assigned patients
            cursor.execute("""
                SELECT p.patient_id, p.first_name, p.last_name, p.date_of_birth
                FROM patients p
                JOIN doctor_patient_assignments dpa ON p.patient_id = dpa.patient_id
                WHERE dpa.doctor_id = %s AND dpa.status = 'active'
            """, (doc_id,))
            patients = cursor.fetchall()
            
            # Get assigned nurses
            cursor.execute("""
                SELECT n.nurse_id, n.first_name, n.last_name, n.department
                FROM nurses n
                JOIN doctor_nurse_assignments dna ON n.nurse_id = dna.nurse_id
                WHERE dna.doctor_id = %s AND dna.status = 'active'
            """, (doc_id,))
            nurses = cursor.fetchall()
            
            with open(filename, 'w') as f:
                f.write(f"# Doctor Report Card: {doc_name}\n")
                f.write(f"**Specialization:** {doctor['specialization']}  \n")
                f.write(f"**License:** {doctor['license_number']}  \n")
                f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d')}\n\n")
                
                f.write("## Assigned Team\n")
                if nurses:
                    for n in nurses:
                        f.write(f"- Nurse {n['first_name']} {n['last_name']} ({n['department']})\n")
                else:
                    f.write("_No nurses assigned._\n")
                
                f.write("\n## Patient Panel Summary\n")
                f.write(f"**Total Patients:** {len(patients)}\n\n")
                
                for p in patients:
                    p_id = p['patient_id']
                    p_name = f"{p['first_name']} {p['last_name']}"
                    
                    # Get stats for this patient
                    cursor.execute("""
                        SELECT count(*) as session_count, 
                               avg(average_heart_rate) as avg_hr,
                               max(max_heart_rate) as peak_hr
                        FROM patient_sessions 
                        WHERE patient_id = %s
                    """, (p_id,))
                    stats = cursor.fetchone()
                    
                    # Get arrhythmia counts
                    cursor.execute("""
                        SELECT arrhythmia_type, count(*) as count
                        FROM arrhythmia_detections ad
                        JOIN patient_sessions ps ON ad.session_id = ps.session_id
                        WHERE ps.patient_id = %s
                        GROUP BY arrhythmia_type
                    """, (p_id,))
                    arrhythmias = cursor.fetchall()
                    
                    f.write(f"### Patient: {p_name} (ID: {p_id})\n")
                    f.write(f"- **Sessions Recorded:** {stats['session_count']}\n")
                    f.write(f"- **Avg Heart Rate:** {int(stats['avg_hr']) if stats['avg_hr'] else 'N/A'} bpm\n")
                    f.write(f"- **Peak Heart Rate:** {stats['peak_hr']} bpm\n")
                    
                    if arrhythmias:
                        f.write("- **Arrhythmias Detected:**\n")
                        for arr in arrhythmias:
                            f.write(f"  - {arr['arrhythmia_type']}: {arr['count']}\n")
                    else:
                        f.write("- **Arrhythmias Detected:** None\n")
                    f.write("\n")

        print(f"✓ Generated {len(doctors)} Doctor reports.")

        # ==================== NURSE REPORTS ====================
        cursor.execute("SELECT * FROM nurses")
        nurses = cursor.fetchall()

        for nurse in nurses:
            nurse_id = nurse['nurse_id']
            nurse_name = f"Nurse {nurse['first_name']} {nurse['last_name']}"
            filename = f"{reports_dir}/Nurse_{nurse_id}_{nurse['last_name']}_Report.md"
            
            # Get assigned patients
            cursor.execute("""
                SELECT p.patient_id, p.first_name, p.last_name
                FROM patients p
                JOIN nurse_patient_assignments npa ON p.patient_id = npa.patient_id
                WHERE npa.nurse_id = %s AND npa.status = 'active'
            """, (nurse_id,))
            patients = cursor.fetchall()
            
            # Get supervising doctor
            cursor.execute("""
                SELECT d.first_name, d.last_name
                FROM doctors d
                JOIN doctor_nurse_assignments dna ON d.doctor_id = dna.doctor_id
                WHERE dna.nurse_id = %s AND dna.status = 'active'
            """, (nurse_id,))
            doctor = cursor.fetchone()
            doc_name = f"{doctor['first_name']} {doctor['last_name']}" if doctor else "None"
            
            with open(filename, 'w') as f:
                f.write(f"# Nurse Report Card: {nurse_name}\n")
                f.write(f"**Department:** {nurse['department']}  \n")
                f.write(f"**Supervising Doctor:** {doc_name}  \n")
                f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d')}\n\n")
                
                f.write("## Assigned Patients\n")
                if patients:
                    for p in patients:
                        # Get latest alert
                        cursor.execute("""
                            SELECT message, severity, created_at
                            FROM alerts
                            WHERE patient_id = %s
                            ORDER BY created_at DESC LIMIT 1
                        """, (p['patient_id'],))
                        last_alert = cursor.fetchone()
                        
                        f.write(f"### {p['first_name']} {p['last_name']} (ID: {p['patient_id']})\n")
                        if last_alert:
                            f.write(f"- **Latest Alert:** {last_alert['message']} ({last_alert['severity'].upper()})\n")
                        else:
                            f.write("- **Latest Alert:** None\n")
                else:
                    f.write("_No patients assigned._\n")
                    
        print(f"✓ Generated {len(nurses)} Nurse reports.")

        # ==================== PATIENT REPORTS ====================
        cursor.execute("SELECT * FROM patients")
        patients = cursor.fetchall()

        for patient in patients:
            p_id = patient['patient_id']
            p_name = f"{patient['first_name']} {patient['last_name']}"
            filename = f"{reports_dir}/Patient_{p_id}_{patient['last_name']}_Report.md"
            
            # Get assigned doctor
            cursor.execute("""
                SELECT d.first_name, d.last_name
                FROM doctors d
                JOIN doctor_patient_assignments dpa ON d.doctor_id = dpa.doctor_id
                WHERE dpa.patient_id = %s AND dpa.status = 'active'
            """, (p_id,))
            doctor = cursor.fetchone()
            doc_name = f"Dr. {doctor['first_name']} {doctor['last_name']}" if doctor else "None"
            
            with open(filename, 'w') as f:
                f.write(f"# Patient Health Report: {p_name}\n")
                f.write(f"**Patient ID:** {p_id}  \n")
                f.write(f"**Primary Doctor:** {doc_name}  \n")
                f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d')}\n\n")
                
                # Health Summary
                cursor.execute("""
                    SELECT count(*) as session_count, 
                           min(session_start_time) as first_session,
                           max(session_start_time) as last_session,
                           avg(average_heart_rate) as avg_hr
                    FROM patient_sessions 
                    WHERE patient_id = %s
                """, (p_id,))
                stats = cursor.fetchone()
                
                f.write("## Monitoring Summary (Last 3 Months)\n")
                f.write(f"- **Total Monitoring Sessions:** {stats['session_count']}\n")
                if stats['first_session']:
                    f.write(f"- **Monitoring Period:** {stats['first_session'].strftime('%Y-%m-%d')} to {stats['last_session'].strftime('%Y-%m-%d')}\n")
                f.write(f"- **Average Heart Rate:** {int(stats['avg_hr']) if stats['avg_hr'] else 'N/A'} bpm\n")
                
                # Arrhythmia History
                f.write("\n## Arrhythmia History\n")
                cursor.execute("""
                    SELECT arrhythmia_type, count(*) as count, max(detected_at) as last_detected
                    FROM arrhythmia_detections ad
                    JOIN patient_sessions ps ON ad.session_id = ps.session_id
                    WHERE ps.patient_id = %s
                    GROUP BY arrhythmia_type
                    ORDER BY count DESC
                """, (p_id,))
                arrhythmias = cursor.fetchall()
                
                if arrhythmias:
                    f.write("| Type | Count | Last Detected |\n")
                    f.write("|------|-------|---------------|\n")
                    for arr in arrhythmias:
                        f.write(f"| {arr['arrhythmia_type']} | {arr['count']} | {arr['last_detected'].strftime('%Y-%m-%d %H:%M')} |\n")
                else:
                    f.write("No arrhythmias detected.\n")

        print(f"✓ Generated {len(patients)} Patient reports.")
        print(f"\nAll reports generated in '{reports_dir}'")

    except Exception as e:
        print(f"Error generating reports: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    generate_reports()
