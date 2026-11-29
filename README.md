# Grand Azure Hotel Management System 🏨

A complete, beginner-friendly, and production-ready **Hotel Management System** built with **Python 3.11+**, **Flask**, and **MongoDB (PyMongo)**. Features a luxury gold & dark blue theme with Bootstrap 5, Chart.js, role-based authentication, and a complete suite of hotel operational workflows.

---

## 🌟 Tech Stack & Architecture

- **Backend:** Python 3.11+ with Flask modular Blueprints
- **Database:** MongoDB via PyMongo (Document-based NoSQL)
- **Frontend:** Jinja2 Templates + Bootstrap 5 (CDN) + Bootstrap Icons + Vanilla JavaScript + Chart.js (CDN)
- **Authentication & Security:** Flask-Login with Werkzeug password hashing and custom `@role_required` decorator
- **Configuration:** `python-dotenv` reading connection strings and environment keys from `.env`

---

## 👥 Roles & Permissions

1. **Admin (`admin@hotel.com` / `admin123`)**
   - Executive dashboard with dynamic occupancy and revenue charts
   - Full room inventory control (Add, Edit, Delete, Pricing, Amenities)
   - Staff management (Manager, Receptionist, Housekeeping, Chef, Security)
   - Hotel service catalog management (Dining, Spa, Laundry, Transportation)
   - Guest reviews oversight and performance analytics

2. **Receptionist (`receptionist@hotel.com` / `recep123`)**
   - Front Desk dashboard with today's scheduled arrivals and departures
   - One-click **Check-In** (changes room status to `Occupied`)
   - One-click **Check-Out** (changes room status to `Cleaning` & auto-creates Housekeeping task)
   - Guest registration and profile management
   - Walk-in reservations and conflict-free booking creation
   - Add extra hotel services to active bookings
   - Payment collection (Cash, Credit/Debit Card, UPI) & printable tax invoices

3. **Guest (`guest@hotel.com` / `guest123`)**
   - Public room catalog and real-time date availability search
   - Seamless booking creation with automatic night & amount calculation
   - View active and past reservations
   - Access printable digital invoices
   - Submit star ratings (1–5) and reviews after completing a stay

---

## 🗄️ MongoDB Collections & Schema

| Collection | Key Fields & Indexes |
| :--- | :--- |
| **`users`** | `_id`, `email` *(Unique Index)*, `password` *(Hashed)*, `role` (`admin`/`receptionist`/`guest`), `name`, `guest_id`, `phone` |
| **`rooms`** | `_id`, `room_number` *(Unique Index)*, `type` (`Single`/`Double`/`Deluxe`/`Suite`), `price_per_night`, `floor`, `capacity`, `amenities`, `status` (`Available`/`Occupied`/`Cleaning`/`Maintenance`) |
| **`guests`** | `_id`, `name`, `email`, `phone`, `address`, `id_proof_type`, `id_proof_number`, `stay_history`, `created_at` |
| **`bookings`** | `_id`, `booking_id` *(Unique Index)*, `room_id`, `guest_id`, `check_in` *(Date)*, `check_out` *(Date)*, `nights`, `status` (`Confirmed`/`Checked-in`/`Checked-out`/`Cancelled`), `total_room_amount`, `services` |
| **`services`** | `_id`, `name`, `category` (Dining, Spa, Laundry, etc.), `price`, `description`, `is_active` |
| **`invoices`** | `_id`, `invoice_number` *(Unique Index)*, `booking_id`, `guest_id`, `room_charge`, `services_charge`, `tax` (12%), `final_total`, `payment_status` (`Pending`/`Paid`), `payment_mode` |
| **`housekeeping_tasks`** | `_id`, `room_id`, `room_number`, `task_type`, `priority`, `assigned_to`, `status` (`Pending`/`In Progress`/`Done`), `notes` |
| **`staff`** | `_id`, `name`, `designation` (Manager, Receptionist, Housekeeping, Chef, Security), `phone`, `shift`, `salary`, `is_active` |
| **`reviews`** | `_id`, `booking_id`, `guest_name`, `room_number`, `rating` (1–5), `cleanliness_rating`, `staff_rating`, `comment`, `created_at` |

---

## 🚀 Quick Start Guide (Windows PowerShell)

