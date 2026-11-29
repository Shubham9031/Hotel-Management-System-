from datetime import datetime, date, timedelta
from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from db import get_db
from utils import to_oid, format_currency

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/live/admin-stats')
@login_required
def admin_live_stats():
    """Real-time JSON endpoint for Admin Dashboard metrics."""
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403

    db = get_db()
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())

    total_rooms = db.rooms.count_documents({})
    available_rooms = db.rooms.count_documents({'status': 'Available'})
    occupied_rooms = db.rooms.count_documents({'status': 'Occupied'})
    cleaning_rooms = db.rooms.count_documents({'status': 'Cleaning'})
    maintenance_rooms = db.rooms.count_documents({'status': 'Maintenance'})

    occupancy_rate = round((occupied_rooms / total_rooms * 100), 1) if total_rooms > 0 else 0

    today_checkins = db.bookings.count_documents({
        'check_in': {'$gte': today_start, '$lte': today_end},
        'status': {'$in': ['Confirmed', 'Checked-in']}
    })
    today_checkouts = db.bookings.count_documents({
        'check_out': {'$gte': today_start, '$lte': today_end},
        'status': {'$in': ['Checked-in', 'Checked-out']}
    })

    # Total and monthly revenue
    paid_invoices = list(db.invoices.find({'payment_status': 'Paid'}))
    total_revenue = sum(inv.get('final_total', 0) for inv in paid_invoices)

    first_of_month = datetime(date.today().year, date.today().month, 1)
    monthly_invoices = [inv for inv in paid_invoices if inv.get('created_at') and inv.get('created_at') >= first_of_month]
    monthly_revenue = sum(inv.get('final_total', 0) for inv in monthly_invoices)

    # Reviews count and avg
    reviews = list(db.reviews.find({}))
    avg_rating = round(sum(r.get('rating', 0) for r in reviews) / len(reviews), 1) if reviews else 0.0

    pending_tasks = db.housekeeping_tasks.count_documents({'status': {'$ne': 'Done'}})

    # Room types counts for chart
    room_types = ['Single', 'Double', 'Deluxe', 'Suite']
    type_counts = [db.rooms.count_documents({'type': rt}) for rt in room_types]

    return jsonify({
        'timestamp': datetime.now().strftime('%H:%M:%S'),
        'total_rooms': total_rooms,
        'available_rooms': available_rooms,
        'occupied_rooms': occupied_rooms,
        'cleaning_rooms': cleaning_rooms,
        'maintenance_rooms': maintenance_rooms,
        'occupancy_rate': occupancy_rate,
        'today_checkins': today_checkins,
        'today_checkouts': today_checkouts,
        'total_revenue': total_revenue,
        'total_revenue_formatted': format_currency(total_revenue),
        'monthly_revenue': monthly_revenue,
        'monthly_revenue_formatted': format_currency(monthly_revenue),
        'avg_rating': avg_rating,
        'reviews_count': len(reviews),
        'pending_tasks': pending_tasks,
        'type_counts': type_counts
    })


@api_bp.route('/live/receptionist-stats')
@login_required
def receptionist_live_stats():
    """Real-time JSON endpoint for Front Desk metrics."""
    if current_user.role not in ['admin', 'receptionist']:
        return jsonify({'error': 'Unauthorized'}), 403

    db = get_db()
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())

    arrivals_count = db.bookings.count_documents({
        'check_in': {'$gte': today_start, '$lte': today_end},
        'status': 'Confirmed'
    })
    departures_count = db.bookings.count_documents({
        'check_out': {'$gte': today_start, '$lte': today_end},
        'status': 'Checked-in'
    })
    active_stays_count = db.bookings.count_documents({'status': 'Checked-in'})
    pending_invoices_count = db.invoices.count_documents({'payment_status': 'Pending'})

    room_status = {
        'available': db.rooms.count_documents({'status': 'Available'}),
        'occupied': db.rooms.count_documents({'status': 'Occupied'}),
        'cleaning': db.rooms.count_documents({'status': 'Cleaning'}),
        'maintenance': db.rooms.count_documents({'status': 'Maintenance'})
    }

    return jsonify({
        'timestamp': datetime.now().strftime('%H:%M:%S'),
        'arrivals_count': arrivals_count,
        'departures_count': departures_count,
        'active_stays_count': active_stays_count,
        'pending_invoices_count': pending_invoices_count,
        'room_status': room_status
    })


@api_bp.route('/live/quick-status', methods=['POST'])
@login_required
def quick_status_update():
    """Instantly update room status via AJAX without page reload."""
    if current_user.role not in ['admin', 'receptionist']:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403

    data = request.get_json() or {}
    room_id = data.get('room_id')
    new_status = data.get('status')

    if not room_id or new_status not in ['Available', 'Occupied', 'Cleaning', 'Maintenance']:
        return jsonify({'success': False, 'message': 'Invalid parameters'}), 400

    db = get_db()
    oid = to_oid(room_id)
    room = db.rooms.find_one({'_id': oid})
    if not room:
        return jsonify({'success': False, 'message': 'Room not found'}), 404

    # Prevent marking available if a guest is currently checked in
    if new_status == 'Available':
        active = db.bookings.find_one({'room_id': oid, 'status': 'Checked-in'})
        if active:
            return jsonify({'success': False, 'message': f'Cannot mark Available: Guest is currently Checked-in to Room {room["room_number"]}'}), 400

    db.rooms.update_one({'_id': oid}, {'$set': {'status': new_status, 'updated_at': datetime.now()}})

    return jsonify({
        'success': True,
        'room_number': room.get('room_number'),
        'new_status': new_status,
        'message': f'Room {room.get("room_number")} status updated to {new_status}'
    })

