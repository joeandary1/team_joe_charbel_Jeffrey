"""
<YOUR PROJECT NAME> -- a Flask web app (team project starter).

Content comes from an external API (see api_client.py). The only data stored
is user accounts and their favorites (see models.py). Authentication is
email + password with Flask sessions.

Run locally:   flask run --debug    ->   http://127.0.0.1:5000
"""
import os
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, abort)
from werkzeug.security import generate_password_hash, check_password_hash

from models import (db, User, SavedTrail, HikeLog, RestaurantReview,
                    Reward, Redemption, now)
import points as points_rules
from seed_rewards import seed_if_empty
import api_client
from validators import validate_signup, validate_login

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")


def database_uri():
    """PostgreSQL on Render (DATABASE_URL), else a local SQLite file."""
    url = os.environ.get("DATABASE_URL")
    if url:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        return url
    return "sqlite:///" + os.path.abspath("app.db")


app.config["SQLALCHEMY_DATABASE_URI"] = database_uri()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)
with app.app_context():
    db.create_all()
    seed_if_empty()


@app.context_processor
def inject_globals():
    """Make the logged-in user (and their saved trail ids) available in templates."""
    user = None
    saved_ids = set()
    if "user_id" in session:
        user = db.session.get(User, session["user_id"])
        if user:
            saved_ids = {s.trail_id for s in user.saved_trails} # (loop through the saved trails of the user and get the trail ids)
        else:
            session.clear()  # user no longer exists (e.g. after reset_db.py)
    return {"current_user": user, "saved_ids": saved_ids}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def get_own_or_403(model, row_id):
    """Load a row by id; 404 if it doesn't exist, 403 if it isn't the
    logged-in member's. Use this for EVERY edit/delete of user data."""
    row = db.session.get(model, row_id)
    if row is None:
        abort(404)
    if row.user_id != session["user_id"]:
        abort(403)
    return row


# ---------- content (from your API) --------------------------------
# ==========================================================
# LEBTRAILS - WEBSITE ROUTES
# ==========================================================

# HOMEPAGE

@app.route("/")
def home():

    trails = api_client.get_catalog_trails()

    featured_trails = trails[:4]

    return render_template(
        "home.html",
        trails=featured_trails,
        total_trails=len(trails)
    )


# ALL HIKING TRAILS

@app.route("/trails")
def trails():

    query = request.args.get("q", "").strip()

    all_trails = api_client.search_catalog_trails(query)

    return render_template(
        "results.html",
        trails=all_trails,
        query=query
    )


# INDIVIDUAL TRAIL DETAILS

@app.route("/trails/<trail_id>")
def trail_detail(trail_id):

    trail = api_client.get_catalog_trail(trail_id)

    if not trail:
        abort(404)

    return render_template(
        "detail.html",
        trail=trail
    )

# ===================================================================
# AUTHENTICATION  --  sign-up, log-in, log-out, sessions
# ===================================================================
# Only the user's id is kept in the session (a signed cookie). Passwords are
# stored only as Werkzeug hashes.

def start_session(user):
    session.clear()              # drop anything left from before logging in
    session["user_id"] = user.id


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        errors, data = validate_signup(request.form)

        # Uniqueness checks (only if the field itself is valid).
        if "email" not in errors and \
                User.query.filter_by(email=data["email"]).first():
            errors["email"] = "An account with this email already exists."
        if "username" not in errors and User.query.filter(
                db.func.lower(User.username) == data["username"].lower()).first():
            errors["username"] = "This username is taken."

        if errors:
            return render_template("signup.html", errors=errors, data=data), 400

        user = User(username=data["username"], email=data["email"],
                    password_hash=generate_password_hash(request.form["password"]))
        db.session.add(user)
        db.session.commit()
        start_session(user)
        flash(f"Welcome to LebTrails, {user.username}!")
        return redirect(url_for("home"))

    return render_template("signup.html", errors={}, data={})


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        errors, data = validate_login(request.form)
        if not errors:
            user = User.query.filter_by(email=data["email"]).first()
            if user and check_password_hash(user.password_hash,
                                            request.form["password"]):
                start_session(user)
                flash(f"Welcome back, {user.username}!")
                return redirect(url_for("home"))
            # Same message whether the email or the password was wrong,
            # so nobody can test which emails have accounts.
            errors["password"] = "Invalid email or password."
        return render_template("login.html", errors=errors, data=data), 400

    return render_template("login.html", errors={}, data={})


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("home"))

