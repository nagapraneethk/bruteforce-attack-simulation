import time
from flask import Flask, request, render_template_string

app = Flask(__name__)

# Hardcoded credentials
USERNAME = "admin"
PASSWORD = "password123"

# Security Configuration
MAX_ATTEMPTS = 3
LOCKOUT_DURATION = 60  # seconds

# In-memory storage for tracking attempts (IP based)
# Structure: { 'ip_address': {'attempts': 0, 'lockout_until': 0} }
login_attempts = {}

LOGIN_TEMPLATE = """
<!doctype html>
<title>Login - Secure Target</title>
<h2>Login (Secure)</h2>
{% if message %}
  <p style="color: red;">{{ message }}</p>
{% endif %}
<form method="post" action="/login">
  <label>Username:</label> <input type="text" name="username" required><br><br>
  <label>Password:</label> <input type="password" name="password" required><br><br>
  <input type="submit" value="Login">
</form>
"""

SUCCESS_TEMPLATE = """
<!doctype html>
<title>Welcome</title>
<h2 style="color: green;">Login Successful!</h2>
<p>Welcome, {{ username }}!</p>
<a href="/login">Logout</a>
"""

@app.route('/')
def home():
    return '<h1>Secure Target</h1><p>This version implements rate limiting.</p><a href="/login">Go to Login</a>'

@app.route('/login', methods=['GET', 'POST'])
def login():
    client_ip = request.remote_addr
    current_time = time.time()

    # Initialize IP record if not exists
    if client_ip not in login_attempts:
        login_attempts[client_ip] = {'attempts': 0, 'lockout_until': 0}

    record = login_attempts[client_ip]

    # Check Lockout
    if current_time < record['lockout_until']:
        remaining = int(record['lockout_until'] - current_time)
        return render_template_string(LOGIN_TEMPLATE, message=f"Account locked due to too many failed attempts. Try again in {remaining} seconds."), 429

    message = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == USERNAME and password == PASSWORD:
            # Reset attempts on success
            login_attempts[client_ip] = {'attempts': 0, 'lockout_until': 0}
            return render_template_string(SUCCESS_TEMPLATE, username=username)
        else:
            # Increment failed attempts
            record['attempts'] += 1
            
            if record['attempts'] >= MAX_ATTEMPTS:
                record['lockout_until'] = current_time + LOCKOUT_DURATION
                record['attempts'] = 0 # Optional: reset attempts or keep them to trigger immediate lock again if needed. Resetting here implies a fresh start after lockout.
                return render_template_string(LOGIN_TEMPLATE, message=f"Too many failed attempts. You are locked out for {LOCKOUT_DURATION} seconds."), 429
            
            remaining_attempts = MAX_ATTEMPTS - record['attempts']
            message = f"Invalid credentials! {remaining_attempts} attempts remaining."
            
    return render_template_string(LOGIN_TEMPLATE, message=message)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

