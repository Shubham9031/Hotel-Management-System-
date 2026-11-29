from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from db import get_db
from auth_helpers import User
from utils import to_oid

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_by_role(current_user.role)

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        if not email or not password:
            flash('Please enter both email and password.', 'warning')
            return render_template('auth/login.html', email=email)

        db = get_db()
        user_doc = db.users.find_one({'email': email})

        if not user_doc or not check_password_hash(user_doc.get('password', ''), password):
            flash('Invalid email or password. Please try again.', 'danger')
            return render_template('auth/login.html', email=email)

        user = User(user_doc)
        login_user(user, remember=remember)
        flash(f'Welcome back, {user.name}!', 'success')

        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)

        return redirect_by_role(user.role)

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_by_role(current_user.role)

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        id_proof_type = request.form.get('id_proof_type', 'Passport')
        id_proof_number = request.form.get('id_proof_number', '').strip()

        # Validation
        if not name or not email or not password:
            flash('Name, email, and password are required.', 'warning')
            return render_template('auth/register.html', form_data=request.form)

        if password != confirm_password:
            flash('Passwords do not match.', 'warning')
            return render_template('auth/register.html', form_data=request.form)

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'warning')
            return render_template('auth/register.html', form_data=request.form)

        db = get_db()
        if db.users.find_one({'email': email}):
            flash('An account with this email address already exists. Please log in.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        # Create Guest profile first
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
        guest_res = db.guests.insert_one(guest_doc)

        # Create User account
        user_doc = {
            'name': name,
            'email': email,
            'password': generate_password_hash(password),
            'role': 'guest',
            'guest_id': guest_res.inserted_id,
            'phone': phone,
            'created_at': datetime.now()
        }
        db.users.insert_one(user_doc)

        # Auto-login after successful registration
        user = User(user_doc)
        login_user(user)
        flash('Account created successfully! Welcome to Grand Azure Hotel.', 'success')
        return redirect(url_for('dashboard.guest'))

    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


def redirect_by_role(role):
    if role == 'admin':
        return redirect(url_for('dashboard.admin'))
    elif role == 'receptionist':
        return redirect(url_for('dashboard.receptionist'))
    else:
        return redirect(url_for('dashboard.guest'))