# saved trails, reviews, hikes & points


@app.route("/saved")
@login_required
def saved():
    rows = SavedTrail.query.filter_by(user_id=session["user_id"]) \
        .order_by(SavedTrail.created_at.desc()).all()
    return render_template("saved.html", saved=rows)

@app.route("/saved/add", methods=["POST"])
@login_required
def saved_add():
    trail_id = request.form.get("trail_id", "").strip()
    trail = api_client.get_catalog_trail(trail_id) if trail_id.isdigit() else None
    if not trail:
        abort(400)
    exists = SavedTrail.query.filter_by(
        user_id=session["user_id"], trail_id=trail_id).first()
    if exists:
        flash("Already in your saved trails.")
    else:
        # the name comes from our trail data, never from the form
        db.session.add(SavedTrail(user_id=session["user_id"], trail_id=trail_id,
                                  trail_name=trail["name"]))
        db.session.commit()
        flash("Trail saved.")
    return redirect(url_for("trail_detail", trail_id=trail_id))

@app.route("/saved/<int:saved_id>/note", methods=["POST"])
@login_required
def saved_note(saved_id):
    row = get_own_or_403(SavedTrail, saved_id)
    note = request.form.get("note", "").strip()
    if len(note) > 300:
        flash("Note must be at most 300 characters.")
    else:
        row.note = note
        db.session.commit()
        flash("Note updated.")
    return redirect(url_for("saved"))

@app.route("/saved/<int:saved_id>/delete", methods=["POST"])
@login_required
def saved_delete(saved_id):
    row = get_own_or_403(SavedTrail, saved_id)
    trail_id = row.trail_id
    db.session.delete(row)
    db.session.commit()
    flash("Removed from saved trails.")
    if request.form.get("next") == "trail":
        return redirect(url_for("trail_detail", trail_id=trail_id))
    return redirect(url_for("saved"))


@app.route("/api/weather/<trail_id>")
def trail_weather(trail_id):


    # 1. Validate trail ID
    if not trail_id.isdigit():
        return {"error": "Invalid trail ID."}, 400

    # 2. Find the requested trail
    trail = api_client.get_catalog_trail(trail_id)

    if not trail:
        return {"error": "Trail not found."}, 404

    # 3. Get selected date
    selected_date = request.args.get("date", "").strip()

    if not selected_date:
        return {"error": "Please select a date."}, 400

    # 4. Get trail coordinates
    # The catalogue stores the geometry, so use its first coordinate.
    segments = trail.get("geometry", [])

    if not segments or not segments[0]:
        return {"error": "Trail coordinates unavailable."}, 404

    latitude = segments[0][0].get("lat")
    longitude = segments[0][0].get("lon")

    # 5. Request weather for selected date
    weather = api_client.get_weather_for_date(
        latitude,
        longitude,
        selected_date
    )

    if weather is None:
        return {
            "error": (
                "Weather unavailable for this date. "
                "Choose a date within the available forecast."
            )
        }, 400

    # 6. Return weather as JSON
    return {
        "trail_id": trail_id,
        "trail_name": trail["name"],
        "weather": weather
    }, 200

    # ==========================================================
# NEARBY RESTAURANTS
# ==========================================================

