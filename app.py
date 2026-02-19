import os
import json
import mysql.connector
from flask import Flask, render_template, request, jsonify
from google import genai
from dotenv import load_dotenv
from datetime import datetime, timedelta
import re

# Load environment variables
load_dotenv()

# Configure Gemini AI
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))

app = Flask(__name__)

# ============================================
# DATABASE CONNECTION
# ============================================
def get_db_connection():
    """Get MySQL database connection with error handling"""
    try:
        return mysql.connector.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', '2006'),
            database=os.getenv('MYSQL_DATABASE', 'fraud_detection_ai')
        )
    except mysql.connector.Error as e:
        print(f"Database connection error: {e}")
        return None

# ============================================
# INPUT VALIDATION & SECURITY
# ============================================
def validate_input(user_id, amount, location):
    """Validate and sanitize user inputs"""
    try:
        # Validate user_id
        user_id = int(user_id)
        if user_id <= 0:
            return False, "Invalid user ID"
        
        # Validate amount
        amount = float(amount)
        if amount < 0 or amount > 10000000:  # Max 1 crore
            return False, "Amount must be between 0 and 10,000,000"
        
        # Validate location
        location = str(location).strip()
        if len(location) < 2 or len(location) > 100:
            return False, "Location must be between 2 and 100 characters"
        
        # Sanitize location (remove special SQL characters)
        location = re.sub(r'[;\'"\\]', '', location)
        
        return True, (user_id, amount, location)
    
    except (ValueError, TypeError) as e:
        return False, f"Invalid input format: {str(e)}"

# ============================================
# USER BEHAVIOR ANALYSIS
# ============================================
def get_user_behavior(user_id):
    """Analyze user transaction history for behavior patterns"""
    try:
        db = get_db_connection()
        if not db:
            return None
        
        cursor = db.cursor(dictionary=True)
        
        # Get user's average transaction amount
        cursor.execute("""
            SELECT 
                AVG(amount) as avg_amount,
                COUNT(*) as total_transactions,
                MAX(amount) as max_amount
            FROM transactions 
            WHERE user_id = %s
        """, (user_id,))
        
        stats = cursor.fetchone()
        
        # Get today's transaction count (velocity detection)
        cursor.execute("""
            SELECT COUNT(*) as today_count
            FROM transactions 
            WHERE user_id = %s 
            AND DATE(transaction_time) = CURDATE()
        """, (user_id,))
        
        today = cursor.fetchone()
        
        cursor.close()
        db.close()
        
        return {
            'avg_amount': float(stats['avg_amount']) if stats['avg_amount'] else 0,
            'total_transactions': stats['total_transactions'],
            'max_amount': float(stats['max_amount']) if stats['max_amount'] else 0,
            'today_count': today['today_count']
        }
    
    except Exception as e:
        print(f"Error analyzing user behavior: {e}")
        return None

