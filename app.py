# app.py - Main Flask Application Entry Point

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from sqlalchemy import or_
from config import config
from database import db
from models import Customer, Booking, Event, Staff, Enquiry, AiChatLog, EmailLog, EmailSettings, Payment, SmsLog, WhatsappLog
import studio_ai
from datetime import datetime, timedelta
from math import ceil
import json
import csv
import io
import smtplib
try:
    import razorpay
except ImportError:
    razorpay = None
import hmac
import hashlib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from sqlalchemy import func, case
import random


import os

def seed_packages_data():
    """Seed initial package catalog details into the packages database table."""
    from models import Package
    category_bases = {
        'Wedding': 29999,
        'Reception': 19999,
        'Engagement': 14999,
        'Birthday': 9999,
        'Baby Shoot': 6999,
        'Maternity': 14999,
        'Pre Wedding': 19999,
        'Corporate': 24999,
        'Graduation': 9999,
        'Temple Events': 12999,
        'Outdoor Shoot': 19999,
        'Fashion Shoot': 19999,
        'College Event': 15999
    }
    for category, base_price in category_bases.items():
        # Silver
        p_silver = Package(
            name=f'{category} Silver',
            category=category,
            price=base_price,
            duration='1 Day (6 Hours)' if category not in ['Baby Shoot', 'Maternity'] else '2 Hours',
            rating=4.7,
            inclusions='1 Traditional Photographer, 1 Standard Photo Book (12x12), 150 edited high-res digital photos, Full event video record',
            details=f'Budget-friendly {category.lower()} package focusing on capturing essential event details.'
        )
        
        # Gold
        p_gold = Package(
            name=f'{category} Gold',
            category=category,
            price=round(base_price * 1.7),
            duration='Full Event Coverage (10 Hours)' if category not in ['Baby Shoot', 'Maternity'] else '3 Hours',
            rating=4.8,
            inclusions='1 Candid Photographer, 1 Traditional Photographer, 1 Cinematic Videographer, 2 Premium Albums (12x15), 5-Min Highlight Video, Soft copies of all photos',
            details=f'Perfect balance of candid event photography and cinematic storytelling for your {category.lower()}.'
        )
        
        # Platinum
        p_platinum = Package(
            name=f'{category} Platinum',
            category=category,
            price=round(base_price * 2.7),
            duration='2 Days Full Coverage' if category not in ['Baby Shoot', 'Maternity'] else '4 Hours',
            rating=4.9,
            inclusions='2 Candid Photographers, 1 Traditional Photographer, 2 Cinematic Videographers, 3 Premium Handcrafted Leather Albums (12x18), Drone (4K) Aerial Shoot, Live Streaming, LED Wall support',
            details=f'Our signature elite package for {category.lower()}. Complete luxury coverage with premium cinematography and albums.'
        )
        
        db.session.add(p_silver)
        db.session.add(p_gold)
        db.session.add(p_platinum)
        
    try:
        db.session.commit()
        print("Initial package catalog seeded successfully!")
    except Exception as e:
        db.session.rollback()
        print("Error seeding packages:", e)


def seed_events_from_catalogue():
    """Seed the events table with the initial catalogue mock data."""
    from models import Event
    if Event.query.count() > 0:
        return

    catalogue_data = [
        {
            'name': 'Royal Wedding Platinum',
            'category': 'Wedding',
            'price': 79999,
            'rating': 4.9,
            'duration': '2 Days',
            'image': 'https://images.unsplash.com/photo-1519741497674-611481863552?auto=format&fit=crop&q=80&w=800',
            'services': ['2 Candid Photographers', '1 Traditional Photographer', '2 Cinematic Videographers', 'Pre-Wedding & Post-Wedding Shoots', 'Drone (4K) Aerial Shoot Included', '3 Premium Handcrafted Leather Albums (12x18)', '100% Retouched High-Res Photos'],
            'details': 'Our flagship wedding package designed for royalty. Complete two-day coverage capturing every ritual from pre-wedding preparations to the grand reception with top-tier equipment.'
        },
        {
            'name': 'Elite Wedding Gold',
            'category': 'Wedding',
            'price': 49999,
            'rating': 4.8,
            'duration': '1.5 Days',
            'image': 'https://images.unsplash.com/photo-1583939003579-730e3918a45a?auto=format&fit=crop&q=80&w=800',
            'services': ['1 Candid Photographer', '1 Traditional Photographer', '1 Cinematic Videographer', '1 Traditional Videographer', '2 Premium Hardcover Albums (12x15)', 'Edited Highlight Video (5 mins)', 'Soft copies of all photos'],
            'details': 'Perfect balance of classic wedding photography and cinematic storytelling. Covers the main wedding ceremonies and reception.'
        },
        {
            'name': 'Classic Wedding Silver',
            'category': 'Wedding',
            'price': 29999,
            'rating': 4.7,
            'duration': '1 Day',
            'image': 'https://images.unsplash.com/photo-1606800052052-a08af7148866?auto=format&fit=crop&q=80&w=800',
            'services': ['1 Traditional Photographer', '1 Traditional Videographer', '1 Standard Album (12x12)', 'Full-length wedding video record', 'Edited digital copies (300+)'],
            'details': 'Budget-friendly wedding package focusing on capturing essential moments traditionally and beautifully.'
        },
        {
            'name': 'Luxury Pre-Wedding Shoot',
            'category': 'Pre Wedding',
            'price': 29999,
            'rating': 4.9,
            'duration': '1 Day',
            'image': 'https://images.unsplash.com/photo-1511285560929-80b456fea0bc?auto=format&fit=crop&q=80&w=800',
            'services': ['2 Portrait Photographers', 'Cinematic Teaser Video (2 mins)', '3 Outfit Changes (Self-provided)', '1 Premium Pre-wedding Album', 'Save the Date video invite'],
            'details': 'Express your love story against beautiful scenic backdrops. Features drone footage and cinematic slow-motions.'
        },
        {
            'name': 'Standard Pre-Wedding Shoot',
            'category': 'Pre Wedding',
            'price': 19999,
            'rating': 4.7,
            'duration': 'Half Day',
            'image': 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&q=80&w=800',
            'services': ['1 Portrait Photographer', '1 Videographer', '2 Outfit Changes', '30 edited digital portraits', 'Digital video invitation'],
            'details': 'Charming, intimate session to capture romantic moments before the big day.'
        },
        {
            'name': 'Little Steps Baby Session',
            'category': 'Baby Shower',
            'price': 6999,
            'rating': 4.9,
            'duration': '2 Hours',
            'image': 'https://images.unsplash.com/photo-1544161515-4ab6ce6db874?auto=format&fit=crop&q=80&w=800',
            'services': ['Thematic studio set-ups (3 options)', 'Props provided (baskets, toys, outfits)', 'Candid baby portrait specialist', '15 fully edited high-res digital files', 'Framed desk portrait (8x10)'],
            'details': 'A gentle, patient photoshoot capturing the adorable innocence of your little one in our temperature-controlled studio.'
        },
        {
            'name': 'Golden Glow Maternity',
            'category': 'Others',
            'price': 14999,
            'rating': 4.8,
            'duration': '3 Hours',
            'image': 'https://images.unsplash.com/photo-1551854838-212c50b4c184?auto=format&fit=crop&q=80&w=800',
            'services': ['Gown styling assistance', 'Professional makeup & hair included', 'Partner & sibling participation', '1 Custom Maternity Album (8x10)', '20 edited digital copies'],
            'details': 'Celebrate the beautiful journey to motherhood with stunning, styled portraits in premium gowns and setups.'
        },
        {
            'name': 'Grand Birthday Bash',
            'category': 'Birthday',
            'price': 9999,
            'rating': 4.8,
            'duration': '4 Hours',
            'image': 'https://images.unsplash.com/photo-1530103862676-de8c9debad1d?auto=format&fit=crop&q=80&w=800',
            'services': ['1 Candid Event Photographer', 'Stage decoration & cake-cutting coverage', 'Photo booth (digital copies shared)', '1 Birthday Photo Album', 'All raw files provided'],
            'details': 'Make your birthday party unforgettable. Complete event coverage capturing guests, activities, and smiles.'
        },
        {
            'name': 'Corporate Summit Premium',
            'category': 'Corporate Event',
            'price': 44999,
            'rating': 4.9,
            'duration': 'Full Day',
            'image': 'https://images.unsplash.com/photo-1511578314322-379afb476865?auto=format&fit=crop&q=80&w=800',
            'services': ['2 Event Photographers', '1 Videographer for highlights', 'Dynamic keynotes and guest coverage', 'Executive headshots setup on-site', 'Next-day delivery of PR photos', '4K event highlight video (3 mins)'],
            'details': 'High-end coverage for annual meetings, summits, and corporate dinners. Professional, sharp imagery suitable for PR and social media.'
        },
        {
            'name': 'Mega College Fest Platinum',
            'category': 'College Event',
            'price': 39999,
            'rating': 4.8,
            'duration': 'Full Day',
            'image': 'https://images.unsplash.com/photo-1523580494863-6f3031224c94?auto=format&fit=crop&q=80&w=800',
            'services': ['3 Event Photographers', '2 Cinematic Videographers', 'Live Stage Performance Coverage', 'Drone Crowd Shots', 'Social Media Real-time Previews', 'Full Event After-movie (10 mins)'],
            'details': 'Electrifying coverage for college fests, symposiums, and cultural days. We capture the youth energy, stage performances, and crowd vibes with cinematic precision.'
        }
    ]

    for item in catalogue_data:
        event = Event(
            event_name=item['name'],
            category=item['category'],
            price=item['price'],
            rating=item['rating'],
            duration=item['duration'],
            cover_image=item['image'],
            services=json.dumps(item['services']),
            description=item['details'],
            status='Active'
        )
        db.session.add(event)

    try:
        db.session.commit()
        print("Events from catalogue seeded successfully!")
    except Exception as e:
        db.session.rollback()
        print("Error seeding events:", e)


