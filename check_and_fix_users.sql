-- Step 1: Check current users
USE fraud_detection_ai;
SELECT * FROM users;

-- Step 2: If empty, insert test users
-- (Only run this if the above query returns no rows)
INSERT INTO users (name, email, card_number, card_limit) VALUES
('Test User 1', 'user1@test.com', '1111-2222-3333-4444', 100000.00),
('Test User 2', 'user2@test.com', '2222-3333-4444-5555', 150000.00),
('Test User 3', 'user3@test.com', '3333-4444-5555-6666', 200000.00);

-- Step 3: Verify insertion
SELECT * FROM users;
