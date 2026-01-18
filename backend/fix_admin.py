import os
import psycopg2
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

# Load .env
load_dotenv()

def update_admin():
    conn = psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'cardiac_monitoring'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'chinna01'),
        port=os.getenv('DB_PORT', '5432')
    )
    cur = conn.cursor()
    bcrypt = Bcrypt()
    password_hash = bcrypt.generate_password_hash('admin123').decode('utf-8')
    
    try:
        cur.execute(
            "UPDATE users SET password_hash = %s WHERE username = 'admin'",
            (password_hash,)
        )
        conn.commit()
        print("Admin user password updated successfully")
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    update_admin()
