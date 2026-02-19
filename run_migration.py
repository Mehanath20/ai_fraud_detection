import mysql.connector
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def add_column_if_not_exists(cursor, table, column_def):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")
        print(f"Added column: {column_def.split()[0]}")
    except mysql.connector.Error as err:
        if err.errno == 1060:  # Duplicate column name
            print(f"Column already exists: {column_def.split()[0]}")
        else:
            raise err

def run_migration():
    try:
        print("Connecting to database...")
        db = mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', '2006'),
            database=os.getenv('MYSQL_DATABASE', 'fraud_detection_ai')
        )
        cursor = db.cursor()
        print("Connected.")

        # Step 1: Add new columns to transactions table
        print("Step 1: Adding columns to transactions table...")
        add_column_if_not_exists(cursor, "transactions", "risk_score INT DEFAULT 0")
        add_column_if_not_exists(cursor, "transactions", "scam_type VARCHAR(50) DEFAULT 'SAFE'")
        add_column_if_not_exists(cursor, "transactions", "recommended_action VARCHAR(30) DEFAULT 'ALLOW'")
        
        # Step 3: Update existing data with defaults
        print("Step 3: Updating existing data...")
        cursor.execute("""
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
        """)

        # Step 4: Add columns to fraud_log table
        print("Step 4: Adding columns to fraud_log table...")
        add_column_if_not_exists(cursor, "fraud_log", "scam_type VARCHAR(50)")
        add_column_if_not_exists(cursor, "fraud_log", "risk_score INT")
        add_column_if_not_exists(cursor, "fraud_log", "recommended_action VARCHAR(30)")

        # Step 5: Update stored procedure
        print("Step 5: Updating stored procedure...")
        cursor.execute("DROP PROCEDURE IF EXISTS add_transaction;")
        
        # Create procedure with simple string, no DELIMITER needed in python execute
        cursor.execute("""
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
            END
        """)

        db.commit()
        print("Migration completed successfully!")
        
        # Verification
        print("\nColumns in transactions table:")
        cursor.execute("DESCRIBE transactions;")
        for column in cursor.fetchall():
            print(column)

        cursor.close()
        db.close()

    except mysql.connector.Error as err:
        print(f"Error: {err}")
        print(f"Error Code: {err.errno}")

if __name__ == "__main__":
    run_migration()
