from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import current_user, login_required
from db import get_db
from auth_helpers import role_required
from utils import to_oid

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')

@dashboard_bp.route('/')
@login_required
def index():
    if current_user.role == 'admin':
        return redirect(url_for('dashboard.admin'))
    elif current_user.role == 'receptionist':
        return redirect(url_for('dashboard.receptionist'))
    else:
        return redirect(url_for('dashboard.guest'))


@dashboard_bp.route('/admin')
@role_required(['admin'])
def admin():
    db = get_db()
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())

    # Room metrics
    total_rooms = db.rooms.count_documents({})
    available_rooms = db.rooms.count_documents({'status': 'Available'})
    occupied_rooms = db.rooms.count_documents({'status': 'Occupied'})
    cleaning_rooms = db.rooms.count_documents({'status': 'Cleaning'})
    maintenance_rooms = db.rooms.count_documents({'status': 'Maintenance'})

    occupancy_rate = round((occupied_rooms / total_rooms * 100), 1) if total_rooms > 0 else 0

    # Today's check-ins & check-outs
    today_checkins = db.bookings.count_documents({
        'check_in': {'$gte': today_start, '$lte': today_end},
        'status': {'$in': ['Confirmed', 'Checked-in']}
    })
    today_checkouts = db.bookings.count_documents({
        'check_out': {'$gte': today_start, '$lte': today_end},
        'status': {'$in': ['Checked-in', 'Checked-out']}
    })

    # Revenue calculation
    invoices = list(db.invoices.find({'payment_status': 'Paid'}))
    total_revenue = sum(inv.get('final_total', 0) for inv in invoices)

    # Current month revenue
    first_of_month = datetime(date.today().year, date.today().month, 1)
    monthly_invoices = list(db.invoices.find({
        'payment_status': 'Paid',
        'created_at': {'$gte': first_of_month}
    }))
    monthly_revenue = sum(inv.get('final_total', 0) for inv in monthly_invoices)

    # Reviews average
    reviews = list(db.reviews.find({}))
    avg_rating = round(sum(r.get('rating', 0) for r in reviews) / len(reviews), 1) if reviews else 0.0

    # Pending housekeeping tasks
    pending_tasks = db.housekeeping_tasks.count_documents({'status': {'$ne': 'Done'}})

    # Recent bookings
    recent_bookings = list(db.bookings.find().sort('created_at', -1).limit(6))
    for b in recent_bookings:
        room = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
        guest = db.guests.find_one({'_id': to_oid(b.get('guest_id'))})
        b['room'] = room
        b['guest'] = guest

    # Chart 1: Rooms by type & status
    room_types = ['Single', 'Double', 'Deluxe', 'Suite']
    type_counts = []
    for rt in room_types:
        type_counts.append(db.rooms.count_documents({'type': rt}))

    # Chart 2: Revenue for past 6 months
    month_labels = []
    month_data = []
    now = datetime.now()
    for i in range(5, -1, -1):
        # calculate month
        year = now.year
        month = now.month - i
        while month <= 0:
            month += 12
            year -= 1
        m_start = datetime(year, month, 1)
        if month == 12:
            m_end = datetime(year + 1, 1, 1)
        else:
            m_end = datetime(year, month + 1, 1)

        m_invs = db.invoices.find({
            'payment_status': 'Paid',
            'created_at': {'$gte': m_start, '$lt': m_end}
        })
        m_rev = sum(inv.get('final_total', 0) for inv in m_invs)
        month_labels.append(m_start.strftime('%b %Y'))
        month_data.append(round(m_rev, 2))

    stats = {
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'occupied_rooms': occupied_rooms,
        'cleaning_rooms': cleaning_rooms,
        'maintenance_rooms': maintenance_rooms,
        'occupancy_rate': occupancy_rate,
        'today_checkins': today_checkins,
        'today_checkouts': today_checkouts,
        'total_revenue': total_revenue,
        'monthly_revenue': monthly_revenue,
        'avg_rating': avg_rating,
        'review_count': len(reviews),
        'pending_tasks': pending_tasks,
        'recent_bookings': recent_bookings,
        'chart_types': room_types,
        'chart_counts': type_counts,
        'month_labels': month_labels,
        'month_data': month_data
    }

    return render_template('dashboard/admin.html', stats=stats)


