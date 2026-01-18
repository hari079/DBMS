import os
import psycopg2
from dotenv import load_dotenv

# Load env vars
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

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
        print(f"Error connecting to database: {e}")
        return None

def update_schema():
    conn = get_db_connection()
    if not conn:
        return

    cursor = conn.cursor()
    
    print("Updating schema for Login Throttling...")
    
    try:
        # Add failed_login_attempts
        cursor.execute("""
            ALTER TABLE users 
            ADD COLUMN IF NOT EXISTS failed_login_attempts INT DEFAULT 0;
        """)
        print("✓ Added failed_login_attempts column")

        # Add locked_until
        cursor.execute("""
            ALTER TABLE users 
            ADD COLUMN IF NOT EXISTS locked_until TIMESTAMP;
        """)
        print("✓ Added locked_until column")

        conn.commit()
        print("Schema update completed successfully.")

    except Exception as e:
        print(f"Error updating schema: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    update_schema()
