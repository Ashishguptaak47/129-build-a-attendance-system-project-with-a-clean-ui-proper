# AttendX - Modern Attendance Management System

A full-featured, lightweight Attendance Management System built with Python and Flask. It includes a modern, responsive web dashboard, member management, batch daily roll-call attendance, historical reporting, CSV export, and a RESTful API.

## Features

- **Dashboard**: Real-time statistics, daily attendance rate, breakdown cards (Present, Late, Absent, Excused), and quick activity feed.
- **Member Management**: Add, update, search, and deactivate members (students/employees) with department, email, and member ID.
- **Daily Roll Call**: Batch attendance marking with status badges, custom check-in timestamps, and optional notes.
- **History & Reports**: Filter records by date range, member, department, and status; one-click CSV export.
- **Clean UI**: Responsive desktop and mobile interface styled with Tailwind CSS and FontAwesome icons.
- **SQLite Storage**: Zero-configuration embedded database with automatic initialization and demo data seeding.
- **Automated Tests**: Comprehensive Pytest suite covering database operations, web routes, and API responses.

## Project Structure

```text
.
├── app/
│   ├── __init__.py        # Application factory
│   ├── database.py        # SQLite schema & query operations
│   ├── routes.py          # View & API endpoints
│   ├── static/
│   │   ├── css/custom.css # Custom theme styles
│   │   └── js/app.js      # Interactive UI logic & toast alerts
│   └── templates/
│       ├── base.html      # Responsive base layout & navigation
│       ├── dashboard.html # Summary metrics & daily summary
│       ├── members.html   # Member directory & modal creation
│       ├── mark.html      # Daily roll-call sheet
│       └── reports.html   # Filterable logs & CSV export
├── tests/
│   └── test_main.py       # Integration and unit tests
├── main.py                # Server entry point
├── requirements.txt       # Dependencies
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites
- Python 3.9+

### Installation

1. Clone or download the repository:
   ```bash
   cd attendance-system
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the application:
   ```bash
   python main.py
   ```

5. Open your browser and navigate to `http://127.0.0.1:5000`.

### Running Tests

```bash
pytest
```