# ============================================
# AI FRAUD DETECTION WITH RISK SCORING
# ============================================
def analyze_fraud_with_ai(amount, location, user_behavior):
    """
    Advanced AI fraud detection with structured JSON response
    Returns: {risk_score, scam_type, reason, recommended_action}
    """
    
    # Build context from user behavior
    behavior_context = ""
    if user_behavior:
        behavior_context = f"""
User Behavior Context:
- Average transaction amount: ₹{user_behavior['avg_amount']:.2f}
- Total past transactions: {user_behavior['total_transactions']}
- Transactions today: {user_behavior['today_count']}
- Maximum past transaction: ₹{user_behavior['max_amount']:.2f}
"""
    
    prompt = f"""You are a senior AI banking fraud detection system.

Analyze this transaction and return ONLY a JSON object with these exact fields:
{{
  "risk_score": <number between 0-100>,
  "scam_type": "<one of: SAFE, UPI_SCAM, PHISHING, CARD_CLONING, ACCOUNT_TAKEOVER, SIM_SWAP, MONEY_LAUNDERING>",
  "reason": "<concise one-line explanation>",
  "recommended_action": "<one of: ALLOW, MONITOR, FREEZE_ACCOUNT>"
}}

Transaction Details:
- Amount: ₹{amount}
- Location: {location}

{behavior_context}

Risk Assessment Rules:
- risk_score 0-40 → SAFE (ALLOW)
- risk_score 41-70 → Medium risk (MONITOR)
- risk_score 71-100 → High risk (FREEZE_ACCOUNT)

Risk Factors:
- Amount > ₹50,000: +25 risk
- Amount >> user's average: +25 risk
- Multiple transactions today (>5): +20 risk (velocity attack)
- Suspicious keywords (UPI scam, phishing, unknown): +20 risk
- New/unusual location: +15 risk

Scam Type Detection:
- UPI_SCAM: UPI-related fraud patterns, quick money transfer
- PHISHING: Suspicious links, email verification, fake websites
- CARD_CLONING: Duplicate card usage, unusual merchant
- ACCOUNT_TAKEOVER: Login from new location, password change
- SIM_SWAP: SIM card replacement fraud
- MONEY_LAUNDERING: Large amounts, complex transactions
- SAFE: Normal legitimate transaction

Return ONLY the JSON. No explanation outside JSON.
"""

    try:
        response = client.models.generate_content(
            model='gemini-1.5-flash-latest',
            contents=prompt
        )
        
        result_text = response.text.strip()
        
        # Extract JSON from response (handle markdown code blocks)
        if '```json' in result_text:
            result_text = result_text.split('```json')[1].split('```')[0].strip()
        elif '```' in result_text:
            result_text = result_text.split('```')[1].split('```')[0].strip()
        
        # Parse JSON
        fraud_data = json.loads(result_text)
        
        # Validate JSON structure
        required_fields = ['risk_score', 'scam_type', 'reason', 'recommended_action']
        if not all(field in fraud_data for field in required_fields):
            raise ValueError("Missing required fields in AI response")
        
        # Validate values
        fraud_data['risk_score'] = max(0, min(100, int(fraud_data['risk_score'])))
        
        valid_scams = ['SAFE', 'UPI_SCAM', 'PHISHING', 'CARD_CLONING', 
                       'ACCOUNT_TAKEOVER', 'SIM_SWAP', 'MONEY_LAUNDERING']
        if fraud_data['scam_type'] not in valid_scams:
            fraud_data['scam_type'] = 'SAFE'
        
        valid_actions = ['ALLOW', 'MONITOR', 'FREEZE_ACCOUNT']
        if fraud_data['recommended_action'] not in valid_actions:
            fraud_data['recommended_action'] = 'ALLOW'
        
        return fraud_data
        
    except Exception as e:
        print(f"AI Error: {e}")
        # Fallback to rule-based system
        return fallback_fraud_detection(amount, location, user_behavior)

def fallback_fraud_detection(amount, location, user_behavior):
    """Rule-based fraud detection fallback"""
    
    risk_score = 0
    scam_type = 'SAFE'
    reason = 'Normal transaction'
    recommended_action = 'ALLOW'
    
    amount_float = float(amount)
    location_lower = location.lower()
    
    # High amount risk
    if amount_float > 50000:
        risk_score += 25
        scam_type = 'CARD_CLONING'
        reason = 'High-value transaction detected'
    
    # Compare with user average
    if user_behavior and user_behavior['avg_amount'] > 0:
        if amount_float > user_behavior['avg_amount'] * 3:
            risk_score += 25
            reason = 'Amount significantly higher than user average'
    
    # Velocity detection
    if user_behavior and user_behavior['today_count'] > 5:
        risk_score += 20
        reason = 'Multiple transactions detected today'
    
    # Keyword-based detection
    if any(keyword in location_lower for keyword in ['upi', 'paytm', 'phonepe', 'gpay']):
        if any(keyword in location_lower for keyword in ['scam', 'unknown', 'suspicious', 'fraud']):
            risk_score += 20
            scam_type = 'UPI_SCAM'
            reason = 'Suspicious UPI transaction pattern'
    
    if any(keyword in location_lower for keyword in ['phishing', 'verify', 'account', 'link', 'email']):
        risk_score += 20
        scam_type = 'PHISHING'
        reason = 'Potential phishing attempt detected'
    
    if any(keyword in location_lower for keyword in ['laundering', 'cash', 'transfer']):
        if amount_float > 100000:
            risk_score += 30
            scam_type = 'MONEY_LAUNDERING'
            reason = 'Large amount transfer with suspicious pattern'
    
    # Determine recommended action
    if risk_score > 70:
        recommended_action = 'FREEZE_ACCOUNT'
    elif risk_score > 40:
        recommended_action = 'MONITOR'
    else:
        recommended_action = 'ALLOW'
        scam_type = 'SAFE'
    
    return {
        'risk_score': min(100, risk_score),
        'scam_type': scam_type,
        'reason': reason,
        'recommended_action': recommended_action
    }

# ============================================
# ROUTES
# ============================================

@app.route('/')
def home():
    """Main fraud detection page"""
    return render_template('index.html')

@app.route('/admin')
def admin():
    """Admin dashboard page"""
    return render_template('admin.html')

