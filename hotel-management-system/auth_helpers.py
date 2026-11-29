from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import UserMixin, current_user, login_required
from bson.objectid import ObjectId

class User(UserMixin):
    def __init__(self, doc):
        self.doc = doc or {}
        self.id = str(doc.get('_id')) if doc and '_id' in doc else None
        self.email = doc.get('email', '') if doc else ''
        self.name = doc.get('name', '') if doc else ''
        self.role = doc.get('role', 'guest') if doc else 'guest'
        self.guest_id = str(doc.get('guest_id')) if doc and doc.get('guest_id') else None

    @property
    def is_admin(self):
        return self.role == 'admin'

    @property
    def is_receptionist(self):
        return self.role == 'receptionist'

    @property
    def is_guest(self):
        return self.role == 'guest'

    def has_role(self, *roles):
        return self.role in roles


def role_required(allowed_roles):
    """
    Decorator to protect routes by role.
    Allowed roles can be a string ('admin') or a list/tuple of strings (['admin', 'receptionist']).
    """
    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]

    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login', next=request.path))
            if current_user.role not in allowed_roles:
                flash(f"Access denied. This page requires {', '.join(allowed_roles)} privileges.", "danger")
                return redirect(url_for('dashboard.index'))
            return fn(*args, **kwargs)
        return wrapper
    return decorator
