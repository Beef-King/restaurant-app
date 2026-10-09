from functools import wraps

import os
import json
import uuid
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()  # reads .env into environment variables before Config is loaded

from config import Config
from models import db, MenuItem, Reservation, Order, OrderItem, SpecialRequest

# Nigeria is UTC+1 all year (no daylight saving), so a fixed offset is safe and
# means the server's own clock timezone (UTC on AWS) never affects "today".
LAGOS = timezone(timedelta(hours=1))

REQUEST_TYPES = {
    "catering": "Catering for an occasion",
    "event": "Private event or large group at the restaurant",
    "developer": "Website enquiry: talk to the developer",
    "other": "Something else",
}
CONTACT_METHODS = {"call": "Phone call", "whatsapp": "WhatsApp"}


def lagos_now():
    return datetime.now(LAGOS)


ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "jfif", "gif", "webp"}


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


def menu_items_as_dicts():
    """Menu items as JSON-safe dicts for embedding into the homepage's DISHES array."""
    items = MenuItem.query.order_by(MenuItem.category, MenuItem.name).all()
    return [
        {
            "id": str(item.id),
            "name": item.name,
            "cat": item.category or "Other",
            "desc": item.description or "",
            "price": float(item.price),
            "img": item.image_url or "",
        }
        for item in items
    ]


@app.route("/")
def home():
    dishes_json = json.dumps(menu_items_as_dicts())
    delivery_json = json.dumps({
        "areas": app.config["DELIVERY_AREAS"],
        "fee": app.config["DELIVERY_FEE"],
    })
    return render_template("index.html", dishes_json=dishes_json, delivery_json=delivery_json)


@app.route("/orders")
def orders():
    # Ordering now lives on the homepage (Order section) — send old links there.
    return redirect(url_for("home"))


@app.route("/api/orders", methods=["POST"])
def api_create_order():
    data = request.get_json(silent=True) or {}
    cart = data.get("items") or {}
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    address = (data.get("address") or "").strip()
    area = (data.get("delivery_area") or "").strip()
    notes = (data.get("notes") or "").strip()

    if not (name and phone and address and cart):
        return jsonify({"error": "Please fill in all required fields and add at least one item."}), 400

    if area not in app.config["DELIVERY_AREAS"]:
        return jsonify({"error": "Sorry, we only deliver within Surulere. Please choose one of the listed areas."}), 400

    order_items = []
    total = 0
    for item_id, qty in cart.items():
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            continue
        if qty <= 0:
            continue

        try:
            menu_item = MenuItem.query.get(int(item_id))
        except (TypeError, ValueError):
            continue
        if not menu_item:
            continue

        order_items.append(OrderItem(
            menu_item_id=menu_item.id,
            name=menu_item.name,
            price=menu_item.price,
            quantity=qty,
        ))
        total += float(menu_item.price) * qty

    if not order_items:
        return jsonify({"error": "No valid items in your order."}), 400

    delivery_fee = app.config["DELIVERY_FEE"]
    grand_total = total + delivery_fee

    order = Order(
        customer_name=name,
        phone=phone,
        delivery_area=area,
        address=address,
        notes=notes,
        delivery_fee=delivery_fee,
        total=grand_total,
        items=order_items,
    )
    db.session.add(order)
    db.session.commit()

    return jsonify({"success": True, "order_id": order.id, "total": grand_total}), 201


@app.route("/menu")
def menu():
    # The menu now lives on the homepage (Menu section) — send old links there.
    return redirect(url_for("home"))


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:120]
        phone = request.form.get("phone", "").strip()[:30]
        party_size = request.form.get("party_size", "").strip()
        date_str = request.form.get("date", "").strip()
        time_str = request.form.get("time", "").strip()
        notes = request.form.get("notes", "").strip()[:300]

        if not (name and phone and party_size and date_str and time_str):
            flash("Please fill in all required fields.", "error")
            return redirect(url_for("contact"))

        try:
            party = int(party_size)
            res_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            res_time = datetime.strptime(time_str, "%H:%M").time()
        except ValueError:
            flash("Please check the details you entered and try again.", "error")
            return redirect(url_for("contact"))

        if party < 1:
            flash("Party size must be at least 1.", "error")
            return redirect(url_for("contact"))

        now = lagos_now()
        if res_date < now.date():
            flash("That date has already passed. Please choose today or a later day.", "error")
            return redirect(url_for("contact"))
        if res_date == now.date() and res_time <= now.time():
            flash("That time has already passed today. Please choose a later time.", "error")
            return redirect(url_for("contact"))

        reservation = Reservation(
            name=name,
            phone=phone,
            party_size=party,
            reservation_date=res_date,
            reservation_time=res_time,
            notes=notes,
        )
        db.session.add(reservation)
        db.session.commit()

        flash("Thanks! Your reservation request has been received.", "success")
        return redirect(url_for("contact"))

    return render_template(
        "contact.html",
        today=lagos_now().date().isoformat(),
        request_types=REQUEST_TYPES,
        contact_methods=CONTACT_METHODS,
    )


