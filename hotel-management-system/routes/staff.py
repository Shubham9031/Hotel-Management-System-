from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from db import get_db
from auth_helpers import role_required
from utils import to_oid

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')

DESIGNATIONS = ['Manager', 'Receptionist', 'Housekeeping', 'Chef', 'Security', 'Maintenance', 'Concierge']
SHIFTS = ['Morning (7 AM - 3 PM)', 'Evening (3 PM - 11 PM)', 'Night (11 PM - 7 AM)', 'General (9 AM - 6 PM)']

@staff_bp.route('/')
@role_required(['admin'])
def list_staff():
    db = get_db()
    search = request.args.get('search', '').strip()
    designation = request.args.get('designation', '').strip()

    query = {}
    if designation and designation in DESIGNATIONS:
        query['designation'] = designation
    if search:
        query['$or'] = [
            {'name': {'$regex': search, '$options': 'i'}},
            {'email': {'$regex': search, '$options': 'i'}},
            {'phone': {'$regex': search, '$options': 'i'}}
        ]

    staff_list = list(db.staff.find(query).sort('name', 1))

    # Designation stats
    stats = {}
    for d in DESIGNATIONS:
        stats[d] = db.staff.count_documents({'designation': d})

    return render_template('staff/list.html',
                           staff_list=staff_list,
                           designations=DESIGNATIONS,
                           selected_designation=designation,
                           search=search,
                           stats=stats)


@staff_bp.route('/add', methods=['GET', 'POST'])
@role_required(['admin'])
def add_staff():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        designation = request.form.get('designation', 'Housekeeping')
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip().lower()
        shift = request.form.get('shift', 'Morning (7 AM - 3 PM)')
        salary = request.form.get('salary', '0')
        address = request.form.get('address', '').strip()

        if not name or not phone:
            flash('Staff name and phone number are required.', 'warning')
            return render_template('staff/form.html', action='add', designations=DESIGNATIONS, shifts=SHIFTS)

        try:
            sal = float(salary)
        except ValueError:
            sal = 0.0

        staff_doc = {
            'name': name,
            'designation': designation,
            'phone': phone,
            'email': email,
            'shift': shift,
            'salary': sal,
            'address': address,
            'is_active': True,
            'joining_date': datetime.now(),
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        db = get_db()
        db.staff.insert_one(staff_doc)
        flash(f'Staff member {name} added successfully as {designation}.', 'success')
        return redirect(url_for('staff.list_staff'))

    return render_template('staff/form.html', action='add', designations=DESIGNATIONS, shifts=SHIFTS)


@staff_bp.route('/<staff_id>/edit', methods=['GET', 'POST'])
@role_required(['admin'])
def edit_staff(staff_id):
    db = get_db()
    oid = to_oid(staff_id)
    member = db.staff.find_one({'_id': oid})

    if not member:
        flash('Staff member not found.', 'danger')
        return redirect(url_for('staff.list_staff'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        designation = request.form.get('designation')
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip().lower()
        shift = request.form.get('shift')
        salary = request.form.get('salary', '0')
        address = request.form.get('address', '').strip()
        is_active = bool(request.form.get('is_active'))

        try:
            sal = float(salary)
        except ValueError:
            sal = member.get('salary', 0.0)

        db.staff.update_one({'_id': oid}, {'$set': {
            'name': name,
            'designation': designation,
            'phone': phone,
            'email': email,
            'shift': shift,
            'salary': sal,
            'address': address,
            'is_active': is_active,
            'updated_at': datetime.now()
        }})

        flash(f'Staff member {name} updated.', 'success')
        return redirect(url_for('staff.list_staff'))

    return render_template('staff/form.html', action='edit', staff=member, designations=DESIGNATIONS, shifts=SHIFTS)


@staff_bp.route('/<staff_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_staff(staff_id):
    db = get_db()
    oid = to_oid(staff_id)
    member = db.staff.find_one({'_id': oid})
    if member:
        db.staff.delete_one({'_id': oid})
        flash(f'Staff member {member["name"]} removed.', 'info')
    return redirect(url_for('staff.list_staff'))
