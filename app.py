import time
from threading import Lock
from flask import Flask, request, render_template_string, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Required for session to store toggle state

# Hardcoded credentials
USERNAME = "admin"
PASSWORD = "password123"

# Security Configuration
MAX_ATTEMPTS = 3
LOCKOUT_DURATION = 60  # seconds

# Global Security State (shared across all users/sessions for demo purposes)
SECURITY_ENABLED = False

# In-memory storage for tracking attempts (IP based)
login_attempts = {}
# Lock to ensure thread safety for the login_attempts dictionary
lock = Lock()

# CSS Styles for Fancy UI
STYLES = """
<style>
    body {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        height: 100vh;
        display: flex;
        justify-content: center;
        align-items: center;
        margin: 0;
    }
    .container {
        background: white;
        padding: 2rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        width: 350px;
        text-align: center;
    }
    h2 { margin-bottom: 1.5rem; color: #333; }
    input[type="text"], input[type="password"] {
        width: 100%;
        padding: 10px;
        margin: 10px 0;
        border: 1px solid #ddd;
        border-radius: 5px;
        box-sizing: border-box;
    }
    input[type="submit"] {
        width: 100%;
        padding: 10px;
        background-color: #667eea;
        color: white;
        border: none;
        border-radius: 5px;
        cursor: pointer;
        font-size: 1rem;
        transition: background 0.3s;
    }
    input[type="submit"]:hover { background-color: #5a6fd6; }
    .message { color: #e53e3e; margin-bottom: 1rem; font-size: 0.9rem; }
    .success { color: #38a169; }
    .toggle-container {
        margin-top: 20px;
        padding-top: 20px;
        border-top: 1px solid #eee;
        font-size: 0.9rem;
    }
    .toggle-btn {
        background: none;
        border: 1px solid #667eea;
        color: #667eea;
        padding: 5px 10px;
        border-radius: 4px;
        cursor: pointer;
        text-decoration: none;
        display: inline-block;
        margin-top: 5px;
    }
    .toggle-btn:hover { background: #f0f4ff; }
    .badge {
        display: inline-block;
        padding: 3px 8px;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: bold;
        margin-bottom: 10px;
    }
    .badge-vuln { background: #fed7d7; color: #c53030; }
    .badge-sec { background: #c6f6d5; color: #2f855a; }
</style>
"""

LOGIN_TEMPLATE = """
<!doctype html>
<title>Login Simulation</title>
{{ styles|safe }}
<div class="container">
    {% if security_enabled %}
        <span class="badge badge-sec">Secure Mode Enabled</span>
    {% else %}
        <span class="badge badge-vuln">Vulnerable Mode</span>
    {% endif %}
    
    <h2>Login</h2>
    
    {% if message %}
        <div class="message">{{ message }}</div>
    {% endif %}
    
    <form method="post" action="/login">
        <input type="text" name="username" placeholder="Username" required>
        <input type="password" name="password" placeholder="Password" required>
        <input type="submit" value="Sign In">
    </form>

    <div class="toggle-container">
        <p>Current Mode: <strong>{{ 'Secure' if security_enabled else 'Vulnerable' }}</strong></p>
        <a href="/toggle_security" class="toggle-btn">Switch to {{ 'Vulnerable' if security_enabled else 'Secure' }} Mode</a>
    </div>
</div>
"""

SUCCESS_TEMPLATE = """
<!doctype html>
<title>Welcome</title>
{{ styles|safe }}
<div class="container">
    <h2 class="success">Login Successful!</h2>
    <p>Welcome, <strong>{{ username }}</strong>!</p>
    <a href="/logout" class="toggle-btn">Logout</a>
</div>
"""

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/toggle_security')
def toggle_security():
    global SECURITY_ENABLED
    SECURITY_ENABLED = not SECURITY_ENABLED
    # Clear attempts when switching modes to provide a clean demo state
    with lock:
        login_attempts.clear()
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    global SECURITY_ENABLED
    security_enabled = SECURITY_ENABLED
    message = None
    
    if request.method == 'POST':
        client_ip = request.remote_addr
        current_time = time.time()
        
        # --- SECURE MODE LOGIC ---
        if security_enabled:
            with lock:
                if client_ip not in login_attempts:
                    login_attempts[client_ip] = {'attempts': 0, 'lockout_until': 0}
                
                record = login_attempts[client_ip]
                
                # Check Lockout
                if current_time < record['lockout_until']:
                    remaining = int(record['lockout_until'] - current_time)
                    return render_template_string(LOGIN_TEMPLATE, styles=STYLES, security_enabled=security_enabled, 
                                               message=f"Account locked! Try again in {remaining}s."), 429
        
        # --- CREDENTIAL CHECK ---
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == USERNAME and password == PASSWORD:
            # Reset attempts on success if secure mode
            if security_enabled:
                with lock:
                    if client_ip in login_attempts:
                        login_attempts[client_ip] = {'attempts': 0, 'lockout_until': 0}
            return render_template_string(SUCCESS_TEMPLATE, styles=STYLES, username=username)
        else:
            # Handle Failure
            if security_enabled:
                with lock:
                    # Re-fetch record inside lock just in case, though the outer lock covers the flow logic usually 
                    # but we need to be careful about scope.
                    # Ideally, we should hold the lock for the whole transaction, but for this simple app:
                    if client_ip in login_attempts:
                        record = login_attempts[client_ip]
                        record['attempts'] += 1
                        if record['attempts'] >= MAX_ATTEMPTS:
                            record['lockout_until'] = current_time + LOCKOUT_DURATION
                            record['attempts'] = 0
                            return render_template_string(LOGIN_TEMPLATE, styles=STYLES, security_enabled=security_enabled,
                                                       message=f"Too many failed attempts. Locked out for {LOCKOUT_DURATION}s."), 429
                        
                        remaining = MAX_ATTEMPTS - record['attempts']
                        message = f"Invalid credentials! {remaining} attempts remaining."
            else:
                message = "Invalid credentials!"

    return render_template_string(LOGIN_TEMPLATE, styles=STYLES, security_enabled=security_enabled, message=message)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
