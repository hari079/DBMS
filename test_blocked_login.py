import requests
import psycopg2
import json

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host='localhost',
            database='cardiac_monitoring',
            user='postgres',
            password='chinna01',
            port='5432'
        )
        return conn
    except Exception as e:
        print(f"DB Connection failed: {e}")
        return None

def test_blocked_login():
    # 1. Register a user
    register_url = "http://localhost:5000/api/auth/register"
    username = "blocked_user_test"
    password = "password123"
    
    reg_data = {
        "username": username,
        "email": "blocked@example.com",
        "password": password,
        "first_name": "Blocked",
        "last_name": "User",
        "user_type": "patient",
        "date_of_birth": "1990-01-01"
    }
    
    # Clean up first if exists
    conn = get_db_connection()
    if conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE username = %s", (username,))
        conn.commit()
        cur.close()
        conn.close()

    requests.post(register_url, json=reg_data)
    
    # 2. Deactivate the user
    conn = get_db_connection()
    if conn:
        cur = conn.cursor()
        cur.execute("UPDATE users SET is_active = FALSE WHERE username = %s", (username,))
        conn.commit()
        cur.close()
        conn.close()
    
    # 3. Try to login
    login_url = "http://localhost:5000/api/auth/login"
    login_data = {
        "username": username,
        "password": password
    }
    
    response = requests.post(login_url, json=login_data)
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    
    if response.status_code == 403 and response.json().get('error') == 'Your access has been blocked':
        print("TEST PASSED: Blocked user correctly received 403 and blocked message.")
    else:
        print("TEST FAILED: Did not receive expected blocking response.")

if __name__ == "__main__":
    test_blocked_login()
