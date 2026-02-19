-- CRITICAL: Add Missing Columns to Transactions Table
-- Run this FIRST before using the app

USE fraud_detection_ai;

-- Step 1: Add new columns to transactions table
ALTER TABLE transactions 
ADD COLUMN IF NOT EXISTS risk_score INT DEFAULT 0,
ADD COLUMN IF NOT EXISTS scam_type VARCHAR(50) DEFAULT 'SAFE',
ADD COLUMN IF NOT EXISTS recommended_action VARCHAR(30) DEFAULT 'ALLOW';

-- Step 2: Verify columns were added
DESCRIBE transactions;

-- Step 3: Update existing data with defaults
UPDATE transactions 
SET 
    scam_type = COALESCE(prediction, 'SAFE'),
    risk_score = CASE 
        WHEN prediction IS NOT NULL AND prediction != 'SAFE' THEN 50 
        ELSE 0 
    END,
    recommended_action = CASE 
        WHEN prediction IS NOT NULL AND prediction != 'SAFE' THEN 'MONITOR' 
        ELSE 'ALLOW' 
    END
WHERE scam_type = 'SAFE' OR scam_type IS NULL;

-- Step 4: Add columns to fraud_log table
ALTER TABLE fraud_log 
ADD COLUMN IF NOT EXISTS scam_type VARCHAR(50),
ADD COLUMN IF NOT EXISTS risk_score INT,
ADD COLUMN IF NOT EXISTS recommended_action VARCHAR(30);

-- Step 5: Update stored procedure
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

-- Verification
SELECT 'Migration completed successfully!' as Status;
SELECT 'Columns in transactions table:' as Info;
DESCRIBE transactions;
