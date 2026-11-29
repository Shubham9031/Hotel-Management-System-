import os
import logging
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, current_user
from dotenv import load_dotenv

# Load environment configuration
load_dotenv()

from db import get_db, check_connection, init_indexes
from auth_helpers import User
from utils import (
    to_oid, format_date, format_datetime, format_currency,
    calculate_nights
)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s')
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    app.secret_key = os.getenv("SECRET_KEY", "hotel-management-super-secret-key-default")

    # Flask-Login initialization
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        try:
            db = get_db()
            oid = to_oid(user_id)
            if not oid:
                return None
            user_doc = db.users.find_one({'_id': oid})
            if user_doc:
                return User(user_doc)
        except Exception as e:
            logger.error(f"Error loading user {user_id}: {e}")
        return None

    # Context processors and Jinja filters
    @app.context_processor
    def inject_globals():
        settings = {}
        try:
            db = get_db()
            settings = db.settings.find_one({}) or {}
        except Exception:
            pass
        return {
            'current_year': datetime.now().year,
            'current_user': current_user,
            'hotel_name': settings.get('hotel_name', 'Grand Azure Hotel & Suites'),
            'hotel_tagline': settings.get('tagline', 'Luxury, Comfort, & Timeless Elegance'),
            'hotel_settings': settings
        }

    app.jinja_env.filters['date'] = format_date
    app.jinja_env.filters['datetime'] = format_datetime
    app.jinja_env.filters['currency'] = format_currency
    app.jinja_env.filters['str'] = lambda val: str(val) if val is not None else ''

    # Check MongoDB health before handling requests
    @app.before_request
    def check_mongo():
        # Allow static files through
        if request.path.startswith('/static/'):
            return None
        if not check_connection():
            return render_template('errors/db_error.html',
                                   mongo_uri=os.getenv('MONGO_URI', 'mongodb://127.0.0.1:27017')), 503

    # Register Blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.rooms import rooms_bp
    from routes.guests import guests_bp
    from routes.bookings import bookings_bp
    from routes.billing import billing_bp
    from routes.housekeeping import housekeeping_bp
    from routes.staff import staff_bp
    from routes.services import services_bp
    from routes.reviews import reviews_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(rooms_bp)
    app.register_blueprint(guests_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(housekeeping_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(services_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(api_bp)

    # Home / Landing Page
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard.index'))

        try:
            db = get_db()
            rooms = list(db.rooms.find({'status': 'Available'}).limit(6))
            reviews = list(db.reviews.find().sort('created_at', -1).limit(3))
            services = list(db.services.find({'is_active': True}).limit(4))
            total_rooms_count = db.rooms.count_documents({})
            total_guests_count = db.guests.count_documents({})
            all_reviews = list(db.reviews.find({}))
            avg_rating = round(sum(r.get('rating', 5) for r in all_reviews) / len(all_reviews), 1) if all_reviews else 5.0
        except Exception:
            rooms, reviews, services = [], [], []
            total_rooms_count, total_guests_count, avg_rating = 0, 0, 5.0

        return render_template('index.html',
                               rooms=rooms,
                               reviews=reviews,
                               services=services,
                               total_rooms_count=total_rooms_count,
                               total_guests_count=total_guests_count,
                               avg_rating=avg_rating)

    # Error Handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        logger.error(f"Internal server error: {e}")
        return render_template('errors/500.html'), 500

    return app


app = create_app()

if __name__ == '__main__':
    # Initialize indexes if MongoDB is connected
    if check_connection():
        init_indexes()
        logger.info("Connected to MongoDB and initialized indexes successfully.")
    else:
        logger.warning("MongoDB is currently offline or unreachable. Please start mongod.")

    port = int(os.getenv('PORT', 5000))
    app.run(host='127.0.0.1', port=port, debug=True)
