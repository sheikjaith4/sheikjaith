from app import app
from database import db
from models import Customer
from datetime import datetime

with app.app_context():
    dummy_customers = [
        {
            'customer_name': 'karthik',
            'phone': '9840123456',
            'email': 'karthik@example.com',
            'address': '12/4 chennai',
            'created_at': datetime(2026, 7, 20)
        },
        {
            'customer_name': 'suresh',
            'phone': '9940987654',
            'email': 'suresh@yahoo.com',
            'address': '45/1 madurai',
            'created_at': datetime(2026, 7, 19)
        },
        {
            'customer_name': 'priya',
            'phone': '9003112233',
            'email': 'priya@gmail.com',
            'address': '8/2 coimbatore',
            'created_at': datetime(2026, 7, 18)
        },
        {
            'customer_name': 'arun',
            'phone': '9176445566',
            'email': 'arun.k@hotmail.com',
            'address': '5/10 trichy',
            'created_at': datetime(2026, 7, 17)
        }
    ]

    for data in dummy_customers:
        # Check if exists first to avoid unique constraint error
        if not Customer.query.filter_by(phone=data['phone']).first():
            customer = Customer(**data)
            db.session.add(customer)
            
    try:
        db.session.commit()
        print("Additional dummy data added successfully!")
    except Exception as e:
        db.session.rollback()
        print("Error adding dummy data:", e)
