from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from db import get_db
from auth_helpers import role_required
from utils import (
    to_oid, parse_date, calculate_nights, generate_booking_id,
    generate_invoice_number
)

bookings_bp = Blueprint('bookings', __name__, url_prefix='/bookings')

BOOKING_STATUSES = ['Confirmed', 'Checked-in', 'Checked-out', 'Cancelled']

def is_room_available(room_id, check_in_dt, check_out_dt, exclude_booking_id=None):
    """
    Check if a room is available for the given date range.
    Two date ranges [A_in, A_out] and [B_in, B_out] overlap if:
    A_in < B_out and A_out > B_in.
    Only checks active bookings (Confirmed, Checked-in).
    """
    db = get_db()
    query = {
        'room_id': to_oid(room_id),
        'status': {'$in': ['Confirmed', 'Checked-in']},
        'check_in': {'$lt': check_out_dt},
        'check_out': {'$gt': check_in_dt}
    }
    if exclude_booking_id:
        query['_id'] = {'$ne': to_oid(exclude_booking_id)}

    overlapping = db.bookings.find_one(query)
    return overlapping is None


def sync_invoice(booking_id):
    """
    Calculate and update/create invoice for a booking based on room charges and services.
    Tax is 12%.
    """
    db = get_db()
    b_oid = to_oid(booking_id)
    booking = db.bookings.find_one({'_id': b_oid})
    if not booking:
        return None

    # Room charge
    room_charge = float(booking.get('total_room_amount', 0))

    # Services charge
    services = booking.get('services', [])
    services_charge = sum(float(s.get('total', float(s.get('price', 0)) * int(s.get('quantity', 1)))) for s in services)

    subtotal = room_charge + services_charge
    tax = round(subtotal * 0.12, 2)
    discount = float(booking.get('discount', 0))
    final_total = round(max(0.0, subtotal + tax - discount), 2)

    invoice = db.invoices.find_one({'booking_id': b_oid})
    if invoice:
        db.invoices.update_one({'_id': invoice['_id']}, {'$set': {
            'room_charge': room_charge,
            'services_charge': services_charge,
            'subtotal': subtotal,
            'tax': tax,
            'tax_rate': 12,
            'discount': discount,
            'final_total': final_total,
            'services': services,
            'updated_at': datetime.now()
        }})
        return invoice['_id']
    else:
        new_inv = {
            'invoice_number': generate_invoice_number(),
            'booking_id': b_oid,
            'booking_ref': booking.get('booking_id'),
            'guest_id': booking.get('guest_id'),
            'room_charge': room_charge,
            'services_charge': services_charge,
            'subtotal': subtotal,
            'tax': tax,
            'tax_rate': 12,
            'discount': discount,
            'final_total': final_total,
            'services': services,
            'payment_status': 'Pending',
            'payment_mode': None,
            'paid_at': None,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }
        res = db.invoices.insert_one(new_inv)
        return res.inserted_id


@bookings_bp.route('/')
@login_required
def list_bookings():
    db = get_db()
    status = request.args.get('status', '').strip()
    search = request.args.get('search', '').strip()

    query = {}
    # Guest only sees own bookings
    if current_user.is_guest:
        guest_doc = db.guests.find_one({'email': current_user.email})
        if guest_doc:
            query['guest_id'] = guest_doc['_id']
        else:
            query['guest_id'] = to_oid(current_user.guest_id)

    if status and status in BOOKING_STATUSES:
        query['status'] = status

    if search:
        query['$or'] = [
            {'booking_id': {'$regex': search, '$options': 'i'}},
            {'special_requests': {'$regex': search, '$options': 'i'}}
        ]

    bookings = list(db.bookings.find(query).sort('created_at', -1))
    for b in bookings:
        b['room'] = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
        b['guest'] = db.guests.find_one({'_id': to_oid(b.get('guest_id'))})
        b['invoice'] = db.invoices.find_one({'booking_id': b['_id']})

    return render_template('bookings/list.html',
                           bookings=bookings,
                           statuses=BOOKING_STATUSES,
                           selected_status=status,
                           search=search)


