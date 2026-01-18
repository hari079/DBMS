"""
Setup Full Demo Environment
1. Downloads BIDMC Dataset (Sample 01)
2. Creates Demo Users (Patient A, Patient B)
3. Ensures appropriate database state
"""
import os
import sys
import requests
import psycopg2
from flask_bcrypt import Bcrypt
from datetime import datetime
from dotenv import load_dotenv

# Add backend directory to path
sys.path.append(os.path.dirname(__file__))

# Load environment variables
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
DATASET_URL = "https://physionet.org/files/bidmc/1.0.0/bidmc_01_Signals.csv"
DATASET_PATH = os.path.join(DATA_DIR, 'bidmc_01_Signals.csv')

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

def download_dataset():
    """Download the BIDMC dataset sample"""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
        print(f"Created directory: {DATA_DIR}")

    import zipfile
    import shutil

    zip_url = "https://physionet.org/static/published-projects/bidmc/bidmc-ppg-and-respiration-dataset-1.0.0.zip"
    zip_path = os.path.join(DATA_DIR, "dataset.zip")
    
    print(f"Downloading dataset ZIP from {zip_url}...")
    headers = {'User-Agent': 'Mozilla/5.0'}
    response = requests.get(zip_url, headers=headers, stream=True)
    print(f"Download status code: {response.status_code}")
    response.raise_for_status()
    
    with open(zip_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
            
    print("Extracting dataset...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(DATA_DIR)
        
    # Find the signals CSV (it might be in a subdir)
    # The ZIP usually extracts to a folder like 'bidmc-ppg-and-respiration-dataset-1.0.0'
    extracted_root = os.path.join(DATA_DIR, "bidmc-ppg-and-respiration-dataset-1.0.0")
    
    # Try to find the file
    # Based on PhysioNet structure, it might be in 'files/...' or just in the root
    # We look for *any* signals csv
    found_file = None
    for root, dirs, files in os.walk(DATA_DIR):
        for file in files:
            if "Signals.csv" in file and "bidmc" in file:
                 # Prefer 01 if available, else take the first one
                 if "01" in file:
                     found_file = os.path.join(root, file)
                     # No break here, continue to find numerics
                 elif not found_file: # Only assign if 01 not found yet
                     found_file = os.path.join(root, file)
            if "Numerics.csv" in file and "bidmc_01" in file:
                found_numerics = os.path.join(root, file)
        # If we found both 01 signals and 01 numerics, we can stop early
        if found_file and "01" in found_file and found_numerics:
            break
            
    if found_file:
        print(f"Found signal file: {found_file}")
        shutil.copy(found_file, DATASET_PATH)
        print(f"Signal Dataset ready at: {DATASET_PATH}")
    
    if found_numerics:
        print(f"Found numerics file: {found_numerics}")
        numerics_dest = os.path.join(DATA_DIR, 'bidmc_01_Numerics.csv')
        shutil.copy(found_numerics, numerics_dest)
        print(f"Numerics Dataset ready at: {numerics_dest}")
        
    if found_file:
        # Cleanup ZIP
        try:
            os.remove(zip_path)
            # Clean up the extracted directory if it's not the DATA_DIR itself
            if extracted_root and os.path.exists(extracted_root) and extracted_root != DATA_DIR:
                shutil.rmtree(extracted_root)
        except Exception as e:
            print(f"Error during cleanup: {e}")
        return True
    else:
        print("Could not find Signals.csv in the extracted files.")
        # Debug: list files
        for root, dirs, files in os.walk(DATA_DIR):
             print(f"{root}: {files}")
        return False

def create_demo_users():
    """Create sample users for the demo"""
    conn = get_db_connection()
    if not conn:
        return

    cursor = conn.cursor()
    bcrypt = Bcrypt()
    
    users = [
        {
            'username': 'demo_patient_a',
            'email': 'patient_a@demo.com',
            'password': 'password123',
            'first_name': 'Alice',
            'last_name': 'Monitor',
            'role': 'patient'
        },
        {
            'username': 'demo_patient_b',
            'email': 'patient_b@demo.com',
            'password': 'password123',
            'first_name': 'Bob',
            'last_name': 'Arrhythmia',
            'role': 'patient'
        }
    ]

    print("\nCreating/Updating Demo Users...")
    
    for user_data in users:
        try:
            # Check if user exists
            cursor.execute("SELECT user_id FROM users WHERE username = %s", (user_data['username'],))
            existing_user = cursor.fetchone()
            
            if existing_user:
                print(f"User {user_data['username']} already exists. Updating...")
                user_id = existing_user[0]
            else:
                print(f"Creating user {user_data['username']}...")
                password_hash = bcrypt.generate_password_hash(user_data['password']).decode('utf-8')
                cursor.execute(
                    "INSERT INTO users (username, email, password_hash, user_type) VALUES (%s, %s, %s, %s) RETURNING user_id",
                    (user_data['username'], user_data['email'], password_hash, user_data['role'])
                )
                user_id = cursor.fetchone()[0]

            # Ensure patient profile exists
            cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
            existing_patient = cursor.fetchone()
            
            if not existing_patient:
                print(f"Creating patient profile for {user_data['username']}...")
                cursor.execute(
                    "INSERT INTO patients (user_id, first_name, last_name, date_of_birth) VALUES (%s, %s, %s, '1980-01-01')",
                    (user_id, user_data['first_name'], user_data['last_name'])
                )
            
            # Ensure a device is assigned (for session creation logic)
            cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
            patient_id = cursor.fetchone()[0]
            
            cursor.execute("SELECT device_id FROM wearable_devices WHERE patient_id = %s", (patient_id,))
            if not cursor.fetchone():
                print(f"Assigning device to {user_data['username']}...")
                # Create a device if needed or assign one
                device_sn = f"SN-DEMO-{patient_id:04d}"
                cursor.execute(
                    "INSERT INTO wearable_devices (device_type, device_serial_number, is_active, patient_id) VALUES ('PulseBand', %s, TRUE, %s)",
                    (device_sn, patient_id)
                )

        except Exception as e:
            print(f"Error processing user {user_data['username']}: {e}")
            conn.rollback()
            continue

    conn.commit()
    cursor.close()
    conn.close()
    print("Demo users setup complete.")

if __name__ == "__main__":
    # Check if we should skip download (e.g. if run with 'users-only' arg)
    skip_download = len(sys.argv) > 1 and sys.argv[1] == 'users-only'
    
    if skip_download:
        create_demo_users()
    else:
        # Try download, but proceed to user creation even if it fails (assuming manual download might exist)
        try:
             download_dataset()
        except Exception as e:
             print(f"Download process encountered an error: {e}")
             print("Proceeding to user creation...")
        
        create_demo_users()
