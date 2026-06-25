# Job Portal Web Application

A Flask-based job portal web application for job seekers, employers, and admin users.

## Features

- User registration and login
- Employer job posting and management
- Job search and filter by title, location, category, company
- Job seeker application process
- Admin user and job management
- SQLite database backend
- Bootstrap-based responsive UI

## Requirements

- Python 3.10+
- Virtual environment recommended

## Setup

1. Clone or copy the project folder.
2. Create a virtual environment:

```bash
python -m venv venv
```

3. Activate the environment:

Windows:
```bash
venv\Scripts\activate
```

4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Start the app:

```bash
python app.py
```

6. Open `http://127.0.0.1:5000` in your browser.

## Admin account

- Email: `admin@jobportal.com`
- Password: `admin123`

## Notes

- The database file `job_portal.db` is created automatically.
- Change `SECRET_KEY` in `app.py` before deploying.
