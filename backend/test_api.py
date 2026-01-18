
import sys
import json
import requests
import time

BASE_URL = "http://localhost:5000/api"

def test_api():
    print("--- Testing API Live ---")
    
    # 1. Login
    print("1. Logging in as patient1...")
    try:
        resp = requests.post(f"{BASE_URL}/auth/login", json={
            "username": "patient1", 
            "password": "patient123"
        })
    except requests.exceptions.ConnectionError:
        print("❌ CRITICAL: Could not connect to backend at http://localhost:5000")
        print("Please ensure 'python app.py' is running in the backend directory.")
        return

    if resp.status_code != 200:
        print(f"❌ Login failed: {resp.status_code} - {resp.text}")
        return

    data = resp.json()
    token = data.get("access_token")
    user_id = data.get("user_id")
    print(f"✅ Login successful. Token obtained. User ID: {user_id}")

    # 2. Get Dashboard Stats
    print("\n2. Fetching Dashboard Stats...")
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{BASE_URL}/dashboard/stats", headers=headers)
    
    if resp.status_code != 200:
        print(f"❌ Failed to get stats: {resp.status_code} - {resp.text}")
        return

    stats = resp.json()
    print("✅ Stats Response received:")
    print(json.dumps(stats, indent=2))
    
    if stats.get("total_sessions", 0) > 0:
        print("\n🎉 SUCCESS: The API is returning data!")
        print("Issue is likely with the Frontend caching or display.")
    else:
        print("\n⚠️ ISSUE: The API returned 0 sessions.")
        print("This points to a Backend logic issue (DB query or ID mapping).")

if __name__ == "__main__":
    test_api()
