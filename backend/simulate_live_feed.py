"""
Simulate Live Data Feed
1. Authenticates as demo users
2. Reads BIDMC dataset
3. Streams data to backend API in real-time loops
"""
import requests
import pandas as pd
import time
import json
import os
import sys

# Configuration
# Configuration
API_BASE_URL = "http://localhost:5000/api"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Data files
SIGNALS_FILE = os.path.join(BASE_DIR, 'data', 'bidmc_01_Signals.csv')
NUMERICS_FILE = os.path.join(BASE_DIR, 'data', 'bidmc_01_Numerics.csv')  # Contains HR, RESP, SpO2

print(f"Signals file: {SIGNALS_FILE}")
print(f"Numerics file: {NUMERICS_FILE}")


USERS = [
    {'username': 'demo_patient_a', 'password': 'password123'},
    {'username': 'demo_patient_b', 'password': 'password123'}
]

def login(username, password):
    """Login and get access token"""
    try:
        response = requests.post(f"{API_BASE_URL}/auth/login", json={
            'username': username,
            'password': password
        })
        if response.status_code == 200:
            return response.json()['access_token']
        else:
            print(f"Login failed for {username}: {response.text}")
            return None
    except Exception as e:
        print(f"Login error: {e}")
        return None

def create_session(token, device_id=None):
    """Create a new monitoring session"""
    headers = {'Authorization': f'Bearer {token}'}
    data = {}
    if device_id:
        data['device_id'] = device_id
        
    try:
        response = requests.post(f"{API_BASE_URL}/sessions", headers=headers, json=data)
        if response.status_code == 201:
            return response.json()['session_id']
        else:
            print(f"Session creation failed: {response.text}")
            return None
    except Exception as e:
        print(f"Session error: {e}")
        return None

def stream_data():
    """Stream data from CSV to backend"""
    print(f"Loading data...")
    try:
        # Load Signals (125 Hz)
        df_sig = pd.read_csv(SIGNALS_FILE)
        print(f"Loaded {len(df_sig)} signal samples.")
        
        # Load Numerics (1 Hz)
        # Columns expected: Time [s], HR, PULSE, RESP, SpO2
        if os.path.exists(NUMERICS_FILE):
            df_num = pd.read_csv(NUMERICS_FILE)
            print(f"Loaded {len(df_num)} numeric samples.")
        else:
            print("Numerics file not found! Will use placeholder values.")
            df_num = None
            
    except Exception as e:
        print(f"Error loading data: {e}")
        return

    # Authenticate Users
    active_sessions = []
    
    print("\nAuthenticating users...")
    for user in USERS:
        token = login(user['username'], user['password'])
        if token:
            session_id = create_session(token)
            if session_id:
                active_sessions.append({
                    'username': user['username'],
                    'token': token,
                    'session_id': session_id
                })
                print(f"  ✓ {user['username']} - Session {session_id} started")
    
    if not active_sessions:
        print("No active sessions. Exiting.")
        return

    print("\nStarting Live Stream (Press Ctrl+C to stop)...")
    print("Streaming 125 samples (1 second) per batch...")

    # Data Streaming Loop
    # Signals are 125Hz, Numerics are 1Hz.
    # We send 1 chunk of signals (125 rows) per loop iteration (which is 1 second).
    # We match this with 1 row of numerics.
    
    chunk_size = 125 # 1 second of data at 125Hz
    current_index = 0
    
    try:
        while True:
            # Get chunk indices
            end_index = current_index + chunk_size
            
            # Reset if end of signals
            if end_index > len(df_sig):
                current_index = 0
                end_index = chunk_size
                print("\nRestarting dataset loop...")
            
            # Get Signals Chunk
            chunk = df_sig.iloc[current_index:end_index]
            
            # Find ECG Column
            ecg_col = ' II' if ' II' in df_sig.columns else None
            if not ecg_col and len(df_sig.columns) > 1:
                ecg_col = df_sig.columns[2] # Fallback
            
            ecg_data = chunk[ecg_col].tolist() if ecg_col else []
            
            # Get Real Numerics (1 Hz)
            # current_index // 125 gives the second number (0, 1, 2...)
            second_idx = current_index // 125
            
            hr_val = 75 # Default
            rr_val = 800
            
            if df_num is not None and second_idx < len(df_num):
                # Columns: ' HR', ' RESP', ' SpO2' (Check for leading spaces common in PhysioNet)
                # Helper to find column loosely
                def get_col(df, name):
                    for c in df.columns:
                        if name in c.strip(): return c
                    return None
                
                hr_col = get_col(df_num, 'HR')
                if hr_col:
                    val = df_num.iloc[second_idx][hr_col]
                    if pd.notna(val): hr_val = int(val)
                
            # Anomaly Injection for Demo (Override Real Data)
            # Every ~20 seconds
            is_anomaly = (current_index % 2500) < 250 
            
            if is_anomaly:
                 hr_val = 130 # Tachycardia
                 print(f"  [Injecting Tachycardia: HR={hr_val}]")

            # Calculate RR interval from HR (60000ms / HR)
            if hr_val > 0:
                rr_val = int(60000 / hr_val)

            # Send to all sessions
            for session in active_sessions:
                payload = {
                    'ecg_signal': ecg_data,
                    'heart_rate': hr_val,
                    'rr_interval': rr_val,
                    'signal_quality': 98.0 # High quality for clinical dataset
                    # We could inject SpO2 here if the backend schema accepted it
                }
                
                try:
                    resp = requests.post(
                        f"{API_BASE_URL}/sessions/{session['session_id']}/readings",
                        headers={'Authorization': f"Bearer {session['token']}"},
                        json=payload,
                        timeout=5 # Add timeout to prevent hang
                    )
                    
                    if resp.status_code == 201:
                        # reading_id = resp.json().get('reading_id')
                        sys.stdout.write(f"\rSec {second_idx}: HR={hr_val} -> {session['username']} [OK]")
                        sys.stdout.flush()
                    else:
                        print(f"\nError sending to {session['username']}: {resp.status_code} - {resp.text}")
                except Exception as e:
                    print(f"\nConnection error: {e}")

            current_index += chunk_size
            time.sleep(1.0) # Real-time simulation
            
    except KeyboardInterrupt:
        print("\nStreaming stopped by user.")

if __name__ == "__main__":
    stream_data()
