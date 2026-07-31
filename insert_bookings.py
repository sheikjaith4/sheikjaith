import sqlite3
import random
from datetime import datetime, timedelta, date
import os

# ── Configuration ────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'photo_studio.db')

TOTAL_BOOKINGS    = 530
DELIVERED_COUNT   = 495   # already delivered events
PENDING_COUNT     = 35    # pending / in-progress bookings

# ── Data pools ───────────────────────────────────────────────────
event_types = [
    "Wedding","Engagement","Birthday","Baby Shoot","Puberty Function",
    "House Warming","Corporate Event","Outdoor Shoot","Temple Function",
    "Reception","Anniversary","Maternity Shoot","Product Shoot",
    "School Event","Graduation","Naming Ceremony","First Birthday",
]

cities = [
    "Chennai","Madurai","Trichy","Thanjavur","Thiruvarur",
    "Nagapattinam","Kumbakonam","Salem","Erode","Coimbatore",
    "Tirunelveli","Vellore","Karur","Cuddalore","Villupuram",
    "Sivagangai","Dindigul","Ramanathapuram","Pudukkottai","Mayiladuthurai",
]

venues = [
    "{city} Marriage Hall","Sri Murugan Kalyana Mandapam, {city}",
    "Royal Garden, {city}","Annai Kalyana Mahal, {city}",
    "Sri Venkatesa Hall, {city}","New Star Marriage Hall, {city}",
    "Indira Nagar, {city}","Bharathi Park, {city}",
    "Town Hall, {city}","Hotel Grand, {city}",
    "Subha Muhurtham Hall, {city}","Sakthi Marriage Hall, {city}",
]

package_types = ["Silver", "Gold", "Platinum"]

pending_statuses  = ["Booked", "Shooting", "Editing", "Album Ready"]
delivered_status  = "Delivered"

# ── Helpers ──────────────────────────────────────────────────────
def random_date_past(days=730):
    """Random date within the past N days."""
    d = date.today() - timedelta(days=random.randint(0, days))
    return d.strftime("%Y-%m-%d")

def random_datetime_past(days=730):
    """Random datetime within the past N days."""
    dt = datetime.now() - timedelta(days=random.randint(0, days))
    return dt.strftime("%Y-%m-%d %H:%M:%S")

def random_amounts(package):
    if package == "Silver":
        total = random.randint(15000, 35000)
    elif package == "Gold":
        total = random.randint(40000, 75000)
    else:  # Platinum
        total = random.randint(80000, 150000)
    advance  = int(total * random.uniform(0.3, 0.6))
    balance  = total - advance
    return total, advance, balance

def random_venue():
    city  = random.choice(cities)
    tmpl  = random.choice(venues)
    return tmpl.format(city=city)

# ── Connect to DB ────────────────────────────────────────────────
if not os.path.exists(DB_PATH):
    print(f"[ERROR] Database not found at: {DB_PATH}")
    print("Run the Flask app at least once first.")
    exit(1)

conn = sqlite3.connect(DB_PATH)
cur  = conn.cursor()

# ── Fetch all existing customer IDs ─────────────────────────────
cur.execute("SELECT customer_id FROM customers")
customer_ids = [row[0] for row in cur.fetchall()]

if not customer_ids:
    print("[ERROR] No customers found in the database. Insert customers first.")
    conn.close()
    exit(1)

print(f"[INFO] Found {len(customer_ids)} customers. Generating {TOTAL_BOOKINGS} bookings...")

# ── Build booking list ───────────────────────────────────────────
bookings = []

# 495 Delivered bookings
for _ in range(DELIVERED_COUNT):
    cid     = random.choice(customer_ids)
    etype   = random.choice(event_types)
    edate   = random_date_past(730)
    venue   = random_venue()
    pkg     = random.choice(package_types)
    total, advance, balance = random_amounts(pkg)
    status  = delivered_status
    created = random_datetime_past(730)
    bookings.append((cid, etype, edate, venue, pkg, total, advance, balance, status, created))

# 35 Pending bookings
for _ in range(PENDING_COUNT):
    cid     = random.choice(customer_ids)
    etype   = random.choice(event_types)
    # Pending events: recent or upcoming dates
    edate   = (date.today() - timedelta(days=random.randint(0, 90))).strftime("%Y-%m-%d")
    venue   = random_venue()
    pkg     = random.choice(package_types)
    total, advance, balance = random_amounts(pkg)
    status  = random.choice(pending_statuses)
    created = random_datetime_past(90)
    bookings.append((cid, etype, edate, venue, pkg, total, advance, balance, status, created))

# Shuffle so pending and delivered are mixed
random.shuffle(bookings)

# ── Insert into DB ───────────────────────────────────────────────
inserted = 0
failed   = 0

for b in bookings:
    try:
        cur.execute(
            """
            INSERT INTO bookings
              (customer_id, event_type, event_date, venue, package_type,
               total_amount, advance_amount, balance_amount, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            b
        )
        inserted += 1
    except Exception as e:
        failed += 1
        print(f"[SKIP] {e}")

conn.commit()

# ── Summary query ────────────────────────────────────────────────
cur.execute("SELECT COUNT(*) FROM bookings")
total_in_db = cur.fetchone()[0]

cur.execute("SELECT status, COUNT(*) FROM bookings GROUP BY status")
status_counts = cur.fetchall()

cur.close()
conn.close()

print()
print("=" * 45)
print(f"  Inserted : {inserted}")
print(f"  Failed   : {failed}")
print(f"  Total in DB (bookings) : {total_in_db}")
print("-" * 45)
print("  Status Breakdown:")
for s, c in status_counts:
    print(f"    {s:<15} : {c}")
print("=" * 45)
print(f"[DB] {DB_PATH}")
