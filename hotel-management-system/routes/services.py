from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from db import get_db
from auth_helpers import role_required
from utils import to_oid

services_bp = Blueprint('services', __name__, url_prefix='/services')

SERVICE_CATEGORIES = ['Food & Dining', 'Laundry & Dry Cleaning', 'Spa & Wellness', 'Room Service', 'Transportation', 'Entertainment']

@services_bp.route('/')
@login_required
def list_services():
    db = get_db()
    category = request.args.get('category', '').strip()
    search = request.args.get('search', '').strip()

    query = {}
    if category and category in SERVICE_CATEGORIES:
        query['category'] = category
    if search:
        query['$or'] = [
            {'name': {'$regex': search, '$options': 'i'}},
            {'description': {'$regex': search, '$options': 'i'}}
        ]

    services = list(db.services.find(query).sort('name', 1))

    return render_template('services/list.html',
                           services=services,
                           categories=SERVICE_CATEGORIES,
                           selected_category=category,
                           search=search)


@services_bp.route('/add', methods=['POST'])
@role_required(['admin'])
def add_service():
    name = request.form.get('name', '').strip()
    category = request.form.get('category', 'Room Service')
    price = request.form.get('price', '0')
    description = request.form.get('description', '').strip()

    if not name or not price:
        flash('Service name and price are required.', 'warning')
        return redirect(url_for('services.list_services'))

    try:
        p = float(price)
    except ValueError:
        flash('Price must be a valid number.', 'warning')
        return redirect(url_for('services.list_services'))

    service_doc = {
        'name': name,
        'category': category,
        'price': p,
        'description': description,
        'is_active': True,
        'created_at': datetime.now(),
        'updated_at': datetime.now()
    }

    db = get_db()
    db.services.insert_one(service_doc)
    flash(f'Service "{name}" added successfully.', 'success')
    return redirect(url_for('services.list_services'))


@services_bp.route('/<service_id>/edit', methods=['POST'])
@role_required(['admin'])
def edit_service(service_id):
    db = get_db()
    oid = to_oid(service_id)
    service = db.services.find_one({'_id': oid})

    if not service:
        flash('Service not found.', 'danger')
        return redirect(url_for('services.list_services'))

    name = request.form.get('name', '').strip()
    category = request.form.get('category')
    price = request.form.get('price')
    description = request.form.get('description', '').strip()
    is_active = bool(request.form.get('is_active'))

    try:
        p = float(price)
    except (ValueError, TypeError):
        p = service.get('price', 0.0)

    db.services.update_one({'_id': oid}, {'$set': {
        'name': name,
        'category': category,
        'price': p,
        'description': description,
        'is_active': is_active,
        'updated_at': datetime.now()
    }})

    flash(f'Service "{name}" updated.', 'success')
    return redirect(url_for('services.list_services'))


@services_bp.route('/<service_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_service(service_id):
    db = get_db()
    oid = to_oid(service_id)
    db.services.delete_one({'_id': oid})
    flash('Service deleted successfully.', 'info')
    return redirect(url_for('services.list_services'))
