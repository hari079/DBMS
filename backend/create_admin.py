import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from flask_bcrypt import Bcrypt
import psycopg2
from dotenv import load_dotenv

# Load .env
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

def create_admin(username, email, password):
    conn = psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'cardiac_monitoring'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', 'postgres'),
        port=os.getenv('DB_PORT', '5432')
    )
    cur = conn.cursor()
    bcrypt = Bcrypt()
    password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    try:
        cur.execute(
            "INSERT INTO users (username, email, password_hash, user_type) VALUES (%s, %s, %s, 'admin') RETURNING user_id",
            (username, email, password_hash)
        )
        user_id = cur.fetchone()[0]
        conn.commit()
        print(f"Admin user {username} created successfully with ID {user_id}")
    except Exception as e:
        print(f"Error creating admin: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    create_admin("admin", "admin@hospital.com", "admin123")
