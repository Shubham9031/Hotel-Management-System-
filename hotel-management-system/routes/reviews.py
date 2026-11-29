from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from db import get_db
from auth_helpers import role_required
from utils import to_oid

reviews_bp = Blueprint('reviews', __name__, url_prefix='/reviews')

@reviews_bp.route('/')
def list_reviews():
    db = get_db()
    reviews = list(db.reviews.find().sort('created_at', -1))
    for r in reviews:
        r['guest'] = db.guests.find_one({'_id': to_oid(r.get('guest_id'))})
        r['room'] = db.rooms.find_one({'_id': to_oid(r.get('room_id'))})

    avg_rating = 0
    if reviews:
        avg_rating = round(sum(r.get('rating', 5) for r in reviews) / len(reviews), 1)

    rating_breakdown = {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}
    for r in reviews:
        rate = r.get('rating', 5)
        if rate in rating_breakdown:
            rating_breakdown[rate] += 1

    return render_template('reviews/list.html',
                           reviews=reviews,
                           avg_rating=avg_rating,
                           total_reviews=len(reviews),
                           breakdown=rating_breakdown)


@reviews_bp.route('/add/<booking_id>', methods=['GET', 'POST'])
@login_required
def add_review(booking_id):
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

    # Ensure booking is checked-out
    if booking.get('status') != 'Checked-out':
        flash('You can only leave a review after your stay is completed (Checked-out).', 'warning')
        return redirect(url_for('bookings.detail_booking', booking_id=booking_id))

    # Check if already reviewed
    existing = db.reviews.find_one({'booking_id': b_oid})
    if existing:
        flash('You have already submitted a review for this stay. Thank you!', 'info')
        return redirect(url_for('reviews.list_reviews'))

    room = db.rooms.find_one({'_id': to_oid(booking.get('room_id'))})
    guest = db.guests.find_one({'_id': to_oid(booking.get('guest_id'))})

    if request.method == 'POST':
        try:
            rating = int(request.form.get('rating', 5))
            if rating < 1 or rating > 5:
                rating = 5
        except ValueError:
            rating = 5

        comment = request.form.get('comment', '').strip()
        cleanliness_rating = int(request.form.get('cleanliness_rating', 5))
        staff_rating = int(request.form.get('staff_rating', 5))
        service_rating = int(request.form.get('service_rating', 5))

        review_doc = {
            'booking_id': b_oid,
            'booking_ref': booking.get('booking_id'),
            'guest_id': booking.get('guest_id'),
            'guest_name': guest.get('name') if guest else current_user.name,
            'room_id': booking.get('room_id'),
            'room_number': room.get('room_number') if room else 'Unknown',
            'rating': rating,
            'cleanliness_rating': cleanliness_rating,
            'staff_rating': staff_rating,
            'service_rating': service_rating,
            'comment': comment,
            'created_at': datetime.now()
        }

        db.reviews.insert_one(review_doc)
        flash('Thank you for your valuable review!', 'success')
        return redirect(url_for('reviews.list_reviews'))

    return render_template('reviews/form.html', booking=booking, room=room, guest=guest)


@reviews_bp.route('/<review_id>/delete', methods=['POST'])
@role_required(['admin'])
def delete_review(review_id):
    db = get_db()
    db.reviews.delete_one({'_id': to_oid(review_id)})
    flash('Review deleted.', 'info')
    return redirect(url_for('reviews.list_reviews'))
