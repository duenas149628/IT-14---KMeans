# CourseLens | IT 14/L Business Analytics

CourseLens helps students choose a study habit to improve after a completed course. PCA and K-Means group similar course records. Apriori and FP-Growth find behaviors that often occur together. A group describes a pattern, not a grade.

**First time on this PC?** Follow steps 1–8 in order. **Already set up?** Jump to [everyday startup](#everyday-startup). If you get stuck, see [troubleshooting](#troubleshooting).

This guide uses **Windows, VS Code and PowerShell**. Every group member gets a separate local database. Accounts, passwords, trained models and assessment histories stay on the computer that created them. The [prepared dataset](Dataset/IT14_OULAD.csv) is included. You can run the website without Google Colab or the seven raw files.

## Everyday startup

After completing the first-time setup, these are the only steps you need.

1. Start MySQL in Laragon. If you use standalone MySQL, start that service instead.
2. In VS Code, open the folder containing `README.md`, `Dataset`, `System` and `.venv`.
3. Choose **Terminal → New Terminal** and run this command once.

```powershell
.\.venv\Scripts\python.exe System\app.py
```

4. Open [CourseLens](http://127.0.0.1:5014/) on the same computer. Keep the terminal open while using the site.
5. To stop Flask, click inside that terminal and press **Ctrl+C**. You can then stop MySQL if no other application needs it.

You can reopen a saved model without retraining. Reinstalling packages, importing SQL and creating an administrator are one-time tasks.

## First-time setup

### Step 1. Install the tools

| Tool | Version used for this project | What to install |
|---|---|---|
| [Python for Windows](https://www.python.org/downloads/windows/) | 3.13.17, 64-bit | Choose Python 3.13 with pip and the Python launcher. |
| [Laragon](https://laragon.org/) or [MySQL Community Server](https://dev.mysql.com/downloads/mysql/) | MySQL 8.4.3 | Use one MySQL 8.4 server on port `3306`. If you already have it, skip the second installation. |
| [Visual Studio Code](https://code.visualstudio.com/) | Current Windows version | In Extensions, search for **Python** and install the extension published by Microsoft. |
| [Git for Windows](https://git-scm.com/download/win) | 2.56.1 | Needed for the Git option in step 2. You can also use Download ZIP. |

Flask serves the website. You don't need Apache, PHP, Node.js or Laragon's `www` folder.

Close and reopen VS Code after installation. Choose **Terminal → New Terminal**. If the prompt does not start with `PS`, use the dropdown beside **+** in the terminal panel and choose **PowerShell**.

Run one command at a time. Copy only the commands, without the `PS C:\...>` prompt. Wait for the prompt to return before running the next command, except when starting the website.

```powershell
py -3.13 --version
```

**Expected:** `Python 3.13.x`. If Python cannot be found, see [troubleshooting](#troubleshooting) before continuing.

### Step 2. Get the project

Choose **one** option.

#### Option A — Git clone

In VS Code, use **File → Open Folder** to open the folder where you want to keep the project. Open a new terminal there.

```powershell
git --version
git clone https://github.com/duenas149628/IT-14---KMeans.git
cd IT-14---KMeans
code .
```

The last command opens the project in VS Code. If `code` is unavailable, use **File → Open Folder** and select `IT-14---KMeans` yourself.

#### Option B — Download ZIP

1. Open the [GitHub repository](https://github.com/duenas149628/IT-14---KMeans).
2. Select the green **Code** button, then **Download ZIP**.
3. In File Explorer, right-click the downloaded archive and choose **Extract All**.
4. In VS Code, choose **File → Open Folder**. Open the extracted folder that directly contains `README.md`. Its name may end in `-main`.

### Step 3. Check that you are in the right folder

Open **Terminal → New Terminal** in the project window. Run:

```powershell
Get-Location
Get-ChildItem -Name
```

You should see at least these items in the same folder.

```text
IT-14---KMeans/
├── Dataset/
│   └── IT14_OULAD.csv
├── Documents/
│   └── CourseLens_IT14.ipynb
├── System/
│   ├── app.py
│   ├── it14_analytics.sql
│   ├── requirements.txt
│   └── setup_db.py
└── README.md
```

**Stay in this folder for every command below.** If your prompt ends in `\System>`, run `cd ..` once. If it already shows the folder containing `System`, stay there.

### Step 4. Install the Python packages

A virtual environment keeps CourseLens packages separate from your other Python projects. Create it once:

```powershell
py -3.13 -m venv .venv
```

A new `.venv` folder should appear. The command may finish without printing anything. Now install the packages using this project's Python:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r System\requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

**Expected:** `No broken requirements found.` If installation reports an error, resolve it before moving on. The commands use the exact interpreter, so activating the environment or changing Windows PATH is unnecessary.

In VS Code, press **Ctrl+Shift+P**, choose **Python: Select Interpreter**, and select `.venv\Scripts\python.exe`. If it isn't listed, choose **Enter interpreter path** and browse to the file.

<details>
<summary>Which Python packages will be installed?</summary>

The [dependency list](System/requirements.txt) pins these direct dependencies. The install command handles them together.

| Purpose | Packages |
|---|---|
| Website and database | Flask 3.1.3, mysql-connector-python 26.10.0 |
| Data processing | pandas 3.1.2, NumPy 2.5.5 |
| Machine learning | scikit-learn 1.10.0, threadpoolctl 3.8.0, MLxtend 0.23.4 |
| Charts | Matplotlib 3.11.2, Plotly 7.2.0 |

</details>

### Step 5. Start MySQL and create the database

**Three different accounts are involved.** Only the last one is used on the website.

| Account | Purpose |
|---|---|
| MySQL `root` | Sets up the database on your PC. Use your own local MySQL password if you set one. |
| MySQL `it14_backend` | Flask uses this account automatically. The setup script creates its password. |
| CourseLens `admin` | Signs in through the website to train models. You create this account in step 6. |

1. Open Laragon and click **Start All**, or start MySQL from its menu. If you installed MySQL separately, start its Windows service instead.
2. Check that the database server is reachable from PowerShell.

```powershell
Test-NetConnection 127.0.0.1 -Port 3306 -InformationLevel Quiet
```

**Expected:** `True`. If it says `False`, start MySQL or check its configured port first.

3. **If your existing MySQL root account has a blank password**, skip this prompt. **If it has a password**, run the following in the same terminal and enter that password when prompted.

```powershell
$env:IT14_ADMIN_PASSWORD = (Get-Credential -UserName root -Message "Enter your local MySQL root password").GetNetworkCredential().Password
```

4. Run the database setup. The second command clears the temporary root password from this terminal.

```powershell
.\.venv\Scripts\python.exe System\setup_db.py
Remove-Item Env:IT14_ADMIN_PASSWORD -ErrorAction SilentlyContinue
```

**Expected:** `Database ready`. The script automatically applies [it14_analytics.sql](System/it14_analytics.sql), creates the application account and grants its permissions. You do **not** need to import the SQL separately.

| Database | Table | What it stores |
|---|---|---|
| `it14_analytics` | `users` | Accounts, password hashes and roles |
| `it14_analytics` | `runs` | Trained models and analysis results |
| `it14_analytics` | `assessments` | Saved answers and personal reports |

Setup preserves existing records. Use the same Windows account for setup and startup. Keep the files under `%LOCALAPPDATA%\IT14Analytics` private. Don't delete them or copy them into GitHub.

<details>
<summary>Optional manual SQL import and table check</summary>

In MySQL Workbench, connect to `127.0.0.1` on port `3306` as root. Choose **File → Open SQL Script**, open `System\it14_analytics.sql` and execute the entire script. Refresh **Schemas** and expand **it14_analytics → Tables**.

If you use the MySQL command-line client, the equivalent PowerShell commands are:

```powershell
mysql -u root -p -e "source System/it14_analytics.sql"
mysql -u root -p -e "SHOW TABLES FROM it14_analytics"
```

The SQL file contains the table structure only. **Still run step 5's Python setup** to connect the local application account. Manual import alone does not create an administrator or train a model.

</details>

### Step 6. Create your website administrator

In the VS Code terminal, run:

```powershell
.\.venv\Scripts\python.exe -m flask --app System/app.py create-admin admin
```

1. At `Password:`, type a new password of 10–256 characters and press Enter.
2. Type the same password again and press Enter. Nothing appears while you type. This is normal.
3. Wait for `Administrator created.` Your website username is **admin**. Remember the password you chose on this PC.

You may replace the final `admin` with an unused email address. Regular website registration makes a student account. It does not give permission to train models.

### Step 7. Start the website

```powershell
.\.venv\Scripts\python.exe System\app.py
```

Look for `Running on http://127.0.0.1:5014`. The terminal stays busy because Flask is serving the site. Leave it open.

- Open [the database status page](http://127.0.0.1:5014/api/status). Look for `it14_analytics` and `IT14 Learner Analytics`. Raw text is normal on this page.
- Open [the dashboard](http://127.0.0.1:5014/) for the visual website.

Port `3306` connects Flask to MySQL. Port `5014` opens the website in a browser on this computer. Keep this development server local.

### Step 8. Train your first model

An empty dashboard is expected on a new database. The CSV came with the project, but your computer still needs a saved training run.

1. Open [Sign in](http://127.0.0.1:5014/sign-in). Enter `admin` and the password you chose in step 6.
2. On **Dashboard**, leave **Training data** set to `IT14_OULAD.csv`. No upload is required.
3. Choose **Apriori** for the first run. You can try **FP-Growth** later.
4. Click **Train model** once. Keep the browser and terminal open. Full evaluation checks 14 configurations and may take several minutes. The bar counts steps, so some steps take longer than others.
5. Wait for the green **Training complete** confirmation. Check that your run appears under **Saved model**.

With the included data, expect **25,536 enrollments**, **5 learner groups**, an average score near **72.97/100** and **97.27%** variation retained by five PCA components. Your first run ID can differ from another member's ID.

## Try a student assessment

Sign out and open [My Assessment](http://127.0.0.1:5014/assessment). Try these example values to check the full workflow.

| Step | Example answers |
|---|---|
| Course | IT14 · First semester 2026, 0 earlier attempts |
| Activity | 48 active days and 480 resource clicks |
| Coursework | Score 87.5, 10 tasks assigned, 8 submitted, 6 on time |

You should see **80% completion** (8 ÷ 10) and **75% on time** (6 ÷ 8). Choose **See my profile**. Guests can download HTML or print to PDF. To test private history, register as a student, select **Save to history**, then open **History**. Save a second assessment to compare the two.

## Troubleshooting

| What you see | What to try |
|---|---|
| Python was not found, or the Microsoft Store opens | Run `py -3.13 --version`. Install Python 3.13 and its launcher if missing. Reopen VS Code. Use the full .venv commands above. |
| Cannot find `System\System` or `requirements.txt` | Repeat step 3. You should see `System` and `Dataset` side by side. |
| `.venv\Scripts\python.exe` cannot be found | Check the folder in step 3, then create the virtual environment in step 4. |
| `ModuleNotFoundError` | Reinstall from `System\requirements.txt` using the .venv interpreter in step 4. |
| MySQL connection refused or error 2003 | Start one MySQL server and repeat the port test in step 5. |
| Access denied for `root` | Repeat the password prompt in step 5, then run setup in that same terminal. The website password does not work here. |
| Access denied for `it14_backend` or missing `db.key` | Use the Windows account that ran setup. Restore the matching original key if it was moved. Setup does not reset an existing backend password. |
| Administrator already registered | Sign in with the original credentials or create a separate administrator using an unused email address. |
| No training controls | Sign out of the student account and sign in using the administrator from step 6. |
| No saved models | Complete step 8. On a different PC, train a local model first. |
| Old page or port already in use | Stop the previous Flask terminal with Ctrl+C. Start one server and refresh with Ctrl+F5. |

## Run the automated tests

From the project root, open a second PowerShell terminal and run:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s System
```

Expect `OK`. The optional `verify_model.py` and `verify_browser.py` scripts assume the original group's OULAD run 2. They are separate from these tests. Browser verification also uses Playwright 1.66.1 and Edge. See [verification notes](System/PHASE_11.md).

## Using another dataset

Use anonymous data only. Dashboard visitors can access the training measurements. Upload a CSV under 4 MiB with 9–40,000 rows and at least eight distinct feature combinations. Rates and scores use a 0–100 scale. The header must include these six columns:

```csv
previous_attempts,active_learning_days,resource_clicks,average_assessment_score,assessment_completion_pct,on_time_submission_pct
```

New assessments use the latest saved run. Selecting an older run changes the dashboard view.

## Reproduce the Google Colab lab

The web app uses the prepared CSV directly. For the full preprocessing lab:

1. Download the [Open University Learning Analytics Dataset](https://doi.org/10.24432/C5KK69) (Kuzilek, Hlosta and Zdrahal, 2017, UCI). Extract the seven CSVs directly into Dataset/Raw.
2. Run `.\.venv\Scripts\python.exe System\build_colab_data.py` to create Documents/CourseLens_Data.zip from the raw files and reference checks.
3. Open [Google Colab](https://colab.research.google.com/), upload [CourseLens_IT14.ipynb](Documents/CourseLens_IT14.ipynb), run all cells and select the compressed data ZIP when prompted. Section 10 compares the rebuilt outputs with reference CSVs.

The prepared data are derived from OULAD. Each record represents one student in one course offering. Identifiers and outcome labels are excluded. We aggregated activity, removed exams and previously credited tasks, excluded enrollments without graded coursework and calculated six numeric indicators. Source attribution and license: [UCI OULAD](https://archive.ics.uci.edu/dataset/349/open+university+learning+analytics+dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
