# VolunteerConnect – Live Shift Planner

## Project Overview

VolunteerConnect – Live Shift Planner is a web-based volunteer management application developed using Python and Django.

The application helps organizations manage events, volunteer shifts, and volunteer registrations. Volunteers can register, log in, view available shifts, and sign up for shifts. Administrators can manage events, shifts, volunteers, and signup requests.

## Objectives

- Simplify volunteer registration and management.
- Organize events and volunteer shifts.
- Allow volunteers to sign up for available shifts.
- Enable administrators to approve or reject signup requests.
- Provide a dashboard to monitor events, shifts, and signups.

## Technologies Used

- **Frontend:** HTML, CSS, Bootstrap
- **Backend:** Python, Django
- **Database:** Django configured database
- **Development Environment:** Visual Studio Code

## Main Features

### 1. User Authentication
- Volunteer registration
- User login and logout
- Role-based access

### 2. Admin Dashboard
- View total events
- View total shifts
- View total signups
- View announcements count

### 3. Event Management
- Create events
- View events
- Edit events
- Delete events

### 4. Shift Management
- Create shifts
- View shifts
- Edit shifts
- Delete shifts

### 5. Volunteer Management
- Volunteer registration
- Store volunteer contact details and skills
- View registered volunteers

### 6. Shift Signup
- View available shifts
- Sign up for shifts
- Prevent duplicate signups
- Prevent overlapping active shift signups
- Check shift capacity

### 7. Signup Approval
Administrators can manage volunteer signup requests using the Django Admin interface.

Available signup statuses:
- Pending
- Approved
- Rejected
- Withdrawn

### 8. My Signups
Volunteers can view their registered shifts and current signup status.

## User Roles

- **Administrator:** Manages the application and signup requests.
- **Volunteer:** Registers, logs in, views available shifts, and signs up for shifts.
- **Organizer:** Role available for event and shift management.

## Project Structure

```text
VolunteerConnect-Live-Shift-Planner/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── templates/
│       └── core/
│
├── core/
│   ├── migrations/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── admin.py
│   └── decorators.py
│
├── manage.py
└── README.md
```

## Installation and Setup

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Navigate to the Project Folder

```bash
cd VolunteerConnect-Live-Shift-Planner
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

For Windows PowerShell:

```powershell
venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```bash
pip install django pillow
```

### Step 6: Apply Migrations

```bash
python manage.py migrate
```

### Step 7: Create an Admin Account

```bash
python manage.py createsuperuser
```

### Step 8: Run the Development Server

```bash
python manage.py runserver
```

Open the application in your browser:

`http://127.0.0.1:8000/`

Admin panel:

`http://127.0.0.1:8000/admin/`

## Testing

The following core functions were tested during development:

- Volunteer registration and login
- Admin login
- Event creation and management
- Shift creation and management
- Volunteer shift signup
- Duplicate signup prevention
- Signup approval
- Signup rejection
- My Signups status display
- Dashboard counts

## Future Enhancements

- Email notifications for signup approval and rejection
- Attendance tracking
- Volunteer activity reports
- Announcement management
- Improved dashboard analytics

## Conclusion

VolunteerConnect – Live Shift Planner provides a simple platform for managing volunteer activities, events, and shift registrations. It helps administrators organize volunteer participation and allows volunteers to find and register for suitable shifts.

---

**Project:** VolunteerConnect – Live Shift Planner  
**Framework:** Django  
**Language:** Python