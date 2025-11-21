# Brute-Force Attack Simulation Report

## 1. Problem Statement
Web applications often fail to implement sufficient protection against automated login attempts. This vulnerability allows attackers to perform **Brute-Force Attacks**, where they systematically guess thousands of passwords until they find the correct one.

In this project, we simulated a vulnerable login panel that:
- Has no limit on login attempts.
- Returns immediate feedback on failure.
- Allows rapid automated guessing.

## 2. How We Tested the Problem (Attack Simulation)
To demonstrate the vulnerability, we used **Hydra**, a powerful online password-cracking tool.

### Attack Setup
- **Target**: Local Flask Application (`http://127.0.0.1:5000/login`)
- **Tool**: Hydra v9.x
- **Wordlist**: A custom list containing common passwords (`wordlists/passwords.txt`).
- **Command Used**:
  ```bash
  hydra -V -f -l admin -P wordlists/passwords.txt -s 5000 127.0.0.1 http-post-form "/login:username=^USER^&password=^PASS^:S=Access Granted"
  ```

**Observation**:
Hydra was able to send multiple requests per second. Since the server did not block the IP address, Hydra cycled through the password list and successfully identified the valid credential (`password123`) within seconds.

> **[Insert Screenshot Here: Terminal showing Hydra successfully finding the password]**

## 3. The Solution
To mitigate this vulnerability, we implemented **Rate Limiting** and **Account Lockout** mechanisms.

### Defense Strategy
1.  **Track Attempts**: Monitor the number of failed login attempts per IP address.
2.  **Threshold**: Allow a maximum of **3 attempts**.
3.  **Penalty**: If the threshold is exceeded, lock the user out for **60 seconds**.
4.  **Thread Safety**: Ensure the counter is accurate even when multiple requests arrive simultaneously (handling concurrency).

## 4. Implementation Details
We modified the Python Flask application (`app.py`) to include these defenses.

### Key Code Logic
We used a dictionary to track attempts and a **Thread Lock** to prevent race conditions (where parallel attacks might slip through before the counter updates).

```python
# Pseudocode of the defense logic
lock = Lock()
login_attempts = {}

if SECURITY_ENABLED:
    with lock:
        # Check if IP is already locked
        if current_time < record['unlock_at']:
            return "Locked out!", 429
            
        # On Failure
        record['count'] += 1
        if record['count'] >= 3:
            record['unlock_at'] = current_time + 60
            return "Too many failed attempts!", 429
```

### Features
- **Toggle Switch**: A feature to switch between "Vulnerable" and "Secure" modes dynamically for demonstration purposes.
- **Global State**: Security settings apply globally to all incoming traffic.

## 5. Results

### Scenario A: Vulnerable Mode
- **Outcome**: :white_check_mark: **Attack Successful**
- **Description**: Hydra found the password immediately. The server accepted every request.

### Scenario B: Secure Mode
- **Outcome**: :x: **Attack Failed / Blocked**
- **Description**:
    1. Hydra started the attack.
    2. After 3 failed guesses, the server started returning `HTTP 429 (Too Many Requests)`.
    3. Hydra could not find the password because its requests were rejected.
    4. Manual login attempts also showed an "Account Locked" message.

> **[Insert Screenshot Here: Browser showing 'System locked for 60s' or Terminal showing Hydra failing]**

## 6. Conclusion
This project demonstrates that while brute-force attacks are effective against unprotected systems, simple defenses like **IP-based rate limiting** and **account lockouts** are highly effective at stopping them. Implementing thread-safe counters ensures that even high-speed, parallel attacks cannot bypass the security rules.
