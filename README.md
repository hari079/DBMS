# AI Integrated Wearable Cardiac Monitoring System

A comprehensive database management system for monitoring cardiac arrhythmias using AI-powered wearable devices.

## Features

- **Real-time ECG Monitoring**: Continuous monitoring of cardiac activity through wearable devices
- **AI-Powered Arrhythmia Detection**: Machine learning models for automatic arrhythmia classification
- **Multi-user Support**: Separate interfaces for patients, doctors, and administrators
- **Alert System**: Critical arrhythmia detection with instant alerts
- **Session Management**: Track and manage monitoring sessions
- **Dashboard Analytics**: Comprehensive statistics and visualizations
- **Secure Authentication**: JWT-based authentication system

## System Architecture

```
├── database/          # Database schema and initialization
├── backend/           # Flask REST API
├── frontend/          # Web-based user interface
├── ai_model/          # Machine learning models for arrhythmia detection
└── requirements.txt   # Python dependencies
```

## Prerequisites

- Python 3.8+
- PostgreSQL 12+
- Node.js (optional, for frontend development)
- pip (Python package manager)

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd dbms
```

### 2. Set Up Database

1. Install PostgreSQL and create a database:
```sql
CREATE DATABASE cardiac_monitoring;
```

2. Update `.env` file with your database credentials:
```bash
cp .env.example .env
# Edit .env with your database settings
```

3. Initialize the database:
```bash
python database/init_db.py
```

Or manually run the SQL schema:
```bash
psql -U postgres -d cardiac_monitoring -f database/schema.sql
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up AI Model (Optional)

The system includes a rule-based fallback predictor. For production, train and save your ML model:
- Place trained model at `ai_model/trained_model.pkl`
- The system will automatically use it if available

### 5. Run the Backend

```bash
cd backend
python app.py
```

The API will be available at `http://localhost:5000`

### 6. Open Frontend

Open `frontend/index.html` in a web browser, or serve it using a local server:

```bash
# Using Python
cd frontend
python -m http.server 8000

# Or using Node.js
npx http-server frontend -p 8000
```

Then navigate to `http://localhost:8000`

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login user

### Patients
- `GET /api/patients` - Get all patients (doctor/admin)
- `GET /api/patients/<id>` - Get patient details

### Sessions
- `POST /api/sessions` - Create new monitoring session
- `GET /api/sessions/<id>` - Get session details
- `POST /api/sessions/<id>/readings` - Add ECG reading

### Detections
- `GET /api/detections` - Get arrhythmia detections

### Alerts
- `GET /api/alerts` - Get alerts
- `PUT /api/alerts/<id>/read` - Mark alert as read

### Dashboard
- `GET /api/dashboard/stats` - Get dashboard statistics

## Database Schema

### Main Tables
- **users**: User authentication and profiles
- **patients**: Patient information
- **doctors**: Doctor information
- **wearable_devices**: Registered wearable devices
- **patient_sessions**: Monitoring sessions
- **ecg_readings**: Raw ECG signal data
- **arrhythmia_detections**: AI-detected arrhythmias
- **alerts**: Critical alerts and notifications
- **medications**: Medication database
- **ai_model_versions**: AI model version tracking

## Usage

### For Patients

1. Register/Login to your account
2. Start a monitoring session
3. View real-time ECG data
4. Check for arrhythmia detections
5. Review alerts and notifications

### For Doctors

1. Login to doctor account
2. View assigned patients
3. Review arrhythmia detections
4. Confirm or modify AI predictions
5. Manage patient medications

## AI Model

The system includes:
- **Rule-based Predictor**: Fallback when ML model is not available
- **ML Model Support**: Load trained models (CNN, LSTM, Transformer)
- **Feature Extraction**: Statistical features from ECG signals
- **Multi-class Classification**: Detects various arrhythmia types

### Supported Arrhythmia Types
- Normal Sinus Rhythm
- Atrial Fibrillation (AFib)
- Atrial Flutter
- Ventricular Tachycardia (VT)
- Supraventricular Tachycardia (SVT)
- Premature Ventricular Contraction (PVC)
- Bradycardia
- Tachycardia

## Development

### Project Structure

```
dbms/
├── database/
│   ├── schema.sql          # Database schema
│   └── init_db.py          # Database initialization script
├── backend/
│   └── app.py              # Flask API application
├── frontend/
│   ├── index.html          # Main HTML file
│   ├── app.js              # Frontend JavaScript
│   └── styles.css          # CSS styles
├── ai_model/
│   └── predictor.py        # AI prediction module
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
└── README.md              # This file
```

## Security Considerations

- Change `JWT_SECRET_KEY` in production
- Use HTTPS in production
- Implement rate limiting
- Add input validation
- Use prepared statements (already implemented)
- Regular security updates

## Troubleshooting

### Database Connection Issues
- Verify PostgreSQL is running
- Check database credentials in `.env`
- Ensure database exists

### API Errors
- Check backend logs
- Verify JWT token is valid
- Check CORS settings

### Frontend Issues
- Clear browser cache
- Check browser console for errors
- Verify API base URL in `app.js`

## Future Enhancements

- [ ] Real-time WebSocket connections
- [ ] Mobile app integration
- [ ] Advanced ML models (Transformer, CNN-LSTM)
- [ ] Data export functionality
- [ ] Report generation
- [ ] Multi-language support
- [ ] Cloud deployment configuration

## License

This project is for educational purposes.

## Contributors

Developed for AI Integrated Wearable Cardiac Monitoring System project.

## Support

For issues and questions, please refer to the project documentation or contact the development team.



