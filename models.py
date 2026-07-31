# models.py - SQLAlchemy ORM Models

from datetime import datetime
from database import db


class Customer(db.Model):
    """
    Customer model representing a photo studio client.
    One customer can have many bookings.
    """
    __tablename__ = 'customers'

    customer_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=True)
    email = db.Column(db.String(150), nullable=True)
    address = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # One-to-many relationship: one customer -> many bookings
    bookings = db.relationship(
        'Booking',
        backref='customer',
        lazy=True,
        cascade='all, delete-orphan'
    )

    @property
    def formatted_id(self):
        """Returns customer ID in format CM + YEAR + 5 DIGITS (e.g., CM202600187)"""
        year = self.created_at.year if self.created_at else datetime.now().year
        return f"CM{year}{self.customer_id:05d}"

    def __repr__(self):
        return f'<Customer {self.customer_name}>'


class Booking(db.Model):
    """
    Booking model representing a photo shoot event booking.
    Each booking belongs to one customer.
    """
    __tablename__ = 'bookings'

    booking_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey('customers.customer_id', ondelete='CASCADE'),
        nullable=False
    )
    event_type = db.Column(db.String(100), nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    venue = db.Column(db.String(255), nullable=True)
    package_type = db.Column(db.String(100), nullable=True)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    advance_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    balance_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)

    # Linked Staff for Analytics
    photographer_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    editor_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=True)
    source = db.Column(db.String(50), default='Website') # Website, AI Chat, Walk-in

    # Status choices (Expanded for Pipeline Analytics)
    STATUS_CHOICES = [
        'Enquiry', 'Booking Confirmed', 'Advance Paid', 'Shoot Scheduled',
        'Shoot Completed', 'Photos Uploaded', 'Photo Selection',
        'Editing', 'Album Design', 'Printing', 'Ready For Delivery', 'Delivered'
    ]

    status = db.Column(
        db.String(50),
        nullable=False,
        default='Booking Confirmed'
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def formatted_id(self):
        """Returns booking ID in format CM + YEAR + 5 DIGITS (e.g., CM202600187)"""
        year = self.created_at.year if self.created_at else datetime.now().year
        return f"CM{year}{self.booking_id:05d}"

    def __repr__(self):
        return f'<Booking {self.booking_id} - {self.event_type}>'


class Staff(db.Model):
    """
    Staff model for tracking Photographer and Editor performance.
    """
    __tablename__ = 'staff'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), nullable=False) # Photographer, Editor
    rating = db.Column(db.Float, default=4.5)
    join_date = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    photographer_bookings = db.relationship('Booking', foreign_keys=[Booking.photographer_id], backref='photographer', lazy=True)
    editor_bookings = db.relationship('Booking', foreign_keys=[Booking.editor_id], backref='editor', lazy=True)

    def __repr__(self):
        return f'<Staff {self.name} - {self.role}>'


class Enquiry(db.Model):
    """
    Tracking lead conversions.
    """
    __tablename__ = 'enquiries'
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20))
    event_type = db.Column(db.String(100))
    status = db.Column(db.String(50), default='Pending') # Pending, Converted, Cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AiChatLog(db.Model):
    """
    Logging AI Chatbot interactions for analytics.
    """
    __tablename__ = 'ai_chat_logs'
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.Text)
    resolved_by_ai = db.Column(db.Boolean, default=True)
    response_time = db.Column(db.Float) # In seconds
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Package(db.Model):
    """
    Package model representing a photography/videography package catalog item.
    """
    __tablename__ = 'packages'

    package_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), nullable=False)  # e.g., Wedding, Birthday
    price = db.Column(db.Numeric(10, 2), nullable=False)
    duration = db.Column(db.String(100), nullable=False)
    rating = db.Column(db.Float, default=4.8)
    inclusions = db.Column(db.Text, nullable=False)  # comma-separated lists of equipment/services
    details = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<Package {self.name} - {self.category}>'


