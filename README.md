# 📷 Photo Studio Management System

A **complete, production-quality photo studio management system** built with Python Flask, MySQL, and Bootstrap 5. Designed as a professional admin dashboard to manage customers and bookings efficiently.

---

## 🌟 Features

- ✅ **Admin Authentication** – Secure session-based login/logout
- 👥 **Customer Management** – Full CRUD (Create, Read, Update, Delete)
- 📅 **Booking Management** – Full CRUD with status tracking
- 📊 **Live Dashboard** – Real-time statistics cards
- 🔍 **Search & Filter** – Multi-field search across customers and bookings
- 📄 **Pagination** – 20 records per page with navigation
- 🔒 **Route Protection** – All dashboard routes require login
- ⚡ **Auto-calculated Balance** – Balance = Total − Advance (live JS)
- 🎨 **Responsive UI** – Bootstrap 5 with Bootstrap Icons
- ⚠️ **Error Pages** – Friendly 404 and 500 error pages
- 💬 **Flash Messages** – Success/error feedback for every action

---

## 🛠️ Technology Stack

| Layer       | Technology            |
|-------------|----------------------|
| Backend     | Python Flask 3.x     |
| Database    | MySQL                |
| ORM         | Flask-SQLAlchemy     |
| Frontend    | HTML5, Bootstrap 5   |
| Icons       | Bootstrap Icons      |
| Auth        | Flask Sessions       |
| Driver      | PyMySQL              |

---

## 📂 Project Structure

```
photo_studio/
├── app.py               # Main Flask application & routes
├── config.py            # App configuration (DB URI, secret key)
├── database.py          # SQLAlchemy db instance
├── models.py            # ORM models: Customer, Booking
├── requirements.txt     # Python dependencies
├── README.md            # Project documentation
├── templates/
│   ├── base.html        # Base layout with navbar
│   ├── login.html       # Admin login page
│   ├── dashboard.html   # Statistics + recent bookings
│   ├── customers.html   # Customer list with search
│   ├── customer_form.html  # Add/Edit customer form
│   ├── bookings.html    # Booking list with filters
│   ├── booking_form.html   # Add/Edit booking form
│   ├── 404.html         # Not found error page
│   └── 500.html         # Server error page
├── static/
│   ├── css/style.css    # Custom styles
│   └── js/script.js     # Custom JavaScript
└── instance/            # Flask instance folder
```

---

## ⚙️ Installation

### 1. Clone or Download the Project

```bash
cd photo_studio
```

### 2. Create a Python Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 🗄️ MySQL Setup

### Step 1: Open MySQL and create the database

```sql
CREATE DATABASE photo_studio_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### Step 2: Update Database URI in `config.py`

```python
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://YOUR_USERNAME:YOUR_PASSWORD@localhost/photo_studio_db'
```

Replace `YOUR_USERNAME` and `YOUR_PASSWORD` with your MySQL credentials.

> **Note:** Tables are created automatically on first run via `db.create_all()`.

---

## ▶️ How to Run

```bash
python app.py
```

Open your browser and navigate to:

```
http://127.0.0.1:5000
```

---

## 🔐 Default Login Credentials

| Field    | Value      |
|----------|------------|
| Username | `admin`    |
| Password | `admin123` |

> ⚠️ Change these in `config.py` before deploying to production.

---

## 📋 Database Schema

### `customers` table

| Column        | Type         | Notes          |
|---------------|--------------|----------------|
| customer_id   | INT (PK)     | Auto-increment |
| customer_name | VARCHAR(150) | Required       |
| phone         | VARCHAR(20)  | Unique         |
| email         | VARCHAR(150) | Optional       |
| address       | TEXT         | Optional       |
| created_at    | DATETIME     | Auto-set       |

### `bookings` table

| Column         | Type          | Notes             |
|----------------|---------------|-------------------|
| booking_id     | INT (PK)      | Auto-increment    |
| customer_id    | INT (FK)      | References customers |
| event_type     | VARCHAR(100)  | Required          |
| event_date     | DATE          | Required          |
| venue          | VARCHAR(255)  | Optional          |
| package_type   | VARCHAR(100)  | Optional          |
| total_amount   | DECIMAL(10,2) | Required          |
| advance_amount | DECIMAL(10,2) | Must ≤ total      |
| balance_amount | DECIMAL(10,2) | Auto-calculated   |
| status         | ENUM          | Booked/Shooting/Editing/Album Ready/Delivered |
| created_at     | DATETIME      | Auto-set          |

---

## 📸 Screenshots

> _Add screenshots of your running application here._

- [ ] Login Page
- [ ] Dashboard with Statistics
- [ ] Customer List
- [ ] Add/Edit Customer Form
- [ ] Booking List with Filters
- [ ] Add/Edit Booking Form

---

## 🚀 Future Enhancements

- [ ] Password hashing with `bcrypt` for secure admin credentials
- [ ] Multi-user support with roles (Admin, Staff)
- [ ] PDF invoice generation for bookings
- [ ] Email notifications on booking status change
- [ ] Image gallery management per booking
- [ ] Revenue reports with charts (Chart.js)
- [ ] WhatsApp reminder integration
- [ ] Calendar view for bookings

---

## 📄 License

This project is open-source and free to use for educational purposes.

---

*Built with ❤️ for a college internship project.*
