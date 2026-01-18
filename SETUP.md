# Setup Instructions

## Quick Start Guide

### Step 1: Database Setup

1. **Install PostgreSQL** (if not already installed)
   - Download from: https://www.postgresql.org/download/
   - Default port: 5432

2. **Create Database**
   ```sql
   CREATE DATABASE cardiac_monitoring;
   ```

3. **Run Schema**
   ```bash
   psql -U postgres -d cardiac_monitoring -f database/schema.sql
   ```

### Step 2: Python Environment

1. **Create Virtual Environment** (recommended)
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Step 3: Configuration

1. **Create .env file**
   ```bash
   # Copy the example
   cp env.example .env
   
   # Edit .env with your database credentials
   ```

2. **Update .env file:**
   ```
   DB_HOST=localhost
   DB_NAME=cardiac_monitoring
   DB_USER=postgres
   DB_PASSWORD=your_password
   DB_PORT=5432
   JWT_SECRET_KEY=your-secret-key-here
   ```

### Step 4: Run Backend

```bash
cd backend
python app.py
```

Backend will run on `http://localhost:5000`

### Step 5: Open Frontend

**Option 1: Direct File**
- Open `frontend/index.html` in your web browser

**Option 2: Local Server**
```bash
# Python
cd frontend
python -m http.server 8000

# Or Node.js
npx http-server frontend -p 8000
```

Then open `http://localhost:8000`

## Testing the System

### 1. Register a User
- Click "Register" on login page
- Fill in the form
- Select "Patient" or "Doctor" account type

### 2. Login
- Use your username and password

### 3. Start Monitoring
- Go to Dashboard
- Click "Start Monitoring"
- Watch real-time ECG chart
- View AI predictions

### 4. View Data
- Check "Detections" for arrhythmia detections
- Check "Alerts" for critical notifications
- View "Sessions" for monitoring history

## Troubleshooting

### Database Connection Error
- Verify PostgreSQL is running
- Check database credentials in `.env`
- Ensure database exists

### Module Not Found
- Activate virtual environment
- Run `pip install -r requirements.txt`

### CORS Errors
- Ensure backend is running on port 5000
- Check API_BASE_URL in `frontend/app.js`

### Port Already in Use
- Change port in `backend/app.py` (line: `app.run(port=5001)`)
- Update API_BASE_URL in `frontend/app.js`

## Default Test Accounts

After running the schema, you can create accounts through the registration page.

For testing, you can manually insert a test user:

```sql
INSERT INTO users (username, email, password_hash, user_type)
VALUES ('testuser', 'test@example.com', '$2b$12$...', 'patient');
```

(Use bcrypt to hash password: `python -c "from flask_bcrypt import Bcrypt; bc = Bcrypt(); print(bc.generate_password_hash('password123').decode())"`)

## Next Steps

1. Train and deploy ML model to `ai_model/trained_model.pkl`
2. Configure production database
3. Set up HTTPS/SSL
4. Deploy to cloud (AWS, Azure, GCP)



