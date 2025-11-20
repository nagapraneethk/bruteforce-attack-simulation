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
    body { font-family: sans-serif; background: #f0f2f5; display: flex; justify-content: center; align-items: center; height: 100vh; }
    .box { background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); width: 300px; text-align: center; }
    input { width: 100%; padding: 8px; margin: 10px 0; border: 1px solid #ddd; border-radius: 4px; box-sizing: border-box; }
    .btn { background: #007bff; color: white; border: none; padding: 10px; width: 100%; border-radius: 4px; cursor: pointer; }
    .btn:hover { background: #0056b3; }
    .error { color: red; margin-bottom: 10px; }
    .success { color: green; }
    .badge { padding: 4px 8px; border-radius: 12px; font-size: 0.8rem; font-weight: bold; display: inline-block; margin-bottom: 15px; }
    .badge-red { background: #ffebee; color: #c62828; }
    .badge-green { background: #e8f5e9; color: #2e7d32; }
    a { color: #007bff; text-decoration: none; font-size: 0.9rem; }
</style>
"""

LOGIN_PAGE = """
<!doctype html>
{{ styles|safe }}
<div class="box">
    {% if security %}
        <span class="badge badge-green">Secure Mode</span>
    {% else %}
        <span class="badge badge-red">Vulnerable Mode</span>
    {% endif %}
    
    <h2>Login</h2>
    {% if msg %} <div class="error">{{ msg }}</div> {% endif %}
    
    <form method="post">
        <input type="text" name="username" placeholder="Username" required>
        <input type="password" name="password" placeholder="Password" required>
        <input type="submit" value="Login" class="btn">
    </form>
    <br>
    <a href="/toggle">Switch Mode</a>
</div>
"""

SUCCESS_PAGE = """
<!doctype html>
{{ styles|safe }}
<div class="box">
    <h2 class="success">Login Successful!</h2>
    <p>Welcome, {{ user }}!</p>
    <a href="/">Logout</a>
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
                                               msg=f"Locked! Wait {wait}s."), 429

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
                                               msg=f"Locked out for {LOCKOUT_TIME}s."), 429
                
                left = MAX_ATTEMPTS - record['count']
                msg = f"Invalid! {left} attempts left."
        else:
            msg = "Invalid credentials!"

    return render_template_string(LOGIN_PAGE, styles=STYLES, security=SECURITY_ENABLED, msg=msg)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
