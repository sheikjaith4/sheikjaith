# config.py - Application Configuration

import os


class Config:
    """Base configuration class."""

    # Secret key for session management - change this in production
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'photo_studio_secret_key_2024'

    # MySQL Database URI
    # Format: mysql+pymysql://username:password@host:port/database_name
    # URI format: mysql+pymysql://username:password@host/database
    # Leave password empty if MySQL root has no password (e.g. XAMPP/WAMP default)
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///photo_studio.db'

    # Disable SQLAlchemy modification tracking (saves memory)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Admin credentials (in production, use hashed passwords from DB)
    ADMIN_USERNAME = 'sheik'
    ADMIN_PASSWORD = 'admin123'

    # Pagination - items per page
    ITEMS_PER_PAGE = 20


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False


# Active configuration
config = DevelopmentConfig
