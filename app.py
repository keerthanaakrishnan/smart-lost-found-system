
import os
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, abort
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///lost_found.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

db = SQLAlchemy(app)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@college.edu")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# DATABASE TABLES

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student")


class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    item_date = db.Column(db.String(20), nullable=False)
    item_type = db.Column(db.String(10), nullable=False)
    photo = db.Column(db.String(255))
    status = db.Column(db.String(20), default="Open")
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    claimed_by = db.Column(db.Integer, db.ForeignKey("user.id"))


# LOGIN HELPER

def get_user():
    if "user_id" not in session:
        return None
    return db.session.get(User, session["user_id"])


def require_login():
    user = get_user()
    if not user:
        return None
    return user


def require_admin():
    user = require_login()
    if not user:
        return False
    return user.role == "admin"


# HOME PAGE

@app.route("/")
def index():
    search = request.args.get("q", "").strip()

    query = Item.query.filter_by(status="Open")

    if search:
        query = query.filter(
            db.or_(
                Item.name.ilike(f"%{search}%"),
                Item.category.ilike(f"%{search}%"),
                Item.location.ilike(f"%{search}%")
            )
        )

    items = query.order_by(Item.id.desc()).all()

    return render_template(
        "index.html",
        items=items,
        user=get_user(),
        search=search
    )


# REGISTER

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or len(password) < 8:
            flash("Enter your name and a password of at least 8 characters.")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already exists.")
            return redirect(url_for("register"))

        role = "admin" if email == ADMIN_EMAIL.lower() else "student"

        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role=role
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please log in.")
        return redirect(url_for("login"))

    return render_template("register.html", user=get_user())


# LOGIN

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session.clear()
            session["user_id"] = user.id
            flash("Login successful!")
            return redirect(url_for("index"))

        flash("Invalid email or password.")

    return render_template("login.html", user=get_user())


# LOGOUT

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.")
    return redirect(url_for("index"))


# REPORT LOST OR FOUND ITEMS

@app.route("/report", methods=["GET", "POST"])
def report():
    user = require_login()

    if not user:
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        item_date = request.form.get("item_date", "")
        item_type = request.form.get("item_type", "")

        if not all([name, category, description, location, item_date]):
            flash("Please complete all required fields.")
            return redirect(url_for("report"))

        if item_type not in ["Lost", "Found"]:
            flash("Invalid report type.")
            return redirect(url_for("report"))

        photo = request.files.get("photo")
        filename = None

        if photo and photo.filename:
            safe_name = secure_filename(photo.filename)
            extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""

            if extension not in ALLOWED_EXTENSIONS:
                flash("Please upload a JPG, PNG or WEBP image.")
                return redirect(url_for("report"))

            filename = datetime.now().strftime("%Y%m%d%H%M%S%f") + "." + extension
            photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        item = Item(
            name=name,
            category=category,
            description=description,
            location=location,
            item_date=item_date,
            item_type=item_type,
            photo=filename,
            user_id=user.id
        )

        db.session.add(item)
        db.session.commit()

        flash("Your item report was submitted successfully!")
        return redirect(url_for("dashboard"))

    return render_template("report.html", user=user)


# MATCHING SYSTEM

def match_score(item1, item2):
    score = 0

    if item1.name.lower() == item2.name.lower():
        score += 40

    if item1.category.lower() == item2.category.lower():
        score += 25

    if item1.location.lower() == item2.location.lower():
        score += 25

    if item1.item_date == item2.item_date:
        score += 10

    return score


# ITEM DETAILS

@app.route("/item/<int:item_id>")
def item_details(item_id):
    user = require_login()

    if not user:
        return redirect(url_for("login"))

    item = db.get_or_404(Item, item_id)

    opposite_type = "Found" if item.item_type == "Lost" else "Lost"

    candidates = Item.query.filter_by(
        item_type=opposite_type,
        status="Open"
    ).all()

    matches = []

    if item.status == "Open":
        for candidate in candidates:
            if candidate.id != item.id:
                score = match_score(item, candidate)
                if score >= 50:
                    matches.append((candidate, score))

    matches.sort(key=lambda x: x[1], reverse=True)

    return render_template(
        "dashboard.html",
        user=user,
        item=item,
        matches=matches[:5],
        items=[],
        mode="details"
    )


# CLAIM AN ITEM

@app.route("/claim/<int:item_id>", methods=["POST"])
def claim(item_id):
    user = require_login()

    if not user:
        return redirect(url_for("login"))

    item = db.get_or_404(Item, item_id)

    if item.item_type != "Found" or item.status != "Open":
        flash("This item cannot be claimed.")
    elif item.user_id == user.id:
        flash("You cannot claim your own found item.")
    else:
        item.claimed_by = user.id
        item.status = "Claim Pending"
        db.session.commit()
        flash("Claim submitted. Please wait for admin verification.")

    return redirect(url_for("item_details", item_id=item.id))


# STUDENT DASHBOARD

@app.route("/dashboard")
def dashboard():
    user = require_login()

    if not user:
        return redirect(url_for("login"))

    items = Item.query.filter_by(user_id=user.id).all()

    claims = Item.query.filter_by(claimed_by=user.id).all()

    return render_template(
        "dashboard.html",
        user=user,
        items=items,
        claims=claims,
        mode="list"
    )


# ADMIN DASHBOARD

@app.route("/admin")
def admin():
    if not require_admin():
        abort(403)

    items = Item.query.order_by(Item.id.desc()).all()

    return render_template(
        "dashboard.html",
        user=get_user(),
        items=items,
        claims=[],
        mode="admin"
    )


# ADMIN APPROVES CLAIM

@app.route("/admin/approve/<int:item_id>", methods=["POST"])
def approve(item_id):
    if not require_admin():
        abort(403)

    item = db.get_or_404(Item, item_id)

    if item.status != "Claim Pending" or not item.claimed_by:
        flash("No pending claim for this item.")
    else:
        item.status = "Resolved"
        db.session.commit()
        flash("Claim approved. Item marked as returned.")

    return redirect(url_for("admin"))


# ADMIN REJECTS CLAIM

@app.route("/admin/reject/<int:item_id>", methods=["POST"])
def reject(item_id):
    if not require_admin():
        abort(403)

    item = db.get_or_404(Item, item_id)

    if item.status == "Claim Pending":
        item.status = "Open"
        item.claimed_by = None
        db.session.commit()
        flash("Claim rejected.")

    return redirect(url_for("admin"))


# CREATE DATABASE

with app.app_context():
    db.create_all()


# START APPLICATION

if __name__ == "__main__":
    app.run(debug=True)
