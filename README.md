# Placement Portal

A role-based web application for campus placement operations built with:

- **Backend:** Flask (Python)
- **Frontend:** Jinja2 templates, HTML, CSS, Bootstrap 5
- **Database:** SQLite via Flask-SQLAlchemy
- **Auth:** Flask-Login

This project supports three roles:

- **Admin** - manages approvals, users, records, and platform control
- **Company** - creates and manages placement drives, reviews applicants
- **Student** - views approved drives and applies for opportunities

---

## Features

### Authentication & Access Control

- Single login page for all roles
- Student and company self-registration
- Admin account is auto-seeded on first run
- Password hashing using `werkzeug.security`
- Session management using `flask_login`
- Role-based route protection
- Blacklisted/inactive users are blocked from access

### Admin Capabilities

- Dashboard stats:
  - Total students
  - Total companies
  - Total drives
  - Total applications
- Approve/reject company registrations
- Approve/reject/close placement drives
- View all students, companies, drives, and applications
- Search:
  - Students by name/email/ID/contact
  - Companies by company name
- Blacklist/unblacklist users
- Activate/deactivate users
- Edit/delete student and company records

### Company Capabilities

- Manage own company profile
- Create placement drives (only if company approved by admin)
- Edit/delete drives
- Close approved drives
- View applications for each drive
- Update applicant status:
  - `shortlisted`
  - `selected`
  - `rejected`

### Student Capabilities

- Manage profile (branch, phone, CGPA)
- Upload resume as PDF
- View only approved drives
- Apply to drives
- View application history and status

---

## Business Rules Implemented

- A student cannot apply to the same drive more than once
  - Enforced at both application logic and DB constraint level
- Only admin-approved companies can create drives
- Students only see drives with status = `approved`
- Admin has visibility of all records/history
- Drive lifecycle supports:
  - `pending` -> `approved` / `rejected` -> `closed`

---

## Project Structure

```text
placement_portal/
├── app/
│   ├── __init__.py
│   ├── models.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── admin.py
│   │   ├── company.py
│   │   └── student.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── company/
│   │   └── student/
│   └── static/
│       ├── css/
│       └── uploads/
├── run.py
├── config.py
├── requirements.txt
└── README.md
```

---

## Tech Stack Details

- **Flask**: app routing, request handling, rendering
- **Flask-SQLAlchemy**: ORM and schema creation
- **Flask-Login**: login sessions and user state
- **SQLite**: lightweight local database (`placement_portal.db`)
- **Bootstrap 5**: responsive UI components

---

## Database Schema

### `User`

- `id`
- `name`
- `email` (unique)
- `password_hash`
- `role` (`admin` / `company` / `student`)
- `is_active`
- `is_blacklisted`

### `Company`

- `id`
- `user_id` (FK -> User)
- `company_name`
- `hr_contact`
- `website`
- `approval_status` (`pending` / `approved` / `rejected`)

### `Student`

- `id`
- `user_id` (FK -> User)
- `branch`
- `cgpa`
- `resume_filename`
- `phone`

### `PlacementDrive`

- `id`
- `company_id` (FK -> Company)
- `job_title`
- `job_description`
- `eligibility_criteria`
- `application_deadline`
- `status` (`pending` / `approved` / `closed` / `rejected`)

### `Application`

- `id`
- `student_id` (FK -> Student)
- `drive_id` (FK -> PlacementDrive)
- `application_date`
- `status` (`applied` / `shortlisted` / `selected` / `rejected`)

Includes unique constraint on `(student_id, drive_id)` to prevent duplicate applications.

---

## Initial Seed Data

On first app startup, tables are auto-created and an admin account is seeded if not present.

- **Email:** `admin@portal.com`
- **Password:** `admin123`

---

## Setup and Installation

### Option A) Run from downloaded ZIP (no git required)

1. Extract the ZIP file.
2. Open terminal/PowerShell inside the extracted `placement_portal` folder.
3. Create virtual environment:

#### Windows (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If script execution is blocked, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

#### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Start the project:

```bash
python run.py
```

6. Open in browser:

- `http://127.0.0.1:5000`

7. Login as admin (first run seed):

- Email: `admin@portal.com`
- Password: `admin123`

### Option B) Run from cloned repository

```bash
git clone <your-repo-url>
cd placement_portal
python -m venv .venv
```

Then follow the same activation + install + run steps above.

### Verify app is running

- You should see Flask server logs in terminal
- On first run, `placement_portal.db` is auto-created
- Admin user is auto-seeded if missing

---

## GitHub and `.venv` (Important)

**Do not upload `.venv` to GitHub.**

Reason:

- `.venv` can be very large
- It is machine/OS-specific and not portable
- Dependencies should be restored using `requirements.txt`

