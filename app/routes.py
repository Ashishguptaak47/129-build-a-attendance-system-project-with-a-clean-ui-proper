from flask import Blueprint, current_app, render_template, request, jsonify, redirect, url_for, Response
from datetime import date, datetime
import io
import csv
from app.database import get_connection

bp = Blueprint('main', __name__)

@bp.route('/')
def dashboard():
    db = get_connection(current_app.config['DATABASE'])
    today = date.today().isoformat()
    
    # Overall member counts
    total_members = db.execute("SELECT COUNT(*) as c FROM members WHERE is_active = 1").fetchone()['c']
    
    # Today's statistics
    stats = db.execute("""
        SELECT 
            COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END), 0) as present_count,
            COALESCE(SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END), 0) as late_count,
            COALESCE(SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END), 0) as absent_count,
            COALESCE(SUM(CASE WHEN status = 'Excused' THEN 1 ELSE 0 END), 0) as excused_count,
            COUNT(*) as marked_count
        FROM attendance
        WHERE attendance_date = ?
    """, (today,)).fetchone()

    # Calculate attendance rate (Present + Late vs Total Active Members)
    attendance_rate = 0
    if total_members > 0:
        attended = stats['present_count'] + stats['late_count']
        attendance_rate = round((attended / total_members) * 100, 1)

    # Recent activity
    recent = db.execute("""
        SELECT a.*, m.full_name, m.member_code, m.department
        FROM attendance a
        JOIN members m ON a.member_id = m.id
        ORDER BY a.created_at DESC
        LIMIT 8
    """).fetchall()

    db.close()
    return render_template(
        'dashboard.html',
        today=today,
        total_members=total_members,
        stats=stats,
        attendance_rate=attendance_rate,
        recent_activity=recent
    )

@bp.route('/members', methods=['GET', 'POST'])
def members():
    db = get_connection(current_app.config['DATABASE'])
    
    if request.method == 'POST':
        code = request.form.get('member_code', '').strip().upper()
        name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        department = request.form.get('department', '').strip()
        role = request.form.get('role', 'Member').strip()

        if not code or not name or not email:
            db.close()
            return redirect(url_for('main.members', error="Missing required fields"))

        try:
            db.execute(
                "INSERT INTO members (member_code, full_name, email, department, role) VALUES (?, ?, ?, ?, ?)",
                (code, name, email, department or 'General', role)
            )
            db.commit()
        except Exception as e:
            db.close()
            return redirect(url_for('main.members', error="Member Code or Email already exists."))
        
        db.close()
        return redirect(url_for('main.members', success="Member added successfully!"))

    search = request.args.get('search', '').strip()
    dept = request.args.get('department', '').strip()
    
    query = "SELECT * FROM members WHERE is_active = 1"
    params = []
    if search:
        query += " AND (full_name LIKE ? OR member_code LIKE ? OR email LIKE ?)"
        like_str = f"%{search}%"
        params.extend([like_str, like_str, like_str])
    if dept:
        query += " AND department = ?"
        params.append(dept)
    query += " ORDER BY full_name ASC"

    all_members = db.execute(query, params).fetchall()
    departments = [row['department'] for row in db.execute("SELECT DISTINCT department FROM members ORDER BY department").fetchall()]
    db.close()
    
    return render_template('members.html', members=all_members, departments=departments, search=search, selected_dept=dept)

@bp.route('/mark', methods=['GET', 'POST'])
def mark_attendance():
    db = get_connection(current_app.config['DATABASE'])
    target_date = request.args.get('date', date.today().isoformat())

    if request.method == 'POST':
        target_date = request.form.get('attendance_date', date.today().isoformat())
        # Read status for each member submitted
        member_ids = request.form.getlist('member_id')
        now_time = datetime.now().strftime("%H:%M")
        
        for m_id in member_ids:
            status = request.form.get(f'status_{m_id}')
            notes = request.form.get(f'notes_{m_id}', '').strip()
            check_in = now_time if status in ('Present', 'Late') else None
            
            if status:
                db.execute("""
                    INSERT INTO attendance (member_id, attendance_date, check_in_time, status, notes)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(member_id, attendance_date) DO UPDATE SET
                        status=excluded.status,
                        check_in_time=COALESCE(attendance.check_in_time, excluded.check_in_time),
                        notes=excluded.notes
                """, (m_id, target_date, check_in, status, notes))
        
        db.commit()
        db.close()
        return redirect(url_for('main.mark_attendance', date=target_date, success="Attendance updated successfully!"))

    # Retrieve members and their current status for target_date
    query = """
        SELECT m.id, m.member_code, m.full_name, m.department, 
               a.status, a.check_in_time, a.notes
        FROM members m
        LEFT JOIN attendance a ON m.id = a.member_id AND a.attendance_date = ?
        WHERE m.is_active = 1
        ORDER BY m.department, m.full_name
    """
    records = db.execute(query, (target_date,)).fetchall()
    db.close()
    return render_template('mark.html', target_date=target_date, records=records)

