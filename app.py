from functools import wraps

import os
import uuid
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()  # reads .env into environment variables before Config is loaded

from config import Config
from models import db, MenuItem, Reservation

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_photo(file_storage):
    """Save an uploaded photo and return its public URL, or None if no valid file."""
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_file(file_storage.filename):
        flash("Photo must be a PNG, JPG, GIF, or WEBP file.", "error")
        return None

    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    safe_name = secure_filename(unique_name)

    upload_dir = os.path.join(app.static_folder, "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    file_storage.save(os.path.join(upload_dir, safe_name))

    return url_for("static", filename=f"uploads/{safe_name}")


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    return app


app = create_app()
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5MB upload limit


def admin_required(view_func):
    """Redirect to login unless the session is marked as an admin."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Please log in to access the admin area.", "error")
            return redirect(url_for("admin_login"))
        return view_func(*args, **kwargs)
    return wrapped


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/orders")
def orders():
    return render_template("orders.html")


@app.route("/menu")
def menu():
    items = MenuItem.query.order_by(MenuItem.category, MenuItem.name).all()
    return render_template("menu.html", items=items)


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        party_size = request.form.get("party_size", "").strip()
        date_str = request.form.get("date", "").strip()
        time_str = request.form.get("time", "").strip()
        notes = request.form.get("notes", "").strip()

        # Basic validation — expand this later
        if not (name and phone and party_size and date_str and time_str):
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("contact"))

        reservation = Reservation(
            name=name,
            phone=phone,
            party_size=int(party_size),
            reservation_date=datetime.strptime(date_str, "%Y-%m-%d").date(),
            reservation_time=datetime.strptime(time_str, "%H:%M").time(),
            notes=notes,
        )
        db.session.add(reservation)
        db.session.commit()

        flash("Thanks! Your reservation request has been received.", "success")
        return redirect(url_for("contact"))

    return render_template("contact.html")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        if password == app.config["ADMIN_PASSWORD"]:
            session["is_admin"] = True
            flash("Logged in.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect password.", "error")
        return redirect(url_for("admin_login"))

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("Logged out.", "success")
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    items = MenuItem.query.order_by(MenuItem.category, MenuItem.name).all()
    return render_template("admin_dashboard.html", items=items)


@app.route("/admin/reservations")
@admin_required
def admin_reservations():
    reservations = Reservation.query.order_by(
        Reservation.reservation_date, Reservation.reservation_time
    ).all()
    return render_template("admin_reservations.html", reservations=reservations)


@app.route("/admin/reservations/<int:reservation_id>/delete", methods=["POST"])
@admin_required
def admin_reservation_delete(reservation_id):
    reservation = Reservation.query.get_or_404(reservation_id)
    db.session.delete(reservation)
    db.session.commit()
    flash("Reservation removed.", "success")
    return redirect(url_for("admin_reservations"))


@app.route("/admin/menu/new", methods=["GET", "POST"])
@admin_required
def admin_menu_new():
    if request.method == "POST":
        item = MenuItem(
            name=request.form.get("name", "").strip(),
            description=request.form.get("description", "").strip(),
            price=request.form.get("price", "0"),
            category=request.form.get("category", "").strip(),
        )
        uploaded_url = save_uploaded_photo(request.files.get("photo"))
        if uploaded_url:
            item.image_url = uploaded_url

        db.session.add(item)
        db.session.commit()
        flash("Menu item added.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("admin_item_form.html", item=None)


@app.route("/admin/menu/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_menu_edit(item_id):
    item = MenuItem.query.get_or_404(item_id)

    if request.method == "POST":
        item.name = request.form.get("name", "").strip()
        item.description = request.form.get("description", "").strip()
        item.price = request.form.get("price", "0")
        item.category = request.form.get("category", "").strip()

        if request.form.get("remove_photo"):
            item.image_url = None
        else:
            uploaded_url = save_uploaded_photo(request.files.get("photo"))
            if uploaded_url:
                item.image_url = uploaded_url

        db.session.commit()
        flash("Menu item updated.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("admin_item_form.html", item=item)


@app.route("/admin/menu/<int:item_id>/delete", methods=["POST"])
@admin_required
def admin_menu_delete(item_id):
    item = MenuItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Menu item deleted.", "success")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    # FLASK_DEBUG=1 locally for auto-reload + detailed error pages.
    # On AWS this env var won't be set, so it defaults to False — safe for production.
    debug_mode = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug_mode)
