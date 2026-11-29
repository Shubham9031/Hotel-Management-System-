from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from db import get_db
from auth_helpers import role_required
from utils import to_oid

billing_bp = Blueprint('billing', __name__, url_prefix='/billing')

PAYMENT_MODES = ['Cash', 'Credit Card', 'Debit Card', 'UPI', 'Net Banking']

@billing_bp.route('/')
@login_required
def list_invoices():
    db = get_db()
    status = request.args.get('status', '').strip()
    search = request.args.get('search', '').strip()

    query = {}
    if current_user.is_guest:
        guest_doc = db.guests.find_one({'email': current_user.email})
        if guest_doc:
            query['guest_id'] = guest_doc['_id']
        else:
            query['guest_id'] = to_oid(current_user.guest_id)

    if status in ['Pending', 'Paid']:
        query['payment_status'] = status

    if search:
        query['$or'] = [
            {'invoice_number': {'$regex': search, '$options': 'i'}},
            {'booking_ref': {'$regex': search, '$options': 'i'}}
        ]

    invoices = list(db.invoices.find(query).sort('created_at', -1))
    for inv in invoices:
        inv['guest'] = db.guests.find_one({'_id': to_oid(inv.get('guest_id'))})
        inv['booking'] = db.bookings.find_one({'_id': to_oid(inv.get('booking_id'))})

    # Stats
    total_paid = sum(inv.get('final_total', 0) for inv in invoices if inv.get('payment_status') == 'Paid')
    total_pending = sum(inv.get('final_total', 0) for inv in invoices if inv.get('payment_status') == 'Pending')

    return render_template('billing/list.html',
                           invoices=invoices,
                           selected_status=status,
                           search=search,
                           total_paid=total_paid,
                           total_pending=total_pending)


@billing_bp.route('/<invoice_id>')
@login_required
def view_invoice_by_id(invoice_id):
    db = get_db()
    oid = to_oid(invoice_id)
    invoice = db.invoices.find_one({'_id': oid})

    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('billing.list_invoices'))

    booking = db.bookings.find_one({'_id': to_oid(invoice.get('booking_id'))})
    guest = db.guests.find_one({'_id': to_oid(invoice.get('guest_id'))})
    room = db.rooms.find_one({'_id': to_oid(booking.get('room_id'))}) if booking else None

    # Guest check
    if current_user.is_guest:
        guest_doc = db.guests.find_one({'email': current_user.email})
        if not guest_doc or invoice.get('guest_id') != guest_doc['_id']:
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.guest'))

    return render_template('billing/invoice.html',
                           invoice=invoice,
                           booking=booking,
                           guest=guest,
                           room=room,
                           payment_modes=PAYMENT_MODES)


@billing_bp.route('/booking/<booking_id>')
@login_required
def view_invoice(booking_id):
    """Direct route to view invoice for a given booking ID."""
    db = get_db()
    b_oid = to_oid(booking_id)
    invoice = db.invoices.find_one({'booking_id': b_oid})

    if not invoice:
        from routes.bookings import sync_invoice
        sync_invoice(b_oid)
        invoice = db.invoices.find_one({'booking_id': b_oid})

    if not invoice:
        flash('Invoice could not be located or generated.', 'danger')
        return redirect(url_for('bookings.detail_booking', booking_id=booking_id))

    return redirect(url_for('billing.view_invoice_by_id', invoice_id=str(invoice['_id'])))


@billing_bp.route('/<invoice_id>/print')
@login_required
def print_invoice(invoice_id):
    db = get_db()
    oid = to_oid(invoice_id)
    invoice = db.invoices.find_one({'_id': oid})

    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('billing.list_invoices'))

    booking = db.bookings.find_one({'_id': to_oid(invoice.get('booking_id'))})
    guest = db.guests.find_one({'_id': to_oid(invoice.get('guest_id'))})
    room = db.rooms.find_one({'_id': to_oid(booking.get('room_id'))}) if booking else None

    # Guest check
    if current_user.is_guest:
        guest_doc = db.guests.find_one({'email': current_user.email})
        if not guest_doc or invoice.get('guest_id') != guest_doc['_id']:
            flash('Access denied.', 'danger')
            return redirect(url_for('dashboard.guest'))

    return render_template('billing/print.html',
                           invoice=invoice,
                           booking=booking,
                           guest=guest,
                           room=room)


@billing_bp.route('/<invoice_id>/pay', methods=['POST'])
@role_required(['admin', 'receptionist'])
def process_payment(invoice_id):
    db = get_db()
    oid = to_oid(invoice_id)
    invoice = db.invoices.find_one({'_id': oid})

    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('billing.list_invoices'))

    payment_mode = request.form.get('payment_mode', 'Credit Card')
    notes = request.form.get('notes', '').strip()

    db.invoices.update_one({'_id': oid}, {'$set': {
        'payment_status': 'Paid',
        'payment_mode': payment_mode,
        'paid_at': datetime.now(),
        'received_by': current_user.name,
        'payment_notes': notes,
        'updated_at': datetime.now()
    }})

    flash(f'Payment of ${invoice.get("final_total", 0):,.2f} recorded via {payment_mode}.', 'success')
    return redirect(url_for('billing.view_invoice_by_id', invoice_id=invoice_id))
