-- Fix the user_type constraint to include 'nurse'
-- Run this if you get the constraint violation error

-- Drop the existing constraint
ALTER TABLE users DROP CONSTRAINT IF EXISTS users_user_type_check;

-- Add the constraint with 'nurse' included
ALTER TABLE users ADD CONSTRAINT users_user_type_check 
    CHECK (user_type IN ('admin', 'doctor', 'patient', 'nurse'));

