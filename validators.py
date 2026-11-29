"""Server-side validation for sign-up and log-in.

Each function returns (errors, data):
  errors -- dict of field -> message (empty means the form is valid)
  data   -- the cleaned values, used to save the user and to refill the form
"""
import re

EMAIL = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
USERNAME = re.compile(r"^[A-Za-z0-9_]{3,20}$")


def validate_signup(form):
    errors = {}
    username = form.get("username", "").strip()
    email = form.get("email", "").strip().lower()
    password = form.get("password", "")
    confirm = form.get("confirm", "")

    if username == "":
        errors["username"] = "Username is required."
    elif not USERNAME.match(username):
        errors["username"] = "3 to 20 characters: letters, numbers or _ only."

    if email == "":
        errors["email"] = "Email is required."
    elif len(email) > 255 or not EMAIL.match(email):
        errors["email"] = "Enter a valid email address."

    if password == "":
        errors["password"] = "Password is required."
    elif len(password) < 8:
        errors["password"] = "Password must be at least 8 characters."

    if confirm == "":
        errors["confirm"] = "Please confirm your password."
    elif confirm != password:
        errors["confirm"] = "Passwords do not match."

    return errors, {"username": username, "email": email}


def validate_login(form):
    errors = {}
    email = form.get("email", "").strip().lower()
    password = form.get("password", "")
    if email == "":
        errors["email"] = "Email is required."
    if password == "":
        errors["password"] = "Password is required."
    return errors, {"email": email}