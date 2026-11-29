from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from db import get_db
from auth_helpers import role_required
from utils import to_oid

guests_bp = Blueprint('guests', __name__, url_prefix='/guests')

ID_PROOF_TYPES = ['Passport', 'Driver License', 'National ID', 'Voter ID', 'Aadhaar Card']

@guests_bp.route('/')
@role_required(['admin', 'receptionist'])
def list_guests():
    db = get_db()
    search = request.args.get('search', '').strip()

    query = {}
    if search:
        query['$or'] = [
            {'name': {'$regex': search, '$options': 'i'}},
            {'email': {'$regex': search, '$options': 'i'}},
            {'phone': {'$regex': search, '$options': 'i'}},
            {'id_proof_number': {'$regex': search, '$options': 'i'}}
        ]

    guests = list(db.guests.find(query).sort('created_at', -1))
    for g in guests:
        # count completed stays
        g['booking_count'] = db.bookings.count_documents({'guest_id': g['_id']})

    return render_template('guests/list.html', guests=guests, search=search)


@guests_bp.route('/add', methods=['GET', 'POST'])
@role_required(['admin', 'receptionist'])
def add_guest():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        id_proof_type = request.form.get('id_proof_type', 'Passport')
        id_proof_number = request.form.get('id_proof_number', '').strip()

        if not name or not phone:
            flash('Guest name and phone number are required.', 'warning')
            return render_template('guests/form.html', action='add', id_proof_types=ID_PROOF_TYPES)

        db = get_db()
        # Optional check if email exists in guests
        if email and db.guests.find_one({'email': email}):
            flash(f'A guest with email {email} already exists.', 'warning')

        guest_doc = {
            'name': name,
            'email': email,
            'phone': phone,
            'address': address,
            'id_proof_type': id_proof_type,
            'id_proof_number': id_proof_number,
            'stay_history': [],
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        res = db.guests.insert_one(guest_doc)
        flash(f'Guest {name} registered successfully.', 'success')
        return redirect(url_for('guests.detail_guest', guest_id=str(res.inserted_id)))

    return render_template('guests/form.html', action='add', id_proof_types=ID_PROOF_TYPES)


@guests_bp.route('/<guest_id>')
@login_required
def detail_guest(guest_id):
    db = get_db()
    oid = to_oid(guest_id)
    guest = db.guests.find_one({'_id': oid})

    # Allow guest to view only their own profile unless admin/receptionist
    if current_user.is_guest:
        if not current_user.guest_id or str(current_user.guest_id) != str(guest_id):
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.guest'))

    if not guest:
        flash('Guest profile not found.', 'danger')
        return redirect(url_for('guests.list_guests'))

    bookings = list(db.bookings.find({'guest_id': oid}).sort('check_in', -1))
    for b in bookings:
        b['room'] = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
        b['invoice'] = db.invoices.find_one({'booking_id': b['_id']})

    invoices = list(db.invoices.find({'guest_id': oid}).sort('created_at', -1))
    total_spent = sum(inv.get('final_total', 0) for inv in invoices if inv.get('payment_status') == 'Paid')

    return render_template('guests/detail.html',
                           guest=guest,
                           bookings=bookings,
                           invoices=invoices,
                           total_spent=total_spent)


@guests_bp.route('/<guest_id>/edit', methods=['GET', 'POST'])
@role_required(['admin', 'receptionist'])
def edit_guest(guest_id):
    db = get_db()
    oid = to_oid(guest_id)
    guest = db.guests.find_one({'_id': oid})
    if not guest:
        flash('Guest profile not found.', 'danger')
        return redirect(url_for('guests.list_guests'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        id_proof_type = request.form.get('id_proof_type')
        id_proof_number = request.form.get('id_proof_number', '').strip()

        if not name or not phone:
            flash('Name and phone are required.', 'warning')
            return render_template('guests/form.html', action='edit', guest=guest, id_proof_types=ID_PROOF_TYPES)

        db.guests.update_one({'_id': oid}, {'$set': {
            'name': name,
            'email': email,
            'phone': phone,
            'address': address,
            'id_proof_type': id_proof_type,
            'id_proof_number': id_proof_number,
            'updated_at': datetime.now()
        }})

        # Also update linked user doc name/phone if exists
        db.users.update_one({'guest_id': oid}, {'$set': {'name': name, 'phone': phone}})

        flash(f'Guest {name} profile updated successfully.', 'success')
        return redirect(url_for('guests.detail_guest', guest_id=guest_id))

    return render_template('guests/form.html', action='edit', guest=guest, id_proof_types=ID_PROOF_TYPES)


@guests_bp.route('/<guest_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_guest(guest_id):
    db = get_db()
    oid = to_oid(guest_id)
    guest = db.guests.find_one({'_id': oid})
    if not guest:
        flash('Guest profile not found.', 'danger')
        return redirect(url_for('guests.list_guests'))

    # Check for active bookings
    active = db.bookings.find_one({'guest_id': oid, 'status': {'$in': ['Confirmed', 'Checked-in']}})
    if active:
        flash(f'Cannot delete {guest["name"]} because they have an active booking.', 'danger')
        return redirect(url_for('guests.detail_guest', guest_id=guest_id))

    db.guests.delete_one({'_id': oid})
    db.users.delete_one({'guest_id': oid})
    flash(f'Guest {guest["name"]} and account removed.', 'success')
    return redirect(url_for('guests.list_guests'))
