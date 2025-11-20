import time
from threading import Lock
from flask import Flask, request, render_template_string, redirect, url_for, session

app = Flask(__name__)
app.secret_key = 'secret'

# Config
USERNAME = "admin"
PASSWORD = "password123"
MAX_ATTEMPTS = 3
LOCKOUT_TIME = 60

# State
SECURITY_ENABLED = False
login_attempts = {}
lock = Lock()

# UI Templates
STYLES = """
<style>
    body {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        background-color: #0d1117; /* Dark fallback to prevent white flash */
        background-image: url('https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?q=80&w=2070&auto=format&fit=crop');
        background-repeat: no-repeat;
        background-position: center center;
        background-attachment: fixed;
        background-size: cover;
        height: 100vh;
        display: flex;
        justify-content: center;
        align-items: center;
        margin: 0;
    }
    .overlay {
        background: rgba(0, 0, 0, 0.6);
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        z-index: 1;
    }
    .box {
        background: rgba(255, 255, 255, 0.95);
        padding: 2.5rem;
        border-radius: 10px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.5);
        width: 350px;
        text-align: center;
        position: relative;
        z-index: 2;
    }
    h2 { margin-bottom: 1.5rem; color: #333; font-weight: 600; }
    input[type="text"], input[type="password"] {
        width: 100%;
        padding: 12px;
        margin: 10px 0;
        border: 1px solid #ccc;
        border-radius: 5px;
        box-sizing: border-box;
        font-size: 1rem;
    }
    .btn {
        width: 100%;
        padding: 12px;
        background-color: #2c3e50;
        color: white;
        border: none;
        border-radius: 5px;
        cursor: pointer;
        font-size: 1rem;
        font-weight: bold;
        transition: background 0.3s;
        margin-top: 10px;
    }
    .btn:hover { background-color: #1a252f; }
    .error { color: #e74c3c; margin-bottom: 1rem; font-weight: 500; }
    .success { color: #27ae60; }
    .badge {
        display: inline-block;
        padding: 5px 10px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: bold;
        margin-bottom: 20px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .badge-vuln { background: #fadbd8; color: #c0392b; border: 1px solid #e6b0aa; }
    .badge-sec { background: #d4efdf; color: #1e8449; border: 1px solid #a9dfbf; }
    .toggle-link {
        display: block;
        margin-top: 20px;
        color: #7f8c8d;
        text-decoration: none;
        font-size: 0.9rem;
        border-top: 1px solid #eee;
        padding-top: 15px;
    }
    .toggle-link:hover { color: #2c3e50; text-decoration: underline; }
</style>
"""

LOGIN_PAGE = """
<!doctype html>
{{ styles|safe }}
<div class="overlay"></div>
<div class="box">
    {% if security %}
        <span class="badge badge-sec">Secure Mode Enabled</span>
    {% else %}
        <span class="badge badge-vuln">Vulnerable Mode</span>
    {% endif %}
    
    <h2>System Login</h2>
    {% if msg %} <div class="error">{{ msg }}</div> {% endif %}
    
    <form method="post">
        <input type="text" name="username" placeholder="Username" required>
        <input type="password" name="password" placeholder="Password" required>
        <input type="submit" value="AUTHENTICATE" class="btn">
    </form>
    
    <a href="/toggle" class="toggle-link">Switch to {{ 'Vulnerable' if security else 'Secure' }} Mode</a>
</div>
"""

SUCCESS_PAGE = """
<!doctype html>
{{ styles|safe }}
<div class="overlay"></div>
<div class="box">
    <h2 class="success">Access Granted</h2>
    <p>Welcome back, <strong>{{ user }}</strong>.</p>
    <br>
    <a href="/" class="btn" style="display:block; text-decoration:none;">Logout</a>
</div>
"""

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/toggle')
def toggle():
    global SECURITY_ENABLED
    SECURITY_ENABLED = not SECURITY_ENABLED
    with lock:
        login_attempts.clear()
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    global SECURITY_ENABLED
    msg = None
    
    if request.method == 'POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        ip = request.remote_addr
        now = time.time()
        
        # Check Security
        if SECURITY_ENABLED:
            with lock:
                if ip not in login_attempts:
                    login_attempts[ip] = {'count': 0, 'unlock_at': 0}
                
                record = login_attempts[ip]
                
                # Blocked?
                if now < record['unlock_at']:
                    wait = int(record['unlock_at'] - now)
                    return render_template_string(LOGIN_PAGE, styles=STYLES, security=SECURITY_ENABLED, 
                                               msg=f"Access Denied. Lockout active for {wait}s."), 429

        # Verify Credentials
        if user == USERNAME and pw == PASSWORD:
            if SECURITY_ENABLED:
                with lock:
                    if ip in login_attempts:
                        login_attempts[ip] = {'count': 0, 'unlock_at': 0}
            return render_template_string(SUCCESS_PAGE, styles=STYLES, user=user)
        
        # Login Failed
        if SECURITY_ENABLED:
            with lock:
                record = login_attempts[ip]
                record['count'] += 1
                
                if record['count'] >= MAX_ATTEMPTS:
                    record['unlock_at'] = now + LOCKOUT_TIME
                    record['count'] = 0
                    return render_template_string(LOGIN_PAGE, styles=STYLES, security=SECURITY_ENABLED, 
                                               msg=f"Too many failures. System locked for {LOCKOUT_TIME}s."), 429
                
                left = MAX_ATTEMPTS - record['count']
                msg = f"Invalid Credentials. {left} attempts remaining."
        else:
            msg = "Invalid Credentials"

    return render_template_string(LOGIN_PAGE, styles=STYLES, security=SECURITY_ENABLED, msg=msg)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
