from datetime import datetime, date
import random
import string
from bson.objectid import ObjectId

def to_oid(val):
    """Safely convert a string or value to a PyMongo ObjectId."""
    if not val:
        return None
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(str(val))
    except Exception:
        return None

def format_date(val, fmt="%b %d, %Y"):
    """Format datetime or date object into a readable date string."""
    if not val:
        return "—"
    if isinstance(val, str):
        try:
            val = datetime.fromisoformat(val)
        except Exception:
            return val
    if isinstance(val, (datetime, date)):
        return val.strftime(fmt)
    return str(val)

def format_datetime(val, fmt="%b %d, %Y %I:%M %p"):
    """Format datetime object into a readable date-time string."""
    if not val:
        return "—"
    if isinstance(val, str):
        try:
            val = datetime.fromisoformat(val)
        except Exception:
            return val
    if isinstance(val, (datetime, date)):
        return val.strftime(fmt)
    return str(val)

def format_currency(val):
    """Format number as currency string."""
    try:
        val = float(val)
        return f"${val:,.2f}"
    except (ValueError, TypeError):
        return "$0.00"

def generate_booking_id():
    """Generate a readable, unique booking ID like BK-202611-9F3A."""
    date_part = datetime.now().strftime("%Y%m")
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"BK-{date_part}-{random_part}"

def generate_invoice_number():
    """Generate a readable, unique invoice number like INV-202611-4812."""
    date_part = datetime.now().strftime("%Y%m")
    random_part = ''.join(random.choices(string.digits, k=5))
    return f"INV-{date_part}-{random_part}"

def parse_date(date_str):
    """Parse 'YYYY-MM-DD' into a datetime object."""
    if not date_str:
        return None
    if isinstance(date_str, datetime):
        return date_str
    try:
        dt = datetime.strptime(date_str.strip(), "%Y-%m-%d")
        return dt
    except Exception:
        return None

def calculate_nights(check_in, check_out):
    """Calculate the number of nights between two dates (minimum 1)."""
    if not check_in or not check_out:
        return 1
    if isinstance(check_in, str):
        check_in = parse_date(check_in)
    if isinstance(check_out, str):
        check_out = parse_date(check_out)
    diff = (check_out.date() if isinstance(check_out, datetime) else check_out) - \
           (check_in.date() if isinstance(check_in, datetime) else check_in)
    return max(1, diff.days)
