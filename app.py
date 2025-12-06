import time
import sqlite3
from datetime import datetime
from threading import Lock
from flask import Flask, request, render_template, redirect, url_for, session, g

app = Flask(__name__)
app.secret_key = 'secret'

# Config
USERNAME = "admin"
PASSWORD = "praneeth123"
# State
MAX_ATTEMPTS = 3
LOCKOUT_TIME = 60
DATABASE = 'security.db'

# State
SECURITY_ENABLED = False
login_attempts = {}
lock = Lock()

# Database Helper Functions
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.execute('''CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip_address TEXT,
            username TEXT,
            success INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )''')
        db.commit()

def log_attempt(ip, user, success):
    try:
        db = get_db()
        db.execute('INSERT INTO logs (ip_address, username, success) VALUES (?, ?, ?)',
                  (ip, user, 1 if success else 0))
        db.commit()
    except Exception as e:
        print(f"Logging error: {e}")

# Routes
@app.route('/')
def home():
    if session.get('logged_in'):
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/toggle')
def toggle():
    global SECURITY_ENABLED
    SECURITY_ENABLED = not SECURITY_ENABLED
    with lock:
        login_attempts.clear()
    return redirect(url_for('login'))

@app.route('/reset')
def reset():
    db = get_db()
    db.execute('DELETE FROM logs')
    db.commit()
    with lock:
        login_attempts.clear()
    return redirect(url_for('monitor'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/monitor')
def monitor():
    # Public War Room Mode - No Login Required
    db = get_db()
    
    # Statistics
    total = db.execute('SELECT COUNT(*) FROM logs').fetchone()[0]
    failed = db.execute('SELECT COUNT(*) FROM logs WHERE success = 0').fetchone()[0]
    blocked_ips = len([k for k, v in login_attempts.items() if v['unlock_at'] > time.time()])
    
    last_attack = db.execute('SELECT ip_address FROM logs WHERE success = 0 ORDER BY id DESC LIMIT 1').fetchone()
    last_ip = last_attack['ip_address'] if last_attack else None

    # Threat Level Calculation
    recent_failures = db.execute("SELECT COUNT(*) FROM logs WHERE success = 0 AND timestamp > datetime('now', '-5 minutes')").fetchone()[0]
    if recent_failures > 20:
        threat_level = "CRITICAL"
        threat_color = "danger"
    elif recent_failures > 5:
        threat_level = "ELEVATED"
        threat_color = "warning"
    else:
        threat_level = "LOW"
        threat_color = "success"

    # Recent Logs (for terminal)
    recent_logs = db.execute('SELECT * FROM logs ORDER BY id DESC LIMIT 50').fetchall()

    return render_template('dashboard.html', 
                         security=SECURITY_ENABLED,
                         total_attempts=total,
                         failed_attempts=failed,
                         blocked_ips=blocked_ips,
                         last_ip=last_ip,
                         threat_level=threat_level,
                         threat_color=threat_color,
                         recent_logs=recent_logs,
                         is_public=True) # Flag to hide admin controls

@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    # Just show simple success page after login
    return render_template('success.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    global SECURITY_ENABLED
    msg = None
    
    if request.method == 'POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        ip = request.remote_addr
        now = time.time()
        
        # Check Security (Rate Limiting)
        if SECURITY_ENABLED:
            with lock:
                if ip not in login_attempts:
                    login_attempts[ip] = {'count': 0, 'unlock_at': 0}
                
                record = login_attempts[ip]
                
                # Blocked?
                if now < record['unlock_at']:
                    wait = int(record['unlock_at'] - now)
                    log_attempt(ip, user, False) # Log blocked attempt
                    return render_template('login.html', security=SECURITY_ENABLED, 
                                        msg=f"Access Denied. Lockout active for {wait}s."), 429

        # Verify Credentials
        if user == USERNAME and pw == PASSWORD:
            if SECURITY_ENABLED:
                with lock:
                    if ip in login_attempts:
                        login_attempts[ip] = {'count': 0, 'unlock_at': 0}
            
            log_attempt(ip, user, True)
            session['logged_in'] = True
            session['user'] = user
            return redirect(url_for('dashboard'))
        
        # Login Failed
        log_attempt(ip, user, False)
        
        if SECURITY_ENABLED:
            with lock:
                record = login_attempts[ip]
                record['count'] += 1
                
                if record['count'] >= MAX_ATTEMPTS:
                    record['unlock_at'] = now + LOCKOUT_TIME
                    record['count'] = 0
                    return render_template('login.html', security=SECURITY_ENABLED, 
                                        msg=f"Too many failures. System locked for {LOCKOUT_TIME}s."), 429
                
                left = MAX_ATTEMPTS - record['count']
                msg = f"Invalid Credentials. {left} attempts remaining."
        else:
            msg = "Invalid Credentials"

    return render_template('login.html', security=SECURITY_ENABLED, msg=msg)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