def seed_analytics_data():
    """Seed dummy analytics data for testing the SaaS dashboard."""
    from models import Staff, Enquiry, AiChatLog, Booking

    # 1. Seed Staff
    if Staff.query.count() == 0:
        photographers = ['Arjun Das', 'Vikram Seth', 'Priya Mani', 'Karthik Raja']
        editors = ['Suriya', 'Anirudh', 'Anu Vardhan']
        for p in photographers:
            db.session.add(Staff(name=p, role='Photographer', rating=4.8))
        for e in editors:
            db.session.add(Staff(name=e, role='Editor', rating=4.6))
        db.session.commit()

    # 2. Seed Enquiries & Customers
    if Customer.query.count() == 0:
        names = ['Surya Reddy', 'Alex Pandian', 'Sathya Murthy', 'Meera Jasmine', 'Karthik Sivakumar']
        for i, name in enumerate(names):
            db.session.add(Customer(
                customer_name=name,
                phone=f'90872334{i:02d}',
                email=f'{name.lower().replace(" ", ".")}@example.com',
                address='T.Nagar, Chennai'
            ))
        db.session.commit()

    if Enquiry.query.count() == 0:
        events = ['Wedding', 'Birthday', 'Maternity', 'Pre Wedding']
        for i in range(50):
            db.session.add(Enquiry(
                customer_name=f'Lead {i}',
                phone=f'98765000{i:02d}',
                event_type=events[i % 4],
                status='Pending' if i % 3 != 0 else 'Converted'
            ))
        db.session.commit()

    # 3. Seed AI Chat Logs
    if AiChatLog.query.count() == 0:
        for i in range(100):
            db.session.add(AiChatLog(
                message='Query',
                resolved_by_ai=True if i % 5 != 0 else False,
                response_time=1.2 + (i % 10) / 10
            ))
        db.session.commit()

    # 4. Seed some Bookings if empty
    if Booking.query.count() == 0:
        customers = Customer.query.limit(5).all()
        staff_photographers = Staff.query.filter_by(role='Photographer').all()
        staff_editors = Staff.query.filter_by(role='Editor').all()

        if customers and staff_photographers and staff_editors:
            event_types = ['Wedding', 'Birthday', 'Maternity', 'Pre Wedding']
            for i, c in enumerate(customers):
                b = Booking(
                    customer_id=c.customer_id,
                    event_type=event_types[i % 4],
                    event_date=(datetime.utcnow() + timedelta(days=i*10)).date(),
                    venue='Grand Palace, Chennai',
                    package_type='Gold',
                    total_amount=35000 + (i*5000),
                    advance_amount=10000,
                    balance_amount=25000 + (i*5000),
                    status='Delivered' if i == 0 else 'Shooting' if i == 1 else 'Booking Confirmed',
                    photographer_id=staff_photographers[i % len(staff_photographers)].id,
                    editor_id=staff_editors[i % len(staff_editors)].id
                )
                db.session.add(b)
            db.session.commit()


def seed_payments_data():
    """Seed dummy payment data for testing the Financial Dashboard."""
    from models import Payment, Booking
    if Payment.query.count() > 0:
        return

    bookings = Booking.query.filter(
        Booking.status.in_(['Delivered', 'Ready For Delivery', 'Advance Paid', 'Editing'])
    ).limit(20).all()

    for i, b in enumerate(bookings):
        # Add Advance Payment
        db.session.add(Payment(
            booking_id=b.booking_id,
            razorpay_order_id=f"order_{random.getrandbits(32)}",
            razorpay_payment_id=f"pay_{random.getrandbits(32)}",
            amount=b.advance_amount,
            status='Captured' if i % 5 != 0 else 'Failed',
            payment_type='Advance',
            method='UPI' if i % 2 == 0 else 'Card',
            created_at=datetime.utcnow() - timedelta(days=random.randint(1, 30))
        ))

        # Add Balance Payment for Delivered ones
        if b.status == 'Delivered' and i % 3 != 0:
            db.session.add(Payment(
                booking_id=b.booking_id,
                razorpay_order_id=f"order_{random.getrandbits(32)}",
                razorpay_payment_id=f"pay_{random.getrandbits(32)}",
                amount=b.balance_amount,
                status='Captured',
                payment_type='Balance',
                method='UPI',
                created_at=datetime.utcnow() - timedelta(days=random.randint(1, 5))
            ))

    try:
        db.session.commit()
        print("Payment history seeded successfully!")
    except Exception as e:
        db.session.rollback()
        print("Error seeding payments:", e)


def create_app():
    """Application factory function."""
    base_dir = os.path.abspath(os.path.dirname(__file__))
    template_dir = os.path.join(base_dir, 'templates')
    static_dir = os.path.join(base_dir, 'static')
    app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
    app.config.from_object(config)

    # Initialize extensions
    db.init_app(app)

    # Register timedelta globally for Jinja templates
    app.jinja_env.globals.update(timedelta=timedelta)

    # Create all database tables on startup if they don't exist
    with app.app_context():
        # EMERGENCY FIX: In a real project we use Migrations.
        from sqlalchemy import inspect
        inspector = inspect(db.engine)

        # Check if tables are out of sync with models
        recreate_needed = False
        table_names = inspector.get_table_names()
        if 'bookings' in table_names:
            cols = [c['name'] for c in inspector.get_columns('bookings')]
            if 'photographer_id' not in cols: recreate_needed = True

        if 'email_logs' in table_names:
            cols = [c['name'] for c in inspector.get_columns('email_logs')]
            if 'customer_name' not in cols: recreate_needed = True

        if 'email_settings' in table_names:
            cols = [c['name'] for c in inspector.get_columns('email_settings')]
            if 'razorpay_enabled' not in cols: recreate_needed = True

        if 'payments' not in table_names:
            recreate_needed = True

        if 'sms_history' not in table_names:
            recreate_needed = True

        if recreate_needed:
            print("Database schema out of sync. Recreating all tables...")
            db.drop_all()
            db.create_all()
        else:
            db.create_all()
        from models import Package, Event
        if Package.query.count() == 0:
            seed_packages_data()
        if Event.query.count() == 0:
            seed_events_from_catalogue()
        seed_analytics_data()
        seed_payments_data()

    return app


app = create_app()

# ---------------------------------------------------------------------------
# Email Service Helper
# ---------------------------------------------------------------------------

