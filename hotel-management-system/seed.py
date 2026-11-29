"""
Database Seed Script for Grand Azure Hotel Management System.
Populates sample data for:
- Users (Admin, Receptionist, Guest)
- 15 Rooms across Single, Double, Deluxe, Suite
- 5 Guests with identification & contact info
- 5 Bookings across Confirmed, Checked-in, and Checked-out
- Extra Services Catalog
- Invoices (Paid and Pending)
- Housekeeping Tasks
- Staff Directory
- Guest Reviews
"""

import os
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash
from dotenv import load_dotenv

load_dotenv()

from db import get_db, init_indexes
from utils import generate_booking_id, generate_invoice_number

def seed_database():
    print("Initializing MongoDB collections and indexes...")
    init_indexes()
    db = get_db()

    # Clear existing collections for a clean, deterministic seed
    print("Clearing previous sample records...")
    db.settings.delete_many({})
    db.users.delete_many({})
    db.rooms.delete_many({})
    db.guests.delete_many({})
    db.bookings.delete_many({})
    db.services.delete_many({})
    db.invoices.delete_many({})
    db.housekeeping_tasks.delete_many({})
    db.staff.delete_many({})
    db.reviews.delete_many({})

    print("Seeding Hotel Settings...")
    db.settings.insert_one({
        'hotel_name': 'Grand Azure Hotel & Suites',
        'tagline': 'Luxury, Comfort, & Timeless Elegance',
        'hero_badge': '★ Five-Star Luxury Experience ★',
        'hero_title': 'Welcome to Grand Azure',
        'hero_description': 'Immerse yourself in world-class hospitality, timeless architecture, and tailored guest experiences designed for unforgettable memories.',
        'phone': '+1 (800) 555-AZURE',
        'email': 'info@grandazurehotel.com',
        'address': '742 Evergreen Terrace, Luxury Boulevard',
        'tax_rate': 12.0,
        'created_at': datetime.now(),
        'updated_at': datetime.now()
    })

    print("Seeding Hotel Services...")
    services_data = [
        {
            'name': 'Gourmet Buffet Breakfast',
            'category': 'Food & Dining',
            'price': 28.00,
            'description': 'Full hot continental and American breakfast buffet with freshly squeezed juices and artisan coffee.',
            'is_active': True,
            'created_at': datetime.now()
        },
        {
            'name': 'Express Laundry & Pressing',
            'category': 'Laundry & Dry Cleaning',
            'price': 22.00,
            'description': 'Same-day professional wash, fold, and steam pressing delivered to your room.',
            'is_active': True,
            'created_at': datetime.now()
        },
        {
            'name': 'Signature Aroma Massage (60 min)',
            'category': 'Spa & Wellness',
            'price': 95.00,
            'description': 'Holistic full-body Swedish massage with organic botanical essential oils.',
            'is_active': True,
            'created_at': datetime.now()
        },
        {
            'name': 'Late Night Room Dining (Chef Platter)',
            'category': 'Room Service',
            'price': 45.00,
            'description': 'Artisan cheese board, charcuterie, and gourmet warm sliders delivered 24/7.',
            'is_active': True,
            'created_at': datetime.now()
        },
        {
            'name': 'VIP Airport Chauffeur Transfer',
            'category': 'Transportation',
            'price': 65.00,
            'description': 'Private luxury sedan pickup or drop-off with meet-and-greet baggage assistance.',
            'is_active': True,
            'created_at': datetime.now()
        },
        {
            'name': 'Evening High Tea for Two',
            'category': 'Food & Dining',
            'price': 50.00,
            'description': 'Fine herbal teas, freshly baked scones with clotted cream, and finger pastries.',
            'is_active': True,
            'created_at': datetime.now()
        }
    ]
    db.services.insert_many(services_data)
    svc_map = {s['name']: s for s in db.services.find()}

    print("Seeding 15 Rooms...")
    rooms_data = [
        # Floor 1
        {'room_number': '101', 'type': 'Single', 'price_per_night': 95.00, 'floor': 1, 'capacity': 1,
         'amenities': ['WiFi', 'Single Bed', 'Work Desk', 'Smart TV', 'Coffee Maker'], 'status': 'Available',
         'description': 'Quiet single room facing inner landscaped courtyard, perfect for solo business travelers.'},
        {'room_number': '102', 'type': 'Single', 'price_per_night': 95.00, 'floor': 1, 'capacity': 1,
         'amenities': ['WiFi', 'Single Bed', 'Work Desk', 'Smart TV'], 'status': 'Available',
         'description': 'Cozy single room with high-speed fiber internet and ergonomic workstation.'},
        {'room_number': '103', 'type': 'Double', 'price_per_night': 140.00, 'floor': 1, 'capacity': 2,
         'amenities': ['WiFi', 'Queen Bed', 'Balcony', 'En-suite Bath', 'Mini Fridge'], 'status': 'Occupied',
         'description': 'Comfortable double suite with sunny private garden patio.'},
        {'room_number': '104', 'type': 'Double', 'price_per_night': 140.00, 'floor': 1, 'capacity': 2,
         'amenities': ['WiFi', 'Twin Beds', 'City View', 'En-suite Bath'], 'status': 'Available',
         'description': 'Modern double room with twin bedding and marble shower.'},

        # Floor 2
        {'room_number': '201', 'type': 'Double', 'price_per_night': 145.00, 'floor': 2, 'capacity': 2,
         'amenities': ['WiFi', 'Queen Bed', 'Smart TV', 'Coffee Bar', 'Safe'], 'status': 'Available',
         'description': 'Bright second-floor double with plush mattress and soundproof windows.'},
        {'room_number': '202', 'type': 'Deluxe', 'price_per_night': 210.00, 'floor': 2, 'capacity': 3,
         'amenities': ['WiFi', 'King Bed', 'Sofa Bed', 'Bathtub', 'City View', 'Mini Bar'], 'status': 'Occupied',
         'description': 'Spacious deluxe room with deep soaking bathtub and panoramic avenue views.'},
        {'room_number': '203', 'type': 'Deluxe', 'price_per_night': 210.00, 'floor': 2, 'capacity': 3,
         'amenities': ['WiFi', 'King Bed', 'Lounge Chair', 'Espresso Machine', 'Bathtub'], 'status': 'Cleaning',
         'description': 'Premium deluxe suite, currently receiving fresh linens and sanitization.'},
        {'room_number': '204', 'type': 'Deluxe', 'price_per_night': 210.00, 'floor': 2, 'capacity': 3,
         'amenities': ['WiFi', 'King Bed', 'Balcony', 'City View', 'Smart TV'], 'status': 'Available',
         'description': 'Deluxe accommodations with private balcony overlooking the fountain.'},

        # Floor 3
        {'room_number': '301', 'type': 'Deluxe', 'price_per_night': 225.00, 'floor': 3, 'capacity': 3,
         'amenities': ['WiFi', 'King Bed', 'Mini Bar', 'Walk-in Closet', 'Bathtub'], 'status': 'Available',
         'description': 'High-floor deluxe room featuring plush velvet seating and marble bathroom.'},
        {'room_number': '302', 'type': 'Suite', 'price_per_night': 350.00, 'floor': 3, 'capacity': 4,
         'amenities': ['WiFi', 'King Bed', 'Living Room', 'Dining Area', 'Ocean View', 'Jacuzzi', 'Butler Service'],
         'status': 'Available',
         'description': 'Executive Corner Suite with private sitting salon, soaking jacuzzi, and skyline vistas.'},
        {'room_number': '303', 'type': 'Suite', 'price_per_night': 350.00, 'floor': 3, 'capacity': 4,
         'amenities': ['WiFi', 'King Bed', 'Living Room', 'Mini Bar', 'Jacuzzi', 'Balcony'],
         'status': 'Maintenance',
         'description': 'Undergoing scheduled seasonal HVAC maintenance and interior polish.'},
        {'room_number': '304', 'type': 'Single', 'price_per_night': 105.00, 'floor': 3, 'capacity': 1,
         'amenities': ['WiFi', 'Single Bed', 'Skyline View', 'Work Desk'], 'status': 'Available',
         'description': 'Quiet penthouse-level single bedroom with spectacular city lights.'},

        # Floor 4 (Penthouse / Suites)
        {'room_number': '401', 'type': 'Suite', 'price_per_night': 420.00, 'floor': 4, 'capacity': 4,
         'amenities': ['WiFi', 'King Bed', 'Master Bath', 'Jacuzzi', 'Wine Cooler', 'Private Terrace'],
         'status': 'Occupied',
         'description': 'Azure Presidential Suite with private wrap-around terrace and premium concierge privileges.'},
        {'room_number': '402', 'type': 'Deluxe', 'price_per_night': 240.00, 'floor': 4, 'capacity': 3,
         'amenities': ['WiFi', 'King Bed', 'Rain Shower', 'Balcony', 'Smart TV'], 'status': 'Available',
         'description': 'Penthouse-level deluxe room with sky views and oversized rain shower.'},
        {'room_number': '403', 'type': 'Double', 'price_per_night': 160.00, 'floor': 4, 'capacity': 2,
         'amenities': ['WiFi', 'Queen Bed', 'Terrace Access', 'Coffee Bar'], 'status': 'Available',
         'description': 'Upper level double room with direct rooftop solarium access.'}
    ]

    for r in rooms_data:
        r['created_at'] = datetime.now()
        r['updated_at'] = datetime.now()

    db.rooms.insert_many(rooms_data)
    room_map = {r['room_number']: r for r in db.rooms.find()}

    print("Seeding 5 Guests...")
    guests_data = [
        {
            'name': 'Alexander Wright',
            'email': 'guest@hotel.com',
            'phone': '+1 (555) 234-8901',
            'address': 'San Francisco, CA',
            'id_proof_type': 'Passport',
            'id_proof_number': 'US987654321',
            'stay_history': [],
            'created_at': datetime.now() - timedelta(days=60),
            'updated_at': datetime.now()
        },
        {
            'name': 'Sophia Laurent',
            'email': 'sophia.laurent@paris.fr',
            'phone': '+33 6 12 34 56 78',
            'address': 'Paris, France',
            'id_proof_type': 'Passport',
            'id_proof_number': 'FR112233445',
            'stay_history': [],
            'created_at': datetime.now() - timedelta(days=45),
            'updated_at': datetime.now()
        },
        {
            'name': 'David Miller',
            'email': 'david.miller@techcorp.com',
            'phone': '+1 (555) 876-5432',
            'address': 'Austin, TX',
            'id_proof_type': 'Driver License',
            'id_proof_number': 'TX-9821456',
            'stay_history': [],
            'created_at': datetime.now() - timedelta(days=30),
            'updated_at': datetime.now()
        },
        {
            'name': 'Amina Al-Mansoor',
            'email': 'amina.mansoor@dubai.ae',
            'phone': '+971 50 123 4567',
            'address': 'Dubai, UAE',
            'id_proof_type': 'National ID',
            'id_proof_number': 'EID-784-1990-1234567-1',
            'stay_history': [],
            'created_at': datetime.now() - timedelta(days=20),
            'updated_at': datetime.now()
        },
        {
            'name': 'Carlos Santana Rivera',
            'email': 'carlos.rivera@madrid.es',
            'phone': '+34 600 123 456',
            'address': 'Madrid, Spain',
            'id_proof_type': 'Passport',
            'id_proof_number': 'ESP-88776655',
            'stay_history': [],
            'created_at': datetime.now() - timedelta(days=10),
            'updated_at': datetime.now()
        }
    ]
    db.guests.insert_many(guests_data)
    guest_map = {g['name']: g for g in db.guests.find()}

    print("Seeding Users (Admin, Receptionist, Guest)...")
    users_data = [
        {
            'name': 'System Administrator',
            'email': 'admin@hotel.com',
            'password': generate_password_hash('admin123'),
            'role': 'admin',
            'phone': '+1 (800) 555-0100',
            'created_at': datetime.now()
        },
        {
            'name': 'Elena Rostova',
            'email': 'receptionist@hotel.com',
            'password': generate_password_hash('recep123'),
            'role': 'receptionist',
            'phone': '+1 (800) 555-0101',
            'created_at': datetime.now()
        },
        {
            'name': 'Alexander Wright',
            'email': 'guest@hotel.com',
            'password': generate_password_hash('guest123'),
            'role': 'guest',
            'guest_id': guest_map['Alexander Wright']['_id'],
            'phone': '+1 (555) 234-8901',
            'created_at': datetime.now()
        }
    ]
    db.users.insert_many(users_data)

    print("Seeding Staff Members...")
    staff_data = [
        {
            'name': 'Elena Rostova',
            'designation': 'Receptionist',
            'phone': '+1 (555) 891-2345',
            'email': 'receptionist@hotel.com',
            'shift': 'Morning (7 AM - 3 PM)',
            'salary': 3400.00,
            'address': 'Downtown Suites, Apt 4B',
            'is_active': True,
            'joining_date': datetime.now() - timedelta(days=365),
            'created_at': datetime.now()
        },
        {
            'name': 'Marco Bellini',
            'designation': 'Manager',
            'phone': '+1 (555) 123-9988',
            'email': 'marco.bellini@hotel.com',
            'shift': 'General (9 AM - 6 PM)',
            'salary': 5800.00,
            'address': 'Ocean View Terraces',
            'is_active': True,
            'joining_date': datetime.now() - timedelta(days=700),
            'created_at': datetime.now()
        },
        {
            'name': 'Rosa Morales',
            'designation': 'Housekeeping',
            'phone': '+1 (555) 456-7890',
            'email': 'rosa.morales@hotel.com',
            'shift': 'Morning (7 AM - 3 PM)',
            'salary': 2600.00,
            'address': 'Pine Valley Way',
            'is_active': True,
            'joining_date': datetime.now() - timedelta(days=200),
            'created_at': datetime.now()
        },
        {
            'name': 'Jacques Dupont',
            'designation': 'Chef',
            'phone': '+1 (555) 789-0123',
            'email': 'chef.jacques@hotel.com',
            'shift': 'Evening (3 PM - 11 PM)',
            'salary': 4900.00,
            'address': 'Culinary Square #12',
            'is_active': True,
            'joining_date': datetime.now() - timedelta(days=400),
            'created_at': datetime.now()
        },
        {
            'name': 'Marcus Vance',
            'designation': 'Security',
            'phone': '+1 (555) 321-6540',
            'email': 'security.marcus@hotel.com',
            'shift': 'Night (11 PM - 7 AM)',
            'salary': 3100.00,
            'address': 'North Harbor Rd',
            'is_active': True,
            'joining_date': datetime.now() - timedelta(days=150),
            'created_at': datetime.now()
        }
    ]
    db.staff.insert_many(staff_data)
    staff_map = {s['name']: s for s in db.staff.find()}

    print("Seeding 5 Bookings & Invoices...")
    now = datetime.now()
    today = date.today()

    # Booking 1: Checked-out (Past) - Alexander Wright (Guest)
    b1_cin = datetime.combine(today - timedelta(days=5), datetime.min.time())
    b1_cout = datetime.combine(today - timedelta(days=2), datetime.min.time())
    b1_room = room_map['203']
    b1_guest = guest_map['Alexander Wright']
    b1_nights = 3
    b1_room_total = b1_nights * b1_room['price_per_night']
    b1_services = [
        {'name': svc_map['Gourmet Buffet Breakfast']['name'], 'category': 'Food & Dining', 'price': 28.00, 'quantity': 3, 'total': 84.00, 'added_at': b1_cin, 'added_by': 'Elena Rostova'}
    ]
    b1_subtotal = b1_room_total + 84.00
    b1_tax = round(b1_subtotal * 0.12, 2)
    b1_final = round(b1_subtotal + b1_tax, 2)

    b1_doc = {
        'booking_id': generate_booking_id(),
        'room_id': b1_room['_id'],
        'guest_id': b1_guest['_id'],
        'check_in': b1_cin,
        'check_out': b1_cout,
        'nights': b1_nights,
        'price_per_night': b1_room['price_per_night'],
        'total_room_amount': b1_room_total,
        'guests_count': 2,
        'special_requests': 'Quiet room away from elevator.',
        'discount': 0.0,
        'services': b1_services,
        'status': 'Checked-out',
        'actual_check_in': b1_cin + timedelta(hours=14),
        'actual_check_out': b1_cout + timedelta(hours=11),
        'created_by': 'admin@hotel.com',
        'created_at': b1_cin - timedelta(days=10),
        'updated_at': b1_cout
    }
    b1_res = db.bookings.insert_one(b1_doc)

    db.invoices.insert_one({
        'invoice_number': generate_invoice_number(),
        'booking_id': b1_res.inserted_id,
        'booking_ref': b1_doc['booking_id'],
        'guest_id': b1_guest['_id'],
        'room_charge': b1_room_total,
        'services_charge': 84.00,
        'subtotal': b1_subtotal,
        'tax': b1_tax,
        'tax_rate': 12,
        'discount': 0.0,
        'final_total': b1_final,
        'services': b1_services,
        'payment_status': 'Paid',
        'payment_mode': 'Credit Card',
        'paid_at': b1_cout,
        'received_by': 'Elena Rostova',
        'payment_notes': 'Settled with Visa ending in 4092.',
        'created_at': b1_cin,
        'updated_at': b1_cout
    })

    # Housekeeping task for Room 203 (auto-created after checkout)
    db.housekeeping_tasks.insert_one({
        'room_id': b1_room['_id'],
        'room_number': b1_room['room_number'],
        'task_type': 'Post Check-out Cleaning',
        'priority': 'High',
        'assigned_to': staff_map['Rosa Morales']['_id'],
        'assigned_staff_name': staff_map['Rosa Morales']['name'],
        'status': 'In Progress',
        'notes': 'Deep sanitize bath, change King duvets, restock mini-bar.',
        'created_at': b1_cout,
        'updated_at': datetime.now()
    })

    # Guest Review from Alexander Wright for this stay
    db.reviews.insert_one({
        'booking_id': b1_res.inserted_id,
        'booking_ref': b1_doc['booking_id'],
        'guest_id': b1_guest['_id'],
        'guest_name': b1_guest['name'],
        'room_id': b1_room['_id'],
        'room_number': b1_room['room_number'],
        'rating': 5,
        'cleanliness_rating': 5,
        'staff_rating': 5,
        'service_rating': 5,
        'comment': 'Outstanding experience! The breakfast buffet was exquisite, and the reception staff made our anniversary truly special.',
        'created_at': b1_cout + timedelta(hours=3)
    })

    # Booking 2: Checked-in (In-House Stay) - Sophia Laurent
    b2_cin = datetime.combine(today - timedelta(days=1), datetime.min.time())
    b2_cout = datetime.combine(today + timedelta(days=2), datetime.min.time())
    b2_room = room_map['103']
    b2_guest = guest_map['Sophia Laurent']
    b2_nights = 3
    b2_room_total = b2_nights * b2_room['price_per_night']
    b2_services = [
        {'name': svc_map['Signature Aroma Massage (60 min)']['name'], 'category': 'Spa & Wellness', 'price': 95.00, 'quantity': 1, 'total': 95.00, 'added_at': b2_cin, 'added_by': 'Elena Rostova'}
    ]
    b2_subtotal = b2_room_total + 95.00
    b2_tax = round(b2_subtotal * 0.12, 2)
    b2_final = round(b2_subtotal + b2_tax, 2)

    b2_doc = {
        'booking_id': generate_booking_id(),
        'room_id': b2_room['_id'],
        'guest_id': b2_guest['_id'],
        'check_in': b2_cin,
        'check_out': b2_cout,
        'nights': b2_nights,
        'price_per_night': b2_room['price_per_night'],
        'total_room_amount': b2_room_total,
        'guests_count': 2,
        'special_requests': 'Champagne on arrival if possible.',
        'discount': 0.0,
        'services': b2_services,
        'status': 'Checked-in',
        'actual_check_in': b2_cin + timedelta(hours=15),
        'created_by': 'receptionist@hotel.com',
        'created_at': b2_cin - timedelta(days=5),
        'updated_at': now
    }
    b2_res = db.bookings.insert_one(b2_doc)

    db.invoices.insert_one({
        'invoice_number': generate_invoice_number(),
        'booking_id': b2_res.inserted_id,
        'booking_ref': b2_doc['booking_id'],
        'guest_id': b2_guest['_id'],
        'room_charge': b2_room_total,
        'services_charge': 95.00,
        'subtotal': b2_subtotal,
        'tax': b2_tax,
        'tax_rate': 12,
        'discount': 0.0,
        'final_total': b2_final,
        'services': b2_services,
        'payment_status': 'Pending',
        'payment_mode': None,
        'paid_at': None,
        'created_at': b2_cin,
        'updated_at': now
    })

    # Booking 3: Checked-in (Presidential Suite) - Amina Al-Mansoor
    b3_cin = datetime.combine(today - timedelta(days=2), datetime.min.time())
    b3_cout = datetime.combine(today + timedelta(days=3), datetime.min.time())
    b3_room = room_map['401']
    b3_guest = guest_map['Amina Al-Mansoor']
    b3_nights = 5
    b3_room_total = b3_nights * b3_room['price_per_night']
    b3_services = [
        {'name': svc_map['VIP Airport Chauffeur Transfer']['name'], 'category': 'Transportation', 'price': 65.00, 'quantity': 1, 'total': 65.00, 'added_at': b3_cin, 'added_by': 'Marco Bellini'}
    ]
    b3_subtotal = b3_room_total + 65.00
    b3_tax = round(b3_subtotal * 0.12, 2)
    b3_final = round(b3_subtotal + b3_tax, 2)

    b3_doc = {
        'booking_id': generate_booking_id(),
        'room_id': b3_room['_id'],
        'guest_id': b3_guest['_id'],
        'check_in': b3_cin,
        'check_out': b3_cout,
        'nights': b3_nights,
        'price_per_night': b3_room['price_per_night'],
        'total_room_amount': b3_room_total,
        'guests_count': 3,
        'special_requests': 'Private terrace breakfast setup every morning.',
        'discount': 0.0,
        'services': b3_services,
        'status': 'Checked-in',
        'actual_check_in': b3_cin + timedelta(hours=16),
        'created_by': 'admin@hotel.com',
        'created_at': b3_cin - timedelta(days=12),
        'updated_at': now
    }
    b3_res = db.bookings.insert_one(b3_doc)

    db.invoices.insert_one({
        'invoice_number': generate_invoice_number(),
        'booking_id': b3_res.inserted_id,
        'booking_ref': b3_doc['booking_id'],
        'guest_id': b3_guest['_id'],
        'room_charge': b3_room_total,
        'services_charge': 65.00,
        'subtotal': b3_subtotal,
        'tax': b3_tax,
        'tax_rate': 12,
        'discount': 0.0,
        'final_total': b3_final,
        'services': b3_services,
        'payment_status': 'Paid',
        'payment_mode': 'UPI',
        'paid_at': b3_cin,
        'received_by': 'Marco Bellini',
        'payment_notes': 'Prepaid full stay via direct bank transfer.',
        'created_at': b3_cin,
        'updated_at': now
    })

    # Booking 4: Confirmed (Arriving Tomorrow) - David Miller
    b4_cin = datetime.combine(today + timedelta(days=1), datetime.min.time())
    b4_cout = datetime.combine(today + timedelta(days=4), datetime.min.time())
    b4_room = room_map['202']
    b4_guest = guest_map['David Miller']
    b4_nights = 3
    b4_room_total = b4_nights * b4_room['price_per_night']
    b4_subtotal = b4_room_total
    b4_tax = round(b4_subtotal * 0.12, 2)
    b4_final = round(b4_subtotal + b4_tax, 2)

    b4_doc = {
        'booking_id': generate_booking_id(),
        'room_id': b4_room['_id'],
        'guest_id': b4_guest['_id'],
        'check_in': b4_cin,
        'check_out': b4_cout,
        'nights': b4_nights,
        'price_per_night': b4_room['price_per_night'],
        'total_room_amount': b4_room_total,
        'guests_count': 1,
        'special_requests': 'High speed wired internet required for video conferences.',
        'discount': 0.0,
        'services': [],
        'status': 'Confirmed',
        'created_by': 'receptionist@hotel.com',
        'created_at': now - timedelta(days=2),
        'updated_at': now
    }
    b4_res = db.bookings.insert_one(b4_doc)

    db.invoices.insert_one({
        'invoice_number': generate_invoice_number(),
        'booking_id': b4_res.inserted_id,
        'booking_ref': b4_doc['booking_id'],
        'guest_id': b4_guest['_id'],
        'room_charge': b4_room_total,
        'services_charge': 0.0,
        'subtotal': b4_subtotal,
        'tax': b4_tax,
        'tax_rate': 12,
        'discount': 0.0,
        'final_total': b4_final,
        'services': [],
        'payment_status': 'Pending',
        'payment_mode': None,
        'paid_at': None,
        'created_at': now,
        'updated_at': now
    })

    # Booking 5: Confirmed (Future stay) - Carlos Santana Rivera
    b5_cin = datetime.combine(today + timedelta(days=7), datetime.min.time())
    b5_cout = datetime.combine(today + timedelta(days=10), datetime.min.time())
    b5_room = room_map['302']
    b5_guest = guest_map['Carlos Santana Rivera']
    b5_nights = 3
    b5_room_total = b5_nights * b5_room['price_per_night']
    b5_subtotal = b5_room_total
    b5_tax = round(b5_subtotal * 0.12, 2)
    b5_final = round(b5_subtotal + b5_tax, 2)

    b5_doc = {
        'booking_id': generate_booking_id(),
        'room_id': b5_room['_id'],
        'guest_id': b5_guest['_id'],
        'check_in': b5_cin,
        'check_out': b5_cout,
        'nights': b5_nights,
        'price_per_night': b5_room['price_per_night'],
        'total_room_amount': b5_room_total,
        'guests_count': 2,
        'special_requests': 'Late check-in anticipated (approx 10 PM).',
        'discount': 0.0,
        'services': [],
        'status': 'Confirmed',
        'created_by': 'admin@hotel.com',
        'created_at': now - timedelta(days=1),
        'updated_at': now
    }
    b5_res = db.bookings.insert_one(b5_doc)

    db.invoices.insert_one({
        'invoice_number': generate_invoice_number(),
        'booking_id': b5_res.inserted_id,
        'booking_ref': b5_doc['booking_id'],
        'guest_id': b5_guest['_id'],
        'room_charge': b5_room_total,
        'services_charge': 0.0,
        'subtotal': b5_subtotal,
        'tax': b5_tax,
        'tax_rate': 12,
        'discount': 0.0,
        'final_total': b5_final,
        'services': [],
        'payment_status': 'Pending',
        'payment_mode': None,
        'paid_at': None,
        'created_at': now,
        'updated_at': now
    })

    # Update guests' stay_history with booking IDs
    db.guests.update_one({'_id': b1_guest['_id']}, {'$push': {'stay_history': b1_res.inserted_id}})
    db.guests.update_one({'_id': b2_guest['_id']}, {'$push': {'stay_history': b2_res.inserted_id}})
    db.guests.update_one({'_id': b3_guest['_id']}, {'$push': {'stay_history': b3_res.inserted_id}})
    db.guests.update_one({'_id': b4_guest['_id']}, {'$push': {'stay_history': b4_res.inserted_id}})
    db.guests.update_one({'_id': b5_guest['_id']}, {'$push': {'stay_history': b5_res.inserted_id}})

    # Additional Housekeeping task for routine maintenance
    db.housekeeping_tasks.insert_one({
        'room_id': room_map['303']['_id'],
        'room_number': room_map['303']['room_number'],
        'task_type': 'Maintenance Repair',
        'priority': 'Urgent',
        'assigned_to': None,
        'assigned_staff_name': 'Unassigned',
        'status': 'Pending',
        'notes': 'Thermostat recalibration and air filtration filter replacement.',
        'created_at': datetime.now() - timedelta(hours=4),
        'updated_at': datetime.now()
    })

    # Another past review to populate stats
    db.reviews.insert_one({
        'booking_id': b1_res.inserted_id,
        'booking_ref': 'BK-PREV-8821',
        'guest_id': guest_map['Sophia Laurent']['_id'],
        'guest_name': 'Sophia Laurent',
        'room_id': room_map['104']['_id'],
        'room_number': '104',
        'rating': 5,
        'cleanliness_rating': 5,
        'staff_rating': 5,
        'service_rating': 4,
        'comment': 'A truly remarkable hotel in every detail. Spotless room, comfortable mattress, and silent nights.',
        'created_at': datetime.now() - timedelta(days=14)
    })

    print("Seeding Historical 5-Month Revenue Data in MongoDB...")
    # Add real past monthly paid invoices so the 6-month revenue chart renders live database data
    past_month_revs = [
        (150, 4200.00, 'Jun 2026', room_map['401'], guest_map['Amina Al-Mansoor']),
        (120, 6800.00, 'Jul 2026', room_map['302'], guest_map['Alexander Wright']),
        (90, 8450.00, 'Aug 2026', room_map['202'], guest_map['David Miller']),
        (60, 5600.00, 'Sep 2026', room_map['103'], guest_map['Sophia Laurent']),
        (30, 7150.00, 'Oct 2026', room_map['402'], guest_map['Carlos Santana Rivera'])
    ]

    for days_ago, amount, m_name, rm, gst in past_month_revs:
        p_date = now - timedelta(days=days_ago)
        p_b_doc = {
            'booking_id': generate_booking_id(),
            'room_id': rm['_id'],
            'guest_id': gst['_id'],
            'check_in': p_date - timedelta(days=4),
            'check_out': p_date,
            'nights': 4,
            'price_per_night': rm['price_per_night'],
            'total_room_amount': round(amount * 0.85, 2),
            'guests_count': 2,
            'special_requests': f'Completed past stay in {m_name}',
            'discount': 0.0,
            'services': [],
            'status': 'Checked-out',
            'created_by': 'admin@hotel.com',
            'created_at': p_date - timedelta(days=10),
            'updated_at': p_date
        }
        p_res = db.bookings.insert_one(p_b_doc)
        db.invoices.insert_one({
            'invoice_number': generate_invoice_number(),
            'booking_id': p_res.inserted_id,
            'booking_ref': p_b_doc['booking_id'],
            'guest_id': gst['_id'],
            'room_charge': round(amount * 0.85, 2),
            'services_charge': round(amount * 0.15, 2),
            'subtotal': round(amount * 0.89, 2),
            'tax': round(amount * 0.11, 2),
            'tax_rate': 12,
            'discount': 0.0,
            'final_total': amount,
            'services': [],
            'payment_status': 'Paid',
            'payment_mode': 'Credit Card',
            'paid_at': p_date,
            'received_by': 'Elena Rostova',
            'created_at': p_date,
            'updated_at': p_date
        })

    print("\n Seed Data Successfully Inserted!")
    print("=" * 60)
    print("Default Login Credentials:")
    print("  1. Admin:        admin@hotel.com        / admin123")
    print("  2. Receptionist: receptionist@hotel.com / recep123")
    print("  3. Guest:        guest@hotel.com        / guest123")
    print("=" * 60)

if __name__ == '__main__':
    seed_database()