@app.route('/predict', methods=['POST'])
def predict():
    """Fraud prediction endpoint with risk scoring"""
    try:
        data = request.get_json()
        
        # Validate inputs
        valid, result = validate_input(
            data.get('user_id'),
            data.get('amount'),
            data.get('location')
        )
        
        if not valid:
            return jsonify({'error': result}), 400
        
        user_id, amount, location = result
        
        # Get user behavior
        user_behavior = get_user_behavior(user_id)
        
        # AI fraud analysis
        fraud_analysis = analyze_fraud_with_ai(amount, location, user_behavior)
        
        # Store in database
        db = get_db_connection()
        if not db:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = db.cursor()
        cursor.callproc("add_transaction", (
            user_id,
            amount,
            location,
            fraud_analysis['scam_type'],  # prediction field
            fraud_analysis['risk_score'],
            fraud_analysis['recommended_action']
        ))
        db.commit()
        
        # Get transaction ID
        cursor.execute("SELECT LAST_INSERT_ID()")
        transaction_id = cursor.fetchone()[0]
        
        cursor.close()
        db.close()
        
        return jsonify({
            'success': True,
            'transaction_id': transaction_id,
            'risk_score': fraud_analysis['risk_score'],
            'scam_type': fraud_analysis['scam_type'],
            'reason': fraud_analysis['reason'],
            'recommended_action': fraud_analysis['recommended_action'],
            'freeze_alert': fraud_analysis['risk_score'] > 80
        })
        
    except Exception as e:
        print(f"Error in predict: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/analytics')
def analytics():
    """Get fraud analytics data for admin dashboard"""
    try:
        db = get_db_connection()
        if not db:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = db.cursor(dictionary=True)
        
        # Total statistics
        cursor.execute("SELECT COUNT(*) as total FROM transactions")
        total_transactions = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM transactions WHERE scam_type != 'SAFE'")
        total_frauds = cursor.fetchone()['total']
        
        cursor.execute("SELECT AVG(risk_score) as avg_risk FROM transactions")
        avg_risk = cursor.fetchone()['avg_risk'] or 0
        
        # Fraud by scam type
        cursor.execute("""
            SELECT scam_type, COUNT(*) as count 
            FROM transactions 
            WHERE scam_type != 'SAFE' 
            GROUP BY scam_type
            ORDER BY count DESC
        """)
        fraud_by_type = cursor.fetchall()
        
        # Risk distribution
        cursor.execute("""
            SELECT 
                CASE 
                    WHEN risk_score BETWEEN 0 AND 40 THEN 'Low'
                    WHEN risk_score BETWEEN 41 AND 70 THEN 'Medium'
                    WHEN risk_score BETWEEN 71 AND 100 THEN 'High'
                END as category,
                COUNT(*) as count
            FROM transactions
            GROUP BY category
        """)
        risk_distribution = cursor.fetchall()
        
        # Recent fraud transactions
        cursor.execute("""
            SELECT 
                t.transaction_id,
                u.name,
                t.amount,
                t.location,
                t.scam_type,
                t.risk_score,
                t.recommended_action,
                DATE_FORMAT(t.transaction_time, '%Y-%m-%d %H:%i:%s') as transaction_time
            FROM transactions t
            JOIN users u ON t.user_id = u.user_id
            WHERE t.scam_type != 'SAFE'
            ORDER BY t.transaction_time DESC
            LIMIT 20
        """)
        fraud_history = cursor.fetchall()
        
        cursor.close()
        db.close()
        
        fraud_rate = (total_frauds / total_transactions * 100) if total_transactions > 0 else 0
        
        return jsonify({
            'total_transactions': total_transactions,
            'total_frauds': total_frauds,
            'fraud_rate': round(fraud_rate, 2),
            'avg_risk_score': round(float(avg_risk), 2),
            'fraud_by_type': fraud_by_type,
            'risk_distribution': risk_distribution,
            'fraud_history': fraud_history
        })
        
    except Exception as e:
        print(f"Error in analytics: {e}")
        return jsonify({'error': 'Failed to fetch analytics'}), 500

@app.route('/history')
def history():
    """Get transaction history"""
    try:
        db = get_db_connection()
        if not db:
            return jsonify({'error': 'Database connection failed'}), 500
        
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT 
                transaction_id, 
                user_id, 
                amount, 
                location, 
                scam_type,
                risk_score,
                recommended_action,
                DATE_FORMAT(transaction_time, '%Y-%m-%d %H:%i:%s') as transaction_time
            FROM transactions 
            ORDER BY transaction_time DESC 
            LIMIT 10
        """)
        transactions = cursor.fetchall()
        cursor.close()
        db.close()
        
        return jsonify({'transactions': transactions})
        
    except Exception as e:
        print(f"Error in history: {e}")
        return jsonify({'error': 'Failed to fetch history'}), 500

if __name__ == '__main__':
    app.run(debug=True)