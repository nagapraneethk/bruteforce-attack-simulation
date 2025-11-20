from flask import Flask, request, render_template_string

app = Flask(__name__)

# Hardcoded credentials for demonstration
USERNAME = "admin"
PASSWORD = "password123"

# Simple HTML template for login
LOGIN_TEMPLATE = """
<!doctype html>
<title>Login - Vulnerable Target</title>
<h2>Login (Vulnerable)</h2>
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
    return '<h1>Brute-Force Simulation Target</h1><a href="/login">Go to Login</a>'

@app.route('/login', methods=['GET', 'POST'])
def login():
    message = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == USERNAME and password == PASSWORD:
            return render_template_string(SUCCESS_TEMPLATE, username=username)
        else:
            message = "Invalid credentials!"
            
    return render_template_string(LOGIN_TEMPLATE, message=message)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

