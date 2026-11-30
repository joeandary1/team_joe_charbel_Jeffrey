"""
reset_db.py -- rebuild the LOCAL database from models.py and seed the rewards.
Run after pulling or changing models.py:  python reset_db.py
Deletes all local data. Never run it on Render.
"""

from app import app
from models import db
from seed_rewards import seed_if_empty

with app.app_context():
    db.drop_all()
    db.create_all()
    added = seed_if_empty()
    print(f"Database reset: all tables created from models.py ({added} rewards seeded).")
