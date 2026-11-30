"""Database models. The only data our app stores: user accounts and the data
users create."""
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    points = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=now)

    saved_trails = db.relationship("SavedTrail", backref="user", cascade="all, delete-orphan") # each one takes us to their class
    hikes = db.relationship("HikeLog", backref="user", cascade="all, delete-orphan") # backref allows us to access the user from saved_trails w bel aaks kamen
    reviews = db.relationship("RestaurantReview", backref="user", cascade="all, delete-orphan") # cascade ensures that when a user is deleted, their saved trails and hikes are also deleted.
    redemptions = db.relationship("Redemption", backref="user", cascade="all, delete-orphan") 


class SavedTrail(db.Model):
    """A member's saved trail with an optional personal note."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    trail_id = db.Column(db.String(30), nullable=False)      # id from A's trail data
    trail_name = db.Column(db.String(255), nullable=False)
    note = db.Column(db.String(300), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=now)
    __table_args__ = (db.UniqueConstraint("user_id", "trail_id",
                                          name="uniq_user_trail"),)


class HikeLog(db.Model):
    IN_PROGRESS = "in_progress"      # these are the statusesa hike can have  
    VERIFIED = "verified"            # start and finish checkins passed, full points
    SELF_REPORTED = "self_reported"  # logged manually, 50% points

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    trail_id = db.Column(db.String(30), nullable=False)
    trail_name = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), nullable=False)

    hike_date = db.Column(db.Date, nullable=False)     
    started_at = db.Column(db.DateTime)                 
    finished_at = db.Column(db.DateTime)                
    start_lat = db.Column(db.Float)
    start_lon = db.Column(db.Float)
    finish_lat = db.Column(db.Float)
    finish_lon = db.Column(db.Float)

    # trail stats at the time of the hike
    km = db.Column(db.Float, nullable=False, default=0)
    gain_m = db.Column(db.Float, nullable=False, default=0)
    difficulty = db.Column(db.String(10), nullable=False, default="Easy")
    est_hours = db.Column(db.Float, nullable=False, default=0)

    points = db.Column(db.Integer, nullable=False, default=0)   # points awarded
    created_at = db.Column(db.DateTime, nullable=False, default=now)


class RestaurantReview(db.Model):
  
    id = db.Column(db.Integer, primary_key=True) # this is the id of the review 
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    restaurant_id = db.Column(db.String(30), nullable=False)   # from OpenStreetMap 
    restaurant_name = db.Column(db.String(255), nullable=False)
    rating = db.Column(db.Integer, nullable=False)              
    comment = db.Column(db.String(500), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=now) 
    updated_at = db.Column(db.DateTime, nullable=False, default=now, onupdate=now)
    __table_args__ = (db.UniqueConstraint("user_id", "restaurant_id", # reject 2 reviews from the same user for the same restaurant
                                          name="uniq_user_restaurant"),)


class Reward(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    category = db.Column(db.String(20), nullable=False)   
    description = db.Column(db.String(300), nullable=False, default="")
    cost = db.Column(db.Integer, nullable=False)          # in points
    stock = db.Column(db.Integer, nullable=False) 


class Redemption(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    reward_id = db.Column(db.Integer, db.ForeignKey("reward.id"), nullable=False)
    points_spent = db.Column(db.Integer, nullable=False)
    code = db.Column(db.String(20), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now)
    reward = db.relationship("Reward") # takes us to the reward that was redeemed 

    