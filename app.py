"""
<YOUR PROJECT NAME> -- a Flask web app (team project starter).

Content comes from an external API (see api_client.py). The only data stored
is user accounts and their favorites (see models.py). Authentication is
email + password with Flask sessions.

Run locally:   flask run --debug    ->   http://127.0.0.1:5000
"""
import math
import os
import secrets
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

# ---------- trail filter (members only) ----------
DIFFICULTIES = ("Easy", "Moderate", "Hard")


def filter_limits(trails):
    """Slider ranges, rounded up from the longest trail in the catalogue."""
    longest_km = max((t["distance_km"] for t in trails if isinstance(t.get("distance_km"), (int, float))), default=30)
    longest_h = max((t["estimated_duration_hours"] for t in trails if isinstance(t.get("estimated_duration_hours"), (int, float))), default=9)
    return {"max_km": math.ceil(longest_km), "max_hours": math.ceil(longest_h * 2) / 2}


def read_trail_filters(args, limits):
    """Clean filter values from the query string. A slider at its top end means "any"."""
    wanted = {value.strip().lower() for value in args.getlist("difficulty")}

    def upper_bound(name, top):
        try:
            value = float(args.get(name, ""))
        except ValueError:
            return None
        if not math.isfinite(value) or value <= 0 or value >= top:
            return None
        return value

    return {
        "difficulty": [d for d in DIFFICULTIES if d.lower() in wanted],
        "max_km": upper_bound("max_km", limits["max_km"]),
        "max_hours": upper_bound("max_hours", limits["max_hours"]),
    }


def trail_matches(trail, filters):
    if filters["difficulty"] and trail.get("difficulty") not in filters["difficulty"]:
        return False
    if filters["max_km"] is not None and not (trail.get("distance_km") or 0) <= filters["max_km"]:
        return False
    if filters["max_hours"] is not None and not (trail.get("estimated_duration_hours") or 0) <= filters["max_hours"]:
        return False
    return True


