from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from db import get_db
from auth_helpers import role_required
from utils import to_oid

housekeeping_bp = Blueprint('housekeeping', __name__, url_prefix='/housekeeping')

TASK_STATUSES = ['Pending', 'In Progress', 'Done']
TASK_TYPES = [
    'Post Check-out Cleaning',
    'Daily Housekeeping',
    'Deep Cleaning',
    'Linen & Towel Replacement',
    'Maintenance Repair',
    'Sanitization'
]
PRIORITIES = ['Low', 'Medium', 'High', 'Urgent']

@housekeeping_bp.route('/')
@role_required(['admin', 'receptionist'])
def list_tasks():
    db = get_db()
    status = request.args.get('status', '').strip()
    search = request.args.get('search', '').strip()

    query = {}
    if status in TASK_STATUSES:
        query['status'] = status
    if search:
        query['$or'] = [
            {'room_number': {'$regex': search, '$options': 'i'}},
            {'task_type': {'$regex': search, '$options': 'i'}},
            {'assigned_staff_name': {'$regex': search, '$options': 'i'}}
        ]

    tasks = list(db.housekeeping_tasks.find(query).sort('created_at', -1))
    for t in tasks:
        t['room'] = db.rooms.find_one({'_id': to_oid(t.get('room_id'))})

    # Available staff for assignment (designation Housekeeping or all staff)
    staff_members = list(db.staff.find({'designation': 'Housekeeping'}))
    if not staff_members:
        staff_members = list(db.staff.find())

    counts = {
        'total': db.housekeeping_tasks.count_documents({}),
        'Pending': db.housekeeping_tasks.count_documents({'status': 'Pending'}),
        'In Progress': db.housekeeping_tasks.count_documents({'status': 'In Progress'}),
        'Done': db.housekeeping_tasks.count_documents({'status': 'Done'})
    }

    return render_template('housekeeping/list.html',
                           tasks=tasks,
                           staff_members=staff_members,
                           task_statuses=TASK_STATUSES,
                           selected_status=status,
                           search=search,
                           counts=counts)


@housekeeping_bp.route('/add', methods=['GET', 'POST'])
@role_required(['admin', 'receptionist'])
def add_task():
    db = get_db()
    if request.method == 'POST':
        room_id = request.form.get('room_id')
        task_type = request.form.get('task_type', 'Daily Housekeeping')
        priority = request.form.get('priority', 'Medium')
        staff_id = request.form.get('staff_id')
        notes = request.form.get('notes', '').strip()

        room = db.rooms.find_one({'_id': to_oid(room_id)})
        if not room:
            flash('Selected room not found.', 'danger')
            return redirect(url_for('housekeeping.add_task'))

        assigned_staff_name = 'Unassigned'
        staff_oid = None
        if staff_id:
            staff = db.staff.find_one({'_id': to_oid(staff_id)})
            if staff:
                assigned_staff_name = staff.get('name')
                staff_oid = staff['_id']

        task_doc = {
            'room_id': room['_id'],
            'room_number': room.get('room_number'),
            'task_type': task_type,
            'priority': priority,
            'assigned_to': staff_oid,
            'assigned_staff_name': assigned_staff_name,
            'status': 'Pending',
            'notes': notes,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        db.housekeeping_tasks.insert_one(task_doc)

        # Update room status to Cleaning if it was Available
        if room.get('status') == 'Available':
            db.rooms.update_one({'_id': room['_id']}, {'$set': {'status': 'Cleaning'}})

        flash(f'Housekeeping task created for Room {room["room_number"]}.', 'success')
        return redirect(url_for('housekeeping.list_tasks'))

    rooms = list(db.rooms.find().sort('room_number', 1))
    staff_members = list(db.staff.find({'designation': 'Housekeeping'}))
    if not staff_members:
        staff_members = list(db.staff.find())

    return render_template('housekeeping/form.html',
                           action='add',
                           rooms=rooms,
                           staff_members=staff_members,
                           task_types=TASK_TYPES,
                           priorities=PRIORITIES)


@housekeeping_bp.route('/<task_id>/update-status', methods=['POST'])
@role_required(['admin', 'receptionist'])
def update_status(task_id):
    db = get_db()
    oid = to_oid(task_id)
    task = db.housekeeping_tasks.find_one({'_id': oid})

    if not task:
        flash('Task not found.', 'danger')
        return redirect(url_for('housekeeping.list_tasks'))

    new_status = request.form.get('status')
    if new_status not in TASK_STATUSES:
        flash('Invalid status.', 'warning')
        return redirect(url_for('housekeeping.list_tasks'))

    update_fields = {
        'status': new_status,
        'updated_at': datetime.now()
    }
    if new_status == 'Done':
        update_fields['completed_at'] = datetime.now()

    db.housekeeping_tasks.update_one({'_id': oid}, {'$set': update_fields})

    # If status is set to Done, update room status to Available if currently Cleaning
    if new_status == 'Done':
        room_id = to_oid(task.get('room_id'))
        room = db.rooms.find_one({'_id': room_id})
        if room and room.get('status') in ['Cleaning', 'Maintenance']:
            # Make sure room is not currently occupied
            active_stay = db.bookings.find_one({'room_id': room_id, 'status': 'Checked-in'})
            if not active_stay:
                db.rooms.update_one({'_id': room_id}, {'$set': {
                    'status': 'Available',
                    'updated_at': datetime.now()
                }})
                flash(f'Task marked as Done. Room {task.get("room_number")} is now Available for booking!', 'success')
            else:
                flash(f'Task marked as Done. (Room remains Occupied as a guest is currently staying).', 'info')
        else:
            flash(f'Housekeeping task marked as Done.', 'success')
    else:
        flash(f'Task status updated to {new_status}.', 'success')

    return redirect(url_for('housekeeping.list_tasks'))


@housekeeping_bp.route('/<task_id>/assign', methods=['POST'])
@role_required(['admin', 'receptionist'])
def assign_staff(task_id):
    db = get_db()
    oid = to_oid(task_id)
    staff_id = request.form.get('staff_id')

    staff = db.staff.find_one({'_id': to_oid(staff_id)})
    if not staff:
        flash('Staff member not found.', 'warning')
        return redirect(url_for('housekeeping.list_tasks'))

    db.housekeeping_tasks.update_one({'_id': oid}, {'$set': {
        'assigned_to': staff['_id'],
        'assigned_staff_name': staff['name'],
        'status': 'In Progress',
        'updated_at': datetime.now()
    }})

    flash(f'Task assigned to {staff["name"]} and marked In Progress.', 'success')
    return redirect(url_for('housekeeping.list_tasks'))


@housekeeping_bp.route('/<task_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_task(task_id):
    db = get_db()
    db.housekeeping_tasks.delete_one({'_id': to_oid(task_id)})
    flash('Housekeeping task deleted.', 'info')
    return redirect(url_for('housekeeping.list_tasks'))