@app.route("/trails/<trail_id>/restaurants")
def trail_restaurants(trail_id):

    # Validate trail ID
    if not trail_id.isdigit():
        return {"error": "Invalid trail ID."}, 400

    # Find trail
    trail = api_client.get_catalog_trail(trail_id)

    if not trail:
        return {"error": "Trail not found."}, 404

    # Get trail geometry
    segments = trail.get("geometry", [])

    if not segments:
        return {"error": "Trail coordinates unavailable."}, 404

    # Use the first trail coordinate
    latitude = segments[0][0].get("lat")
    longitude = segments[0][0].get("lon")

    # Get nearby restaurants
    radius = request.args.get("radius", default=1500, type=int)

    if radius < 100 or radius > 5000:
        return {"error": "Radius must be between 100 and 5000 metres."}, 400

    restaurants = api_client.get_nearby_restaurants(
        latitude,
        longitude,
        radius=radius
    )

    return {
        "trail_id": trail_id,
        "trail_name": trail["name"],
        "search_radius": radius,
        "total_restaurants": len(restaurants),
        "restaurants": restaurants
    }, 200
# ==========================================================
# RESTAURANT REVIEWS
# ==========================================================

@app.route("/restaurants/<restaurant_id>")
@login_required
def restaurant_reviews(restaurant_id):

    if not restaurant_id.isdigit():
        abort(400)

    reviews = RestaurantReview.query.filter_by(
        restaurant_id=restaurant_id
    ).order_by(
        RestaurantReview.created_at.desc()
    ).all()

    average_rating = db.session.query(
        db.func.avg(RestaurantReview.rating)
    ).filter_by(
        restaurant_id=restaurant_id
    ).scalar()

    return {
        "restaurant_id": restaurant_id,
        "total_reviews": len(reviews),
        "average_rating": round(average_rating, 2) if average_rating else None,

        "reviews": [
            {
                "id": review.id,
                "username": review.user.username,
                "rating": review.rating,
                "comment": review.comment,
                "created_at": review.created_at.isoformat()
            }
            for review in reviews
        ]
    }, 200

@app.route(
    "/restaurants/<restaurant_id>/reviews",
    methods=["POST"]
)
@login_required
def add_restaurant_review(restaurant_id):

    if not restaurant_id.isdigit():
        abort(400)

    # Accept form data or JSON
    data = request.get_json(silent=True) or request.form

    restaurant_name = data.get(
        "restaurant_name", ""
    ).strip()

    comment = data.get("comment", "").strip()

    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return {"error": "Rating must be an integer."}, 400

    if not restaurant_name or len(restaurant_name) > 255:
        return {"error": "Invalid restaurant name."}, 400

    if rating < 1 or rating > 5:
        return {"error": "Rating must be between 1 and 5."}, 400

    if len(comment) > 500:
        return {"error": "Comment must not exceed 500 characters."}, 400

    # Prevent duplicate reviews
    existing = RestaurantReview.query.filter_by(
        user_id=session["user_id"],
        restaurant_id=restaurant_id
    ).first()

    if existing:
        return {
            "error": "You have already reviewed this restaurant."
        }, 409

    review = RestaurantReview(
        user_id=session["user_id"],
        restaurant_id=restaurant_id,
        restaurant_name=restaurant_name,
        rating=rating,
        comment=comment
    )

    db.session.add(review)

    try:
        db.session.commit()

    except Exception as error:
        db.session.rollback()
        print("Review creation error:", error)

        return {"error": "Could not save review."}, 500

    return {
        "message": "Review submitted successfully.",
        "review_id": review.id
    }, 201

@app.route(
    "/reviews/<int:review_id>/edit",
    methods=["POST"]
)
@login_required
def edit_restaurant_review(review_id):

    review = get_own_or_403(
        RestaurantReview,
        review_id
    )

    data = request.get_json(silent=True) or request.form

    try:
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return {"error": "Invalid rating."}, 400

    comment = data.get("comment", "").strip()

    if rating < 1 or rating > 5:
        return {"error": "Rating must be between 1 and 5."}, 400

    if len(comment) > 500:
        return {"error": "Comment must not exceed 500 characters."}, 400

    review.rating = rating
    review.comment = comment

    db.session.commit()

    return {
        "message": "Review updated successfully."
    }, 200

