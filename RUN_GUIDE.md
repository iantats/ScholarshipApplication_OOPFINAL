# GRC Scholarship Portal - Flask + MySQL

## Features
- Student registration and login
- Admin login
- Scholarship create, edit, and delete
- Student application with file upload
- Admin review with Pending, Approved, and Rejected statuses
- Student application tracking
- Responsive red and white design using the provided GRC logo

## Default Admin Account
Email: admin@grc.edu.ph
Password: admin123

The system creates this admin account automatically after the database is connected. Change the password after first login.

## Step-by-Step XAMPP Localhost Setup

### 1. Install requirements
Install XAMPP and Python 3.10 or newer.

### 2. Start XAMPP
Open XAMPP Control Panel and start Apache and MySQL.

### 3. Create the database
Open http://localhost/phpmyadmin in your browser.

Option A:
1. Click Import
2. Choose database.sql
3. Click Go

Option B:
1. Click SQL
2. Copy all content from database.sql
3. Click Go

### 4. Open the project folder
Extract the zip file, then open Command Prompt inside the extracted scholarship_portal folder.

### 5. Create and activate a Python environment
Windows:
python -m venv venv
venv\Scripts\activate

Mac/Linux:
python3 -m venv venv
source venv/bin/activate

### 6. Install packages
pip install -r requirements.txt

### 7. Check database settings
Default XAMPP settings are already used:
- host: localhost
- user: root
- password: empty
- database: scholarship_portal

If your MySQL password is different, edit config.py.

### 8. Run the system
python app.py

### 9. Open in browser
http://127.0.0.1:5000

## Student Test Flow
1. Click Apply Now
2. Register a student account
3. Open Scholarships
4. Click Apply
5. Submit the application form
6. Track status in My Applications

## Admin Test Flow
1. Login using admin@grc.edu.ph and admin123
2. Open Applications
3. Review applications
4. Update status and remarks
5. Create or edit scholarship programs

## Common Problems

### MySQL connection error
Make sure MySQL is running in XAMPP and database.sql was imported.

### Module not found
Run pip install -r requirements.txt while the virtual environment is active.

### File upload does not work
Make sure the static/uploads folder exists. It is already included in this package.