@app.route("/contact/request", methods=["POST"])
def special_request():
    name = request.form.get("name", "").strip()[:120]
    phone = request.form.get("phone", "").strip()[:30]
    request_type = request.form.get("request_type", "")
    contact_method = request.form.get("contact_method", "call")
    details = request.form.get("details", "").strip()[:1000]

    if request_type not in REQUEST_TYPES:
        flash("Please choose what we can help you with.", "error")
        return redirect(url_for("contact"))
    if not (name and phone and details):
        flash("Please fill in your name, phone number and the details of your request.", "error")
        return redirect(url_for("contact"))
    if contact_method not in CONTACT_METHODS:
        contact_method = "call"

    event_date = None
    guests = None
    if request_type in ("catering", "event"):
        date_str = request.form.get("event_date", "").strip()
        guests_str = request.form.get("guests", "").strip()
        try:
            if date_str:
                event_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            if guests_str:
                guests = int(guests_str)
        except ValueError:
            flash("Please check the date and number of guests.", "error")
            return redirect(url_for("contact"))
        if event_date and event_date < lagos_now().date():
            flash("The event date has already passed. Please choose a later date.", "error")
            return redirect(url_for("contact"))
        if guests is not None and guests < 1:
            flash("Number of guests must be at least 1.", "error")
            return redirect(url_for("contact"))

    db.session.add(SpecialRequest(
        name=name,
        phone=phone,
        contact_method=contact_method,
        request_type=request_type,
        event_date=event_date,
        guests=guests,
        details=details,
    ))
    db.session.commit()

    flash("Thank you! We've received your request and will get back to you soon.", "success")
    return redirect(url_for("contact"))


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


@app.route("/admin/orders")
@admin_required
def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin_orders.html", orders=orders)


@app.route("/admin/orders/<int:order_id>/fulfill", methods=["POST"])
@admin_required
def admin_order_fulfill(order_id):
    order = Order.query.get_or_404(order_id)
    order.status = "new" if order.status == "fulfilled" else "fulfilled"
    db.session.commit()
    flash("Order updated.", "success")
    return redirect(url_for("admin_orders"))


@app.route("/admin/orders/<int:order_id>/delete", methods=["POST"])
@admin_required
def admin_order_delete(order_id):
    order = Order.query.get_or_404(order_id)
    db.session.delete(order)
    db.session.commit()
    flash("Order removed.", "success")
    return redirect(url_for("admin_orders"))


@app.route("/admin/requests")
@admin_required
def admin_requests():
    items = SpecialRequest.query.order_by(SpecialRequest.created_at.desc()).all()
    return render_template(
        "admin_requests.html",
        special_requests=items,
        request_types=REQUEST_TYPES,
        contact_methods=CONTACT_METHODS,
    )


@app.route("/admin/requests/<int:request_id>/done", methods=["POST"])
@admin_required
def admin_request_done(request_id):
    item = SpecialRequest.query.get_or_404(request_id)
    item.status = "new" if item.status == "done" else "done"
    db.session.commit()
    flash("Request updated.", "success")
    return redirect(url_for("admin_requests"))


@app.route("/admin/requests/<int:request_id>/delete", methods=["POST"])
@admin_required
def admin_request_delete(request_id):
    item = SpecialRequest.query.get_or_404(request_id)
    db.session.delete(item)
    db.session.commit()
    flash("Request removed.", "success")
    return redirect(url_for("admin_requests"))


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
