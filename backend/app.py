"""
AI Integrated Wearable Cardiac Monitoring System - Backend API
Flask REST API for cardiac arrhythmia monitoring
"""
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta
import psycopg2
from psycopg2.extras import RealDictCursor
import os
from dotenv import load_dotenv
import json
import numpy as np
from ai_model.predictor import ArrhythmiaPredictor

# Load .env from parent directory
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

app = Flask(__name__)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

CORS(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

# Initialize AI predictor
predictor = ArrhythmiaPredictor()

# Database connection helper
def get_db_connection():
    """Get database connection"""
    try:
        conn = psycopg2.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            database=os.getenv('DB_NAME', 'cardiac_monitoring'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'postgres'),
            port=os.getenv('DB_PORT', '5432')
        )
        return conn
    except psycopg2.Error as e:
        print(f"Database connection error: {e}")
        return None

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.json
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        user_type = data.get('user_type', 'patient')
        
        if not username or not email or not password:
            return jsonify({'error': 'Missing required fields'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if user exists
        cursor.execute("SELECT user_id FROM users WHERE username = %s OR email = %s", (username, email))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'error': 'Username or email already exists'}), 400
        
        # Hash password
        password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        
        # Insert user
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, user_type) VALUES (%s, %s, %s, %s) RETURNING user_id",
            (username, email, password_hash, user_type)
        )
        user_id = cursor.fetchone()['user_id']
        
        # Create profile based on user type
        if user_type == 'patient':
            cursor.execute(
                "INSERT INTO patients (user_id, first_name, last_name, date_of_birth) VALUES (%s, %s, %s, %s)",
                (user_id, data.get('first_name', ''), data.get('last_name', ''), data.get('date_of_birth', '2000-01-01'))
            )
        elif user_type == 'doctor':
            license_number = data.get('license_number')
            if not license_number:
                conn.rollback()
                cursor.close()
                conn.close()
                return jsonify({'error': 'Doctor registration requires a license number'}), 400
            
            # Basic validation: 6-20 alphanumeric characters
            if not license_number.isalnum() or len(license_number) < 6 or len(license_number) > 20: # Added validation
                conn.rollback()
                cursor.close()
                conn.close()
                return jsonify({'error': 'Invalid license credentials'}), 400

            cursor.execute(
                "INSERT INTO doctors (user_id, first_name, last_name, license_number) VALUES (%s, %s, %s, %s)",
                (user_id, data.get('first_name', ''), data.get('last_name', ''), license_number)
            )
        elif user_type == 'nurse':
            license_number = data.get('license_number')
            if not license_number:
                conn.rollback()
                cursor.close()
                conn.close()
                return jsonify({'error': 'Nurse registration requires a license number'}), 400
            
            # Basic validation: 6-20 alphanumeric characters
            if not license_number.isalnum() or len(license_number) < 6 or len(license_number) > 20: # Added validation
                conn.rollback()
                cursor.close()
                conn.close()
                return jsonify({'error': 'Invalid license credentials'}), 400

            cursor.execute(
                "INSERT INTO nurses (user_id, first_name, last_name, license_number) VALUES (%s, %s, %s, %s)",
                (user_id, data.get('first_name', ''), data.get('last_name', ''), license_number)
            )
        elif user_type == 'admin':
            system_id = data.get('system_id')
            if system_id != 'ADMIN123':
                conn.rollback()
                cursor.close()
                conn.close()
                return jsonify({'error': 'Invalid System Admin ID'}), 403

        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'message': 'User registered successfully', 'user_id': user_id}), 201
        
    except Exception as e:
        if 'conn' in locals() and conn:
            conn.rollback()
        import traceback
        print(f"REGISTRATION ERROR: {str(e)}")
        print(traceback.format_exc())
        with open('registration_error.log', 'a') as f:
            f.write(f"--- {datetime.now()} ---\n")
            f.write(f"Error: {str(e)}\n")
            f.write(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'error': 'Username and password required'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute(
            "SELECT user_id, username, email, password_hash, user_type, is_active, failed_login_attempts, locked_until FROM users WHERE username = %s",
            (username,)
        )
        user = cursor.fetchone()
        
        if not user:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Invalid credentials'}), 401
            
        # Check Account Lockout
        if user['locked_until'] and user['locked_until'] > datetime.now():
            cursor.close()
            conn.close()
            lock_time = user['locked_until'].strftime('%H:%M:%S')
            return jsonify({'error': f'Account locked until {lock_time} due to too many failed attempts.'}), 403

        if not user['is_active']:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Your access has been blocked'}), 403
            
        if not bcrypt.check_password_hash(user['password_hash'], password):
            # Increment failed attempts
            new_fails = (user['failed_login_attempts'] or 0) + 1
            
            if new_fails >= 3:
                # Lock account
                lock_duration = timedelta(minutes=15)
                locked_until = datetime.now() + lock_duration
                cursor.execute(
                    "UPDATE users SET failed_login_attempts = %s, locked_until = %s WHERE user_id = %s",
                    (new_fails, locked_until, user['user_id'])
                )
                conn.commit()
                cursor.close()
                conn.close()
                return jsonify({'error': 'Account locked for 15 minutes due to 3 failed attempts.'}), 403
            else:
                # Update failures
                cursor.execute(
                    "UPDATE users SET failed_login_attempts = %s WHERE user_id = %s",
                    (new_fails, user['user_id'])
                )
                conn.commit()
                cursor.close()
                conn.close()
                remaining = 3 - new_fails
                return jsonify({'error': f'Invalid credentials. {remaining} attempts remaining.'}), 401
        
        # Successful Login - Reset counters
        cursor.execute(
            "UPDATE users SET failed_login_attempts = 0, locked_until = NULL WHERE user_id = %s",
            (user['user_id'],)
        )
        conn.commit()
        cursor.close()
        conn.close()
        
        access_token = create_access_token(identity=str(user['user_id']))
        
        return jsonify({
            'access_token': access_token,
            'user_id': user['user_id'],
            'username': user['username'],
            'user_type': user['user_type']
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== PATIENT ROUTES ====================

@app.route('/api/patients', methods=['GET'])
@jwt_required()
def get_patients():
    """Get all patients (doctor/admin only)"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check user type
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        if user['user_type'] not in ['doctor', 'admin', 'nurse']:
            return jsonify({'error': 'Unauthorized'}), 403
        
        cursor.execute("""
            SELECT p.*, u.email, u.username 
            FROM patients p 
            JOIN users u ON p.user_id = u.user_id
            ORDER BY p.created_at DESC
        """)
        patients = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify([dict(p) for p in patients]), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/patients/me', methods=['GET'])
@jwt_required()
def get_my_patient():
    """Get current user's patient profile"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        if user['user_type'] != 'patient':
            return jsonify({'error': 'Not a patient account'}), 403
        
        cursor.execute("""
            SELECT p.*, u.email, u.username 
            FROM patients p 
            JOIN users u ON p.user_id = u.user_id
            WHERE p.user_id = %s
        """, (user_id,))
        patient = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if not patient:
            return jsonify({'error': 'Patient profile not found'}), 404
        
        return jsonify(dict(patient)), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/patients/<int:patient_id>', methods=['GET'])
@jwt_required()
def get_patient(patient_id):
    """Get patient details"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check authorization
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        if user['user_type'] == 'patient':
            cursor.execute("SELECT user_id FROM patients WHERE patient_id = %s", (patient_id,))
            patient = cursor.fetchone()
            if not patient or patient['user_id'] != user_id:
                return jsonify({'error': 'Unauthorized'}), 403
        
        cursor.execute("""
            SELECT p.*, u.email, u.username 
            FROM patients p 
            JOIN users u ON p.user_id = u.user_id
            WHERE p.patient_id = %s
        """, (patient_id,))
        patient = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
        
        return jsonify(dict(patient)), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== SESSION ROUTES ====================

@app.route('/api/sessions', methods=['POST'])
@jwt_required()
def create_session():
    """Create a new monitoring session"""
    try:
        user_id = get_jwt_identity()
        data = request.json
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Get patient_id from user_id
        cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
        patient = cursor.fetchone()
        
        if not patient:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Patient not found'}), 404
        
        patient_id = patient['patient_id']
        device_id = data.get('device_id')
        
        if not device_id:
            # Try to find assigned device
            cursor.execute("SELECT device_id FROM wearable_devices WHERE patient_id = %s LIMIT 1", (patient_id,))
            device = cursor.fetchone()
            if device:
                device_id = device['device_id']
            else:
                # For demo, pick any active device
                cursor.execute("SELECT device_id FROM wearable_devices WHERE is_active = TRUE LIMIT 1")
                device = cursor.fetchone()
                if device:
                    device_id = device['device_id']
                else:
                    cursor.close()
                    conn.close()
                    return jsonify({'error': 'No available devices found. Please contact staff.'}), 400

        cursor.execute("""
            INSERT INTO patient_sessions (patient_id, device_id, session_start_time, status)
            VALUES (%s, %s, %s, 'active')
            RETURNING session_id
        """, (patient_id, device_id, datetime.now()))
        
        session_id = cursor.fetchone()['session_id']
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'message': 'Session created', 'session_id': session_id}), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sessions', methods=['GET'])
@jwt_required()
def get_sessions():
    """Get all sessions for the logged-in user"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        if user['user_type'] == 'patient':
            # Get patient's sessions
            cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
            patient = cursor.fetchone()
            if patient:
                cursor.execute("""
                    SELECT s.*, p.first_name, p.last_name
                    FROM patient_sessions s
                    JOIN patients p ON s.patient_id = p.patient_id
                    WHERE s.patient_id = %s
                    ORDER BY s.session_start_time DESC
                """, (patient['patient_id'],))
            else:
                return jsonify([]), 200
        elif user['user_type'] in ['doctor', 'nurse']:
            # Get sessions for assigned patients
            if user['user_type'] == 'doctor':
                cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
                doctor = cursor.fetchone()
                if doctor:
                    cursor.execute("""
                        SELECT DISTINCT s.*, p.first_name, p.last_name
                        FROM patient_sessions s
                        JOIN patients p ON s.patient_id = p.patient_id
                        JOIN doctor_patient_assignments dpa ON s.patient_id = dpa.patient_id
                        WHERE dpa.doctor_id = %s
                        ORDER BY s.session_start_time DESC
                    """, (doctor['doctor_id'],))
                else:
                    return jsonify([]), 200
            else:  # nurse
                cursor.execute("SELECT nurse_id FROM nurses WHERE user_id = %s", (user_id,))
                nurse = cursor.fetchone()
                if nurse:
                    cursor.execute("""
                        SELECT DISTINCT s.*, p.first_name, p.last_name
                        FROM patient_sessions s
                        JOIN patients p ON s.patient_id = p.patient_id
                        JOIN nurse_patient_assignments npa ON s.patient_id = npa.patient_id
                        WHERE npa.nurse_id = %s
                        ORDER BY s.session_start_time DESC
                    """, (nurse['nurse_id'],))
                else:
                    return jsonify([]), 200
        else:
            return jsonify([]), 200
        
        sessions = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify([dict(s) for s in sessions]), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sessions/<int:session_id>', methods=['GET'])
@jwt_required()
def get_session(session_id):
    """Get session details"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("""
            SELECT s.*, p.first_name, p.last_name
            FROM patient_sessions s
            JOIN patients p ON s.patient_id = p.patient_id
            WHERE s.session_id = %s
        """, (session_id,))
        
        session = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        return jsonify(dict(session)), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sessions/<int:session_id>/readings', methods=['POST'])
@jwt_required()
def add_ecg_reading(session_id):
    """Add ECG reading and get AI prediction"""
    try:
        user_id = int(get_jwt_identity())
        data = request.json
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify session exists and belongs to user
        cursor.execute("""
            SELECT s.session_id, s.patient_id, p.user_id
            FROM patient_sessions s
            JOIN patients p ON s.patient_id = p.patient_id
            WHERE s.session_id = %s
        """, (session_id,))
        
        session = cursor.fetchone()
        if not session or session['user_id'] != user_id:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Unauthorized'}), 403
        
        # Extract ECG data
        ecg_signal = data.get('ecg_signal', [])
        heart_rate = data.get('heart_rate')
        timestamp = datetime.now()
        
        # Get AI prediction
        prediction = predictor.predict(ecg_signal, heart_rate=heart_rate)
        
        # Insert ECG reading
        cursor.execute("""
            INSERT INTO ecg_readings (session_id, timestamp, heart_rate, ecg_signal_data, rr_interval_ms, signal_quality)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING reading_id
        """, (
            session_id,
            timestamp,
            heart_rate,
            json.dumps(ecg_signal),
            data.get('rr_interval'),
            data.get('signal_quality', 95.0)
        ))
        
        reading_id = cursor.fetchone()['reading_id']
        
        # Get active model version
        cursor.execute("SELECT model_version_id FROM ai_model_versions WHERE is_active = TRUE LIMIT 1")
        model_version = cursor.fetchone()
        model_version_id = model_version['model_version_id'] if model_version else None
        
        # Insert arrhythmia detection
        cursor.execute("""
            INSERT INTO arrhythmia_detections 
            (reading_id, session_id, model_version_id, arrhythmia_type, confidence_score, severity, detected_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING detection_id
        """, (
            reading_id,
            session_id,
            model_version_id,
            prediction['arrhythmia_type'],
            prediction['confidence'],
            prediction['severity'],
            timestamp
        ))
        
        detection_id = cursor.fetchone()['detection_id']
        
        # Create alert if critical
        if prediction['severity'] in ['high', 'critical']:
            cursor.execute("""
                INSERT INTO alerts (patient_id, detection_id, alert_type, severity, message)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                session['patient_id'],
                detection_id,
                'Arrhythmia Detected',
                prediction['severity'],
                f"Critical arrhythmia detected: {prediction['arrhythmia_type']} with {prediction['confidence']:.1f}% confidence"
            ))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'reading_id': reading_id,
            'detection_id': detection_id,
            'prediction': prediction
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== DETECTIONS ROUTES ====================

@app.route('/api/detections', methods=['GET'])
@jwt_required()
def get_detections():
    """Get arrhythmia detections"""
    try:
        user_id = get_jwt_identity()
        patient_id = request.args.get('patient_id', type=int)
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check authorization
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        query = """
            SELECT d.*, s.patient_id, p.first_name, p.last_name
            FROM arrhythmia_detections d
            JOIN patient_sessions s ON d.session_id = s.session_id
            JOIN patients p ON s.patient_id = p.patient_id
        """
        params = []
        limit = request.args.get('limit', type=int)
        
        if user['user_type'] == 'patient':
            cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
            patient = cursor.fetchone()
            if patient:
                query += " WHERE s.patient_id = %s"
                params.append(patient['patient_id'])
            else:
                return jsonify([]), 200
        elif user['user_type'] == 'doctor':
            cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
            doctor = cursor.fetchone()
            if doctor:
                query += """
                    WHERE EXISTS (
                        SELECT 1 FROM doctor_patient_assignments dpa 
                        WHERE dpa.doctor_id = %s AND dpa.patient_id = s.patient_id
                    )
                """
                params.append(doctor['doctor_id'])
            else:
                return jsonify([]), 200
        elif user['user_type'] == 'nurse':
            cursor.execute("SELECT nurse_id FROM nurses WHERE user_id = %s", (user_id,))
            nurse = cursor.fetchone()
            if nurse:
                query += """
                    WHERE EXISTS (
                        SELECT 1 FROM nurse_patient_assignments npa 
                        WHERE npa.nurse_id = %s AND npa.patient_id = s.patient_id
                    )
                """
                params.append(nurse['nurse_id'])
            else:
                return jsonify([]), 200
        elif patient_id:
            query += " WHERE s.patient_id = %s"
            params.append(patient_id)
        
        query += " ORDER BY d.detected_at DESC"
        
        if limit:
            query += " LIMIT %s"
            params.append(limit)
        
        cursor.execute(query, tuple(params))
        detections = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify([dict(d) for d in detections]), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/detections/<int:detection_id>/confirm', methods=['PUT'])
@jwt_required()
def confirm_detection_api(detection_id):
    """Confirm or reject an arrhythmia detection"""
    try:
        user_id = get_jwt_identity()
        data = request.get_json()
        action = data.get('action') # 'confirm' or 'reject'
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if user is a doctor
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or user['user_type'] != 'doctor':
            cursor.close()
            conn.close()
            return jsonify({'error': 'Unauthorized. Only doctors can confirm detections.'}), 403
            
        is_confirmed = (action == 'confirm')
        
        cursor.execute("""
            UPDATE arrhythmia_detections 
            SET is_confirmed = %s, confirmed_at = CURRENT_TIMESTAMP 
            WHERE detection_id = %s
        """, (is_confirmed, detection_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'message': f'Detection {action}ed successfully'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== ALERTS ROUTES ====================

@app.route('/api/alerts', methods=['GET'])
@jwt_required()
def get_alerts():
    """Get alerts"""
    try:
        user_id = get_jwt_identity()
        target_patient_id = request.args.get('patient_id', type=int)
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        query = """
            SELECT a.*, p.first_name, p.last_name
            FROM alerts a
            JOIN patients p ON a.patient_id = p.patient_id
        """
        params = []
        
        if user['user_type'] == 'patient':
            cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
            patient = cursor.fetchone()
            if patient:
                query += " WHERE a.patient_id = %s"
                params.append(patient['patient_id'])
            else:
                return jsonify([]), 200
        elif user['user_type'] == 'doctor':
            cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
            doctor = cursor.fetchone()
            if doctor:
                query += """
                    JOIN doctor_patient_assignments dpa ON a.patient_id = dpa.patient_id
                    WHERE dpa.doctor_id = %s
                """
                params.append(doctor['doctor_id'])
            else:
                return jsonify([]), 200
        elif user['user_type'] == 'nurse':
            cursor.execute("SELECT nurse_id FROM nurses WHERE user_id = %s", (user_id,))
            nurse = cursor.fetchone()
            if nurse:
                query += """
                    JOIN nurse_patient_assignments npa ON a.patient_id = npa.patient_id
                    WHERE npa.nurse_id = %s
                """
                params.append(nurse['nurse_id'])
            else:
                return jsonify([]), 200
        else:
            # Admin can see all, start WHERE clause if specific patient requested underneath
             query += " WHERE 1=1 "

        # Append patient specific filter if requested
        if target_patient_id:
            # If we already have a WHERE clause (from doctor/nurse/patient logic), use AND
            # Actually, my logic above for patient/doctor/nurse uses WHERE.
            # So I need to be careful with string concatenation.
            # Best approach: wrap the role-based logic in a subquery or just strictly append logical ANDs.
            # Given the simple structure above:
            # Patient: WHERE a.patient_id = X
            # Doctor: WHERE dpa.doctor_id = Y
            # Nurse: WHERE npa.nurse_id = Z
            # Admin: WHERE 1=1
            
            # So we can safely append " AND a.patient_id = %s"
            query += " AND a.patient_id = %s"
            params.append(target_patient_id)

        query += " ORDER BY a.created_at DESC"
        
        cursor.execute(query, tuple(params))
        alerts = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify([dict(a) for a in alerts]), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts/<int:alert_id>/read', methods=['PUT'])
@jwt_required()
def mark_alert_read(alert_id):
    """Mark alert as read"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        if user['user_type'] == 'doctor':
            cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
            doctor = cursor.fetchone()
            doctor_id = doctor['doctor_id'] if doctor else None
            
            cursor.execute("""
                UPDATE alerts 
                SET is_read = TRUE, read_by_doctor_id = %s, read_at = %s
                WHERE alert_id = %s
            """, (doctor_id, datetime.now(), alert_id))
        else:
            cursor.execute("""
                UPDATE alerts 
                SET is_read = TRUE, read_at = %s
                WHERE alert_id = %s
            """, (datetime.now(), alert_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'message': 'Alert marked as read'}), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== DASHBOARD STATS ====================

@app.route('/api/dashboard/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 401
        
        stats = {}
        one_month_ago = datetime.now() - timedelta(days=30)
        
        if user['user_type'] == 'patient':
            cursor.execute("SELECT patient_id FROM patients WHERE user_id = %s", (user_id,))
            patient = cursor.fetchone()
            if patient:
                patient_id = patient['patient_id']
                
                # Total sessions
                cursor.execute("""
                    SELECT COUNT(*) as total_sessions FROM patient_sessions WHERE patient_id = %s
                """, (patient_id,))
                stats['total_sessions'] = cursor.fetchone()['total_sessions']
                
                # Last month sessions
                cursor.execute("""
                    SELECT COUNT(*) as last_month_sessions 
                    FROM patient_sessions 
                    WHERE patient_id = %s AND session_start_time >= %s
                """, (patient_id, one_month_ago))
                stats['last_month_sessions'] = cursor.fetchone()['last_month_sessions']
                
                # Total detections
                cursor.execute("""
                    SELECT COUNT(*) as total_detections 
                    FROM arrhythmia_detections d
                    JOIN patient_sessions s ON d.session_id = s.session_id
                    WHERE s.patient_id = %s
                """, (patient_id,))
                stats['total_detections'] = cursor.fetchone()['total_detections']
                
                # Last month detections
                cursor.execute("""
                    SELECT COUNT(*) as last_month_detections 
                    FROM arrhythmia_detections d
                    JOIN patient_sessions s ON d.session_id = s.session_id
                    WHERE s.patient_id = %s AND d.detected_at >= %s
                """, (patient_id, one_month_ago))
                stats['last_month_detections'] = cursor.fetchone()['last_month_detections']
                
                # Average heart rate (last month)
                cursor.execute("""
                    SELECT AVG(heart_rate) as avg_heart_rate
                    FROM ecg_readings r
                    JOIN patient_sessions s ON r.session_id = s.session_id
                    WHERE s.patient_id = %s AND r.timestamp >= %s
                """, (patient_id, one_month_ago))
                result = cursor.fetchone()
                stats['avg_heart_rate'] = round(result['avg_heart_rate'], 1) if result['avg_heart_rate'] else 0
                
                # Unread alerts
                cursor.execute("""
                    SELECT COUNT(*) as unread_alerts 
                    FROM alerts WHERE patient_id = %s AND is_read = FALSE
                """, (patient_id,))
                stats['unread_alerts'] = cursor.fetchone()['unread_alerts']
                
                # Most common arrhythmia
                cursor.execute("""
                    SELECT arrhythmia_type, COUNT(*) as count
                    FROM arrhythmia_detections d
                    JOIN patient_sessions s ON d.session_id = s.session_id
                    WHERE s.patient_id = %s AND d.detected_at >= %s
                    GROUP BY arrhythmia_type
                    ORDER BY count DESC
                    LIMIT 1
                """, (patient_id, one_month_ago))
                common = cursor.fetchone()
                stats['most_common_arrhythmia'] = common['arrhythmia_type'] if common else 'None'
                
        elif user['user_type'] == 'doctor':
            cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
            doctor = cursor.fetchone()
            doctor_id = doctor['doctor_id'] if doctor else None
            
            # Assigned patients
            cursor.execute("""
                SELECT COUNT(DISTINCT patient_id) as total_patients 
                FROM doctor_patient_assignments 
                WHERE doctor_id = %s AND status = 'active'
            """, (doctor_id,))
            stats['total_patients'] = cursor.fetchone()['total_patients']
            
            # Last month sessions for assigned patients
            cursor.execute("""
                SELECT COUNT(*) as last_month_sessions
                FROM patient_sessions s
                JOIN doctor_patient_assignments dpa ON s.patient_id = dpa.patient_id
                WHERE dpa.doctor_id = %s AND s.session_start_time >= %s
            """, (doctor_id, one_month_ago))
            stats['last_month_sessions'] = cursor.fetchone()['last_month_sessions']
            
            # Pending reviews
            cursor.execute("""
                SELECT COUNT(*) as pending_reviews 
                FROM arrhythmia_detections d
                JOIN patient_sessions s ON d.session_id = s.session_id
                JOIN doctor_patient_assignments dpa ON s.patient_id = dpa.patient_id
                WHERE dpa.doctor_id = %s AND d.is_confirmed = FALSE
            """, (doctor_id,))
            stats['pending_reviews'] = cursor.fetchone()['pending_reviews']
            
            # Critical alerts
            cursor.execute("""
                SELECT COUNT(*) as critical_alerts 
                FROM alerts a
                JOIN doctor_patient_assignments dpa ON a.patient_id = dpa.patient_id
                WHERE dpa.doctor_id = %s AND a.severity = 'critical' AND a.is_read = FALSE
            """, (doctor_id,))
            stats['critical_alerts'] = cursor.fetchone()['critical_alerts']
            
            # Last month detections
            cursor.execute("""
                SELECT COUNT(*) as last_month_detections
                FROM arrhythmia_detections d
                JOIN patient_sessions s ON d.session_id = s.session_id
                JOIN doctor_patient_assignments dpa ON s.patient_id = dpa.patient_id
                WHERE dpa.doctor_id = %s AND d.detected_at >= %s
            """, (doctor_id, one_month_ago))
            stats['last_month_detections'] = cursor.fetchone()['last_month_detections']
            
        elif user['user_type'] == 'nurse':
            cursor.execute("SELECT nurse_id FROM nurses WHERE user_id = %s", (user_id,))
            nurse = cursor.fetchone()
            nurse_id = nurse['nurse_id'] if nurse else None
            
            # Assigned patients
            cursor.execute("""
                SELECT COUNT(DISTINCT patient_id) as total_patients 
                FROM nurse_patient_assignments 
                WHERE nurse_id = %s AND status = 'active'
            """, (nurse_id,))
            stats['total_patients'] = cursor.fetchone()['total_patients']
            
            # Active sessions
            cursor.execute("""
                SELECT COUNT(*) as active_sessions
                FROM patient_sessions s
                JOIN nurse_patient_assignments npa ON s.patient_id = npa.patient_id
                WHERE npa.nurse_id = %s AND s.status = 'active'
            """, (nurse_id,))
            stats['active_sessions'] = cursor.fetchone()['active_sessions']
            
            # Last month sessions
            cursor.execute("""
                SELECT COUNT(*) as last_month_sessions
                FROM patient_sessions s
                JOIN nurse_patient_assignments npa ON s.patient_id = npa.patient_id
                WHERE npa.nurse_id = %s AND s.session_start_time >= %s
            """, (nurse_id, one_month_ago))
            stats['last_month_sessions'] = cursor.fetchone()['last_month_sessions']
            
            # Priority alerts
            cursor.execute("""
                SELECT COUNT(*) as priority_alerts 
                FROM alerts a
                JOIN nurse_patient_assignments npa ON a.patient_id = npa.patient_id
                WHERE npa.nurse_id = %s AND a.severity IN ('high', 'critical') AND a.is_read = FALSE
            """, (nurse_id,))
            stats['priority_alerts'] = cursor.fetchone()['priority_alerts']
        
        elif user['user_type'] == 'admin':
            cursor.execute("SELECT COUNT(*) as total_users FROM users")
            stats['total_users'] = cursor.fetchone()['total_users']
            
            cursor.execute("SELECT COUNT(*) as total_patients FROM patients")
            stats['total_patients'] = cursor.fetchone()['total_patients']
            
            cursor.execute("SELECT COUNT(*) as total_devices FROM wearable_devices")
            stats['total_devices'] = cursor.fetchone()['total_devices']
            
            cursor.execute("SELECT COUNT(*) as total_alerts FROM alerts")
            stats['total_alerts'] = cursor.fetchone()['total_alerts']
            
            stats['system_status'] = 'Optimal'
            
        cursor.close()
        conn.close()
        
        return jsonify(stats), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== ADMIN ROUTES ====================

@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
def admin_get_users():
    """Get all users for admin"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify admin
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or user['user_type'] != 'admin':
            return jsonify({'error': 'Unauthorized'}), 403
            
        cursor.execute("SELECT user_id, username, email, user_type, is_active, created_at FROM users ORDER BY created_at DESC")
        users = cursor.fetchall()
        
        cursor.close()
        conn.close()
        return jsonify(users), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/admin/users/<int:target_user_id>/deactivate', methods=['POST'])
@jwt_required()
def admin_deactivate_user(target_user_id):
    """Deactivate or reactivate a user"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify admin
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or user['user_type'] != 'admin':
            return jsonify({'error': 'Unauthorized'}), 403
            
        # Get current status
        cursor.execute("SELECT is_active FROM users WHERE user_id = %s", (target_user_id,))
        target = cursor.fetchone()
        if not target:
            return jsonify({'error': 'User not found'}), 404
            
        new_status = not target['is_active']
        cursor.execute("UPDATE users SET is_active = %s WHERE user_id = %s", (new_status, target_user_id))
        conn.commit()
        
        cursor.close()
        conn.close()
        return jsonify({'message': f'User {"activated" if new_status else "deactivated"} successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== DEVICE ROUTES ====================

@app.route('/api/devices', methods=['GET'])
@jwt_required()
def get_devices():
    """Get all devices (nurse/admin only)"""
    try:
        user_id = get_jwt_identity()
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user or user['user_type'] not in ['nurse', 'admin']:
            return jsonify({'error': 'Unauthorized'}), 403
            
        cursor.execute("""
            SELECT d.*, p.first_name, p.last_name 
            FROM wearable_devices d
            LEFT JOIN patients p ON d.patient_id = p.patient_id
            ORDER BY d.device_id
        """)
        devices = cursor.fetchall()
        
        cursor.close()
        conn.close()
        return jsonify([dict(d) for d in devices]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/devices', methods=['POST'])
@jwt_required()
def register_device():
    """Register a new device"""
    try:
        user_id = get_jwt_identity()
        data = request.json
        serial = data.get('device_serial_number')
        model = data.get('model', 'ECG Monitor')
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        
        if not user or user['user_type'] not in ['nurse', 'admin']:
            return jsonify({'error': 'Unauthorized'}), 403
            
        cursor.execute("""
            INSERT INTO wearable_devices (device_serial_number, model, is_active)
            VALUES (%s, %s, TRUE)
            RETURNING device_id
        """, (serial, model))
        
        device_id = cursor.fetchone()['device_id']
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Device registered successfully', 'device_id': device_id}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== UPDATE ROUTES ====================

@app.route('/api/sessions/<int:session_id>', methods=['PUT'])
@jwt_required()
def update_session(session_id):
    """Update session status"""
    try:
        data = request.json
        status = data.get('status')
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        cursor.execute("UPDATE patient_sessions SET status = %s WHERE session_id = %s", (status, session_id))
        conn.commit()
        
        cursor.close()
        conn.close()
        return jsonify({'message': 'Session updated'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/doctors/assign', methods=['POST'])
@jwt_required()
def assign_patient():
    """Assign a patient to the current doctor"""
    try:
        user_id = get_jwt_identity()
        data = request.json
        patient_email = data.get('email')
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify doctor
        cursor.execute("SELECT user_type FROM users WHERE user_id = %s", (user_id,))
        user = cursor.fetchone()
        if not user or user['user_type'] != 'doctor':
            return jsonify({'error': 'Unauthorized'}), 403
            
        cursor.execute("SELECT doctor_id FROM doctors WHERE user_id = %s", (user_id,))
        doctor = cursor.fetchone()
        
        # Find patient by email
        cursor.execute("""
            SELECT p.patient_id 
            FROM patients p
            JOIN users u ON p.user_id = u.user_id
            WHERE u.email = %s
        """, (patient_email,))
        patient = cursor.fetchone()
        
        if not patient:
            return jsonify({'error': 'Patient not found'}), 404
            
        # Create assignment
        cursor.execute("""
            INSERT INTO doctor_patient_assignments (doctor_id, patient_id, status)
            VALUES (%s, %s, 'active')
            ON CONFLICT (doctor_id, patient_id) DO UPDATE SET status = 'active'
        """, (doctor['doctor_id'], patient['patient_id']))
        
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'message': 'Patient assigned successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/forgot-password', methods=['POST'])
def forgot_password():
    """Simulated forgot password endpoint"""
    try:
        data = request.json
        email = data.get('email')
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        
        if not user:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Email not found'}), 404
            
        # In a real app, we would send an email. 
        # Here we just return success for demonstration.
        cursor.close()
        conn.close()
        return jsonify({'message': 'Password reset instructions sent to your email.'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/sessions/<int:session_id>/readings', methods=['GET'])
@jwt_required()
def get_session_readings(session_id):
    """Get recent ECG readings for a session"""
    try:
        user_id = get_jwt_identity()
        limit = request.args.get('limit', default=20, type=int)
        
        conn = get_db_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Verify session access
        cursor.execute("""
            SELECT s.patient_id, p.user_id 
            FROM patient_sessions s
            JOIN patients p ON s.patient_id = p.patient_id
            WHERE s.session_id = %s
        """, (session_id,))
        session = cursor.fetchone()
        
        if not session:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Session not found'}), 404
            
        # Basic check: patient can see their own, doctors/nurses can see assigned
        # For simplicity in this demo, we allow authorized users to see the session data
        # if they are logged in.
        
        cursor.execute("""
            SELECT r.*, d.arrhythmia_type, d.confidence_score, d.severity 
            FROM ecg_readings r
            LEFT JOIN arrhythmia_detections d ON r.reading_id = d.reading_id
            WHERE r.session_id = %s 
            ORDER BY r.timestamp DESC 
            LIMIT %s
        """, (session_id, limit))
        
        readings = cursor.fetchall()
        cursor.close()
        conn.close()
        
        return jsonify([dict(r) for r in reversed(readings)]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)



