# Brute-Force Attack Simulation Report

## 1. Objective
The objective of this project was to simulate a brute-force password attack on a web application to understand the vulnerability and demonstrate the effectiveness of rate-limiting defenses.

## 2. Methodology

### Target Environment
- **Language/Framework**: Python Flask
- **Application**: `app.py` (Integrated Vulnerable and Secure modes)
- **Port**: 5000

### Attack Tool
- **Tool**: Hydra v9.x
- **Command**:
  ```bash
  hydra -V -f -l admin -P wordlists/passwords.txt -s 5000 127.0.0.1 http-post-form "/login:username=^USER^&password=^PASS^:F=Invalid credentials"
  ```

## 3. Results

### Scenario A: Vulnerable Application
**Status**: :white_check_mark: **Success**

When running the attack against `app.py` in **Vulnerable Mode**, Hydra successfully identified the password `password123`. The application allowed unlimited requests per second, enabling the attacker to cycle through the wordlist rapidly.

**Hydra Output Snippet**:
```
[5000][http-post-form] host: 127.0.0.1   login: admin   password: password123
1 of 1 target successfully completed, 1 valid password found
```

### Scenario B: Secure Application
**Status**: :x: **Failed / Mitigated**

When running the attack against `app.py` in **Secure Mode**, the attack failed to find the password efficiently.
- After 3 failed attempts, the server returned HTTP 429 (Too Many Requests).
- Hydra received "Invalid credentials" or the lockout message, treating them as failures.
- Because Hydra moves fast, most attempts were blocked by the lockout mechanism immediately.

**Observation**:
The implementation of a 3-attempt threshold with a 60-second lockout significantly slows down the attack, making brute-forcing computationally infeasible for long wordlists.

## 4. Defense Implementation Details
The secure mode implements the following defenses:

1.  **In-Memory Tracking**: Uses a dictionary to track `attempts` and `lockout_until` timestamps for each client IP.
2.  **Threshold**: Max 3 attempts allowed.
3.  **Penalty**: 60-second lockout period upon exceeding the threshold.
4.  **Feedback**: Returns HTTP 429 status code when locked out.

## 5. Conclusion
Rate limiting and account lockout policies are essential defenses against online brute-force attacks. While they do not prevent offline cracking if a database is stolen, they effectively protect live login forms from automated guessing tools like Hydra.