@app.route(
    "/reviews/<int:review_id>/delete",
    methods=["POST"]
)
@login_required
def delete_restaurant_review(review_id):

    review = get_own_or_403(
        RestaurantReview,
        review_id
    )

    db.session.delete(review)
    db.session.commit()

    return {
        "message": "Review deleted successfully."
    }, 200


# ---------- hikes & points -----------------------------------------
def paid_hikes_on(user_id, day):
    """How many of this member's hikes on `day` already earned points."""
    return HikeLog.query.filter(HikeLog.user_id == user_id,
                                HikeLog.hike_date == day,
                                HikeLog.points > 0).count()


def has_logged_before(user_id, trail_id):
    """True if this member already logged this trail (any finished hike)."""
    return HikeLog.query.filter(HikeLog.user_id == user_id,
                                HikeLog.trail_id == trail_id,
                                HikeLog.status != HikeLog.IN_PROGRESS).first() is not None


@app.route("/trails/<trail_id>/complete", methods=["POST"])
@login_required
def hike_manual(trail_id):
    """Manual (self-reported) hike: earns 50% of the trail's points."""
    trail = api_client.get_catalog_trail(trail_id) if trail_id.isdigit() else None
    if not trail:
        abort(404)

    user = db.session.get(User, session["user_id"])
    today = now().date()
    km = trail.get("distance_km") or 0
    gain = trail.get("elevation_gain_m") or 0
    difficulty = trail.get("difficulty") or "Easy"

    # check the fair-use rules BEFORE adding the new hike
    is_repeat = has_logged_before(user.id, trail_id)
    paid_today = paid_hikes_on(user.id, today)

    full = points_rules.calculate_points(difficulty, km, gain)
    earned = points_rules.award_points(full, verified=False,
                                       is_repeat=is_repeat,
                                       paid_hikes_today=paid_today)

    db.session.add(HikeLog(
        user_id=user.id, trail_id=trail_id, trail_name=trail["name"],
        status=HikeLog.SELF_REPORTED, hike_date=today,
        km=km, gain_m=gain, difficulty=difficulty,
        est_hours=trail.get("estimated_duration_hours") or 0,
        points=earned))
    user.points += earned
    db.session.commit()

    if earned == 0:
        flash("Hike logged. No points: you already earned points on 2 hikes today.")
    elif is_repeat:
        flash(f"Hike logged: +{earned} points (repeat trail, 25% of the self-reported points).")
    else:
        flash(f"Hike logged: +{earned} points (self-reported hikes earn 50%).")
    return redirect(url_for("hikes"))



@app.route("/hikes")
@login_required
def hikes():
    """The member's hike history, newest first, with a few totals."""
    rows = HikeLog.query.filter_by(user_id=session["user_id"]) \
        .order_by(HikeLog.created_at.desc()).all()
    done = [h for h in rows if h.status != HikeLog.IN_PROGRESS]
    return render_template("hikes.html",
                           hikes=rows,
                           total_hikes=len(done),
                           total_km=round(sum(h.km for h in done), 1),
                           total_gain=int(sum(h.gain_m for h in done)))

@app.route("/hikes/<int:hike_id>/delete", methods=["POST"])
@login_required
def hike_delete(hike_id):
    """Delete one of my hikes and take back the points it earned."""
    hike = get_own_or_403(HikeLog, hike_id)
    user = db.session.get(User, session["user_id"])
    user.points = max(user.points - hike.points, 0)
    db.session.delete(hike)
    db.session.commit()
    flash(f"Hike deleted. {hike.points} points were removed from your balance.")
    return redirect(url_for("hikes"))









# ==========================================================
# RUN FLASK APPLICATION
# ==========================================================

if __name__ == "__main__":
    app.run(debug=True)

