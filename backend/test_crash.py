
import sys
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
load_dotenv()

def test_invalid_user():
    print("--- Testing Invalid User ID ---")
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
    except Exception as e:
        print(f"Connection Error: {e}")
        return

    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    # Simulate get_dashboard_stats with invalid user_id
    user_id = 999999
    
    print(f"Querying for user_id: {user_id}")
    try:
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        # This is the line in app.py that would crash
        print(f"User Type: {user['user_type']}")
        
    except TypeError as e:
        print(f"CAUGHT EXPECTED CRASH: {e}")
        print("Conclusion: Backend crashes (500) if user_id from token doesn't exist.")
    except Exception as e:
        print(f"Other Error: {e}")
    
    conn.close()

if __name__ == "__main__":
    test_invalid_user()