@bookings_bp.route('/search')
def search_rooms():
    """Search available rooms by check-in date, check-out date, and guests count."""
    db = get_db()
    check_in_str = request.args.get('check_in', '')
    check_out_str = request.args.get('check_out', '')
    guests_count = request.args.get('guests', '1')
    room_type = request.args.get('type', '')

    available_rooms = []
    nights = 1

    if check_in_str and check_out_str:
        cin = parse_date(check_in_str)
        cout = parse_date(check_out_str)

        if cin and cout and cout > cin:
            nights = calculate_nights(cin, cout)
            # Find all rooms matching capacity and type
            room_query = {'status': {'$ne': 'Maintenance'}}
            try:
                g_num = int(guests_count)
                room_query['capacity'] = {'$gte': g_num}
            except ValueError:
                pass

            if room_type:
                room_query['type'] = room_type

            candidate_rooms = list(db.rooms.find(room_query))
            for r in candidate_rooms:
                if is_room_available(r['_id'], cin, cout):
                    r['total_estimate'] = r['price_per_night'] * nights
                    available_rooms.append(r)
        else:
            flash('Check-out date must be after check-in date.', 'warning')
    else:
        # Default: show all available rooms for tomorrow/today
        available_rooms = list(db.rooms.find({'status': 'Available'}))

    room_types = ['Single', 'Double', 'Deluxe', 'Suite']
    return render_template('bookings/search.html',
                           rooms=available_rooms,
                           check_in=check_in_str,
                           check_out=check_out_str,
                           guests=guests_count,
                           room_types=room_types,
                           selected_type=room_type,
                           nights=nights)


@bookings_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_booking():
    db = get_db()

    if request.method == 'POST':
        room_id = request.form.get('room_id')
        check_in_str = request.form.get('check_in')
        check_out_str = request.form.get('check_out')
        guests_count = int(request.form.get('guests_count', 1))
        special_requests = request.form.get('special_requests', '').strip()
        discount = float(request.form.get('discount', 0))

        # Determine guest_id
        if current_user.is_guest:
            guest_doc = db.guests.find_one({'email': current_user.email})
            if not guest_doc:
                flash('Guest profile not found. Please contact support.', 'danger')
                return redirect(url_for('dashboard.guest'))
            guest_id = guest_doc['_id']
        else:
            guest_id_str = request.form.get('guest_id')
            if not guest_id_str:
                flash('Please select a guest for this booking.', 'warning')
                return redirect(url_for('bookings.create_booking'))
            guest_id = to_oid(guest_id_str)

        # Dates validation
        cin = parse_date(check_in_str)
        cout = parse_date(check_out_str)
        if not cin or not cout or cout <= cin:
            flash('Invalid dates. Check-out must be after check-in.', 'danger')
            return redirect(url_for('bookings.create_booking', room_id=room_id))

        room = db.rooms.find_one({'_id': to_oid(room_id)})
        if not room:
            flash('Selected room does not exist.', 'danger')
            return redirect(url_for('bookings.create_booking'))

        # Check availability (no overlap!)
        if not is_room_available(room_id, cin, cout):
            flash(f'Room {room["room_number"]} is already booked for these dates. Please choose different dates or another room.', 'danger')
            return redirect(url_for('bookings.search_rooms', check_in=check_in_str, check_out=check_out_str))

        nights = calculate_nights(cin, cout)
        price_per_night = float(room.get('price_per_night', 0))
        total_room_amount = nights * price_per_night

        booking_doc = {
            'booking_id': generate_booking_id(),
            'room_id': room['_id'],
            'guest_id': guest_id,
            'check_in': cin,
            'check_out': cout,
            'nights': nights,
            'price_per_night': price_per_night,
            'total_room_amount': total_room_amount,
            'guests_count': guests_count,
            'special_requests': special_requests,
            'discount': discount,
            'services': [],
            'status': 'Confirmed',
            'created_by': current_user.email,
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        b_res = db.bookings.insert_one(booking_doc)
        booking_id = b_res.inserted_id

        # Generate corresponding invoice
        sync_invoice(booking_id)

        # Add to guest stay history
        db.guests.update_one({'_id': guest_id}, {'$push': {'stay_history': booking_id}})

        flash(f'Booking {booking_doc["booking_id"]} confirmed successfully for Room {room["room_number"]}!', 'success')
        return redirect(url_for('bookings.detail_booking', booking_id=str(booking_id)))

    # GET request
    preselected_room_id = request.args.get('room_id')
    preselected_check_in = request.args.get('check_in', date.today().strftime('%Y-%m-%d'))
    preselected_check_out = request.args.get('check_out', (date.today() + timedelta(days=1)).strftime('%Y-%m-%d'))

    rooms = list(db.rooms.find({'status': {'$ne': 'Maintenance'}}).sort('room_number', 1))
    guests = list(db.guests.find().sort('name', 1)) if not current_user.is_guest else []

    return render_template('bookings/create.html',
                           rooms=rooms,
                           guests=guests,
                           selected_room_id=preselected_room_id,
                           check_in=preselected_check_in,
                           check_out=preselected_check_out)


@bookings_bp.route('/<booking_id>')
@login_required
def detail_booking(booking_id):
    db = get_db()
    b_oid = to_oid(booking_id)
    booking = db.bookings.find_one({'_id': b_oid})

    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('bookings.list_bookings'))

    # Security check for guest
    if current_user.is_guest:
        guest_doc = db.guests.find_one({'email': current_user.email})
        if not guest_doc or booking.get('guest_id') != guest_doc['_id']:
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.guest'))

    room = db.rooms.find_one({'_id': to_oid(booking.get('room_id'))})
    guest = db.guests.find_one({'_id': to_oid(booking.get('guest_id'))})
    invoice = db.invoices.find_one({'booking_id': b_oid})
    available_services = list(db.services.find({'is_active': True}))
    review = db.reviews.find_one({'booking_id': b_oid})

    return render_template('bookings/detail.html',
                           booking=booking,
                           room=room,
                           guest=guest,
                           invoice=invoice,
                           services=available_services,
                           review=review)


