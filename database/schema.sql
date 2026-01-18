-- AI Integrated Wearable Cardiac Monitoring System Database Schema
-- For Cardiac Arrhythmia Detection

-- Drop existing tables if they exist (for clean setup)
DROP TABLE IF EXISTS arrhythmia_detections CASCADE;
DROP TABLE IF EXISTS ecg_readings CASCADE;
DROP TABLE IF EXISTS patient_sessions CASCADE;
DROP TABLE IF EXISTS wearable_devices CASCADE;
DROP TABLE IF EXISTS nurse_patient_assignments CASCADE;
DROP TABLE IF EXISTS doctor_nurse_assignments CASCADE;
DROP TABLE IF EXISTS doctor_patient_assignments CASCADE;
DROP TABLE IF EXISTS patients CASCADE;
DROP TABLE IF EXISTS doctors CASCADE;
DROP TABLE IF EXISTS nurses CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS ai_model_versions CASCADE;
DROP TABLE IF EXISTS alerts CASCADE;
DROP TABLE IF EXISTS medications CASCADE;
DROP TABLE IF EXISTS patient_medications CASCADE;

-- Users table (for authentication)
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    user_type VARCHAR(20) NOT NULL CHECK (user_type IN ('admin', 'doctor', 'patient', 'nurse')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Doctors table
CREATE TABLE doctors (
    doctor_id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    license_number VARCHAR(50) UNIQUE NOT NULL,
    specialization VARCHAR(100),
    phone VARCHAR(20),
    hospital_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Nurses table
CREATE TABLE nurses (
    nurse_id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    license_number VARCHAR(50) UNIQUE NOT NULL,
    department VARCHAR(100),
    phone VARCHAR(20),
    hospital_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patients table
CREATE TABLE patients (
    patient_id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE REFERENCES users(user_id) ON DELETE CASCADE,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender VARCHAR(10) CHECK (gender IN ('Male', 'Female', 'Other')),
    phone VARCHAR(20),
    address TEXT,
    emergency_contact_name VARCHAR(100),
    emergency_contact_phone VARCHAR(20),
    medical_history TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Doctor-Patient relationship
CREATE TABLE doctor_patient_assignments (
    assignment_id SERIAL PRIMARY KEY,
    doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
    assigned_date DATE DEFAULT CURRENT_DATE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    UNIQUE(doctor_id, patient_id)
);

-- Doctor-Nurse relationship (which nurse works under which doctor)
CREATE TABLE doctor_nurse_assignments (
    assignment_id SERIAL PRIMARY KEY,
    doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE CASCADE,
    nurse_id INTEGER REFERENCES nurses(nurse_id) ON DELETE CASCADE,
    assigned_date DATE DEFAULT CURRENT_DATE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    UNIQUE(doctor_id, nurse_id)
);

-- Nurse-Patient relationship (which nurse is assigned to which patient)
CREATE TABLE nurse_patient_assignments (
    assignment_id SERIAL PRIMARY KEY,
    nurse_id INTEGER REFERENCES nurses(nurse_id) ON DELETE CASCADE,
    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
    assigned_date DATE DEFAULT CURRENT_DATE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    UNIQUE(nurse_id, patient_id)
);

-- Wearable devices table
CREATE TABLE wearable_devices (
    device_id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
    device_serial_number VARCHAR(100) UNIQUE NOT NULL,
    device_type VARCHAR(50) DEFAULT 'ECG Monitor',
    manufacturer VARCHAR(100),
    model VARCHAR(100),
    firmware_version VARCHAR(50),
    battery_level INTEGER CHECK (battery_level >= 0 AND battery_level <= 100),
    is_active BOOLEAN DEFAULT TRUE,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_sync_at TIMESTAMP
);

-- Patient sessions (monitoring sessions)
CREATE TABLE patient_sessions (
    session_id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
    device_id INTEGER REFERENCES wearable_devices(device_id) ON DELETE SET NULL,
    session_start_time TIMESTAMP NOT NULL,
    session_end_time TIMESTAMP,
    duration_minutes INTEGER,
    average_heart_rate INTEGER,
    min_heart_rate INTEGER,
    max_heart_rate INTEGER,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'completed', 'paused')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ECG readings table (raw sensor data)
CREATE TABLE ecg_readings (
    reading_id SERIAL PRIMARY KEY,
    session_id INTEGER REFERENCES patient_sessions(session_id) ON DELETE CASCADE,
    timestamp TIMESTAMP NOT NULL,
    heart_rate INTEGER,
    ecg_signal_data JSONB, -- Stores array of ECG voltage values
    rr_interval_ms INTEGER, -- R-R interval in milliseconds
    qrs_duration_ms INTEGER, -- QRS complex duration
    qt_interval_ms INTEGER, -- QT interval
    pr_interval_ms INTEGER, -- PR interval
    st_segment_elevation DECIMAL(5,2), -- ST segment elevation in mV
    signal_quality DECIMAL(5,2) CHECK (signal_quality >= 0 AND signal_quality <= 100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- AI Model versions table
CREATE TABLE ai_model_versions (
    model_version_id SERIAL PRIMARY KEY,
    version_name VARCHAR(50) UNIQUE NOT NULL,
    model_type VARCHAR(50) NOT NULL,
    model_path VARCHAR(255),
    accuracy DECIMAL(5,2),
    precision DECIMAL(5,2),
    recall DECIMAL(5,2),
    f1_score DECIMAL(5,2),
    training_date DATE,
    is_active BOOLEAN DEFAULT FALSE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Arrhythmia detections table (AI predictions)
CREATE TABLE arrhythmia_detections (
    detection_id SERIAL PRIMARY KEY,
    reading_id INTEGER REFERENCES ecg_readings(reading_id) ON DELETE CASCADE,
    session_id INTEGER REFERENCES patient_sessions(session_id) ON DELETE CASCADE,
    model_version_id INTEGER REFERENCES ai_model_versions(model_version_id),
    arrhythmia_type VARCHAR(50) NOT NULL, -- 'Normal', 'AFib', 'AFlutter', 'VT', 'SVT', etc.
    confidence_score DECIMAL(5,2) CHECK (confidence_score >= 0 AND confidence_score <= 100),
    severity VARCHAR(20) CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    is_confirmed BOOLEAN DEFAULT FALSE, -- Confirmed by doctor
    confirmed_by_doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE SET NULL,
    confirmation_notes TEXT,
    detected_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Alerts table (for critical arrhythmias)
CREATE TABLE alerts (
    alert_id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
    detection_id INTEGER REFERENCES arrhythmia_detections(detection_id) ON DELETE SET NULL,
    alert_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    read_by_doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE SET NULL,
    read_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Medications table
CREATE TABLE medications (
    medication_id SERIAL PRIMARY KEY,
    medication_name VARCHAR(100) NOT NULL,
    dosage_form VARCHAR(50),
    strength VARCHAR(50),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patient medications (prescribed medications)
CREATE TABLE patient_medications (
    prescription_id SERIAL PRIMARY KEY,
    patient_id INTEGER REFERENCES patients(patient_id) ON DELETE CASCADE,
    medication_id INTEGER REFERENCES medications(medication_id) ON DELETE CASCADE,
    doctor_id INTEGER REFERENCES doctors(doctor_id) ON DELETE SET NULL,
    dosage VARCHAR(50),
    frequency VARCHAR(50),
    start_date DATE,
    end_date DATE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'completed', 'discontinued')),
    notes TEXT,
    prescribed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX idx_ecg_readings_session ON ecg_readings(session_id);
CREATE INDEX idx_ecg_readings_timestamp ON ecg_readings(timestamp);
CREATE INDEX idx_ecg_readings_heart_rate ON ecg_readings(heart_rate);
CREATE INDEX idx_arrhythmia_detections_session ON arrhythmia_detections(session_id);
CREATE INDEX idx_arrhythmia_detections_type ON arrhythmia_detections(arrhythmia_type);
CREATE INDEX idx_arrhythmia_detections_severity ON arrhythmia_detections(severity);
CREATE INDEX idx_patient_sessions_patient ON patient_sessions(patient_id);
CREATE INDEX idx_patient_sessions_status ON patient_sessions(status);
CREATE INDEX idx_alerts_patient ON alerts(patient_id);
CREATE INDEX idx_alerts_severity ON alerts(severity);
CREATE INDEX idx_alerts_is_read ON alerts(is_read);

-- Insert sample AI model version
INSERT INTO ai_model_versions (version_name, model_type, accuracy, precision, recall, f1_score, is_active, description)
VALUES 
    ('v1.0', 'CNN-LSTM', 95.5, 94.2, 96.1, 95.1, TRUE, 'Initial CNN-LSTM model for arrhythmia classification'),
    ('v2.0', 'Transformer', 97.2, 96.8, 97.5, 97.1, FALSE, 'Advanced Transformer-based model');

-- Insert sample medications
INSERT INTO medications (medication_name, dosage_form, strength, description)
VALUES 
    ('Metoprolol', 'Tablet', '25mg', 'Beta-blocker for heart rhythm control'),
    ('Amiodarone', 'Tablet', '200mg', 'Antiarrhythmic medication'),
    ('Warfarin', 'Tablet', '5mg', 'Anticoagulant for stroke prevention'),
    ('Aspirin', 'Tablet', '81mg', 'Blood thinner');