class Event(db.Model):
    """
    Event model representing a specific event package for management.
    """
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.Text, nullable=True)
    delivery_days = db.Column(db.Integer, nullable=True)
    duration = db.Column(db.String(100), nullable=True) # Added
    rating = db.Column(db.Float, default=4.8)           # Added
    cover_image = db.Column(db.String(255), nullable=True)
    gallery_images = db.Column(db.Text, nullable=True)  # JSON string of image paths
    services = db.Column(db.Text, nullable=True)        # JSON string of included services
    status = db.Column(db.String(20), default='Active') # Active or Inactive
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'event_name': self.event_name,
            'category': self.category,
            'price': float(self.price),
            'description': self.description,
            'delivery_days': self.delivery_days,
            'duration': self.duration,
            'rating': self.rating,
            'cover_image': self.cover_image,
            'gallery_images': self.gallery_images,
            'services': self.services,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

    def __repr__(self):
        return f'<Event {self.event_name} - {self.category}>'


class EmailLog(db.Model):
    """
    Tracking all automated emails sent to customers with expanded metadata.
    """
    __tablename__ = 'email_logs'
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.booking_id'), nullable=True)
    customer_name = db.Column(db.String(150))
    event_name = db.Column(db.String(100))
    recipient_email = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text)
    status = db.Column(db.String(20), default='Sent') # Sent, Pending, Failed
    error_message = db.Column(db.Text)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<EmailLog to {self.recipient_email} - {self.status}>'


class EmailSettings(db.Model):
    """
    Admin configuration for SMTP server and Razorpay.
    """
    __tablename__ = 'email_settings'
    id = db.Column(db.Integer, primary_key=True, default=1)
    smtp_host = db.Column(db.String(255))
    smtp_port = db.Column(db.Integer, default=587)
    smtp_user = db.Column(db.String(255))
    smtp_pass = db.Column(db.String(255))
    sender_email = db.Column(db.String(255))
    sender_name = db.Column(db.String(255), default='AI Photo Studio')
    enabled = db.Column(db.Boolean, default=True)

    # Razorpay Settings
    razorpay_enabled = db.Column(db.Boolean, default=False)
    razorpay_key_id = db.Column(db.String(255))
    razorpay_key_secret = db.Column(db.String(255))
    razorpay_live_mode = db.Column(db.Boolean, default=False)
    razorpay_auto_capture = db.Column(db.Boolean, default=True)


class Payment(db.Model):
    """
    Tracking all payments made via Razorpay.
    """
    __tablename__ = 'payments'
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.booking_id'), nullable=False)
    razorpay_order_id = db.Column(db.String(255), nullable=False)
    razorpay_payment_id = db.Column(db.String(255))
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(10), default='INR')
    status = db.Column(db.String(50), default='Created') # Created, Captured, Failed, Refunded
    payment_type = db.Column(db.String(50)) # Advance, Balance, Full
    method = db.Column(db.String(50)) # UPI, Card, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship back to booking
    booking = db.relationship('Booking', backref=db.backref('payment_records', lazy=True))

    def __repr__(self):
        return f'<Payment {self.razorpay_order_id} - {self.status}>'


class SmsLog(db.Model):
    """
    History of all SMS notifications sent to customers.
    """
    __tablename__ = 'sms_history'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.customer_id'), nullable=True)
    customer_name = db.Column(db.String(150))
    mobile_number = db.Column(db.String(20), nullable=False)
    event_name = db.Column(db.String(100))
    notification_type = db.Column(db.String(100))
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='Sent') # Sent, Pending, Failed
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<SmsLog to {self.mobile_number} - {self.status}>'


class WhatsappLog(db.Model):
    """
    History of all WhatsApp notifications sent to customers.
    """
    __tablename__ = 'whatsapp_history'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.customer_id'), nullable=True)
    customer_name = db.Column(db.String(150))
    mobile_number = db.Column(db.String(20), nullable=False)
    event_name = db.Column(db.String(100))
    notification_type = db.Column(db.String(100))
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='Sent') # Sent, Pending, Failed
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<WhatsappLog to {self.mobile_number} - {self.status}>'

