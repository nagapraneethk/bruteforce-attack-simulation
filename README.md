# Brute-Force Attack Simulation

This project demonstrates a brute-force password attack simulation on a vulnerable web application and implements defenses against it.

## Project Structure

- `app.py`: Vulnerable Flask application (Target).
- `app_secure.py`: Secure Flask application with rate limiting (Defense).
- `wordlists/`: Contains password lists for the attack.
- `run_attack.sh`: Script to execute the Hydra attack.
- `REPORT.md`: Findings and analysis.

## Setup

1. **Create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Run the Vulnerable App:**
   ```bash
   python app.py
   ```

2. **Run the Attack:**
   Open a new terminal window and run:
   ```bash
   chmod +x run_attack.sh
   ./run_attack.sh
   ```

3. **Run the Secure App:**
   Stop `app.py` (Ctrl+C) and run:
   ```bash
   python app_secure.py
   ```

