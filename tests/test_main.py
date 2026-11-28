import os
import tempfile
import pytest
from datetime import date
from app import create_app
from app.database import get_connection

@pytest.fixture
def app():
    db_fd, db_path = tempfile.mkstemp()
    app = create_app({
        'TESTING': True,
        'DATABASE': db_path,
    })

    yield app

    os.close(db_fd)
    os.unlink(db_path)

@pytest.fixture
def client(app):
    return app.test_client()

def test_dashboard_renders(client):
    """Verify dashboard home loads with correct 200 status."""
    response = client.get('/')
    assert response.status_code == 200
    assert b"Attendance Overview" in response.data
    assert b"AttendX" in response.data

def test_member_creation(client, app):
    """Test adding a new member through the web form."""
    res = client.post('/members', data={
        'member_code': 'TEST-99',
        'full_name': 'Jordan Smith',
        'email': 'jordan@test.local',
        'department': 'Testing',
        'role': 'QA Lead'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Member added successfully" in response_or_url(res)

    # Verify DB content
    with app.app_context():
        db = get_connection(app.config['DATABASE'])
        row = db.execute("SELECT * FROM members WHERE member_code = 'TEST-99'").fetchone()
        assert row is not None
        assert row['full_name'] == 'Jordan Smith'
        db.close()

def test_mark_attendance(client, app):
    """Test recording daily roll call."""
    today = date.today().isoformat()
    # Post attendance for member ID 1
    res = client.post('/mark', data={
        'attendance_date': today,
        'member_id': ['1'],
        'status_1': 'Present',
        'notes_1': 'Automated test check-in'
    }, follow_redirects=True)
    assert res.status_code == 200

    with app.app_context():
        db = get_connection(app.config['DATABASE'])
        rec = db.execute("SELECT * FROM attendance WHERE member_id = 1 AND attendance_date = ?", (today,)).fetchone()
        assert rec is not None
        assert rec['status'] == 'Present'
        assert rec['notes'] == 'Automated test check-in'
        db.close()

def test_export_csv(client):
    """Test CSV generation route."""
    res = client.get('/export/csv')
    assert res.status_code == 200
    assert res.headers["Content-Type"].startswith("text/csv")
    assert b"Member Code,Full Name,Department,Status" in res.data

def test_api_attendance_and_stats(client):
    """Test REST API endpoints for attendance posting and metrics."""
    payload = {
        'member_id': 2,
        'date': '2025-01-01',
        'status': 'Late',
        'notes': 'API update'
    }
    post_res = client.post('/api/attendance', json=payload)
    assert post_res.status_code == 200
    assert post_res.get_json()['status'] == 'Late'

    # Test stats API
    stats_res = client.get('/api/stats')
    assert stats_res.status_code == 200
    data = stats_res.get_json()
    assert 'total_members' in data
    assert 'present' in data

def response_or_url(response):
    return response.data
