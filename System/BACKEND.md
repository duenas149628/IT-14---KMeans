# Local IT14 backend

Start MySQL in Laragon on port 3306 if stopped. In PowerShell from System, use Python 3.13.

    $python = "$HOME\AppData\Local\Programs\Python\Python313\python.exe"
    & $python -m pip install -r requirements.txt
    & $python setup_db.py
    & $python app.py

Setup runs once per machine. It uses the local MySQL root account for initialization only. Set IT14_ADMIN_PASSWORD in the environment if required. Keep the generated local account key in %LOCALAPPDATA%\IT14Analytics outside the project.

Open http://127.0.0.1:5014/ for the dashboard or /api/status to check MySQL. Use a single running server. Stop it with Ctrl+C before restarting.

Sign in as an administrator to train. Confirm the six indicators shown in the training panel. Choose the prepared file or an anonymous CSV, then Apriori or FP-Growth. Select Train model once. The latest saved run powers new assessments. Use only anonymous data because visitors can see the training measurements. A request must fit within 4 MiB and the local row limit is 40,000.

Run tests with & $python -m unittest. Keep this development server on localhost.

## Optional accounts

Guests can use /assessment and download a standalone HTML report. Answers are held in a signed browser session cookie, readable on the device. Use Clear and start over on shared devices. Signing out clears the session. Registration always creates a student. Saving a result is explicit.

Only admins can train. In the System folder create a separate admin account using an unregistered address. Replace the example address and enter your chosen password twice at the hidden prompt.

    python -m flask --app app create-admin your-address@example.com

Sign in on the dashboard to enable training. Uploaded datasets must be anonymous and suitable for sharing with dashboard visitors. The dashboard exposes indicator rows and model results. The newest saved model is used for new assessments. Keep the server local.

## Account, comparison and export
Open Account to change a known password. Other sessions must sign in again after the change. Existing installations need the password_hash column grant in setup_db.py. Registration creates students only. There is no email reset service.

Save two results, then choose a starting assessment and a comparison in History. Differences use the displayed personal values. Percentage changes in submission rates are measured in percentage points. Saved times use UTC. Open a report to download offline HTML or use Print / Save PDF and choose Save as PDF in your browser.