@bookings_bp.route('/<booking_id>/checkin', methods=['POST'])
@role_required(['admin', 'receptionist'])
def check_in(booking_id):
    db = get_db()
    b_oid = to_oid(booking_id)
    booking = db.bookings.find_one({'_id': b_oid})

    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('bookings.list_bookings'))

    if booking['status'] != 'Confirmed':
        flash(f'Cannot check in: Booking status is {booking["status"]}.', 'warning')
        return redirect(url_for('bookings.detail_booking', booking_id=booking_id))

    # Update booking status
    db.bookings.update_one({'_id': b_oid}, {'$set': {
        'status': 'Checked-in',
        'actual_check_in': datetime.now(),
        'updated_at': datetime.now()
    }})

    # Update room status to Occupied
    db.rooms.update_one({'_id': to_oid(booking['room_id'])}, {'$set': {
        'status': 'Occupied',
        'updated_at': datetime.now()
    }})

    flash(f'Guest checked in successfully! Room marked as Occupied.', 'success')
    return redirect(url_for('bookings.detail_booking', booking_id=booking_id))


@bookings_bp.route('/<booking_id>/checkout', methods=['POST'])
@role_required(['admin', 'receptionist'])
def check_out(booking_id):
    db = get_db()
    b_oid = to_oid(booking_id)
    booking = db.bookings.find_one({'_id': b_oid})

    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('bookings.list_bookings'))

    if booking['status'] != 'Checked-in':
        flash(f'Cannot check out: Booking status is {booking["status"]}.', 'warning')
        return redirect(url_for('bookings.detail_booking', booking_id=booking_id))

    # Update booking status
    db.bookings.update_one({'_id': b_oid}, {'$set': {
        'status': 'Checked-out',
        'actual_check_out': datetime.now(),
        'updated_at': datetime.now()
    }})

    # Update room status to Cleaning
    room_id = to_oid(booking['room_id'])
    db.rooms.update_one({'_id': room_id}, {'$set': {
        'status': 'Cleaning',
        'updated_at': datetime.now()
    }})

    # Auto-create housekeeping task
    room = db.rooms.find_one({'_id': room_id})
    room_num = room['room_number'] if room else 'Unknown'

    task_doc = {
        'room_id': room_id,
        'room_number': room_num,
        'task_type': 'Post Check-out Cleaning',
        'priority': 'High',
        'assigned_to': None,
        'assigned_staff_name': 'Unassigned',
        'status': 'Pending',
        'notes': f'Auto-created after checkout for booking {booking.get("booking_id")}. Sanitize, change linens, restock toiletries.',
        'created_at': datetime.now(),
        'updated_at': datetime.now()
    }
    db.housekeeping_tasks.insert_one(task_doc)

    # Sync invoice
    sync_invoice(b_oid)

    flash(f'Guest checked out successfully! Room {room_num} marked for Cleaning. Housekeeping task dispatched.', 'success')
    return redirect(url_for('billing.view_invoice', booking_id=booking_id))


