from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from db import get_db
from auth_helpers import role_required
from utils import to_oid

rooms_bp = Blueprint('rooms', __name__, url_prefix='/rooms')

ROOM_TYPES = ['Single', 'Double', 'Deluxe', 'Suite']
ROOM_STATUSES = ['Available', 'Occupied', 'Cleaning', 'Maintenance']

@rooms_bp.route('/')
@login_required
def list_rooms():
    db = get_db()
    search = request.args.get('search', '').strip()
    room_type = request.args.get('type', '').strip()
    status = request.args.get('status', '').strip()

    query = {}
    if search:
        query['$or'] = [
            {'room_number': {'$regex': search, '$options': 'i'}},
            {'amenities': {'$regex': search, '$options': 'i'}}
        ]
    if room_type and room_type in ROOM_TYPES:
        query['type'] = room_type
    if status and status in ROOM_STATUSES:
        query['status'] = status

    rooms = list(db.rooms.find(query).sort('room_number', 1))

    # Summary counts
    status_counts = {
        'total': db.rooms.count_documents({}),
        'Available': db.rooms.count_documents({'status': 'Available'}),
        'Occupied': db.rooms.count_documents({'status': 'Occupied'}),
        'Cleaning': db.rooms.count_documents({'status': 'Cleaning'}),
        'Maintenance': db.rooms.count_documents({'status': 'Maintenance'})
    }

    return render_template('rooms/list.html',
                           rooms=rooms,
                           room_types=ROOM_TYPES,
                           room_statuses=ROOM_STATUSES,
                           selected_type=room_type,
                           selected_status=status,
                           search=search,
                           status_counts=status_counts)


@rooms_bp.route('/add', methods=['GET', 'POST'])
@role_required(['admin'])
def add_room():
    if request.method == 'POST':
        room_number = request.form.get('room_number', '').strip()
        room_type = request.form.get('type', 'Deluxe')
        price_per_night = request.form.get('price_per_night', '0')
        floor = request.form.get('floor', '1')
        capacity = request.form.get('capacity', '2')
        amenities = request.form.get('amenities', '').strip()
        status = request.form.get('status', 'Available')
        description = request.form.get('description', '').strip()

        if not room_number or not price_per_night:
            flash('Room number and price per night are required.', 'warning')
            return render_template('rooms/form.html', action='add', room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES)

        db = get_db()
        if db.rooms.find_one({'room_number': room_number}):
            flash(f'Room {room_number} already exists! Please use a unique room number.', 'danger')
            return render_template('rooms/form.html', action='add', room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES, form_data=request.form)

        try:
            price = float(price_per_night)
            fl = int(floor)
            cap = int(capacity)
        except ValueError:
            flash('Price, floor, and capacity must be valid numbers.', 'warning')
            return render_template('rooms/form.html', action='add', room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES, form_data=request.form)

        amenities_list = [a.strip() for a in amenities.split(',') if a.strip()]

        room_doc = {
            'room_number': room_number,
            'type': room_type,
            'price_per_night': price,
            'floor': fl,
            'capacity': cap,
            'amenities': amenities_list,
            'status': status,
            'description': description,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        db.rooms.insert_one(room_doc)
        flash(f'Room {room_number} added successfully.', 'success')
        return redirect(url_for('rooms.list_rooms'))

    return render_template('rooms/form.html', action='add', room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES)


@rooms_bp.route('/<room_id>/edit', methods=['GET', 'POST'])
@role_required(['admin', 'receptionist'])
def edit_room(room_id):
    db = get_db()
    oid = to_oid(room_id)
    room = db.rooms.find_one({'_id': oid})
    if not room:
        flash('Room not found.', 'danger')
        return redirect(url_for('rooms.list_rooms'))

    if request.method == 'POST':
        # Receptionist can only change status
        if not current_user.is_admin:
            status = request.form.get('status', room.get('status'))
            db.rooms.update_one({'_id': oid}, {'$set': {'status': status, 'updated_at': datetime.now()}})
            flash(f'Room {room["room_number"]} status updated to {status}.', 'success')
            return redirect(url_for('rooms.detail_room', room_id=room_id))

        room_number = request.form.get('room_number', '').strip()
        room_type = request.form.get('type')
        price_per_night = request.form.get('price_per_night')
        floor = request.form.get('floor')
        capacity = request.form.get('capacity')
        amenities = request.form.get('amenities', '').strip()
        status = request.form.get('status')
        description = request.form.get('description', '').strip()

        # Check unique room number
        existing = db.rooms.find_one({'room_number': room_number, '_id': {'$ne': oid}})
        if existing:
            flash(f'Another room already has number {room_number}.', 'danger')
            return render_template('rooms/form.html', action='edit', room=room, room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES)

        try:
            price = float(price_per_night)
            fl = int(floor)
            cap = int(capacity)
        except (ValueError, TypeError):
            flash('Price, floor, and capacity must be valid numbers.', 'warning')
            return render_template('rooms/form.html', action='edit', room=room, room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES)

        amenities_list = [a.strip() for a in amenities.split(',') if a.strip()]

        update_fields = {
            'room_number': room_number,
            'type': room_type,
            'price_per_night': price,
            'floor': fl,
            'capacity': cap,
            'amenities': amenities_list,
            'status': status,
            'description': description,
            'updated_at': datetime.now()
        }

        db.rooms.update_one({'_id': oid}, {'$set': update_fields})
        flash(f'Room {room_number} updated successfully.', 'success')
        return redirect(url_for('rooms.detail_room', room_id=room_id))

    return render_template('rooms/form.html', action='edit', room=room, room_types=ROOM_TYPES, room_statuses=ROOM_STATUSES)


@rooms_bp.route('/<room_id>')
@login_required
def detail_room(room_id):
    db = get_db()
    oid = to_oid(room_id)
    room = db.rooms.find_one({'_id': oid})
    if not room:
        flash('Room not found.', 'danger')
        return redirect(url_for('rooms.list_rooms'))

    # Get recent bookings for this room
    recent_bookings = list(db.bookings.find({'room_id': oid}).sort('check_in', -1).limit(5))
    for b in recent_bookings:
        b['guest'] = db.guests.find_one({'_id': to_oid(b.get('guest_id'))})

    # Get active housekeeping task if any
    task = db.housekeeping_tasks.find_one({'room_id': oid, 'status': {'$ne': 'Done'}})

    return render_template('rooms/detail.html', room=room, bookings=recent_bookings, task=task)


@rooms_bp.route('/<room_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_room(room_id):
    db = get_db()
    oid = to_oid(room_id)
    room = db.rooms.find_one({'_id': oid})
    if not room:
        flash('Room not found.', 'danger')
        return redirect(url_for('rooms.list_rooms'))

    # Check if there are active bookings
    active_booking = db.bookings.find_one({
        'room_id': oid,
        'status': {'$in': ['Confirmed', 'Checked-in']}
    })
    if active_booking:
        flash(f'Cannot delete Room {room["room_number"]} because it has an active or confirmed booking.', 'danger')
        return redirect(url_for('rooms.detail_room', room_id=room_id))

    db.rooms.delete_one({'_id': oid})
    flash(f'Room {room["room_number"]} was successfully deleted.', 'success')
    return redirect(url_for('rooms.list_rooms'))
