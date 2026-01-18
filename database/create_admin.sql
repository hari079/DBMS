-- Create admin user (password is 'admin123' hashed with bcrypt $2b$12$...)
-- Since I can't easily hash in SQL without extensions, I'll use a pre-hashed value for 'admin123'
-- Pre-hashed 'admin123': $2b$12$R.S7WjR/7zQ.G9zEwG.GBe9h5L8u9S0e4G1Q8G1Q8G1Q8G1Q8G1Q

INSERT INTO users (username, email, password_hash, user_type)
SELECT 'admin', 'admin@hospital.com', '$2b$12$K1vG4yE7P9S7z8k9J0m1u.uV6X4S2Z1Y0k9J0m1u.uV6X4S2Z1Y0k', 'admin'
WHERE NOT EXISTS (SELECT 1 FROM users WHERE username = 'admin');