@bookings_bp.route('/<booking_id>/cancel', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    db = get_db()
    b_oid = to_oid(booking_id)
    booking = db.bookings.find_one({'_id': b_oid})

    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('bookings.list_bookings'))

    # Security check for guest
    if current_user.is_guest:
        guest_doc = db.guests.find_one({'email': current_user.email})
        if not guest_doc or booking.get('guest_id') != guest_doc['_id']:
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.guest'))

    if booking['status'] in ['Checked-in', 'Checked-out']:
        flash('Cannot cancel a booking that is currently checked-in or already checked-out.', 'danger')
        return redirect(url_for('bookings.detail_booking', booking_id=booking_id))

    db.bookings.update_one({'_id': b_oid}, {'$set': {
        'status': 'Cancelled',
        'cancelled_at': datetime.now(),
        'cancelled_by': current_user.email,
        'updated_at': datetime.now()
    }})

    # If room was marked occupied/reserved, ensure it's available
    room = db.rooms.find_one({'_id': to_oid(booking['room_id'])})
    if room and room.get('status') == 'Occupied':
        db.rooms.update_one({'_id': room['_id']}, {'$set': {'status': 'Available'}})

    flash(f'Booking {booking.get("booking_id")} has been cancelled.', 'info')
    return redirect(url_for('bookings.detail_booking', booking_id=booking_id))


@bookings_bp.route('/<booking_id>/add-service', methods=['POST'])
@role_required(['admin', 'receptionist'])
def add_service(booking_id):
    """Add extra service (Food, Laundry, Spa, etc.) to an active booking."""
    db = get_db()
    b_oid = to_oid(booking_id)
    booking = db.bookings.find_one({'_id': b_oid})

    if not booking:
        flash('Booking not found.', 'danger')
        return redirect(url_for('bookings.list_bookings'))

    service_id = request.form.get('service_id')
    service_doc = db.services.find_one({'_id': to_oid(service_id)})

    if not service_doc:
        flash('Service not found.', 'danger')
        return redirect(url_for('bookings.detail_booking', booking_id=booking_id))

    try:
        qty = int(request.form.get('quantity', 1))
        if qty < 1:
            qty = 1
    except ValueError:
        qty = 1

    unit_price = float(service_doc.get('price', 0))
    total_price = round(unit_price * qty, 2)

    service_item = {
        'service_id': service_doc['_id'],
        'name': service_doc.get('name'),
        'category': service_doc.get('category'),
        'price': unit_price,
        'quantity': qty,
        'total': total_price,
        'added_at': datetime.now(),
        'added_by': current_user.name
    }

    db.bookings.update_one({'_id': b_oid}, {
        '$push': {'services': service_item},
        '$set': {'updated_at': datetime.now()}
    })

    # Recalculate invoice
    sync_invoice(b_oid)

    flash(f'Added {qty}x {service_doc["name"]} (${total_price:.2f}) to booking.', 'success')
    return redirect(url_for('bookings.detail_booking', booking_id=booking_id))
