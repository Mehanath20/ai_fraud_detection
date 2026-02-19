-- PRODUCTION-LEVEL AI BANKING FRAUD DETECTION SYSTEM
-- Database Schema Migration Script
-- This script adds new fields for risk scoring and analytics

USE fraud_detection_ai;

-- ============================================
-- STEP 1: ADD NEW COLUMNS TO TRANSACTIONS TABLE
-- ============================================
ALTER TABLE transactions 
ADD COLUMN IF NOT EXISTS risk_score INT DEFAULT 0,
ADD COLUMN IF NOT EXISTS scam_type VARCHAR(50) DEFAULT 'SAFE',
ADD COLUMN IF NOT EXISTS recommended_action VARCHAR(30) DEFAULT 'ALLOW';

-- Update existing rows with intelligent defaults
UPDATE transactions 
SET scam_type = COALESCE(prediction, 'SAFE'),
    risk_score = CASE 
        WHEN prediction IS NOT NULL AND prediction != 'SAFE' THEN 75 
        ELSE 0 
    END,
    recommended_action = CASE 
        WHEN prediction IS NOT NULL AND prediction != 'SAFE' THEN 'MONITOR' 
        ELSE 'ALLOW' 
    END
WHERE scam_type = 'SAFE';

-- ============================================
-- STEP 2: ADD NEW COLUMNS TO FRAUD_LOG TABLE
-- ============================================
ALTER TABLE fraud_log 
ADD COLUMN IF NOT EXISTS scam_type VARCHAR(50),
ADD COLUMN IF NOT EXISTS risk_score INT,
ADD COLUMN IF NOT EXISTS recommended_action VARCHAR(30);

-- ============================================
-- STEP 3: UPDATE STORED PROCEDURE
-- ============================================
DROP PROCEDURE IF EXISTS add_transaction;

DELIMITER //
CREATE PROCEDURE add_transaction(
    IN uid INT,
    IN amt DECIMAL(10,2),
    IN loc VARCHAR(100),
    IN pred VARCHAR(50),
    IN risk INT,
    IN action VARCHAR(30)
)
BEGIN
    INSERT INTO transactions(
        user_id, 
        amount, 
        location, 
        prediction, 
        scam_type, 
        risk_score, 
        recommended_action
    )
    VALUES(uid, amt, loc, pred, pred, risk, action);
END //
DELIMITER ;

-- ============================================
-- STEP 4: UPDATE TRIGGER FOR FRAUD LOGGING
-- ============================================
DROP TRIGGER IF EXISTS auto_log_fraud;

DELIMITER //
CREATE TRIGGER auto_log_fraud
AFTER INSERT ON transactions
FOR EACH ROW
BEGIN
    IF NEW.scam_type != 'SAFE' THEN
        INSERT INTO fraud_log(
            transaction_id, 
            reason, 
            scam_type, 
            risk_score, 
            recommended_action
        )
        VALUES (
            NEW.transaction_id, 
            CONCAT('Detected by Gemini AI - Risk Score: ', NEW.risk_score, '%'),
            NEW.scam_type,
            NEW.risk_score,
            NEW.recommended_action
        );
    END IF;
END //
DELIMITER ;

-- ============================================
-- STEP 5: CREATE ANALYTICS VIEWS
-- ============================================

-- Fraud Statistics by Scam Type
CREATE OR REPLACE VIEW fraud_statistics AS
SELECT 
    scam_type,
    COUNT(*) as fraud_count,
    AVG(risk_score) as avg_risk_score,
    SUM(amount) as total_amount
FROM transactions
WHERE scam_type != 'SAFE'
GROUP BY scam_type
ORDER BY fraud_count DESC;

-- High Risk Transactions
CREATE OR REPLACE VIEW high_risk_transactions AS
SELECT 
    t.transaction_id,
    u.name as user_name,
    u.email,
    t.amount,
    t.location,
    t.scam_type,
    t.risk_score,
    t.recommended_action,
    t.transaction_time
FROM transactions t
JOIN users u ON t.user_id = u.user_id
WHERE t.risk_score > 70
ORDER BY t.risk_score DESC, t.transaction_time DESC;

-- Risk Distribution View
CREATE OR REPLACE VIEW risk_distribution AS
SELECT 
    CASE 
        WHEN risk_score BETWEEN 0 AND 40 THEN 'Low Risk'
        WHEN risk_score BETWEEN 41 AND 70 THEN 'Medium Risk'
        WHEN risk_score BETWEEN 71 AND 100 THEN 'High Risk'
    END as risk_category,
    COUNT(*) as count
FROM transactions
GROUP BY risk_category;

-- ============================================
-- STEP 6: VERIFICATION QUERIES
-- ============================================

-- Verify new columns exist
DESCRIBE transactions;
DESCRIBE fraud_log;

-- Show updated stored procedure
SHOW CREATE PROCEDURE add_transaction;

-- Show updated trigger
SHOW CREATE TRIGGER auto_log_fraud;

-- Test analytics views
SELECT * FROM fraud_statistics;
SELECT * FROM risk_distribution;
SELECT * FROM high_risk_transactions LIMIT 5;

-- Final summary
SELECT 
    'Database upgrade completed successfully!' as Status,
    (SELECT COUNT(*) FROM users) as Total_Users,
    (SELECT COUNT(*) FROM transactions) as Total_Transactions,
    (SELECT COUNT(*) FROM fraud_log) as Total_Frauds_Logged;