Recommended approach:

- Commit source code + `requirements.txt` + `README.md`
- Ignore local runtime artifacts via `.gitignore`

Suggested `.gitignore`:

```gitignore
# Python virtual environment
.venv/
venv/

# Bytecode / cache
__pycache__/
*.pyc

# Local database
placement_portal.db

# Uploaded files (optional: keep folder with .gitkeep)
app/static/uploads/*
!app/static/uploads/.gitkeep

# OS/editor files
.DS_Store
Thumbs.db
```

---

## Configuration

Configuration is in `config.py`.

Important values:

- `SECRET_KEY`
- `SQLALCHEMY_DATABASE_URI`
- `MAX_CONTENT_LENGTH` (upload size limit)

You can set `SECRET_KEY` via environment variable in production:

```powershell
$env:SECRET_KEY="your-secure-secret"
```

---

## Operational Workflows (Detailed)

### A) Platform bootstrap flow

1. Start app with `python run.py`
2. Flask app factory initializes extensions
3. App creates required tables automatically
4. App seeds admin user if missing
5. Upload directory is ensured at `app/static/uploads/`

### B) Student onboarding and application flow

1. Student registers via `/register` selecting `student`
2. Student logs in from `/login`
3. Student updates profile and uploads PDF resume (optional)
4. Student dashboard lists only approved drives
5. Student clicks **Apply**
6. System checks duplicate application
7. Application stored with status `applied`
8. Student tracks progress from dashboard

### C) Company onboarding and drive publication flow

1. Company registers via `/register` selecting `company`
2. Company logs in and sees pending approval state
3. Admin approves company registration
4. Company can now create drives
5. Created drive enters `pending` status
6. Admin reviews and approves/rejects drive
7. If approved, drive becomes visible to students
8. Company reviews applicants and updates statuses

### D) Admin governance flow

1. Admin logs in
2. Reviews pending companies and drives
3. Approves/rejects items
4. Searches and audits students/companies
5. Blacklists or deactivates problematic accounts
6. Edits/deletes records if required
7. Monitors all historical applications

---

## Route Summary

### Auth (`app/routes/auth.py`)

- `/` -> redirect to login/dashboard
- `/login` -> login for all roles
- `/register` -> student/company registration
- `/logout` -> logout
- `/redirect-dashboard` -> role-based redirect

### Admin (`app/routes/admin.py`)

- `/admin/dashboard`
- `/admin/students`
- `/admin/companies`
- `/admin/drives`
- `/admin/applications`
- approval/status/action routes for companies, drives, and users

### Company (`app/routes/company.py`)

- `/company/dashboard`
- `/company/profile`
- `/company/drives/new`
- `/company/drives/<id>/edit`
- `/company/drives/<id>/delete`
- `/company/drives/<id>/close`
- `/company/drives/<id>/applications`
- `/company/applications/<id>/status`

### Student (`app/routes/student.py`)

- `/student/dashboard`
- `/student/profile`
- `/student/drives/<id>/apply`

---

## UI Notes

- All templates extend `base.html`
- Navbar adapts based on logged-in role
- Flash messages are used for success/error feedback
- Bootstrap components are used for responsiveness and readability

---

## File Upload Behavior

- Resume upload path: `app/static/uploads/`
- Allowed file type: `.pdf` only
- Filenames are sanitized and prefixed with UUID to avoid collisions

---

## Security Notes

- Passwords are hashed, not stored in plaintext
- Role and login checks are enforced on protected routes
- Blacklisted/inactive users are denied access
- Form input validation is applied server-side for critical fields

For production, also add:

- CSRF protection (e.g., Flask-WTF)
- Strong secret key and environment-based config
- HTTPS termination
- Proper logging and monitoring

---

## Troubleshooting

### App starts but admin login fails

- Ensure DB file exists in project root after first run
- Confirm seeded admin credentials:
  - `admin@portal.com` / `admin123`
- If needed, delete `placement_portal.db` and restart to reseed

### Upload not working

- Check file extension is `.pdf`
- Check file size under configured limit
- Ensure `app/static/uploads/` exists and is writable

### Drive not visible to students

- Company must be `approved`
- Drive must be `approved` (not pending/rejected/closed)

### Company cannot create drive

- Admin approval of company is required first

---

## Future Improvements (Optional)

- Add REST API blueprints returning JSON for dashboards/reporting
- Add chart widgets (Chart.js) for analytics
- Add pagination for large tables
- Add audit logging for admin actions
- Add automated tests (`pytest`)

---

## License

This project is provided for educational/use-case demonstration purposes.  
Add your preferred open-source license in this section (e.g., MIT).