@dashboard_bp.route('/receptionist')
@role_required(['admin', 'receptionist'])
def receptionist():
    db = get_db()
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())

    # Today's arrivals (Confirmed bookings with check_in <= today_end)
    arrivals = list(db.bookings.find({
        'check_in': {'$gte': today_start, '$lte': today_end},
        'status': 'Confirmed'
    }))
    for b in arrivals:
        b['room'] = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
        b['guest'] = db.guests.find_one({'_id': to_oid(b.get('guest_id'))})

    # Today's departures (Checked-in bookings with check_out <= today_end)
    departures = list(db.bookings.find({
        'check_out': {'$gte': today_start, '$lte': today_end},
        'status': 'Checked-in'
    }))
    for b in departures:
        b['room'] = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
        b['guest'] = db.guests.find_one({'_id': to_oid(b.get('guest_id'))})

    # Active Stays (Checked-in)
    active_stays = list(db.bookings.find({'status': 'Checked-in'}))
    for b in active_stays:
        b['room'] = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
        b['guest'] = db.guests.find_one({'_id': to_oid(b.get('guest_id'))})

    # Pending Payments
    pending_invoices = list(db.invoices.find({'payment_status': 'Pending'}))
    for inv in pending_invoices:
        inv['booking'] = db.bookings.find_one({'_id': to_oid(inv.get('booking_id'))})
        inv['guest'] = db.guests.find_one({'_id': to_oid(inv.get('guest_id'))})

    # Room summary
    room_status = {
        'available': db.rooms.count_documents({'status': 'Available'}),
        'occupied': db.rooms.count_documents({'status': 'Occupied'}),
        'cleaning': db.rooms.count_documents({'status': 'Cleaning'}),
        'maintenance': db.rooms.count_documents({'status': 'Maintenance'}),
    }

    return render_template('dashboard/receptionist.html',
                           arrivals=arrivals,
                           departures=departures,
                           active_stays=active_stays,
                           pending_invoices=pending_invoices,
                           room_status=room_status)


@dashboard_bp.route('/guest')
@role_required(['guest', 'admin', 'receptionist'])
def guest():
    db = get_db()
    # Find guest record for current user
    guest_doc = None
    if current_user.guest_id:
        guest_doc = db.guests.find_one({'_id': to_oid(current_user.guest_id)})
    if not guest_doc:
        guest_doc = db.guests.find_one({'email': current_user.email})

    guest_id = guest_doc['_id'] if guest_doc else None

    bookings = []
    invoices = []
    if guest_id:
        bookings = list(db.bookings.find({'guest_id': guest_id}).sort('check_in', -1))
        for b in bookings:
            b['room'] = db.rooms.find_one({'_id': to_oid(b.get('room_id'))})
            b['invoice'] = db.invoices.find_one({'booking_id': b['_id']})
            b['has_reviewed'] = db.reviews.find_one({'booking_id': b['_id']}) is not None

        invoices = list(db.invoices.find({'guest_id': guest_id}).sort('created_at', -1))

    # Room types showcase for quick booking
    available_rooms = list(db.rooms.find({'status': 'Available'}).limit(4))

    return render_template('dashboard/guest.html',
                           guest=guest_doc,
                           bookings=bookings,
                           invoices=invoices,
                           featured_rooms=available_rooms)


@dashboard_bp.route('/settings', methods=['GET', 'POST'])
@role_required(['admin'])
def settings():
    db = get_db()
    current_settings = db.settings.find_one({}) or {}

    if request.method == 'POST':
        updated_data = {
            'hotel_name': request.form.get('hotel_name', 'Grand Azure Hotel & Suites').strip(),
            'tagline': request.form.get('tagline', 'Luxury, Comfort, & Timeless Elegance').strip(),
            'hero_badge': request.form.get('hero_badge', '★ Five-Star Luxury Experience ★').strip(),
            'hero_title': request.form.get('hero_title', 'Welcome to Grand Azure').strip(),
            'hero_description': request.form.get('hero_description', '').strip(),
            'phone': request.form.get('phone', '+1 (800) 555-AZURE').strip(),
            'email': request.form.get('email', 'info@grandazurehotel.com').strip(),
            'address': request.form.get('address', '742 Evergreen Terrace, Luxury Boulevard').strip(),
            'updated_at': datetime.now()
        }

        db.settings.update_one({}, {'$set': updated_data}, upsert=True)
        flash('Hotel settings updated successfully in database!', 'success')
        return redirect(url_for('dashboard.settings'))

    return render_template('dashboard/settings.html', settings=current_settings)
