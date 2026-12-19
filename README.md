# CourseLens | IT 14/L Business Analytics

CourseLens helps a student choose a study priority after completing an online course. It groups similar enrollment records with PCA and K-Means and explores behaviors that occur together with Apriori or FP-Growth. A group describes a course record, not a grade or prediction.

## 1. Install on Windows

Use Windows PowerShell or a VS Code PowerShell terminal. The app uses Windows LOCALAPPDATA. Tested with Python **3.13.17** (64-bit), MySQL Community Server **8.4.3** via Laragon on port **3306**, and Git **2.56.1**. Other Python 3.13 patches may also work.

- [Python 3.13](https://www.python.org/downloads/windows/) with the Python launcher and pip.
- [MySQL Server 8.4](https://dev.mysql.com/downloads/mysql/) or [Laragon](https://laragon.org/) with MySQL 8.4. Start **one** local MySQL server. Apache, PHP and Node.js are unnecessary.
- [Git for Windows](https://git-scm.com/download/win) to clone, or use GitHub's Download ZIP and extract it.
- Optional [VS Code](https://code.visualstudio.com/) with Microsoft's Python extension. Select the interpreter in .venv.

From the folder where you want to keep the project:

```powershell
git clone https://github.com/duenas149628/IT-14---KMeans.git
cd IT-14---KMeans
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r System\requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

For an extracted ZIP, open the folder containing System and Dataset and start at the Python version check. All commands below run from this same project root. The full interpreter path avoids the Windows Store shortcut and requires no activation or PATH changes.

[System/requirements.txt](System/requirements.txt) pins Flask 3.1.3, mysql-connector-python 26.10.0, pandas 3.1.2, NumPy 2.5.5, Matplotlib 3.11.2, scikit-learn 1.10.0, threadpoolctl 3.8.0, MLxtend 0.23.4 and Plotly 7.2.0.

## 2. Apply the SQL file

Start MySQL first. The setup uses local MySQL root privileges to create the schema and a limited application account. If root has a password, enter it into the session using the following prompt. Skip this block for an existing blank-password local installation.

```powershell
$env:IT14_ADMIN_PASSWORD = (Get-Credential -UserName root -Message "Local MySQL password").GetNetworkCredential().Password
```

**Recommended:** run the following once. It automatically applies [System/it14_analytics.sql](System/it14_analytics.sql), creates the application user and grants the permissions it needs.

```powershell
.\.venv\Scripts\python.exe System\setup_db.py
Remove-Item Env:IT14_ADMIN_PASSWORD -ErrorAction SilentlyContinue
```

Expect **Database ready**. The schema creates it14_analytics with users, runs and assessments. It contains no accounts, model runs, passwords or student histories. Rerunning setup preserves existing records.

**Manual SQL import:** in MySQL Workbench connect to localhost as root, choose File → Open SQL Script, select System/it14_analytics.sql and execute the whole script. Alternatively use the MySQL client from the project root:

```powershell
mysql -u root -p -e "source System/it14_analytics.sql"
mysql -u root -p -e "SHOW TABLES FROM it14_analytics"
```

After a manual import, still run the Python setup above to provision the local account. The script creates a random database key under %LOCALAPPDATA%\IT14Analytics. Flask creates its session key there as well. Run setup and the app under the same Windows user. Keep both keys private.

## 3. Create an administrator and start Flask

On a fresh database, replace the example address with an unused address and enter a new password twice (10–256 characters). The prompt hides the characters. Normal website registration creates students only.

```powershell
.\.venv\Scripts\python.exe -m flask --app System/app.py create-admin your-email@example.com
.\.venv\Scripts\python.exe System\app.py
```

Open [CourseLens](http://127.0.0.1:5014/) or [check the database connection](http://127.0.0.1:5014/api/status). Keep the terminal open. This is a localhost development app. Do not expose it publicly.

## 4. Train the first model

1. Sign in as the administrator. Select the included [IT14_OULAD.csv](Dataset/IT14_OULAD.csv) and Apriori or FP-Growth.
2. Select **Train model** once. Leave the tab open for several minutes while the application evaluates 14 configurations. The progress bar counts steps, not seconds.
3. Wait for the saved run confirmation. Check for 25,536 enrollments, five retained components and five groups. Inspect the evaluation section. The dashboard can reopen saved runs. New assessments use the latest run.
4. Sign out to test guest access. In My Assessment, enter a completed course. Eight submissions from ten tasks gives 80% completion. Six on time out of eight gives 75%. Download HTML or choose Print / Save PDF. Register to save and compare private reports.

Only upload anonymous CSV data. Dashboard visitors can access the training indicators. The six numeric columns are previous_attempts, active_learning_days, resource_clicks, average_assessment_score, assessment_completion_pct and on_time_submission_pct. Rates and scores are on a 0–100 scale. Use a CSV under 4 MiB with 9–40,000 rows and at least eight distinct feature combinations.

## Everyday startup

Start MySQL, open the project root and run the command below. Stop the server with Ctrl+C before restarting. No need to reinstall, import SQL or retrain each time.

```powershell
.\.venv\Scripts\python.exe System\app.py
```

## Testing and troubleshooting

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s System
```

- **Python not found:** use py -3.13 to create the environment. Use the .venv commands above thereafter.
- **Access denied or connection refused:** check MySQL on 127.0.0.1:3306, the root password during setup and the Windows account holding db.key. An existing backend account with a different key needs its matching original key. Setup does not rotate passwords.
- **No models:** sign in as an administrator and train once. Classroom reference files do not seed the database.
- **Old interface or port busy:** stop other CourseLens terminals on port 5014 before starting one instance. Refresh with Ctrl+F5.
- **Optional reference checks:** verify_model.py and verify_browser.py assume the authors' OULAD run 2. They are separate from the unit suite. Browser checks also require Playwright 1.66.1 and Edge. See [verification notes](System/PHASE_11.md).

## Reproduce the Google Colab lab

The web app uses the prepared CSV directly. For the full preprocessing lab:

1. Download the [Open University Learning Analytics Dataset](https://doi.org/10.24432/C5KK69) (Kuzilek, Hlosta and Zdrahal, 2017, UCI). Extract the seven CSVs directly into Dataset/Raw.
2. Run `.\.venv\Scripts\python.exe System\build_colab_data.py` to create Documents/CourseLens_Data.zip from the raw files and reference checks.
3. Open [Google Colab](https://colab.research.google.com/), upload [CourseLens_IT14.ipynb](Documents/CourseLens_IT14.ipynb), run all cells and select the compressed data ZIP when prompted. Section 10 compares the rebuilt outputs with reference CSVs.

The prepared data are derived from OULAD. Each record represents one student in one course offering. Identifiers and outcome labels are excluded. We aggregated activity, removed exams and previously credited tasks, excluded enrollments without graded coursework and calculated six numeric indicators. Source attribution and license: [UCI OULAD](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

