"""
Fix database constraint and setup relationships
Run this to fix the nurse constraint issue and ensure all tables exist
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def fix_database():
    """Fix the user_type constraint and create relationship tables"""
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
        
        cursor = conn.cursor()
        
        print("Fixing user_type constraint...")
        # Drop existing constraint
        try:
            cursor.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_user_type_check")
            print("  ✓ Dropped old constraint")
        except Exception as e:
            print(f"  - Constraint may not exist: {e}")
        
        # Add new constraint with nurse
        cursor.execute("""
            ALTER TABLE users ADD CONSTRAINT users_user_type_check 
            CHECK (user_type IN ('admin', 'doctor', 'patient', 'nurse'))
        """)
        print("  ✓ Added new constraint with 'nurse'")
        
        # Check if nurses table exists, if not create it
        print("\nChecking for nurses table...")
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'nurses'
            )
        """)
        nurses_table_exists = cursor.fetchone()[0]
        
        if not nurses_table_exists:
            print("  - Nurses table does not exist, creating...")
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
        
        # Create relationship tables if they don't exist
        print("\nCreating relationship tables...")
        
        # Check if doctor_nurse_assignments exists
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
        
        # Check if nurse_patient_assignments exists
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
        
        conn.commit()
        print("\n✅ Database fixed successfully!")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"\n❌ Error fixing database: {e}")
        raise

if __name__ == "__main__":
    fix_database()