def send_status_email(booking, status_type):
    """
    Sends a professional HTML email based on booking status.
    """
    settings = EmailSettings.query.get(1)
    if not settings:
        settings = EmailSettings(id=1)
        db.session.add(settings)
        db.session.commit()
    if not settings or not settings.enabled or not settings.smtp_host:
        return False, "Email settings not configured or disabled."

    customer = booking.customer
    if not customer.email:
        return False, "Customer has no email address."

    subject = ""
    html_content = ""

    if status_type == 'Ready For Delivery':
        subject = "🎉 Your Photo Album is Ready for Delivery!"
        html_content = f"""
        <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f0f2f5; padding: 40px 0; margin: 0;">
            <div style="max-width: 650px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 40px rgba(0,0,0,0.1);">

                <!-- HEADER: Dark Purple/Blue Branding -->
                <div style="background: linear-gradient(135deg, #1a0b38 0%, #311b92 100%); padding: 35px 40px; color: #ffffff;">
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td width="60" style="vertical-align: middle;">
                                <div style="background-color: #ffffff; width: 50px; height: 50px; border-radius: 12px; text-align: center; line-height: 50px;">
                                    <span style="font-size: 28px;">📷</span>
                                </div>
                            </td>
                            <td style="padding-left: 20px; vertical-align: middle;">
                                <h1 style="margin: 0; font-size: 22px; letter-spacing: 2px; font-weight: 800; text-transform: uppercase;">AI PHOTO STUDIO</h1>
                                <p style="margin: 5px 0 0; font-size: 13px; color: #b39ddb; text-transform: uppercase; font-weight: 600; letter-spacing: 1px;">Capturing Your Best Moments</p>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- MAIN SECTION -->
                <div style="padding: 45px 40px;">
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td style="vertical-align: top; padding-right: 20px;">
                                <h2 style="color: #1a1a1a; margin: 0 0 15px; font-size: 26px; font-weight: 700;">Hello {customer.customer_name},</h2>
                                <p style="color: #555555; font-size: 16px; line-height: 1.6; margin: 0 0 15px;">Great news! Your photo album is now <br><strong style="color: #311b92; font-size: 18px;">READY FOR DELIVERY.</strong></p>

                                <div style="margin: 25px 0; background-color: #f3f0ff; border-radius: 10px; padding: 15px; border-left: 4px solid #311b92;">
                                    <table width="100%">
                                        <tr>
                                            <td width="30" style="vertical-align: top;"><span style="font-size: 20px;">📅</span></td>
                                            <td style="font-size: 14px; color: #4a148c; font-weight: 600;">You can collect your album from our studio between <strong>10:00 AM and 7:00 PM</strong>.</td>
                                        </tr>
                                    </table>
                                </div>
                                <p style="color: #777777; font-size: 14px; margin-top: 25px;">Thank you for choosing AI Photo Studio.</p>
                            </td>
                            <td width="220" style="vertical-align: middle; text-align: right;">
                                <img src="https://images.unsplash.com/photo-1544161515-4ab6ce6db874?auto=format&fit=crop&q=80&w=400"
                                     alt="Album Preview" width="220" style="border-radius: 12px; box-shadow: 0 15px 35px rgba(0,0,0,0.15); border: 1px solid #eee;">
                            </td>
                        </tr>
                    </table>

                    <!-- ORDER DETAILS GRID -->
                    <div style="margin-top: 50px; border-top: 1px solid #f0f0f0; padding-top: 35px;">
                        <div style="text-align: center; position: relative; margin-bottom: 30px;">
                            <span style="background: #ffffff; padding: 0 15px; color: #311b92; font-size: 13px; font-weight: 800; text-transform: uppercase; letter-spacing: 2px;">Order Details</span>
                        </div>

                        <table width="100%" cellpadding="0" cellspacing="0" style="text-align: center;">
                            <tr>
                                <td width="20%">
                                    <p style="margin: 0; color: #999; font-size: 10px; text-transform: uppercase; font-weight: 700; letter-spacing: 1px;">Order ID</p>
                                    <p style="margin: 5px 0 0; color: #1a1a1a; font-size: 13px; font-weight: 700;">{booking.formatted_id}</p>
                                </td>
                                <td width="20%">
                                    <p style="margin: 0; color: #999; font-size: 10px; text-transform: uppercase; font-weight: 700; letter-spacing: 1px;">Package</p>
                                    <p style="margin: 5px 0 0; color: #1a1a1a; font-size: 13px; font-weight: 700;">{booking.package_type or 'Premium'}</p>
                                </td>
                                <td width="20%">
                                    <p style="margin: 0; color: #999; font-size: 10px; text-transform: uppercase; font-weight: 700; letter-spacing: 1px;">Event Date</p>
                                    <p style="margin: 5px 0 0; color: #1a1a1a; font-size: 13px; font-weight: 700;">{booking.event_date.strftime('%d %b %Y')}</p>
                                </td>
                                <td width="20%">
                                    <p style="margin: 0; color: #999; font-size: 10px; text-transform: uppercase; font-weight: 700; letter-spacing: 1px;">Status</p>
                                    <div style="margin-top: 5px; display: inline-block; background-color: #e8f5e9; color: #2e7d32; font-size: 10px; font-weight: 800; padding: 4px 10px; border-radius: 50px; text-transform: uppercase;">Ready</div>
                                </td>
                                <td width="20%">
                                    <p style="margin: 0; color: #999; font-size: 10px; text-transform: uppercase; font-weight: 700; letter-spacing: 1px;">Amount</p>
                                    <p style="margin: 5px 0 0; color: #1a1a1a; font-size: 13px; font-weight: 700;">₹{booking.total_amount:,.0f}</p>
                                </td>
                            </tr>
                        </table>
                    </div>

                    <!-- INFO FOOTER BOX -->
                    <div style="margin-top: 45px; background-color: #f8fafc; border-radius: 12px; padding: 25px; border: 1px solid #edf2f7;">
                        <table width="100%" cellpadding="0" cellspacing="0">
                            <tr>
                                <td width="50%" style="border-right: 1px solid #e2e8f0; padding-right: 20px;">
                                    <h4 style="margin: 0 0 10px; color: #1a1a1a; font-size: 14px; font-weight: 700;">Studio Address</h4>
                                    <p style="margin: 0; color: #666; font-size: 12px; line-height: 1.6;">
                                        45 Residency Road,<br>
                                        Kumbakonam - 612001<br>
                                        <strong>Phone:</strong> +91 76049 79920
                                    </p>
                                </td>
                                <td width="50%" style="padding-left: 20px;">
                                    <h4 style="margin: 0 0 10px; color: #1a1a1a; font-size: 14px; font-weight: 700;">Need Help?</h4>
                                    <p style="margin: 0; color: #666; font-size: 12px; line-height: 1.8;">
                                        📞 +91 76049 79920<br>
                                        ✉️ support@aiphotostudio.com<br>
                                        💬 Chat on WhatsApp
                                    </p>
                                </td>
                            </tr>
                        </table>
                    </div>

                    <!-- CTA BUTTON -->
                    <div style="text-align: center; margin-top: 40px;">
                        <a href="#" style="background-color: #311b92; color: #ffffff; padding: 18px 45px; text-decoration: none; border-radius: 10px; font-weight: 800; font-size: 14px; display: inline-block; letter-spacing: 1px; box-shadow: 0 10px 25px rgba(49, 27, 146, 0.25);">TRACK YOUR ORDER 📦</a>
                    </div>
                </div>

                <!-- SUB FOOTER -->
                <div style="background-color: #070707; padding: 40px; text-align: center;">
                    <div style="margin-bottom: 20px;">
                        <span style="color: #ffffff; margin: 0 10px; font-size: 18px; font-weight: bold;">f</span>
                        <span style="color: #ffffff; margin: 0 10px; font-size: 18px; font-weight: bold;">i</span>
                        <span style="color: #ffffff; margin: 0 10px; font-size: 18px; font-weight: bold;">y</span>
                        <span style="color: #ffffff; margin: 0 10px; font-size: 18px; font-weight: bold;">w</span>
                    </div>
                    <p style="margin: 0; color: #888; font-size: 12px; font-weight: 500;">Thank you for trusting us!</p>
                    <p style="margin: 10px 0 0; color: #ffffff; font-size: 10px; opacity: 0.6;">© 2026 AI Photo Studio. All rights reserved.</p>
                </div>
            </div>
        </div>
        """
    elif status_type == 'Delivered':
        subject = "Your Order has been Successfully Delivered"
        html_content = f"""
        <div style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f0f2f5; padding: 40px 0; margin: 0;">
            <div style="max-width: 650px; margin: 0 auto; background-color: #ffffff; border-radius: 12px; overflow: hidden; box-shadow: 0 10px 40px rgba(0,0,0,0.1);">

                <!-- HEADER: Dark Purple/Blue Branding -->
                <div style="background: linear-gradient(135deg, #070707 0%, #1a1a1a 100%); padding: 35px 40px; color: #ffffff; border-bottom: 4px solid #4caf50;">
                    <table width="100%" cellpadding="0" cellspacing="0">
                        <tr>
                            <td width="60" style="vertical-align: middle;">
                                <div style="background-color: #ffffff; width: 50px; height: 50px; border-radius: 12px; text-align: center; line-height: 50px;">
                                    <span style="font-size: 28px;">✅</span>
                                </div>
                            </td>
                            <td style="padding-left: 20px; vertical-align: middle;">
                                <h1 style="margin: 0; font-size: 22px; letter-spacing: 2px; font-weight: 800; text-transform: uppercase;">AI PHOTO STUDIO</h1>
                                <p style="margin: 5px 0 0; font-size: 13px; color: #4caf50; text-transform: uppercase; font-weight: 600; letter-spacing: 1px;">Your Memories, Delivered.</p>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- MAIN SECTION -->
                <div style="padding: 45px 40px;">
                    <h2 style="color: #1a1a1a; margin: 0 0 15px; font-size: 26px; font-weight: 700;">Hello {customer.customer_name},</h2>
                    <p style="color: #555555; font-size: 16px; line-height: 1.6; margin: 0 0 25px;">We are happy to confirm that your order <strong style="color: #1a1a1a;">#{booking.formatted_id}</strong> has been <strong style="color: #4caf50;">SUCCESSFULLY DELIVERED.</strong></p>

                    <p style="color: #555555; font-size: 15px; line-height: 1.6; margin: 0 0 25px;">We hope you love the captures and they bring a smile to your face every time you look at them!</p>

                    <p style="color: #777777; font-size: 14px; margin-top: 30px;">Thank you for letting us be part of your special memories. We would love to hear your feedback.</p>

                    <!-- FEEDBACK BUTTONS -->
                    <div style="text-align: center; margin: 40px 0;">
                        <a href="#" style="background-color: #311b92; color: #ffffff; padding: 15px 30px; text-decoration: none; border-radius: 50px; font-weight: bold; margin-right: 15px; display: inline-block;">Give Feedback 💬</a>
                        <a href="#" style="background-color: #ffffff; color: #311b92; border: 2px solid #311b92; padding: 13px 30px; text-decoration: none; border-radius: 50px; font-weight: bold; display: inline-block;">Review on Google ⭐</a>
                    </div>
                </div>

                <!-- SUB FOOTER -->
                <div style="background-color: #070707; padding: 40px; text-align: center;">
                    <p style="margin: 0; color: #888; font-size: 12px; font-weight: 500;">Thank you for trusting us!</p>
                    <p style="margin: 10px 0 0; color: #ffffff; font-size: 10px; opacity: 0.6;">© 2026 AI Photo Studio. All rights reserved.</p>
                </div>
            </div>
        </div>
        """
    else:
        return False, "No template for this status."

    try:
        msg = MIMEMultipart()
        msg['From'] = f"{settings.sender_name} <{settings.sender_email}>"
        msg['To'] = customer.email
        msg['Subject'] = subject
        msg.attach(MIMEText(html_content, 'html'))

        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port)
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_pass)
        server.send_message(msg)
        server.quit()

        # Log success with metadata
        log = EmailLog(
            booking_id=booking.booking_id,
            customer_name=customer.customer_name,
            event_name=booking.event_type,
            recipient_email=customer.email,
            subject=subject,
            message=html_content,
            status='Sent'
        )
        db.session.add(log)
        db.session.commit()
        return True, "Email sent successfully."
    except Exception as e:
        # Log failure with metadata
        log = EmailLog(
            booking_id=booking.booking_id,
            customer_name=customer.customer_name,
            event_name=booking.event_type,
            recipient_email=customer.email,
            subject=subject,
            message=html_content,
            status='Failed',
            error_message=str(e)
        )
        db.session.add(log)
        db.session.commit()
        return False, str(e)


def send_direct_email(recipient_email, subject, body, customer_name="Direct", event_name="General"):
    """Sends a non-template direct email and logs it."""
    settings = EmailSettings.query.get(1)
    if not settings or not settings.enabled or not settings.smtp_host:
        return False, "Email settings not configured or disabled."

    try:
        msg = MIMEMultipart()
        msg['From'] = f"{settings.sender_name} <{settings.sender_email}>"
        msg['To'] = recipient_email
        msg['Subject'] = subject

        # High-contrast wrapper for direct emails
        html_content = f"""
        <div style="font-family: 'Inter', sans-serif; background-color: #000; color: #fff; padding: 40px; border: 1px solid #333; border-radius: 15px;">
            <h2 style="color: #D4AF37;">Message from ClickMagic</h2>
            <div style="font-size: 16px; line-height: 1.6; margin: 20px 0;">{body}</div>
            <hr style="border: 0; border-top: 1px solid #333; margin: 30px 0;">
            <p style="font-size: 12px; color: #888;">© 2026 ClickMagic Photo Studio | Kumbakonam</p>
        </div>
        """
        msg.attach(MIMEText(html_content, 'html'))

        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port)
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_pass)
        server.send_message(msg)
        server.quit()

        log = EmailLog(
            customer_name=customer_name,
            event_name=event_name,
            recipient_email=recipient_email,
            subject=subject,
            message=html_content,
            status='Sent'
        )
        db.session.add(log)
        db.session.commit()
        return True, "Email sent."
    except Exception as e:
        log = EmailLog(
            customer_name=customer_name,
            event_name=event_name,
            recipient_email=recipient_email,
            subject=subject,
            message=body,
            status='Failed',
            error_message=str(e)
        )
        db.session.add(log)
        db.session.commit()
        return False, str(e)

# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------

from functools import wraps


def login_required(f):
    """Decorator to protect routes that require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def page_not_found(e):
    """Render a friendly 404 error page."""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_server_error(e):
    """Render a friendly 500 error page."""
    return render_template('500.html'), 500


# ---------------------------------------------------------------------------
# Authentication Routes
# ---------------------------------------------------------------------------

@app.route('/')
def catalogue():
    """Render the public catalogue page with dynamic event data."""
    active_events = Event.query.filter_by(status='Active').all()
    events_json = [e.to_dict() for e in active_events]
    return render_template('catalogue.html', events_json=events_json)


@app.route('/api/public/book', methods=['POST'])
def public_book():
    """Handle public booking requests from the catalogue page."""
    try:
        data = request.get_json() or {}
        customer_name = data.get('customer_name', '').strip()
        phone = data.get('phone', '').strip()
        email = data.get('email', '').strip() or None
        address = data.get('address', '').strip() or None
        
        event_type = data.get('event_type', '').strip()
        event_date_str = data.get('event_date', '').strip()
        package_type = data.get('package_type', '').strip()
        venue = data.get('venue', '').strip() or None
        
        if not customer_name or not phone or not event_type or not event_date_str:
            return {'success': False, 'message': 'Missing required fields: Name, Phone, Event Type, and Date are required.'}, 400
            
        try:
            event_date = datetime.strptime(event_date_str, '%Y-%m-%d').date()
        except ValueError:
            return {'success': False, 'message': 'Invalid date format. Use YYYY-MM-DD.'}, 400
            
        # Standard Package Rates
        package_rates = {
            'Wedding': {'Silver': 29999, 'Gold': 49999, 'Platinum': 79999},
            'Reception': {'Silver': 19999, 'Gold': 34999, 'Platinum': 54999},
            'Engagement': {'Silver': 14999, 'Gold': 24999, 'Platinum': 39999},
            'Birthday': {'Silver': 9999, 'Gold': 17999, 'Platinum': 29999},
            'Baby Shoot': {'Silver': 6999, 'Gold': 12999, 'Platinum': 19999},
            'Maternity': {'Silver': 14999, 'Gold': 24999, 'Platinum': 39999},
            'Corporate': {'Silver': 24999, 'Gold': 44999, 'Platinum': 69999},
            'Graduation': {'Silver': 9999, 'Gold': 15999, 'Platinum': 24999},
            'Temple Events': {'Silver': 12999, 'Gold': 19999, 'Platinum': 29999},
            'Outdoor Shoot': {'Silver': 19999, 'Gold': 29999, 'Platinum': 44999},
            'Fashion Shoot': {'Silver': 19999, 'Gold': 34999, 'Platinum': 54999},
            'Pre Wedding': {'Silver': 19999, 'Gold': 29999, 'Platinum': 44999},
            'College Event': {'Silver': 15999, 'Gold': 25999, 'Platinum': 39999}
        }
        
        # Calculate amount based on event_type and package_type
        event_key = event_type
        found_key = None
        for key in package_rates:
            if key.lower() == event_key.lower():
                found_key = key
                break
                
        rates = package_rates.get(found_key or 'Wedding')
        total_amount = rates.get(package_type, 29999)
        
        # Public bookings start as 'Booked' with 0 paid advance initially
        advance_amount = 0.00
        balance_amount = total_amount
        
        # Find or create customer
        customer = Customer.query.filter_by(phone=phone).first()
        if not customer:
            customer = Customer(
                customer_name=customer_name,
                phone=phone,
                email=email,
                address=address
            )
            db.session.add(customer)
            db.session.flush() # get customer_id
            
        # Create booking
        booking = Booking(
            customer_id=customer.customer_id,
            event_type=event_type,
            event_date=event_date,
            venue=venue,
            package_type=package_type,
            total_amount=total_amount,
            advance_amount=advance_amount,
            balance_amount=balance_amount,
            status='Booked'
        )
        db.session.add(booking)
        db.session.commit()
        
        # Return booking ID in the format CM + YEAR + 5 DIGITS (like CM202600125)
        formatted_id = f"CM{datetime.now().year}{booking.booking_id:05d}"
        
        return {
            'success': True,
            'message': 'Booking request submitted successfully!',
            'booking_id': formatted_id,
            'numeric_booking_id': booking.booking_id
        }, 201
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Server error: {str(e)}'}, 500


@app.route('/api/public/track/<string:booking_id>', methods=['GET'])
def public_track(booking_id):
    """Retrieve tracking status for a booking using Booking ID."""
    import re
    from datetime import timedelta
    try:
        numeric_id_str = re.sub(r'\D', '', booking_id)
        booking = None
        if booking_id.isdigit():
            booking = Booking.query.get(int(booking_id))
        
        if not booking and len(numeric_id_str) > 4:
            actual_id_str = numeric_id_str[4:]
            if actual_id_str.isdigit():
                booking = Booking.query.get(int(actual_id_str))
                
        if not booking and numeric_id_str.isdigit():
            booking = Booking.query.get(int(numeric_id_str))
            
        if not booking:
            return {'success': False, 'message': 'Booking not found. Please verify your Order ID.'}, 404
            
        raw_name = booking.customer.customer_name
        masked_name = raw_name[0] + '*' * (len(raw_name) - 1) if len(raw_name) > 1 else raw_name
        
        formatted_id = f"CM{booking.created_at.year}{booking.booking_id:05d}"
        
        status_rank = {
            'Booked': 1,
            'Shooting': 2,
            'Editing': 3,
            'Album Ready': 4,
            'Delivered': 5
        }
        current_rank = status_rank.get(booking.status, 1)
        
        steps = [
            {'name': 'Enquiry Received', 'completed': True, 'date': booking.created_at.strftime('%d %b %Y, %I:%M %p')},
            {'name': 'Booking Confirmed', 'completed': current_rank >= 1, 'date': booking.created_at.strftime('%d %b %Y, %I:%M %p')},
            {'name': 'Advance Payment Received', 'completed': booking.advance_amount > 0 or current_rank > 1, 'date': (booking.created_at + timedelta(hours=2)).strftime('%d %b %Y, %I:%M %p') if (booking.advance_amount > 0 or current_rank > 1) else None},
            {'name': 'Shoot Scheduled', 'completed': current_rank >= 2, 'date': booking.event_date.strftime('%d %b %Y') if current_rank >= 2 else None},
            {'name': 'Shoot Completed', 'completed': current_rank > 2, 'date': booking.event_date.strftime('%d %b %Y') if current_rank > 2 else None},
            {'name': 'Editing in Progress', 'completed': current_rank >= 3, 'date': (booking.event_date + timedelta(days=2)).strftime('%d %b %Y') if current_rank >= 3 else None},
            {'name': 'Album Design', 'completed': current_rank >= 4, 'date': (booking.event_date + timedelta(days=7)).strftime('%d %b %Y') if current_rank >= 4 else None},
            {'name': 'Printing', 'completed': current_rank >= 4, 'date': (booking.event_date + timedelta(days=10)).strftime('%d %b %Y') if current_rank >= 4 else None},
            {'name': 'Ready for Delivery', 'completed': current_rank >= 4, 'date': (booking.event_date + timedelta(days=12)).strftime('%d %b %Y') if current_rank >= 4 else None},
            {'name': 'Delivered', 'completed': current_rank == 5, 'date': (booking.event_date + timedelta(days=14)).strftime('%d %b %Y') if current_rank == 5 else None}
        ]
        
        progress_percentage = {
            'Booked': 20,
            'Shooting': 50,
            'Editing': 70,
            'Album Ready': 90,
            'Delivered': 100
        }.get(booking.status, 10)
        
        return {
            'success': True,
            'booking_id': formatted_id,
            'customer_name': masked_name,
            'event_type': booking.event_type,
            'event_date': booking.event_date.strftime('%d %b %Y'),
            'venue': booking.venue or 'Studio Shoot',
            'package_type': booking.package_type or 'Custom',
            'status': booking.status,
            'progress_percent': progress_percentage,
            'steps': steps
        }
    except Exception as e:
        return {'success': False, 'message': f'Server error: {str(e)}'}, 500


@app.route('/api/public/chat', methods=['POST'])
def public_chat():
    """Handle public client-facing chat queries with session-based state management."""
    try:
        data = request.get_json() or {}
        message = data.get('message', '').strip()
        
        if not message:
            return {'reply': 'Please say something.', 'language': 'english'}, 400
            
        # Get session state dictionary
        state = session.get('public_chat_state')
        if not isinstance(state, dict):
            state = {}
            
        # Process message with state
        response = studio_ai.process_public_message(message, state)
        
        # Save state back to session
        session['public_chat_state'] = state
        session.modified = True
        
        return response
    except Exception as e:
        app.logger.error(f"Error in Public Studio AI: {str(e)}")
        return {
            'reply': 'Sorry, I encountered an internal error processing your request.',
            'language': 'english'
        }, 500


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle admin login."""
    # If already logged in, redirect to dashboard
    if 'logged_in' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        # Validate against config credentials
        if (username == app.config['ADMIN_USERNAME'] and
                password == app.config['ADMIN_PASSWORD']):
            session['logged_in'] = True
            session['username'] = username
            flash('Welcome back! You are now logged in.', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Destroy session and redirect to login."""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))


# ---------------------------------------------------------------------------
# Dashboard Route
# ---------------------------------------------------------------------------

@app.route('/dashboard')
@login_required
def dashboard():
    """Display dashboard with statistics and latest bookings."""
    try:
        # Statistics - all calculated dynamically using ORM
        total_customers = Customer.query.count()
        total_bookings = Booking.query.count()

        # Pending deliveries: any booking not yet 'Delivered'
        pending_deliveries = Booking.query.filter(
            Booking.status != 'Delivered'
        ).count()

        # Delivered events
        delivered_events = Booking.query.filter_by(status='Delivered').count()

        # Latest 5 bookings with customer info, ordered by newest first
        latest_bookings = (
            Booking.query
            .options(db.joinedload(Booking.customer))
            .order_by(Booking.created_at.desc())
            .limit(10)
            .all()
        )

        return render_template(
            'dashboard.html',
            total_customers=total_customers,
            total_bookings=total_bookings,
            pending_deliveries=pending_deliveries,
            delivered_events=delivered_events,
            latest_bookings=latest_bookings
        )
    except Exception as e:
        app.logger.error(f"Dashboard Error: {str(e)}")
        flash(f"Error loading dashboard data: {str(e)}", "danger")
        return render_template('dashboard.html', total_customers=0, total_bookings=0, pending_deliveries=0, delivered_events=0, latest_bookings=[])


@app.route('/admin/enquiries')
@login_required
def admin_enquiries():
    """List all leads/enquiries."""
    enquiries = Enquiry.query.order_by(Enquiry.created_at.desc()).all()
    return render_template('enquiries.html', enquiries=enquiries)


@app.route('/admin/orders')
@login_required
def admin_orders():
    """List all production orders (bookings in progress)."""
    orders = Booking.query.filter(Booking.status != 'Delivered').order_by(Booking.created_at.desc()).all()
    return render_template('orders.html', orders=orders)


# ---------------------------------------------------------------------------
# Customer Routes (CRUD)
# ---------------------------------------------------------------------------

@app.route('/customers')
@login_required
def customers():
    """List all customers with optional search and pagination."""
    search_name = request.args.get('search_name', '').strip()
    search_phone = request.args.get('search_phone', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = app.config['ITEMS_PER_PAGE']

    # Build query with filters
    query = Customer.query

    if search_name:
        query = query.filter(Customer.customer_name.ilike(f'%{search_name}%'))
    if search_phone:
        query = query.filter(Customer.phone.ilike(f'%{search_phone}%'))

    # Order by newest first
    query = query.order_by(Customer.created_at.desc())

    # Pagination
    total = query.count()
    total_pages = ceil(total / per_page) if total > 0 else 1
    customers_list = query.offset((page - 1) * per_page).limit(per_page).all()

    return render_template(
        'customers.html',
        customers=customers_list,
        search_name=search_name,
        search_phone=search_phone,
        page=page,
        total_pages=total_pages,
        total=total
    )


@app.route('/customers/add', methods=['GET', 'POST'])
@login_required
def add_customer():
    """Add a new customer."""
    if request.method == 'POST':
        customer_name = request.form.get('customer_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()

        # Validation
        errors = []
        if not customer_name:
            errors.append('Customer name is required.')
        if not phone:
            errors.append('Phone number is required.')
        else:
            # Check phone uniqueness
            existing = Customer.query.filter_by(phone=phone).first()
            if existing:
                errors.append('A customer with this phone number already exists.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('customer_form.html', action='Add', customer=None,
                                   form_data=request.form)

        # Create and save new customer
        new_customer = Customer(
            customer_name=customer_name,
            phone=phone,
            email=email or None,
            address=address or None
        )
        db.session.add(new_customer)
        db.session.commit()

        flash(f'Customer "{customer_name}" added successfully!', 'success')
        return redirect(url_for('customers'))

    return render_template('customer_form.html', action='Add', customer=None, form_data={})


@app.route('/customers/edit/<int:customer_id>', methods=['GET', 'POST'])
@login_required
def edit_customer(customer_id):
    """Edit an existing customer."""
    customer = Customer.query.get_or_404(customer_id)

    if request.method == 'POST':
        customer_name = request.form.get('customer_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()

        # Validation
        errors = []
        if not customer_name:
            errors.append('Customer name is required.')
        if not phone:
            errors.append('Phone number is required.')
        else:
            # Check phone uniqueness excluding current customer
            existing = Customer.query.filter(
                Customer.phone == phone,
                Customer.customer_id != customer_id
            ).first()
            if existing:
                errors.append('A customer with this phone number already exists.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('customer_form.html', action='Edit',
                                   customer=customer, form_data=request.form)

        # Update customer fields
        customer.customer_name = customer_name
        customer.phone = phone
        customer.email = email or None
        customer.address = address or None
        db.session.commit()

        flash(f'Customer "{customer_name}" updated successfully!', 'success')
        return redirect(url_for('customers'))

    return render_template('customer_form.html', action='Edit',
                           customer=customer, form_data={})


@app.route('/customers/delete/<int:customer_id>', methods=['POST'])
@login_required
def delete_customer(customer_id):
    """Delete a customer (and their bookings via cascade)."""
    customer = Customer.query.get_or_404(customer_id)
    name = customer.customer_name
    db.session.delete(customer)
    db.session.commit()
    flash(f'Customer "{name}" deleted successfully!', 'success')
    return redirect(url_for('customers'))


# ---------------------------------------------------------------------------
# Booking Routes (CRUD)
# ---------------------------------------------------------------------------

@app.route('/bookings')
@login_required
def bookings():
    """List all bookings with optional search, filter, and pagination."""
    search_customer = request.args.get('search_customer', '').strip()
    search_event = request.args.get('search_event', '').strip()
    search_date = request.args.get('search_date', '').strip()
    filter_status = request.args.get('filter_status', '').strip()
    filter_event_type = request.args.get('filter_event_type', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = app.config['ITEMS_PER_PAGE']

    # Build query with joins for customer info
    query = Booking.query.join(Customer)

    # Apply search filters
    if search_customer:
        query = query.filter(
            Customer.customer_name.ilike(f'%{search_customer}%')
        )
    if search_event:
        query = query.filter(
            Booking.event_type.ilike(f'%{search_event}%')
        )
    if search_date:
        try:
            date_obj = datetime.strptime(search_date, '%Y-%m-%d').date()
            query = query.filter(Booking.event_date == date_obj)
        except ValueError:
            flash('Invalid date format. Please use YYYY-MM-DD.', 'warning')

    # Apply dropdown filters
    if filter_status:
        query = query.filter(Booking.status == filter_status)
    if filter_event_type:
        query = query.filter(
            Booking.event_type.ilike(f'%{filter_event_type}%')
        )

    query = query.order_by(Booking.created_at.desc())

    # Pagination
    total = query.count()
    total_pages = ceil(total / per_page) if total > 0 else 1
    bookings_list = query.offset((page - 1) * per_page).limit(per_page).all()

    # Get distinct event types for filter dropdown
    event_types = db.session.query(Booking.event_type).distinct().all()
    event_types = [et[0] for et in event_types]

    settings = EmailSettings.query.get(1)
    rzp_key_id = settings.razorpay_key_id if settings else None

    return render_template(
        'bookings.html',
        bookings=bookings_list,
        search_customer=search_customer,
        search_event=search_event,
        search_date=search_date,
        filter_status=filter_status,
        filter_event_type=filter_event_type,
        status_choices=Booking.STATUS_CHOICES,
        event_types=event_types,
        page=page,
        total_pages=total_pages,
        total=total,
        rzp_key_id=rzp_key_id
    )


@app.route('/bookings/add', methods=['GET', 'POST'])
@login_required
def add_booking():
    """Add a new booking."""
    customers_list = Customer.query.order_by(Customer.customer_name).all()

    if request.method == 'POST':
        customer_id = request.form.get('customer_id', '').strip()
        event_type = request.form.get('event_type', '').strip()
        event_date = request.form.get('event_date', '').strip()
        venue = request.form.get('venue', '').strip()
        package_type = request.form.get('package_type', '').strip()
        total_amount = request.form.get('total_amount', '0').strip()
        advance_amount = request.form.get('advance_amount', '0').strip()
        status = request.form.get('status', 'Booked').strip()

        # Validation
        errors = []
        if not customer_id:
            errors.append('Please select a customer.')
        if not event_type:
            errors.append('Event type is required.')
        if not event_date:
            errors.append('Event date is required.')

        try:
            total_amt = float(total_amount)
            advance_amt = float(advance_amount)
            if advance_amt > total_amt:
                errors.append('Advance amount cannot exceed total amount.')
            balance_amt = round(total_amt - advance_amt, 2)
        except ValueError:
            errors.append('Please enter valid numeric amounts.')
            total_amt = advance_amt = balance_amt = 0

        if status not in Booking.STATUS_CHOICES:
            errors.append('Invalid status selected.')

        parsed_date = None
        if event_date:
            try:
                parsed_date = datetime.strptime(event_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid date format.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template(
                'booking_form.html', action='Add', booking=None,
                customers=customers_list, status_choices=Booking.STATUS_CHOICES,
                form_data=request.form
            )

        # Create new booking
        new_booking = Booking(
            customer_id=int(customer_id),
            event_type=event_type,
            event_date=parsed_date,
            venue=venue or None,
            package_type=package_type or None,
            total_amount=total_amt,
            advance_amount=advance_amt,
            balance_amount=balance_amt,
            status=status
        )
        db.session.add(new_booking)
        db.session.commit()

        flash(f'Booking for "{event_type}" added successfully!', 'success')
        return redirect(url_for('bookings'))

    return render_template(
        'booking_form.html', action='Add', booking=None,
        customers=customers_list, status_choices=Booking.STATUS_CHOICES,
        form_data={}
    )


@app.route('/bookings/edit/<int:booking_id>', methods=['GET', 'POST'])
@login_required
def edit_booking(booking_id):
    """Edit an existing booking."""
    booking = Booking.query.get_or_404(booking_id)
    customers_list = Customer.query.order_by(Customer.customer_name).all()

    if request.method == 'POST':
        customer_id = request.form.get('customer_id', '').strip()
        event_type = request.form.get('event_type', '').strip()
        event_date = request.form.get('event_date', '').strip()
        venue = request.form.get('venue', '').strip()
        package_type = request.form.get('package_type', '').strip()
        total_amount = request.form.get('total_amount', '0').strip()
        advance_amount = request.form.get('advance_amount', '0').strip()
        status = request.form.get('status', 'Booked').strip()

        # Validation
        errors = []
        if not customer_id:
            errors.append('Please select a customer.')
        if not event_type:
            errors.append('Event type is required.')
        if not event_date:
            errors.append('Event date is required.')

        try:
            total_amt = float(total_amount)
            advance_amt = float(advance_amount)
            if advance_amt > total_amt:
                errors.append('Advance amount cannot exceed total amount.')
            balance_amt = round(total_amt - advance_amt, 2)
        except ValueError:
            errors.append('Please enter valid numeric amounts.')
            total_amt = advance_amt = balance_amt = 0

        if status not in Booking.STATUS_CHOICES:
            errors.append('Invalid status selected.')

        parsed_date = None
        if event_date:
            try:
                parsed_date = datetime.strptime(event_date, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid date format.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template(
                'booking_form.html', action='Edit', booking=booking,
                customers=customers_list, status_choices=Booking.STATUS_CHOICES,
                form_data=request.form
            )

        # Update booking fields
        old_status = booking.status
        booking.customer_id = int(customer_id)
        booking.event_type = event_type
        booking.event_date = parsed_date
        booking.venue = venue or None
        booking.package_type = package_type or None
        booking.total_amount = total_amt
        booking.advance_amount = advance_amt
        booking.balance_amount = balance_amt
        booking.status = status
        db.session.commit()

        # Trigger Automated Email if status changed to critical stages
        if status != old_status and status in ['Ready For Delivery', 'Delivered']:
            success, msg = send_status_email(booking, status)
            if success:
                flash(f'Booking updated and {status} email sent to customer.', 'success')
            else:
                flash(f'Booking updated but email failed: {msg}', 'warning')
        else:
            flash(f'Booking updated successfully!', 'success')

        return redirect(url_for('bookings'))

    return render_template(
        'booking_form.html', action='Edit', booking=booking,
        customers=customers_list, status_choices=Booking.STATUS_CHOICES,
        form_data={}
    )


@app.route('/bookings/delete/<int:booking_id>', methods=['POST'])
@login_required
def delete_booking(booking_id):
    """Delete a booking."""
    booking = Booking.query.get_or_404(booking_id)
    event = booking.event_type
    db.session.delete(booking)
    db.session.commit()
    flash(f'Booking for "{event}" deleted successfully!', 'success')
    return redirect(url_for('bookings'))


# ---------------------------------------------------------------------------
# Event Management Routes (CRUD + Extra Features)
# ---------------------------------------------------------------------------

@app.route('/events')
@login_required
def events():
    """List all events with search, filter, and pagination."""
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    status = request.args.get('status', '').strip()
    sort = request.args.get('sort', 'newest')
    page = request.args.get('page', 1, type=int)
    per_page = 10

    query = Event.query

    if search:
        query = query.filter(
            or_(
                Event.event_name.ilike(f'%{search}%'),
                Event.description.ilike(f'%{search}%')
            )
        )
    if category:
        query = query.filter(Event.category == category)
    if status:
        query = query.filter(Event.status == status)

    if sort == 'oldest':
        query = query.order_by(Event.created_at.asc())
    elif sort == 'price_low':
        query = query.order_by(Event.price.asc())
    elif sort == 'price_high':
        query = query.order_by(Event.price.desc())
    else:
        query = query.order_by(Event.created_at.desc())

    total = query.count()
    total_pages = ceil(total / per_page) if total > 0 else 1
    events_list = query.offset((page - 1) * per_page).limit(per_page).all()

    # Get distinct categories for filter
    categories = [
        "Wedding", "Birthday", "Pre Wedding", "Reception", "Engagement",
        "Baby Shower", "House Warming", "Corporate Event", "College Event",
        "Temple Function", "Others"
    ]

    return render_template(
        'events.html',
        events=events_list,
        categories=categories,
        search=search,
        current_category=category,
        current_status=status,
        current_sort=sort,
        page=page,
        total_pages=total_pages,
        total=total
    )


@app.route('/events/add', methods=['GET', 'POST'])
@login_required
def add_event():
    """Create a new event package."""
    categories = [
        "Wedding", "Birthday", "Pre Wedding", "Reception", "Engagement",
        "Baby Shower", "House Warming", "Corporate Event", "College Event",
        "Temple Function", "Others"
    ]
    services_list = [
        "Photography", "Videography", "Drone", "Album",
        "Live Streaming", "LED Wall", "Crane Camera", "Photo Frame"
    ]

    if request.method == 'POST':
        name = request.form.get('event_name', '').strip()
        category = request.form.get('category', '').strip()
        price = request.form.get('price', '0')
        description = request.form.get('description', '').strip()
        delivery_days = request.form.get('delivery_days', '0')
        duration = request.form.get('duration', '').strip()
        rating = request.form.get('rating', '4.8')
        status = request.form.get('status', 'Active')
        selected_services = request.form.getlist('services')

        # Simple file handling (usually you'd save to a folder and store the path)
        cover_image = request.form.get('cover_image', '') # Placeholder for now

        # Validation
        errors = []
        if not name: errors.append("Event Name is required.")
        if not category: errors.append("Category is required.")
        try:
            p_val = float(price)
            if p_val < 0: errors.append("Price cannot be negative.")
        except ValueError:
            errors.append("Invalid price.")

        if errors:
            for e in errors: flash(e, 'danger')
            return render_template('event_form.html', action='Add', categories=categories, services_list=services_list, current_services=selected_services)

        new_event = Event(
            event_name=name,
            category=category,
            price=float(price),
            description=description,
            delivery_days=int(delivery_days) if delivery_days.isdigit() else 0,
            duration=duration,
            rating=float(rating) if rating else 4.8,
            status=status,
            services=json.dumps(selected_services),
            cover_image=cover_image
        )
        db.session.add(new_event)
        db.session.commit()
        flash("Event created successfully!", "success")
        return redirect(url_for('events'))

    return render_template('event_form.html', action='Add', categories=categories, services_list=services_list, current_services=[])


@app.route('/events/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_event(id):
    """Update an existing event."""
    event_item = Event.query.get_or_404(id)
    categories = ["Wedding", "Birthday", "Pre Wedding", "Reception", "Engagement", "Baby Shower", "House Warming", "Corporate Event", "College Event", "Temple Function", "Others"]
    services_list = ["Photography", "Videography", "Drone", "Album", "Live Streaming", "LED Wall", "Crane Camera", "Photo Frame"]

    current_services = json.loads(event_item.services) if event_item.services else []

    if request.method == 'POST':
        event_item.event_name = request.form.get('event_name', '').strip()
        event_item.category = request.form.get('category', '').strip()
        event_item.price = float(request.form.get('price', 0))
        event_item.description = request.form.get('description', '').strip()
        event_item.delivery_days = int(request.form.get('delivery_days', 0))
        event_item.duration = request.form.get('duration', '').strip()
        event_item.rating = float(request.form.get('rating', 4.8))
        event_item.status = request.form.get('status', 'Active')
        event_item.services = json.dumps(request.form.getlist('services'))

        db.session.commit()
        flash("Event updated successfully!", "success")
        return redirect(url_for('events'))

    return render_template('event_form.html', action='Edit', event=event_item, categories=categories, services_list=services_list, current_services=current_services)


@app.route('/events/delete/<int:id>', methods=['POST'])
@login_required
def delete_event(id):
    """Delete an event."""
    event_item = Event.query.get_or_404(id)
    db.session.delete(event_item)
    db.session.commit()
    flash("Event deleted successfully!", "success")
    return redirect(url_for('events'))


@app.route('/events/toggle_status/<int:id>')
@login_required
def toggle_event_status(id):
    """Toggle status between Active and Inactive."""
    event_item = Event.query.get_or_404(id)
    event_item.status = 'Inactive' if event_item.status == 'Active' else 'Active'
    db.session.commit()
    return redirect(url_for('events'))


@app.route('/events/duplicate/<int:id>', methods=['POST'])
@login_required
def duplicate_event(id):
    """Duplicate an existing event."""
    original = Event.query.get_or_404(id)
    new_event = Event(
        event_name=f"{original.event_name} (Copy)",
        category=original.category,
        price=original.price,
        description=original.description,
        delivery_days=original.delivery_days,
        status='Inactive', # Default to inactive for copies
        services=original.services,
        cover_image=original.cover_image,
        gallery_images=original.gallery_images
    )
    db.session.add(new_event)
    db.session.commit()
    flash("Event duplicated successfully!", "success")
    return redirect(url_for('events'))


@app.route('/events/bulk_action', methods=['POST'])
@login_required
def bulk_event_action():
    """Handle bulk delete or status update."""
    event_ids = request.form.getlist('event_ids')
    action = request.form.get('action')

    if not event_ids:
        flash("No events selected.", "warning")
        return redirect(url_for('events'))

    if action == 'delete':
        Event.query.filter(Event.id.in_(event_ids)).delete(synchronize_session=False)
        flash(f"Successfully deleted {len(event_ids)} events.", "success")
    elif action == 'activate':
        Event.query.filter(Event.id.in_(event_ids)).update({Event.status: 'Active'}, synchronize_session=False)
        flash(f"Successfully activated {len(event_ids)} events.", "success")
    elif action == 'deactivate':
        Event.query.filter(Event.id.in_(event_ids)).update({Event.status: 'Inactive'}, synchronize_session=False)
        flash(f"Successfully deactivated {len(event_ids)} events.", "success")

    db.session.commit()
    return redirect(url_for('events'))


@app.route('/events/export/<string:format>')
@login_required
def export_events(format):
    """Export events to CSV or Excel (simulated as CSV for Excel)."""
    events_list = Event.query.all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Name', 'Category', 'Price', 'Status', 'Created Date'])

    for e in events_list:
        writer.writerow([e.id, e.event_name, e.category, float(e.price), e.status, e.created_at.strftime('%Y-%m-%d')])

    output.seek(0)
    filename = f"events_export_{datetime.now().strftime('%Y%m%d')}.csv"

    from flask import Response
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"}
    )


@app.route('/admin/bookings/send-ready-mail/<int:booking_id>')
@login_required
def send_ready_mail_route(booking_id):
    """Manually trigger the Ready For Delivery email."""
    booking = Booking.query.get_or_404(booking_id)
    success, msg = send_status_email(booking, 'Ready For Delivery')
    if success:
        flash(f'Professional "Ready for Delivery" email sent to {booking.customer.customer_name}.', 'success')
    else:
        flash(f'Failed to send email: {msg}', 'danger')
    return redirect(url_for('bookings'))


# ---------------------------------------------------------------------------
# Email History & Settings
# ---------------------------------------------------------------------------

@app.route('/admin/email-history')
@login_required
def email_history():
    """View history of all sent automated emails with search and stats."""
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 15

    query = EmailLog.query

    if search:
        query = query.filter(or_(
            EmailLog.customer_name.ilike(f'%{search}%'),
            EmailLog.recipient_email.ilike(f'%{search}%'),
            EmailLog.subject.ilike(f'%{search}%')
        ))

    if status_filter:
        query = query.filter(EmailLog.status == status_filter)

    query = query.order_by(EmailLog.sent_at.desc())

    # Pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    logs = pagination.items

    # Statistics
    stats = {
        'total': EmailLog.query.count(),
        'sent': EmailLog.query.filter_by(status='Sent').count(),
        'pending': EmailLog.query.filter_by(status='Pending').count(),
        'failed': EmailLog.query.filter_by(status='Failed').count(),
        'today': EmailLog.query.filter(func.date(EmailLog.sent_at) == datetime.now().date()).count()
    }

    # Sample data seeding if empty for demo
    if stats['total'] == 0:
        samples = [
            {'name': 'Arun Kumar', 'email': 'arun@gmail.com', 'event': 'Wedding', 'subject': 'Album Ready', 'status': 'Sent'},
            {'name': 'Priya', 'email': 'priya@gmail.com', 'event': 'Reception', 'subject': 'Album Ready', 'status': 'Pending'},
            {'name': 'Rahim', 'email': 'rahim@gmail.com', 'event': 'Engagement', 'subject': 'Album Ready', 'status': 'Failed', 'error': 'SMTP connection timeout'}
        ]
        for s in samples:
            db.session.add(EmailLog(
                customer_name=s['name'],
                recipient_email=s['email'],
                event_name=s['event'],
                subject=s['subject'],
                status=s['status'],
                message="<p>Dear Customer, your album is ready.</p>",
                error_message=s.get('error')
            ))
        db.session.commit()
        return redirect(url_for('email_history'))

    return render_template(
        'email_history.html',
        logs=logs,
        stats=stats,
        pagination=pagination,
        search=search,
        status_filter=status_filter
    )


@app.route('/admin/email-logs/retry/<int:log_id>', methods=['POST'])
@login_required
def retry_email(log_id):
    """Retry sending a failed email from history."""
    log = EmailLog.query.get_or_404(log_id)
    booking = Booking.query.get(log.booking_id) if log.booking_id else None

    # Handle Direct Messages (No linked booking)
    if not booking and not log.booking_id:
        success, msg = send_direct_email(
            log.recipient_email,
            log.subject,
            log.message,
            log.customer_name,
            log.event_name
        )
        if success:
            flash("Email resent successfully!", "success")
        else:
            flash(f"Retry failed: {msg}", "danger")
        return redirect(url_for('email_history'))

    if not booking:
        flash("Cannot retry: Linked booking not found.", "danger")
        return redirect(url_for('email_history'))

    # Determine template type from log metadata
    status_type = 'Ready For Delivery' if 'Ready for Delivery' in log.subject else 'Delivered'

    success, msg = send_status_email(booking, status_type)
    if success:
        flash("Email resent successfully!", "success")
    else:
        flash(f"Retry failed: {msg}", "danger")

    return redirect(url_for('email_history'))


@app.route('/admin/email-logs/view/<int:log_id>')
@login_required
def get_email_content(log_id):
    """Get HTML content of a logged email."""
    log = EmailLog.query.get_or_404(log_id)
    return {"content": log.message, "subject": log.subject}


@app.route('/admin/email-logs')
@login_required
def email_logs_redirect():
    """Redirect old route to new professional history page."""
    return redirect(url_for('email_history'))


@app.route('/admin/email/compose', methods=['POST'])
@login_required
def compose_email():
    """Handle direct email composition from admin."""
    recipient = request.form.get('recipient', '').strip()
    subject = request.form.get('subject', '').strip()
    body = request.form.get('message', '').strip()
    customer_name = request.form.get('customer_name', 'Direct Message').strip()

    if not recipient or not subject or not body:
        flash("Recipient, Subject, and Message are required.", "danger")
        return redirect(url_for('email_history'))

    success, msg = send_direct_email(recipient, subject, body, customer_name)
    if success:
        flash("Email sent and logged successfully!", "success")
    else:
        flash(f"Failed to send email: {msg}", "danger")

    return redirect(url_for('email_history'))


@app.route('/admin/email-settings', methods=['GET', 'POST'])
@login_required
def email_settings():
    """Configure SMTP and Razorpay settings."""
    settings = EmailSettings.query.get(1)
    if not settings:
        settings = EmailSettings(id=1)
        db.session.add(settings)
        db.session.commit()

    if request.method == 'POST':
        # SMTP
        settings.smtp_host = request.form.get('smtp_host')
        settings.smtp_port = int(request.form.get('smtp_port') or 587)
        settings.smtp_user = request.form.get('smtp_user')
        settings.smtp_pass = request.form.get('smtp_pass')
        settings.sender_email = request.form.get('sender_email')
        settings.sender_name = request.form.get('sender_name')
        settings.enabled = 'enabled' in request.form

        # Razorpay
        settings.razorpay_enabled = 'razorpay_enabled' in request.form
        settings.razorpay_key_id = request.form.get('razorpay_key_id')
        settings.razorpay_key_secret = request.form.get('razorpay_key_secret')
        settings.razorpay_live_mode = 'razorpay_live_mode' in request.form
        settings.razorpay_auto_capture = 'razorpay_auto_capture' in request.form

        db.session.commit()
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('email_settings'))

    return render_template('email_settings.html', settings=settings)


# ---------------------------------------------------------------------------
# Razorpay Payments PRO Dashboard
# ---------------------------------------------------------------------------

@app.route('/admin/payments-pro')
@login_required
def payments_pro():
    """Premium Razorpay Payments Dashboard matching the requested UI."""
    settings = EmailSettings.query.get(1)
    if not settings:
        settings = EmailSettings(id=1)
        db.session.add(settings)
        db.session.commit()

    # KPI Data
    total_payments = db.session.query(db.func.sum(Payment.amount)).filter_by(status='Captured').scalar() or 0
    advance_payments = db.session.query(db.func.sum(Payment.amount)).filter_by(status='Captured', payment_type='Advance').scalar() or 0
    balance_payments = db.session.query(db.func.sum(Payment.amount)).filter_by(status='Captured', payment_type='Balance').scalar() or 0
    failed_payments = db.session.query(db.func.sum(Payment.amount)).filter_by(status='Failed').scalar() or 0
    refunds = db.session.query(db.func.sum(Payment.amount)).filter_by(status='Refunded').scalar() or 0

    total_count = Payment.query.count()
    success_count = Payment.query.filter_by(status='Captured').count()
    success_rate = (success_count / total_count * 100) if total_count > 0 else 100

    # Payment History
    history = Payment.query.order_by(Payment.created_at.desc()).all()

    # Latest Captured Payment for Bottom Section
    latest_payment = Payment.query.filter_by(status='Captured').order_by(Payment.created_at.desc()).first()

    return render_template(
        'payments_pro.html',
        settings=settings,
        total_payments=total_payments,
        advance_payments=advance_payments,
        balance_payments=balance_payments,
        failed_payments=failed_payments,
        refunds=refunds,
        success_rate=success_rate,
        history=history,
        latest_payment=latest_payment,
        timedelta=timedelta
    )


def get_razorpay_client():
    """Helper to initialize Razorpay client with database settings."""
    if razorpay is None:
        return None
    settings = EmailSettings.query.get(1)
    if not settings or not settings.razorpay_key_id or not settings.razorpay_key_secret:
        return None
    try:
        return razorpay.Client(auth=(settings.razorpay_key_id, settings.razorpay_key_secret))
    except:
        return None


@app.route('/api/razorpay/test-connection')
@login_required
def razorpay_test_connection():
    """Test if Razorpay keys are valid by making a simple API call."""
    client = get_razorpay_client()
    if not client:
        return {'success': False, 'message': 'Razorpay SDK not found or keys not configured.'}
    try:
        # Fetching a single order as a test
        client.order.all({'count': 1})
        return {'success': True, 'message': 'Connected Successfully!'}
    except Exception as e:
        return {'success': False, 'message': f'Connection Failed: {str(e)}'}


@app.route('/api/razorpay/create-order', methods=['POST'])
@login_required
def razorpay_create_order():
    """Create a new Razorpay Order for a booking."""
    data = request.json
    booking_id = data.get('booking_id')
    amount = float(data.get('amount', 0))
    payment_type = data.get('payment_type', 'Advance')

    booking = Booking.query.get_or_404(booking_id)
    client = get_razorpay_client()

    if not client:
        return {'success': False, 'message': 'Razorpay integration is not configured.'}, 400

    try:
        order_data = {
            'amount': int(amount * 100), # amount in paise
            'currency': 'INR',
            'receipt': f'rcpt_{booking_id}_{int(datetime.utcnow().timestamp())}',
            'payment_capture': 1 if EmailSettings.query.get(1).razorpay_auto_capture else 0
        }
        order = client.order.create(data=order_data)

        # Save payment record as 'Created'
        new_payment = Payment(
            booking_id=booking_id,
            razorpay_order_id=order['id'],
            amount=amount,
            payment_type=payment_type,
            status='Created'
        )
        db.session.add(new_payment)
        db.session.commit()

        return {'success': True, 'order': order}
    except Exception as e:
        return {'success': False, 'message': f'Order creation failed: {str(e)}'}, 500


@app.route('/api/razorpay/verify-payment', methods=['POST'])
@login_required
def razorpay_verify_payment():
    """Verify payment signature and update booking/payment records."""
    data = request.json
    razorpay_order_id = data.get('razorpay_order_id')
    razorpay_payment_id = data.get('razorpay_payment_id')
    razorpay_signature = data.get('razorpay_signature')

    settings = EmailSettings.query.get(1)
    if not settings:
        return {'success': False, 'message': 'Settings not found.'}, 500

    # Verification
    client = get_razorpay_client()
    if not client:
        return {'success': False, 'message': 'Razorpay not configured.'}, 400

    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })

        # Signature verified
        payment = Payment.query.filter_by(razorpay_order_id=razorpay_order_id).first()
        if not payment:
            return {'success': False, 'message': 'Payment record not found in database.'}, 404

        payment.status = 'Captured'
        payment.razorpay_payment_id = razorpay_payment_id

        booking = payment.booking
        if payment.payment_type == 'Advance':
            booking.advance_amount = float(booking.advance_amount) + float(payment.amount)
            booking.status = 'Advance Paid'
        else:
            booking.advance_amount = float(booking.advance_amount) + float(payment.amount)
            booking.status = 'Delivered' # Or fully paid

        booking.balance_amount = float(booking.total_amount) - float(booking.advance_amount)

        db.session.commit()
        return {'success': True}
    except Exception as e:
        return {'success': False, 'message': f'Signature verification failed: {str(e)}'}, 400


@app.route('/api/razorpay/webhook', methods=['POST'])
def razorpay_webhook():
    """Handle Razorpay Webhooks."""
    settings = EmailSettings.query.get(1)
    if not settings:
        settings = EmailSettings(id=1)
        db.session.add(settings)
        db.session.commit()
    if not settings or not settings.razorpay_key_secret:
        return "Not configured", 400

    webhook_body = request.data.decode('utf-8')
    signature = request.headers.get('X-Razorpay-Signature')

    # Verification logic (simplified for implementation)
    # In production, use razorpay library's verify_webhook_signature

    data = request.json
    event = data.get('event')

    if event == 'payment.captured':
        payment_id = data['payload']['payment']['entity']['id']
        order_id = data['payload']['payment']['entity']['order_id']

        payment_record = Payment.query.filter_by(razorpay_order_id=order_id).first()
        if payment_record:
            payment_record.status = 'Captured'
            payment_record.razorpay_payment_id = payment_id

            # Update booking status
            booking = payment_record.booking
            if payment_record.payment_type == 'Advance':
                booking.status = 'Advance Paid'
                booking.advance_amount = payment_record.amount
            elif payment_record.payment_type == 'Balance':
                booking.status = 'Delivered' # Or Fully Paid

            db.session.commit()

    return {"status": "ok"}


# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Analytics PRO Dashboard
# ---------------------------------------------------------------------------

@app.route('/analytics-pro')
@login_required
def analytics_pro():
    """Native Flask Analytics Dashboard using Chart.js."""
    try:
        # Aggregated Stats
        total_customers = Customer.query.count()
        total_bookings = Booking.query.count()
        total_revenue = db.session.query(db.func.sum(Booking.total_amount)).scalar() or 0
        ready_for_delivery = Booking.query.filter_by(status='Ready For Delivery').count()

        # Revenue by Category (Pie Chart Data)
        revenue_data = db.session.query(
            Booking.event_type,
            db.func.sum(Booking.total_amount)
        ).group_by(Booking.event_type).all()

        # Booking Trends (Last 6 Months)
        trends = db.session.query(
            db.func.strftime('%Y-%m', Booking.created_at).label('month'),
            db.func.count(Booking.booking_id)
        ).group_by('month').order_by('month').limit(6).all()

        return render_template(
            'analytics_pro.html',
            total_customers=total_customers,
            total_bookings=total_bookings,
            total_revenue=total_revenue,
            ready_for_delivery=ready_for_delivery,
            revenue_labels=[r[0] for r in revenue_data],
            revenue_values=[float(r[1] or 0) for r in revenue_data],
            trend_labels=[t[0] for t in trends],
            trend_values=[t[1] for t in trends]
        )
    except Exception as e:
        app.logger.error(f"Analytics PRO Error: {str(e)}")
        flash(f"Error loading analytics: {str(e)}", "danger")
        return redirect(url_for('dashboard'))

# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------

@app.route('/studio-ai')
@login_required
def studio_ai_page():
    """Render the Studio AI chatbot assistant page."""
    return render_template('studio_ai.html')


@app.route('/studio-ai/chat', methods=['POST'])
@login_required
def studio_ai_chat():
    """Handle chat requests and return responses from the NLP engine."""
    data = request.get_json() or {}
    message = data.get('message', '').strip()
    
    if not message:
        return {'reply': 'Please say something.', 'language': 'english'}, 400
        
    try:
        response = studio_ai.process_message(message)
        return response
    except Exception as e:
        app.logger.error(f"Error in Studio AI: {str(e)}")
        return {
            'reply': 'Sorry, I encountered an internal error processing your request.',
            'language': 'english'
        }, 500



# ---------------------------------------------------------------------------
# SMS & WhatsApp Notifications
# ---------------------------------------------------------------------------

@app.route('/admin/notifications')
@login_required
def admin_notifications():
    """Render the SMS & WhatsApp Notifications dashboard with filters."""
    search = request.args.get('search', '').strip()
    platform = request.args.get('platform', '').strip() # SMS, WhatsApp
    status = request.args.get('status', '').strip() # Sent, Pending, Failed
    date_str = request.args.get('date', '').strip()

    customers = Customer.query.order_by(Customer.customer_name).all()

    # Base Queries
    sms_query = SmsLog.query
    wa_query = WhatsappLog.query

    # Search Filtering
    if search:
        sms_query = sms_query.filter(SmsLog.customer_name.ilike(f'%{search}%'))
        wa_query = wa_query.filter(WhatsappLog.customer_name.ilike(f'%{search}%'))

    # Status Filtering
    if status:
        sms_query = sms_query.filter(SmsLog.status == status)
        wa_query = wa_query.filter(WhatsappLog.status == status)

    # Date Filtering
    if date_str:
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            sms_query = sms_query.filter(func.date(SmsLog.created_at) == date_obj)
            wa_query = wa_query.filter(func.date(WhatsappLog.created_at) == date_obj)
        except ValueError:
            pass

    # KPI Stats
    sms_sent = SmsLog.query.filter_by(status='Sent').count()
    wa_sent = WhatsappLog.query.filter_by(status='Sent').count()
    pending = SmsLog.query.filter_by(status='Pending').count() + WhatsappLog.query.filter_by(status='Pending').count()
    failed = SmsLog.query.filter_by(status='Failed').count() + WhatsappLog.query.filter_by(status='Failed').count()

    # Combined History
    history = []
    if not platform or platform == 'SMS':
        sms_logs = sms_query.order_by(SmsLog.created_at.desc()).limit(100).all()
        for l in sms_logs:
            history.append({'type': 'SMS', 'data': l, 'created_at': l.created_at})

    if not platform or platform == 'WhatsApp':
        wa_logs = wa_query.order_by(WhatsappLog.created_at.desc()).limit(100).all()
        for l in wa_logs:
            history.append({'type': 'WhatsApp', 'data': l, 'created_at': l.created_at})

    history = sorted(history, key=lambda x: x['created_at'], reverse=True)

    return render_template(
        'notifications.html',
        customers=customers,
        stats={'sms': sms_sent, 'wa': wa_sent, 'pending': pending, 'failed': failed},
        history=history,
        search=search,
        current_platform=platform,
        current_status=status,
        current_date=date_str
    )


@app.route('/api/notifications/send', methods=['POST'])
@login_required
def api_send_notification():
    """API endpoint to send SMS/WhatsApp notifications."""
    data = request.json
    customer_id = data.get('customer_id')
    mobile = data.get('mobile')
    msg_body = data.get('message')
    platforms = data.get('platforms', []) # ['sms', 'whatsapp']
    notif_type = data.get('notif_type', 'Custom')
    event_name = data.get('event_name', 'General')

    customer = Customer.query.get(customer_id) if customer_id else None
    customer_name = customer.customer_name if customer else data.get('customer_name', 'Guest')

    results = []

    if 'sms' in platforms:
        # Mock sending SMS
        new_log = SmsLog(
            customer_id=customer_id,
            customer_name=customer_name,
            mobile_number=mobile,
            event_name=event_name,
            notification_type=notif_type,
            message=msg_body,
            status='Sent'
        )
        db.session.add(new_log)
        results.append('SMS Sent')

    if 'whatsapp' in platforms:
        # Mock sending WhatsApp
        new_log = WhatsappLog(
            customer_id=customer_id,
            customer_name=customer_name,
            mobile_number=mobile,
            event_name=event_name,
            notification_type=notif_type,
            message=msg_body,
            status='Sent'
        )
        db.session.add(new_log)
        results.append('WhatsApp Sent')

    # Workflow Integration: If "Album Ready", update first matching booking
    if notif_type == 'Album Ready for Collection' and customer:
        booking = Booking.query.filter_by(customer_id=customer.customer_id).filter(Booking.status != 'Delivered').order_by(Booking.created_at.desc()).first()
        if booking:
            booking.status = 'Ready For Delivery'

    db.session.commit()
    return {'success': True, 'results': results}


@app.route('/api/notifications/resend/<string:platform>/<int:log_id>', methods=['POST'])
@login_required
def api_resend_notification(platform, log_id):
    """Resend a notification from history."""
    try:
        if platform == 'SMS':
            old_log = SmsLog.query.get_or_404(log_id)
            new_log = SmsLog(
                customer_id=old_log.customer_id,
                customer_name=old_log.customer_name,
                mobile_number=old_log.mobile_number,
                event_name=old_log.event_name,
                notification_type=old_log.notification_type,
                message=old_log.message,
                status='Sent'
            )
            db.session.add(new_log)
        else:
            old_log = WhatsappLog.query.get_or_404(log_id)
            new_log = WhatsappLog(
                customer_id=old_log.customer_id,
                customer_name=old_log.customer_name,
                mobile_number=old_log.mobile_number,
                event_name=old_log.event_name,
                notification_type=old_log.notification_type,
                message=old_log.message,
                status='Sent'
            )
            db.session.add(new_log)

        db.session.commit()
        return {'success': True}
    except Exception as e:
        return {'success': False, 'message': str(e)}, 500


@app.route('/api/notifications/delete/<string:platform>/<int:log_id>', methods=['POST'])
@login_required
def api_delete_notification(platform, log_id):
    """Delete a notification log from history."""
    try:
        if platform == 'SMS':
            log = SmsLog.query.get_or_404(log_id)
        else:
            log = WhatsappLog.query.get_or_404(log_id)

        db.session.delete(log)
        db.session.commit()
        return {'success': True}
    except Exception as e:
        return {'success': False, 'message': str(e)}, 500


# ---------------------------------------------------------------------------
# Run the application
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    app.run(debug=True)
