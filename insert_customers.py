import sqlite3
import random
from datetime import datetime, timedelta
import os

# ── Configuration ────────────────────────────────────────────────
DB_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'photo_studio.db')

# ── Data pools ───────────────────────────────────────────────────
first_names = [
    "Arun","Priya","Karthik","Suresh","Ramesh","Deepa","Divya","Vinoth",
    "Anand","Vignesh","Vijay","Ajith","Surya","Kamal","Rajini","Dhanush",
    "Simbu","Trisha","Nayanthara","Samantha","Sneha","Kavya","Swathi",
    "Ashok","Sanjay","Manoj","Prabhu","Kannan","Gopi","Balaji","Ganesh",
    "Murugan","Senthil","Saravanan","Prakash","Muthu","Raja","Sekar",
    "Lakshmi","Saraswathi","Parvathi","Meena","Kala","Shanthi","Geetha",
    "Anitha","Sunitha","Kavitha","Sujatha","Vani","Mala","Latha","Sathya",
    "Bharathi","Thilaga","Nithya","Ranjith","Selvam","Pandian","Arumugam",
]

last_names = [
    "Kumar","Raj","Kannan","Swamy","Natarajan","Krishnan","Iyer",
    "Pillai","Gounder","Chettiar","Thevar","Nadar","Reddy","Naidu",
    "S","R","K","M","V","A","P","T","N","B","C","D","G","L",
]

cities = [
    "Chennai","Madurai","Trichy","Thanjavur","Thiruvarur",
    "Nagapattinam","Kumbakonam","Salem","Erode","Coimbatore",
    "Tirunelveli","Vellore","Karur","Cuddalore","Villupuram",
    "Sivagangai","Dindigul","Ramanathapuram","Pudukkottai","Mayiladuthurai",
]

streets = [
    "Anna Nagar","Gandhi Street","Bharathi Nagar","Kamarajar Salai",
    "Main Road","Cross Street","Periyar Nagar","Bazaar Street",
    "South Street","North Street","East Street","West Street",
    "Netaji Road","Nehru Street","TNHB Colony","Housing Board",
    "Raja Street","Kovil Street","Market Street","Temple Road",
]

domains = ["gmail.com","yahoo.com","outlook.com","hotmail.com"]

# ── Helpers ──────────────────────────────────────────────────────
def random_phone():
    first = random.choice(["6","7","8","9"])
    rest  = "".join(str(random.randint(0,9)) for _ in range(9))
    return first + rest

def random_date():
    days_ago = random.randint(0, 365)
    return (datetime.now() - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")

# ── Generate records ─────────────────────────────────────────────
used_phones  = set()
used_emails  = set()
customers    = []

attempts = 0
while len(customers) < 360 and attempts < 10000:
    attempts += 1
    fname = random.choice(first_names)
    lname = random.choice(last_names)
    name  = f"{fname} {lname}"

    phone = random_phone()
    if phone in used_phones:
        continue

    email = f"{fname.lower()}{lname.lower()}{random.randint(1,9999)}@{random.choice(domains)}"
    if email in used_emails:
        continue

    door   = random.randint(1, 999)
    street = random.choice(streets)
    city   = random.choice(cities)
    addr   = f"{door} {street}, {city}"

    created = random_date()

    used_phones.add(phone)
    used_emails.add(email)
    customers.append((name, phone, email, addr, created))

# ── Insert into SQLite ───────────────────────────────────────────
if not os.path.exists(DB_PATH):
    print(f"[ERROR] Database not found at: {DB_PATH}")
    print("Make sure you have run the Flask app at least once to create the DB.")
    exit(1)

conn = sqlite3.connect(DB_PATH)
cur  = conn.cursor()

inserted = 0
skipped  = 0
for c in customers:
    try:
        cur.execute(
            """
            INSERT INTO customers (customer_name, phone, email, address, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            c
        )
        inserted += 1
    except sqlite3.IntegrityError:
        skipped += 1

conn.commit()
cur.close()
conn.close()

print(f"[OK] Done! Inserted: {inserted} | Skipped (duplicates): {skipped}")
print(f"[DB] Database: {DB_PATH}")
