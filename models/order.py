from datetime import datetime
from extensions import db


ORDER_STATUSES = [
    ("pending", "Pending"),
    ("confirmed", "Confirmed"),
    ("processing", "Processing"),
    ("shipped", "Shipped"),
    ("delivered", "Delivered"),
    ("cancelled", "Cancelled"),
    ("refunded", "Refunded"),
]

PAYMENT_STATUSES = [
    ("pending", "Pending"),
    ("paid", "Paid"),
    ("failed", "Failed"),
    ("refunded", "Refunded"),
]

PAYMENT_METHODS = [
    "KHQR",
]

NEXT_STATUS_FLOW = {
    "pending": ("confirmed", "Confirm Order", "fa-circle-check"),
    "confirmed": ("processing", "Start Processing", "fa-boxes-packing"),
    "processing": ("shipped", "Mark as Shipped", "fa-truck-fast"),
    "shipped": ("delivered", "Mark as Delivered", "fa-box-check"),
}

VALID_ORDER_STATUS_KEYS = {k for k, _ in ORDER_STATUSES}
VALID_PAYMENT_STATUS_KEYS = {k for k, _ in PAYMENT_STATUSES}


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_number = db.Column(db.String(40), unique=True, nullable=False, index=True)

    # Customer & shipping details
    customer_name = db.Column(db.String(150), nullable=False)
    customer_email = db.Column(db.String(120), nullable=True)
    customer_phone = db.Column(db.String(50), nullable=True)
    shipping_address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    zip_code = db.Column(db.String(30), nullable=True)

    # Financials
    subtotal = db.Column(db.Float, nullable=False, default=0.0)
    tax = db.Column(db.Float, nullable=False, default=0.0)
    shipping_fee = db.Column(db.Float, nullable=False, default=0.0)
    total = db.Column(db.Float, nullable=False, default=0.0)

    # Payment & lifecycle
    payment_method = db.Column(db.String(50), nullable=False, default="KHQR")
    payment_status = db.Column(db.String(30), nullable=False, default="pending")
    khqr_md5 = db.Column(db.String(64), nullable=True, index=True)
    status = db.Column(db.String(30), nullable=False, default="pending", index=True)

    # Fulfillment tracking
    carrier = db.Column(db.String(80), nullable=True)
    tracking_number = db.Column(db.String(120), nullable=True)
    admin_notes = db.Column(db.Text, nullable=True)
    stock_deducted = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.now, onupdate=datetime.now, nullable=False
    )

    items = db.relationship(
        "OrderItem",
        backref="order",
        cascade="all, delete-orphan",
        lazy="select",
    )
    history = db.relationship(
        "OrderStatusHistory",
        backref="order",
        cascade="all, delete-orphan",
        order_by="OrderStatusHistory.created_at.desc(), OrderStatusHistory.id.desc()",
        lazy="select",
    )

    @staticmethod
    def generate_order_number(order_id):
        date_part = datetime.now().strftime("%Y%m%d")
        return f"ORD-{date_part}-{order_id:04d}"

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items)

    @property
    def next_action(self):
        return NEXT_STATUS_FLOW.get(self.status)

    def to_dict(self):
        return {
            "id": self.id,
            "order_number": self.order_number,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email or "",
            "customer_phone": self.customer_phone or "",
            "shipping_address": self.shipping_address,
            "city": self.city,
            "zip_code": self.zip_code or "",
            "subtotal": round(self.subtotal, 2),
            "tax": round(self.tax, 2),
            "shipping_fee": round(self.shipping_fee, 2),
            "total": round(self.total, 2),
            "payment_method": self.payment_method,
            "payment_status": self.payment_status,
            "khqr_md5": self.khqr_md5 or "",
            "status": self.status,
            "carrier": self.carrier or "",
            "tracking_number": self.tracking_number or "",
            "admin_notes": self.admin_notes or "",
            "stock_deducted": self.stock_deducted,
            "item_count": self.item_count,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M") if self.created_at else "",
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else "",
        }


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id", ondelete="SET NULL"), nullable=True)

    product_name = db.Column(db.String(150), nullable=False)
    product_image = db.Column(db.String(255), nullable=True)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    line_total = db.Column(db.Float, nullable=False, default=0.0)


class OrderStatusHistory(db.Model):
    __tablename__ = "order_status_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False, index=True)
    from_status = db.Column(db.String(30), nullable=True)
    to_status = db.Column(db.String(30), nullable=False)
    note = db.Column(db.String(255), nullable=True)
    changed_by = db.Column(db.String(80), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)
