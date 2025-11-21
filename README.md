# Brute-Force Attack Simulation

This project demonstrates a brute-force password attack simulation on a vulnerable web application and implements defenses against it.

## Project Structure

- `app.py`: Flask application containing both vulnerable and secure modes (toggled via UI).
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

1. **Run the Application:**
   ```bash
   python app.py
   ```
   The app runs on `http://127.0.0.1:5000`.

2. **Toggle Security Mode:**
   - Open your browser to `http://127.0.0.1:5000`.
   - Use the **"Switch to Secure Mode"** link at the bottom of the login card to enable rate limiting.
   - Use **"Switch to Vulnerable Mode"** to disable defenses.

3. **Run the Attack:**
   
   **Option A: The Hacker Way (Recommended for Demos)**
   Type the command manually in your terminal. See `CHEAT_SHEET.md` for the exact command.
   
   **Option B: The Script Way**
   Open a new terminal window and run:
   ```bash
   chmod +x run_attack.sh
   ./run_attack.sh
   ```
   - **Vulnerable Mode**: Hydra will find the password.
   - **Secure Mode**: Hydra will likely fail or be blocked by rate limiting.
