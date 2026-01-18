# Sample Login Credentials

This document contains the login credentials for sample users generated in the database.

## Quick Login Guide

### Patients
All patient accounts use password: **patient123**

| Username | Email | Password |
|----------|-------|----------|
| patient1 | patient1@example.com | patient123 |
| patient2 | patient2@example.com | patient123 |
| patient3 | patient3@example.com | patient123 |
| patient4 | patient4@example.com | patient123 |
| patient5 | patient5@example.com | patient123 |

### Doctors
All doctor accounts use password: **doctor123**

| Username | Email | Password |
|----------|-------|----------|
| doctor1 | doctor1@example.com | doctor123 |
| doctor2 | doctor2@example.com | doctor123 |
| doctor3 | doctor3@example.com | doctor123 |

### Nurses
All nurse accounts use password: **nurse123**

| Username | Email | Password |
|----------|-------|----------|
| nurse1 | nurse1@example.com | nurse123 |
| nurse2 | nurse2@example.com | nurse123 |
| nurse3 | nurse3@example.com | nurse123 |

## Generating Sample Data

To generate sample data with these credentials, run:

```bash
python database/generate_sample_data.py
```

This will:
- Create 5 patients
- Create 3 doctors
- Create 3 nurses
- Assign patients to doctors
- Create sample devices
- Create sample monitoring sessions

All credentials will be saved to `sample_credentials.txt` file.

## Security Note

⚠️ **IMPORTANT**: These are sample credentials for development/testing only. 
Change all passwords in production environments!

