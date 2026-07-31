# database.py - Database initialization

from flask_sqlalchemy import SQLAlchemy

# Create a single SQLAlchemy instance to be used across the app
db = SQLAlchemy()
