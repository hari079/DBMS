"""
Create missing tables (especially nurses table) if they don't exist
Run this if you get "relation does not exist" errors
"""
import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def create_missing_tables():
    """Create missing tables"""
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
        
        cursor = conn.cursor()
        
        print("Creating missing tables...")
        
        # Create nurses table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nurses (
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
        print("  ✓ Created/verified nurses table")
        
        # Create doctor_nurse_assignments if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS doctor_nurse_assignments (
                assignment_id SERIAL PRIMARY KEY,
                doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE CASCADE,
                nurse_id INTEGER REFERENCES nurses(nurse_id) ON DELETE CASCADE,
                assigned_date DATE DEFAULT CURRENT_DATE,
                status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
                UNIQUE(doctor_id, nurse_id)
            )
        """)
        print("  ✓ Created/verified doctor_nurse_assignments table")
        
        # Create nurse_patient_assignments if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nurse_patient_assignments (
                assignment_id SERIAL PRIMARY KEY,
                nurse_id INTEGER REFERENCES nurses(nurse_id) ON DELETE CASCADE,
                patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
                assigned_date DATE DEFAULT CURRENT_DATE,
                status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
                UNIQUE(nurse_id, patient_id)
            )
        """)
        print("  ✓ Created/verified nurse_patient_assignments table")
        
        conn.commit()
        print("\n✅ All tables created successfully!")
        
        cursor.close()
        conn.close()
        
    except psycopg2.Error as e:
        print(f"\n❌ Error creating tables: {e}")
        print("\nNote: Make sure you've run the main schema.sql first!")
        print("Run: psql -U postgres -d cardiac_monitoring -f database/schema.sql")
        raise

if __name__ == "__main__":
    create_missing_tables()

