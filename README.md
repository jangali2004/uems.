# University Events Management System

A full-stack web application built with **Python (Flask)**, **SQLite/SQLAlchemy**, and **Bootstrap**, demonstrating MVC architecture, OOP principles, and Agile (Scrum-inspired) development structure.

---

## Tech Stack

| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3.10+ / Flask 3.0            |
| Database   | SQLite (swappable to MySQL)         |
| ORM        | SQLAlchemy + raw SQL schema         |
| Frontend   | Jinja2 templates, Bootstrap 5, JS   |
| Auth       | Flask-Login                         |
| QR Codes   | qrcode + Pillow                     |

---

## Quick Start

### 1. Clone / unzip the project

```bash
cd university_events
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python run.py
```

Visit: **http://127.0.0.1:5000**

The database (`instance/university_events.db`) is created automatically on first run, along with a default admin account.

### Default Admin Credentials

| Field    | Value                        |
|----------|------------------------------|
| Email    | `admin@university.edu`       |
| Password | `Admin@1234`                 |

---

## Folder Structure

```
university_events/
├── app/
│   ├── models/          ← MVC: Model layer (SQLAlchemy + OOP classes)
│   │   ├── user.py      ← User, Student, AssociationRep, Administrator
│   │   └── models.py    ← Association, Event, Registration, Waitlist, etc.
│   ├── routes/          ← MVC: Controller layer (Flask Blueprints)
│   │   ├── auth_routes.py
│   │   ├── admin_routes.py
│   │   ├── association_routes.py
│   │   ├── event_routes.py
│   │   └── student_routes.py
│   ├── services/        ← Business Logic layer (Abstraction / Service pattern)
│   │   ├── auth_service.py
│   │   ├── association_service.py
│   │   ├── event_service.py
│   │   ├── registration_service.py
│   │   └── report_service.py
│   ├── templates/       ← MVC: View layer (Jinja2 HTML templates)
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── association/
│   │   ├── events/
│   │   └── student/
│   └── static/          ← CSS, JS, QR codes
├── schema.sql           ← Raw SQL schema (separate from ORM)
├── config.py            ← Configuration (Encapsulation pattern)
├── run.py               ← Application entry point
├── requirements.txt
└── README.md
```

---

## Architecture

### MVC Pattern

```
HTTP Request → Route (Controller) → Service (Business Logic) → Model (Database) → Template (View) → HTTP Response
```

- **Models** (`app/models/`) — define database tables using SQLAlchemy ORM
- **Views** (`app/templates/`) — Jinja2 HTML templates rendered by controllers
- **Controllers** (`app/routes/`) — Flask Blueprints that handle HTTP requests
- **Services** (`app/services/`) — contain ALL business logic, keeping controllers thin

### OOP Principles

#### 1. Encapsulation
- `User.set_password()` / `User.check_password()` — password is never accessed directly
- `Event.is_full` / `Event.spots_remaining` — capacity logic encapsulated as properties
- `Association.approve()` — status transition method controls how approval happens

#### 2. Inheritance
```
User (base)
├── Student             (extra: student_id, faculty, year)
├── AssociationRepresentative (extra: position, association_id)
└── Administrator       (extra: department)
```

#### 3. Polymorphism
- `get_dashboard_url()` — returns different URL per role
- `can_create_events()` — returns `True` for reps and admins, `False` for students
- `can_approve()` — only `True` for `Administrator`

#### 4. Abstraction
- Service classes expose simple methods (`register_student()`, `approve_event()`)
- Callers never know the internal steps (QR generation, waitlist promotion, notifications)

---

## Agile Sprint Structure

| Sprint | Feature Area                        | Files                              |
|--------|-------------------------------------|------------------------------------|
| 1      | Authentication System               | `auth_service.py`, `auth_routes.py`|
| 2      | Association Management              | `association_service.py`           |
| 3      | Event Management                    | `event_service.py`                 |
| 4      | Registration & Waitlist             | `registration_service.py`          |
| 5      | Dashboard & Analytics               | `report_service.py`, dashboards    |
| 6      | QR Attendance & Feedback            | `AttendanceService`, `FeedbackService` |

---

## User Roles & Permissions

| Feature                  | Student | Association Rep | Admin |
|--------------------------|:-------:|:---------------:|:-----:|
| Browse approved events   | ✅      | ✅              | ✅    |
| Register for events      | ✅      | —               | —     |
| Submit feedback          | ✅      | —               | —     |
| Create events            | —       | ✅              | ✅    |
| Submit association       | —       | ✅              | —     |
| Mark attendance (QR)     | —       | ✅              | —     |
| Approve associations     | —       | —               | ✅    |
| Approve events           | —       | —               | ✅    |
| View all users           | —       | —               | ✅    |
| Export CSV reports       | —       | ✅              | ✅    |

---

## Business Rules

1. Only **approved associations** can create events
2. Events must be **admin-approved** before students can see them
3. **No duplicate registrations** — enforced by database unique constraint
4. When an event is **full**, students are added to a **waitlist**
5. When a spot opens (cancellation), the **first waitlist entry is automatically promoted**
6. Registration deadline is **enforced** — no registrations after deadline
7. **QR codes** are generated per registration for check-in
8. **Feedback** can only be submitted after the event ends and if student attended

---

## Switching to MySQL

1. Install: `pip install PyMySQL`
2. Update `config.py`:
```python
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://user:password@localhost/university_events'
```
3. Run `schema.sql` (change `AUTOINCREMENT` → `AUTO_INCREMENT`)
