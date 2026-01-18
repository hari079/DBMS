# Fix Instructions for Nurse Constraint Error

## Problem
The database constraint doesn't allow 'nurse' as a user_type because the database was created before the schema update.

## Solution

### Option 1: Quick Fix (Recommended)
Run the fix script to update the constraint and create relationship tables:

```bash
python database/fix_and_setup.py
```

This will:
- Fix the user_type constraint to include 'nurse'
- Create relationship tables (doctor_nurse_assignments, nurse_patient_assignments)

### Option 2: Manual SQL Fix
Run the SQL script directly:

```bash
psql -U postgres -d cardiac_monitoring -f database/fix_nurse_constraint.sql
```

Then create the relationship tables by running the relevant parts of `database/schema.sql`.

### Option 3: Recreate Database (If you don't have important data)
1. Drop and recreate the database:
```sql
DROP DATABASE cardiac_monitoring;
CREATE DATABASE cardiac_monitoring;
```

2. Run the full schema:
```bash
psql -U postgres -d cardiac_monitoring -f database/schema.sql
```

## After Fixing

Once the constraint is fixed, run the sample data generator:

```bash
python database/generate_sample_data.py
```

This will create:
- 5 Patients
- 3 Doctors  
- 3 Nurses
- Relationships:
  - Doctor-Patient assignments
  - Doctor-Nurse assignments (which nurse works under which doctor)
  - Nurse-Patient assignments (which nurse is assigned to which patient)

## Relationship Structure

The system now supports:
1. **Doctor-Patient**: Which doctor is assigned to which patient
2. **Doctor-Nurse**: Which nurse works under which doctor
3. **Nurse-Patient**: Which nurse is assigned to which patient

This creates a hierarchical structure:
```
Doctor
  ├── Patients (assigned to doctor)
  └── Nurses (working under doctor)
      └── Patients (assigned to nurse)
```