Follow these exact commands inside PowerShell to set up and run the system:

### 1. Open Terminal & Navigate to Project
```powershell
cd "c:\Users\hp\Desktop\Hotel Management System\hotel-management-system"
```

### 2. Create and Activate Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell restricts script execution, run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process` first)*

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Setup Environment File
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```

### 5. Start MongoDB (if not running as a service)
In a separate terminal or background job:
```powershell
# Create data folder and start MongoDB daemon
mkdir mongo_data -ErrorAction SilentlyContinue
mongod --dbpath mongo_data
```

### 6. Seed Sample Data
Populates 15 rooms, 5 guests, 5 bookings, services, staff, and initial accounts:
```powershell
python seed.py
```

### 7. Run the Application
```powershell
python app.py
```
Open your browser and navigate to:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🔑 Demo Login Accounts

| Role | Email | Password | Dashboard Access |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@hotel.com` | `admin123` | Full access, analytics, staff, pricing, rooms |
| **Receptionist** | `receptionist@hotel.com` | `recep123` | Check-in/out, guests, bookings, billing |
| **Guest** | `guest@hotel.com` | `guest123` | Personal bookings, invoices, reviews |

---

## 📂 Project Directory Structure

```
hotel-management-system/
├── app.py                     # Main Flask Application & Error Handlers
├── db.py                      # MongoDB connection & index initialization
├── auth_helpers.py            # User model & @role_required decorator
├── utils.py                   # Date, currency, ID generation utilities
├── seed.py                    # Database sample data population script
├── requirements.txt           # Python package requirements
├── .env.example               # Configuration template
├── .env                       # Local environment variables
├── .gitignore                 # Git ignore rules
├── README.md                  # Comprehensive Documentation
├── routes/                    # Flask Blueprints
│   ├── auth.py                # Login, Register, Logout
│   ├── dashboard.py           # Admin, Receptionist, Guest Dashboards
│   ├── rooms.py               # Room CRUD, Status & Amenities
│   ├── guests.py              # Guest directory & stay records
│   ├── bookings.py            # Overlap checking, Check-in/out, Services
│   ├── billing.py             # Invoices, 12% tax, Payments, Printing
│   ├── housekeeping.py        # Task assignment & Room auto-availability
│   ├── staff.py               # Personnel & shift schedules
│   ├── services.py            # Extra amenities catalog
│   ├── reviews.py             # Guest feedback & ratings
│   └── api.py                 # Real-time polling & quick status JSON APIs
├── static/
│   ├── css/
│   │   └── style.css          # Custom Gold & Navy luxury styling
│   └── js/
│       └── main.js            # Auto-dismiss alerts, live calculations
└── templates/
    ├── base.html              # Luxury base layout with responsive sidebar
    ├── index.html             # Hotel landing page
    ├── errors/                # 403, 404, 500, db_error.html
    ├── auth/                  # login.html, register.html
    ├── dashboard/             # admin.html, receptionist.html, guest.html
    ├── rooms/                 # list.html, form.html, detail.html
    ├── guests/                # list.html, form.html, detail.html
    ├── bookings/              # list.html, create.html, detail.html, search.html
    ├── billing/               # list.html, invoice.html, print.html
    ├── housekeeping/          # list.html, form.html
    ├── staff/                 # list.html, form.html
    ├── services/              # list.html
    └── reviews/               # list.html, form.html
```

---

## 🛡️ Key Features Highlights

- **Overlapping Booking Prevention:** Algorithm checks existing reservations to ensure no two guests can book the same room on colliding dates.
- **Automatic Status Synchronization:** Check-in flips room status to `Occupied`; Check-out flips room to `Cleaning` and dispatches a task to Housekeeping; completing the task automatically flips the room to `Available`.
- **Dynamic Invoice Calculation:** Automatically sums accommodation nights, extra ordered services (food, spa, transport), computes 12% tax, applies discounts, and supports multi-mode payments (Cash, Card, UPI).
- **Printable Tax Invoices:** Built-in clean layout with print stylesheet for instant thermal/A4 printing or PDF export.
- **Fail-Safe Offline Mode:** If MongoDB is offline, displays a user-friendly instructional screen instead of an unhandled crash.

