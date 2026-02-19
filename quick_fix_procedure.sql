-- QUICK FIX: Update the stored procedure to accept new parameters
-- Run this to fix the "Incorrect number of arguments" error

USE fraud_detection_ai;

-- Drop the old procedure
DROP PROCEDURE IF EXISTS add_transaction;

-- Create the updated procedure with 6 parameters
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

-- Verify it worked
SHOW CREATE PROCEDURE add_transaction;

SELECT 'Stored procedure updated successfully!' as Status;
