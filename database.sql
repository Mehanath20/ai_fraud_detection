-- COMPLETE DATABASE SETUP WITH TEST DATA
-- Run this entire file to set up the database properly

-- Drop and recreate database (CAUTION: This deletes all existing data)
DROP DATABASE IF EXISTS fraud_detection_ai;
CREATE DATABASE fraud_detection_ai;
USE fraud_detection_ai;

-- USERS TABLE
CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE,
    card_number VARCHAR(20) UNIQUE,
    card_limit DECIMAL(10,2) NOT NULL
);

-- INSERT TEST USERS (IMPORTANT: Must be done before transactions)
INSERT INTO users (name, email, card_number, card_limit) VALUES
('John Doe', 'john.doe@email.com', '4532-1234-5678-9010', 100000.00),
('Jane Smith', 'jane.smith@email.com', '5412-9876-5432-1098', 150000.00),
('Robert Johnson', 'robert.j@email.com', '3782-8765-4321-0987', 200000.00),
('Emily Davis', 'emily.davis@email.com', '6011-2345-6789-0123', 75000.00),
('Michael Brown', 'michael.b@email.com', '3714-4567-8901-2345', 120000.00);

-- Verify users were inserted
SELECT 'Users created:' as Status, COUNT(*) as Count FROM users;
SELECT * FROM users;

-- TRANSACTIONS TABLE
CREATE TABLE transactions (
    transaction_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    amount DECIMAL(10,2),
    location VARCHAR(100),
    transaction_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    prediction VARCHAR(50),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- FRAUD LOG TABLE
CREATE TABLE fraud_log (
    fraud_id INT PRIMARY KEY AUTO_INCREMENT,
    transaction_id INT,
    reason VARCHAR(255),
    detected_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id)
);

-- STORED PROCEDURE
DELIMITER //
CREATE PROCEDURE add_transaction(
    IN uid INT,
    IN amt DECIMAL(10,2),
    IN loc VARCHAR(100),
    IN pred VARCHAR(50)
)
BEGIN
    INSERT INTO transactions(user_id, amount, location, prediction)
    VALUES(uid, amt, loc, pred);
END //
DELIMITER ;

-- TRIGGER
DELIMITER //
CREATE TRIGGER auto_log_fraud
AFTER INSERT ON transactions
FOR EACH ROW
BEGIN
    IF NEW.prediction != 'SAFE' THEN
        INSERT INTO fraud_log(transaction_id, reason)
        VALUES (NEW.transaction_id, CONCAT('Detected by Gemini AI - ', NEW.prediction));
    END IF;
END //
DELIMITER ;

-- VIEW
CREATE VIEW fraud_transactions AS
SELECT t.transaction_id, u.name, t.amount, t.location, t.prediction, t.transaction_time
FROM transactions t
JOIN users u ON t.user_id = u.user_id
WHERE t.prediction != 'SAFE';

-- FINAL VERIFICATION
SELECT 'Database setup complete!' as Status;
SELECT 'Available Users:' as Info;
SELECT user_id, name, email FROM users;