@bp.route('/reports')
def reports():
    db = get_connection(current_app.config['DATABASE'])
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    status = request.args.get('status', '')
    dept = request.args.get('department', '')

    query = """
        SELECT a.id, a.attendance_date, a.check_in_time, a.status, a.notes,
               m.member_code, m.full_name, m.department
        FROM attendance a
        JOIN members m ON a.member_id = m.id
        WHERE 1=1
    """
    params = []
    if start_date:
        query += " AND a.attendance_date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND a.attendance_date <= ?"
        params.append(end_date)
    if status:
        query += " AND a.status = ?"
        params.append(status)
    if dept:
        query += " AND m.department = ?"
        params.append(dept)

    query += " ORDER BY a.attendance_date DESC, m.full_name ASC LIMIT 200"
    records = db.execute(query, params).fetchall()
    departments = [r['department'] for r in db.execute("SELECT DISTINCT department FROM members").fetchall()]
    db.close()

    return render_template(
        'reports.html',
        records=records,
        departments=departments,
        start_date=start_date,
        end_date=end_date,
        selected_status=status,
        selected_dept=dept
    )

@bp.route('/export/csv')
def export_csv():
    db = get_connection(current_app.config['DATABASE'])
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    status = request.args.get('status', '')
    
    query = """
        SELECT a.attendance_date, m.member_code, m.full_name, m.department, a.status, a.check_in_time, a.notes
        FROM attendance a
        JOIN members m ON a.member_id = m.id
        WHERE 1=1
    """
    params = []
    if start_date:
        query += " AND a.attendance_date >= ?"
        params.append(start_date)
    if end_date:
        query += " AND a.attendance_date <= ?"
        params.append(end_date)
    if status:
        query += " AND a.status = ?"
        params.append(status)
    query += " ORDER BY a.attendance_date DESC, m.member_code ASC"
    
    records = db.execute(query, params).fetchall()
    db.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Member Code', 'Full Name', 'Department', 'Status', 'Check-in Time', 'Notes'])
    for r in records:
        writer.writerow([r['attendance_date'], r['member_code'], r['full_name'], r['department'], r['status'], r['check_in_time'] or '', r['notes'] or ''])

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={"Content-disposition": f"attachment; filename=attendance_export_{date.today().isoformat()}.csv"}
    )

# REST API Endpoints
@bp.route('/api/attendance', methods=['POST'])
def api_mark_attendance():
    data = request.get_json() or {}
    member_id = data.get('member_id')
    att_date = data.get('date', date.today().isoformat())
    status = data.get('status')
    notes = data.get('notes', '')
    check_in = data.get('check_in_time', datetime.now().strftime("%H:%M"))

    if not member_id or status not in ['Present', 'Late', 'Absent', 'Excused']:
        return jsonify({'error': 'Invalid member_id or status'}), 400

    db = get_connection(current_app.config['DATABASE'])
    db.execute("""
        INSERT INTO attendance (member_id, attendance_date, check_in_time, status, notes)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(member_id, attendance_date) DO UPDATE SET
            status=excluded.status,
            check_in_time=excluded.check_in_time,
            notes=excluded.notes
    """, (member_id, att_date, check_in, status, notes))
    db.commit()
    db.close()
    return jsonify({'message': 'Attendance recorded successfully', 'member_id': member_id, 'status': status})

@bp.route('/api/stats')
def api_stats():
    db = get_connection(current_app.config['DATABASE'])
    today = date.today().isoformat()
    stats = db.execute("""
        SELECT 
            COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END), 0) as present,
            COALESCE(SUM(CASE WHEN status = 'Late' THEN 1 ELSE 0 END), 0) as late,
            COALESCE(SUM(CASE WHEN status = 'Absent' THEN 1 ELSE 0 END), 0) as absent,
            COALESCE(SUM(CASE WHEN status = 'Excused' THEN 1 ELSE 0 END), 0) as excused
        FROM attendance WHERE attendance_date = ?
    """, (today,)).fetchone()
    total_members = db.execute("SELECT COUNT(*) as c FROM members WHERE is_active=1").fetchone()['c']
    db.close()
    return jsonify({
        'date': today,
        'total_members': total_members,
        'present': stats['present'],
        'late': stats['late'],
        'absent': stats['absent'],
        'excused': stats['excused']
    })
