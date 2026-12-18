# EventSync – Live Workshop Check-In

## CYBERNAUT – Month 3 Mini Project 2

### 1. Project Overview
EventSync is a web-based workshop registration and attendance management application developed using Python, Flask and SQLite.

It helps participants register for workshops and check in using six-digit codes. Organizers can manage events, sessions and attendance records.

### 2. Technologies Used
- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Pytest
- Git and GitHub

### 3. Main Features

#### Participant
- User registration and login
- Explore events and sessions
- Workshop session registration
- Registration cancellation
- Six-digit check-in code generation
- View registrations

#### Checker
- Participant code verification
- Expired code validation
- Attendance recording
- Duplicate check-in prevention

#### Organizer
- Event management
- Session management
- Seat capacity management
- Attendance dashboard
- Participant attendance records
- Audit history

### 4. Database Structure
The application uses SQLite with seven tables:
1. User
2. Event
3. Session
4. Registration
5. Participant_Code
6. Checkin
7. Audit_Entry

### 5. Installation

Create virtual environment:

    python -m venv venv

Activate on Windows:

    venv\Scripts\Activate.ps1

Install dependencies:

    pip install -r requirements.txt

Configure the FLASK_SECRET_KEY environment variable.

Run the application:

    python app.py

Open http://127.0.0.1:5000 in your browser.

### 6. Automated Testing

Run tests:

    python -m pytest -v

Verified test cases:
- Home page redirect
- Database connection
- Login page loading
- Registration page loading
- Dashboard authentication protection

Latest verified result: 5 tests passed.

### 7. Security Features
- Password hashing
- Role-based access control
- Short-lived check-in codes
- Duplicate check-in prevention
- Session capacity validation
- Audit logging

### 8. Project Information
Project Name: EventSync – Live Workshop Check-In

Program: CYBERNAUT Internship

Project: Month 3 Mini Project 2

Developer: Subasri R

Backend: Flask

Database: SQLite

EventSync – Make Every Moment Count.
