"""
Complete Database Setup - Run this to set up everything from scratch
This script will:
1. Fix the user_type constraint
2. Create missing tables (nurses, relationship tables)
3. Verify all tables exist
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def complete_setup():
    """Complete database setup"""
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
        
        cursor = conn.cursor()
        
        print("="*60)
        print("COMPLETE DATABASE SETUP")
        print("="*60)
        
        # Step 1: Fix user_type constraint
        print("\n1. Fixing user_type constraint...")
        try:
            cursor.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_user_type_check")
            print("  ✓ Dropped old constraint")
        except Exception as e:
            print(f"  - Note: {e}")
        
        cursor.execute("""
            ALTER TABLE users ADD CONSTRAINT users_user_type_check 
            CHECK (user_type IN ('admin', 'doctor', 'patient', 'nurse'))
        """)
        print("  ✓ Added new constraint with 'nurse'")
        
        # Step 2: Create nurses table if it doesn't exist
        print("\n2. Creating nurses table...")
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'nurses'
            )
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("""
                CREATE TABLE nurses (
                    nurse_id SERIAL PRIMARY KEY,
                    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
                    first_name VARCHAR(50) NOT NULL,
                    last_name VARCHAR(50) NOT NULL,
                    license_number VARCHAR(50) UNIQUE NOT NULL,
                    department VARCHAR(100),
                    phone VARCHAR(20),
                    hospital_name VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("  ✓ Created nurses table")
        else:
            print("  ✓ Nurses table already exists")
        
        # Step 3: Create relationship tables
        print("\n3. Creating relationship tables...")
        
        # Check and create doctor_nurse_assignments
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'doctor_nurse_assignments'
            )
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("""
                CREATE TABLE doctor_nurse_assignments (
                    assignment_id SERIAL PRIMARY KEY,
                    doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE CASCADE,
                    nurse_id INTEGER REFERENCES nurses(nurse_id) ON DELETE CASCADE,
                    assigned_date DATE DEFAULT CURRENT_DATE,
                    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
                    UNIQUE(doctor_id, nurse_id)
                )
            """)
            print("  ✓ Created doctor_nurse_assignments table")
        else:
            print("  ✓ doctor_nurse_assignments table already exists")
        
        # Check and create nurse_patient_assignments
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'nurse_patient_assignments'
            )
        """)
        if not cursor.fetchone()[0]:
            cursor.execute("""
                CREATE TABLE nurse_patient_assignments (
                    assignment_id SERIAL PRIMARY KEY,
                    nurse_id INTEGER REFERENCES nurses(nurse_id) ON DELETE CASCADE,
                    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
                    assigned_date DATE DEFAULT CURRENT_DATE,
                    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
                    UNIQUE(nurse_id, patient_id)
                )
            """)
            print("  ✓ Created nurse_patient_assignments table")
        else:
            print("  ✓ nurse_patient_assignments table already exists")
        
        # Step 4: Verify all tables exist
        print("\n4. Verifying all tables...")
        required_tables = [
            'users', 'patients', 'doctors', 'nurses',
            'doctor_patient_assignments', 'doctor_nurse_assignments', 
            'nurse_patient_assignments', 'wearable_devices', 
            'patient_sessions', 'ecg_readings', 'arrhythmia_detections',
            'alerts', 'medications', 'patient_medications', 'ai_model_versions'
        ]
        
        missing_tables = []
        for table in required_tables:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' 
                    AND table_name = %s
                )
            """, (table,))
            if cursor.fetchone()[0]:
                print(f"  ✓ {table}")
            else:
                print(f"  ✗ {table} - MISSING")
                missing_tables.append(table)
        
        conn.commit()
        
        if missing_tables:
            print(f"\n⚠️  Warning: {len(missing_tables)} table(s) are missing:")
            for table in missing_tables:
                print(f"   - {table}")
            print("\nPlease run the full schema.sql to create all tables:")
            print("   psql -U postgres -d cardiac_monitoring -f database/schema.sql")
        else:
            print("\n✅ All required tables exist!")
        
        print("\n" + "="*60)
        print("SETUP COMPLETE!")
        print("="*60)
        print("\nNext step: Run sample data generator")
        print("   python database/generate_sample_data.py")
        print("="*60)
        
        cursor.close()
        conn.close()
        
    except psycopg2.Error as e:
        print(f"\n❌ Error during setup: {e}")
        raise

if __name__ == "__main__":
    complete_setup()

