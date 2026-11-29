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

from models import db, User, Favorite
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


@app.context_processor
def inject_globals():
    """Make the logged-in user (and their favorite ids) available in templates."""
    user = None
    favorite_ids = set()
    if "user_id" in session:
        user = db.session.get(User, session["user_id"])
        if user:
            favorite_ids = {f.item_id for f in user.favorites}
        else:
            session.clear()  # user no longer exists (e.g. after reset_db.py)
    return {"current_user": user, "favorite_ids": favorite_ids}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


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


# ---------- favorites (login required) -----------------------------
@app.route("/favorites")
@login_required
def favorites():
    items = Favorite.query.filter_by(user_id=session["user_id"]).all()
    return render_template("favorites.html", favorites=items)


@app.route("/favorites/add", methods=["POST"])
@login_required
def favorites_add():
    item_id = request.form.get("item_id", "").strip()
    if item_id:
        exists = Favorite.query.filter_by(
            user_id=session["user_id"], item_id=item_id).first()
        if exists:
            flash("Already in your favorites.")
        else:
            db.session.add(Favorite(
                user_id=session["user_id"], item_id=item_id,
                item_title=request.form.get("item_title", ""),
                item_image=request.form.get("item_image", "")))
            db.session.commit()
            flash("Saved to favorites.")
    return redirect(request.form.get("next") or url_for("favorites"))


@app.route("/favorites/remove", methods=["POST"])
@login_required
def favorites_remove():
    item_id = request.form.get("item_id", "").strip()
    fav = Favorite.query.filter_by(
        user_id=session["user_id"], item_id=item_id).first()
    if fav:
        db.session.delete(fav)
        db.session.commit()
        flash("Removed from favorites.")
    return redirect(request.form.get("next") or url_for("favorites"))



if __name__ == "__main__":
    app.run(debug=True)