def read_location(value):
    """'lat,lon' from the address bar, or None if missing or impossible."""
    try:
        lat, lon = (float(part) for part in value.split(","))
    except (ValueError, AttributeError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def with_distance_from(trails, lat, lon):
    """Copies of the trails, nearest trailhead first, each with `away_km`."""
    result = []
    for trail in trails:
        segments = [s for s in trail.get("geometry", []) if s]
        away = None
        if segments:
            start = segments[0][0]
            away = round(api_client.haversine(lat, lon, start["lat"], start["lon"]), 1)
        result.append({**trail, "away_km": away})
    return sorted(result, key=lambda t: (t["away_km"] is None, t["away_km"] or 0))


@app.route("/trails")
def trails():

    query = request.args.get("q", "").strip()

    all_trails = api_client.search_catalog_trails(query)

    # "Trails near me": ?sort=nearby asks the browser for a location, which then
    # comes back as ?near=lat,lon and sorts the trails by distance.
    near = read_location(request.args.get("near", ""))
    if near:
        all_trails = with_distance_from(all_trails, *near)

    # Every search result is rendered; trails outside the filter are hidden so
    # the page's script can show them again instantly when filters change.
    limits = filter_limits(api_client.get_catalog_trails())
    filters = {"difficulty": [], "max_km": None, "max_hours": None}
    if "user_id" in session:
        filters = read_trail_filters(request.args, limits)
    matching = {t["id"] for t in all_trails if trail_matches(t, filters)}

    return render_template(
        "results.html",
        trails=all_trails,
        query=query,
        filters=filters,
        limits=limits,
        matching=matching,
        difficulty_counts={d: sum(1 for t in all_trails if t.get("difficulty") == d) for d in DIFFICULTIES},
        filtering=bool(filters["difficulty"] or filters["max_km"] or filters["max_hours"]),
        near=near,
        near_param=request.args.get("near", "") if near else "",
        want_nearby=request.args.get("sort") == "nearby" and not near
    )


# INDIVIDUAL TRAIL DETAILS

@app.route("/trails/<trail_id>")
def trail_detail(trail_id):

    trail = api_client.get_catalog_trail(trail_id)

    if not trail:
        abort(404)

    # Members who already earned points on the maximum number of hikes today
    # are warned before they log another one (it would earn 0 points).
    daily_limit_reached = "user_id" in session and \
        paid_hikes_on(session["user_id"], now().date()) >= points_rules.MAX_PAID_HIKES_PER_DAY

    return render_template(
        "detail.html",
        trail=trail,
        daily_limit_reached=daily_limit_reached,
        daily_limit=points_rules.MAX_PAID_HIKES_PER_DAY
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
    # Avoid external API requests for HEAD requests
    if request.method == "HEAD":
        return "", 200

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

@app.route("/trails/<trail_id>/nearby")
def trail_nearby(trail_id):
    """Page listing restaurants near the trailhead, with hiker reviews."""
    trail = api_client.get_catalog_trail(trail_id)
    if not trail or not trail.get("geometry"):
        abort(404)
    return render_template("nearby.html", trail=trail)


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

    # Copy each place (the API caches its list) and add the distance from the
    # trail start plus the LebTrails rating summary. Nearest first; places
    # OpenStreetMap has no name for go last.
    ratings = review_summaries(r["id"] for r in restaurants)
    restaurants = sorted(
        (
            {
                **r,
                "distance_km": round(api_client.haversine(
                    latitude, longitude, r["latitude"], r["longitude"]), 2),
                **ratings.get(r["id"], {"average_rating": None, "total_reviews": 0}),
            }
            for r in restaurants
        ),
        key=lambda r: (r["name"] == "Unnamed Restaurant", r["distance_km"])
    )

    return {
        "trail_id": trail_id,
        "trail_name": trail["name"],
        "search_radius": radius,
        "start": {"lat": latitude, "lon": longitude},
        "total_restaurants": len(restaurants),
        "restaurants": restaurants
    }, 200
# ==========================================================
# RESTAURANT REVIEWS
# ==========================================================

def review_summaries(restaurant_ids):
    """{restaurant_id: {average_rating, total_reviews}} in one query."""
    ids = list(restaurant_ids)
    totals = {}
    if ids:
        rows = RestaurantReview.query.filter(
            RestaurantReview.restaurant_id.in_(ids)).all()
        for review in rows:
            count, total = totals.get(review.restaurant_id, (0, 0))
            totals[review.restaurant_id] = (count + 1, total + review.rating)
    return {
        rid: {"average_rating": round(total / count, 2), "total_reviews": count}
        for rid, (count, total) in totals.items()
    }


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

    my_review = next(
        (r for r in reviews if r.user_id == session["user_id"]), None)

    return {
        "restaurant_id": restaurant_id,
        "my_review_id": my_review.id if my_review else None,
        "total_reviews": len(reviews),
        "average_rating": round(average_rating, 2) if average_rating else None,

        "reviews": [
            {
                "id": review.id,
                "username": review.user.username,
                "rating": review.rating,
                "comment": review.comment,
                "created_at": review.created_at.isoformat(),
                "updated_at": review.updated_at.isoformat(),
                "mine": review.user_id == session["user_id"]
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


# GPS check-in rules 
CHECKIN_RADIUS_M = 300        # must be within 300 m of a trail end
MAX_ACCURACY_M = 200          # GPS reading must be accurate to 200 m or better
MIN_TIME_SHARE = 0.5          # finish after at least half the estimated time


def trail_ends(trail):
    """The first and last points of the trail's geometry, as (lat, lon)."""
    segments = [s for s in trail.get("geometry", []) if s]
    if not segments:
        return []
    first, last = segments[0][0], segments[-1][-1] # 0 0 is the start and -1 -1 is the end of the last segment
    return [(first["lat"], first["lon"]), (last["lat"], last["lon"])]


def metres_to_nearest_end(trail, lat, lon):
    """Distance in metres from (lat, lon) to the closest trail end."""
    ends = trail_ends(trail)
    if not ends:
        return None
    return min(api_client.haversine(lat, lon, e_lat, e_lon) * 1000
               for e_lat, e_lon in ends)


def read_position(form):
    """Read lat, lon and accuracy sent by the browser. Returns (lat, lon, accuracy)
    or None if anything is missing, not a number, or impossible."""
    try:
        lat = float(form.get("lat", ""))
        lon = float(form.get("lon", ""))
        accuracy = float(form.get("accuracy", ""))
    except ValueError:
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180 and accuracy >= 0):
        return None
    return lat, lon, accuracy

@app.route("/trails/<trail_id>/checkin/start", methods=["POST"])
@login_required
def checkin_start(trail_id):
    """GPS start check-in: begins a hike if the member is at a trail end."""
    trail = api_client.get_catalog_trail(trail_id) if trail_id.isdigit() else None
    if not trail:
        abort(404)
    back = redirect(url_for("trail_detail", trail_id=trail_id))

    # only one hike in progress at a time
    open_hike = HikeLog.query.filter_by(user_id=session["user_id"],
                                        status=HikeLog.IN_PROGRESS).first()
    if open_hike:
        flash(f"You already have a hike in progress on {open_hike.trail_name}. "
              "Finish it, or delete it from My hikes, first.")
        return back

    position = read_position(request.form)
    if position is None:
        flash("We couldn't read your location. Allow location access and try again.")
        return back
    lat, lon, accuracy = position

    if accuracy > MAX_ACCURACY_M:
        flash(f"Your GPS is only accurate to {int(accuracy)} m. "
              f"Wait for a better signal ({MAX_ACCURACY_M} m or better) and try again.")
        return back

    distance = metres_to_nearest_end(trail, lat, lon)
    if distance is None or distance > CHECKIN_RADIUS_M:
        message = f"You must be within {CHECKIN_RADIUS_M} m of the start or end of the trail."
        if distance is not None:
            message += f" You are about {distance / 1000:.1f} km away."
        flash(message)
        return back

    started = now()
    db.session.add(HikeLog(
        user_id=session["user_id"], trail_id=trail_id, trail_name=trail["name"],
        status=HikeLog.IN_PROGRESS, hike_date=started.date(),
        started_at=started, start_lat=lat, start_lon=lon,
        km=trail.get("distance_km") or 0, gain_m=trail.get("elevation_gain_m") or 0,
        difficulty=trail.get("difficulty") or "Easy",
        est_hours=trail.get("estimated_duration_hours") or 0,
        points=0))
    db.session.commit()
    flash("Hike started! Check in again at an end of the trail to earn full points.")
    return back

@app.route("/hikes/<int:hike_id>/checkin/finish", methods=["POST"])
@login_required
def checkin_finish(hike_id):
    """GPS finish check-in: completes a hike started with checkin_start."""
    hike = get_own_or_403(HikeLog, hike_id)
    back = redirect(url_for("trail_detail", trail_id=hike.trail_id))
    if hike.status != HikeLog.IN_PROGRESS:
        flash("This hike is already finished.")
        return back
    trail = api_client.get_catalog_trail(hike.trail_id)
    if not trail:
        abort(404)

    position = read_position(request.form)
    if position is None:
        flash("We couldn't read your location. Allow location access and try again.")
        return back
    lat, lon, accuracy = position

    if accuracy > MAX_ACCURACY_M:
        flash(f"Your GPS is only accurate to {int(accuracy)} m. "
              f"Wait for a better signal ({MAX_ACCURACY_M} m or better) and try again.")
        return back

    distance = metres_to_nearest_end(trail, lat, lon)
    if distance is None or distance > CHECKIN_RADIUS_M:
        message = f"To finish, you must be within {CHECKIN_RADIUS_M} m of the start or end of the trail."
        if distance is not None:
            message += f" You are about {distance / 1000:.1f} km away."
        flash(message)
        return back

    finished = now()
    elapsed_h = (finished - hike.started_at).total_seconds() / 3600
    needed_h = hike.est_hours * MIN_TIME_SHARE
    if elapsed_h < needed_h:
        wait_min = math.ceil((needed_h - elapsed_h) * 60)
        flash(f"Too soon to finish: this trail takes about {hike.est_hours:g} h, "
              f"so at least {needed_h:g} h must pass. Try again in {wait_min} min.")
        return back

    # fair-use rules, counted on the day the hike is finished
    today = finished.date()
    is_repeat = has_logged_before(session["user_id"], hike.trail_id)
    paid_today = paid_hikes_on(session["user_id"], today)
    full = points_rules.calculate_points(hike.difficulty, hike.km, hike.gain_m)
    earned = points_rules.award_points(full, verified=True,
                                       is_repeat=is_repeat,
                                       paid_hikes_today=paid_today)

    user = db.session.get(User, session["user_id"])
    hike.status = HikeLog.VERIFIED
    hike.finished_at = finished
    hike.finish_lat, hike.finish_lon = lat, lon
    hike.hike_date = today
    hike.points = earned
    user.points += earned
    db.session.commit()

    if earned == 0:
        flash("Hike verified, but no points: " + f"you can earn points on up to {points_rules.MAX_PAID_HIKES_PER_DAY} hikes a day, and you have reached today's limit. Hikes you log tomorrow will earn points again.", "warning")
    elif is_repeat:
        flash(f"Hike verified: +{earned} points (repeat trail, 25%).")
    else:
        flash(f"Hike verified: +{earned} points, the full amount!")
    return redirect(url_for("hikes"))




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
        flash("Hike logged, but no points: " + f"you can earn points on up to {points_rules.MAX_PAID_HIKES_PER_DAY} hikes a day, and you have reached today's limit. Hikes you log tomorrow will earn points again.", "warning")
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
# REWARDS -- spend points on badges, vouchers and gear
# ==========================================================
# All the redeeming rules live here, so they are easy to change later.
REWARD_RULES = {
    "min_finished_hikes": 1,        # must have finished at least this many hikes
    "verified_only": False,         # True: only GPS-verified hikes count above
    "once_per_member": {"badge"},   # categories a member can redeem only once
}
UNLIMITED_STOCK = 9999              # stock at or above this shows as "Unlimited"
REWARD_GROUPS = [                   # page order and wording for each category
    ("badge", "Badges", "Collect badges as you explore Lebanon's trails."),
    ("voucher", "Food vouchers", "Treat yourself at a partner restaurant near a trail."),
    ("gear", "Trail gear", "Useful kit for your next hike."),
]


def finished_hike_count(user_id):
    statuses = [HikeLog.VERIFIED] if REWARD_RULES["verified_only"] \
        else [HikeLog.VERIFIED, HikeLog.SELF_REPORTED]
    return HikeLog.query.filter(HikeLog.user_id == user_id,
                                HikeLog.status.in_(statuses)).count()


def redeem_problem(user, reward, finished, already_have):
    """Why this member cannot redeem this reward right now (None if they can)."""
    needed = REWARD_RULES["min_finished_hikes"]
    if finished < needed:
        kind = "GPS-verified " if REWARD_RULES["verified_only"] else ""
        return f"Finish {needed} {kind}hike{'s' if needed > 1 else ''} to unlock rewards."
    if reward.category in REWARD_RULES["once_per_member"] and already_have:
        return "You already have this badge."
    if reward.stock <= 0:
        return "Out of stock."
    if user.points < reward.cost:
        return f"You need {reward.cost - user.points:,} more points."
    return None


def new_redemption_code():
    """Short unique pick-up code such as LT-7KQ2-M9XD."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O or 1/I look-alikes
    while True:
        code = "LT-" + "".join(secrets.choice(alphabet) for _ in range(4)) + \
               "-" + "".join(secrets.choice(alphabet) for _ in range(4))
        if not Redemption.query.filter_by(code=code).first():
            return code


@app.route("/rewards")
@login_required
def rewards():
    user = db.session.get(User, session["user_id"])
    finished = finished_hike_count(user.id)
    mine = Redemption.query.filter_by(user_id=user.id) \
        .order_by(Redemption.created_at.desc()).all()
    owned = {r.reward_id for r in mine}
    catalog = Reward.query.order_by(Reward.cost).all()
    groups = []
    for category, title, blurb in REWARD_GROUPS:
        items = [{
            "reward": r,
            "problem": redeem_problem(user, r, finished, r.id in owned),
            "owned": r.id in owned,
            "unlimited": r.stock >= UNLIMITED_STOCK,
        } for r in catalog if r.category == category]
        if items:
            groups.append({"category": category, "title": title, "blurb": blurb, "items": items})
    next_goal = next((r for r in catalog if r.cost > user.points and r.stock > 0), None)
    return render_template("rewards.html", user=user, groups=groups, redemptions=mine,
                           finished=finished, rules=REWARD_RULES, next_goal=next_goal,
                           highlight=request.args.get("new", ""))


@app.route("/rewards/<int:reward_id>/redeem", methods=["POST"])
@login_required
def reward_redeem(reward_id):
    reward = db.session.get(Reward, reward_id)
    if reward is None:
        abort(404)
    user = db.session.get(User, session["user_id"])
    already = Redemption.query.filter_by(user_id=user.id, reward_id=reward.id).first() is not None
    problem = redeem_problem(user, reward, finished_hike_count(user.id), already)
    if problem:
        flash(problem)
        return redirect(url_for("rewards"))

    # Points, stock and the redemption are saved together, or not at all.
    code = new_redemption_code()
    user.points -= reward.cost
    if reward.stock < UNLIMITED_STOCK:
        reward.stock -= 1
    db.session.add(Redemption(user_id=user.id, reward_id=reward.id,
                              points_spent=reward.cost, code=code))
    try:
        db.session.commit()
    except Exception as error:
        db.session.rollback()
        print("Redemption error:", error)
        flash("Something went wrong. Your points were not spent. Please try again.")
        return redirect(url_for("rewards"))
    flash(f"You redeemed {reward.name}! Your code is {code}.")
    return redirect(url_for("rewards", new=code) + "#my-rewards")


# ==========================================================
# RUN FLASK APPLICATION
# ==========================================================

if __name__ == "__main__":
    app.run(debug=True)

