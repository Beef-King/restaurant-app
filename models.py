from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class MenuItem(db.Model):
    __tablename__ = "menu_items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(300))
    price = db.Column(db.Numeric(6, 2), nullable=False)
    category = db.Column(db.String(50))  # e.g. "Starter", "Main", "Drink"
    image_url = db.Column(db.String(500))  # optional link to a hosted photo

    def __repr__(self):
        return f"<MenuItem {self.name}>"


class Reservation(db.Model):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    party_size = db.Column(db.Integer, nullable=False)
    reservation_date = db.Column(db.Date, nullable=False)
    reservation_time = db.Column(db.Time, nullable=False)
    notes = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Reservation {self.name} - {self.reservation_date}>"


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    delivery_area = db.Column(db.String(80))  # one of Config.DELIVERY_AREAS (null on older orders)
    address = db.Column(db.String(300), nullable=False)
    notes = db.Column(db.String(300))
    delivery_fee = db.Column(db.Numeric(8, 2), nullable=False, default=0)  # flat fee snapshot
    total = db.Column(db.Numeric(8, 2), nullable=False, default=0)  # items + delivery_fee
    status = db.Column(db.String(20), nullable=False, default="new")  # "new" or "fulfilled"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order {self.id} - {self.customer_name}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"))  # nullable: item may be deleted later
    name = db.Column(db.String(120), nullable=False)   # snapshot at order time
    price = db.Column(db.Numeric(6, 2), nullable=False)  # snapshot at order time
    quantity = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f"<OrderItem {self.quantity}x {self.name}>"


class SpecialRequest(db.Model):
    __tablename__ = "special_requests"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    contact_method = db.Column(db.String(20))      # "call" or "whatsapp"
    request_type = db.Column(db.String(30), nullable=False)  # catering / event / developer / other
    event_date = db.Column(db.Date)                # only for catering / event
    guests = db.Column(db.Integer)                 # only for catering / event
    details = db.Column(db.String(1000), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="new")  # "new" or "done"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<SpecialRequest {self.request_type} - {self.name}>"
