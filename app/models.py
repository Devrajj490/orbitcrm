from datetime import date, datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(40), default="CRM Manager")


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    segment = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(30), nullable=False)
    assigned_to = db.Column(db.String(80), nullable=False)
    last_contacted = db.Column(db.Date, nullable=True)
    next_follow_up = db.Column(db.Date, nullable=True)
    renewal_date = db.Column(db.Date, nullable=True)
    engagement_score = db.Column(db.Integer, default=50)
    open_tickets = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, nullable=True)

    deals = db.relationship(
        "Deal", backref="customer", lazy=True, cascade="all, delete-orphan"
    )
    interactions = db.relationship(
        "Interaction", backref="customer", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def health_score(self):
        score = self.engagement_score
        score -= self.open_tickets * 8

        if self.last_contacted:
            score -= max((date.today() - self.last_contacted).days - 3, 0) * 2

        if self.renewal_date:
            days_left = (self.renewal_date - date.today()).days
            if days_left <= 10:
                score -= 12
            elif days_left <= 30:
                score -= 5

        return max(min(score, 100), 0)

    @property
    def follow_up_priority(self):
        priority = 100 - self.health_score
        if self.next_follow_up:
            overdue_days = (date.today() - self.next_follow_up).days
            if overdue_days > 0:
                priority += overdue_days * 4
        return max(priority, 0)

    @property
    def history_count(self):
        return len(self.interactions)


class Lead(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(120), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    source = db.Column(db.String(80), nullable=False)
    stage = db.Column(db.String(30), default="New")
    tags = db.Column(db.String(200), nullable=True)
    assigned_to = db.Column(db.String(80), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def tag_list(self):
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(",") if tag.strip()]


class Deal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customer.id", ondelete="CASCADE"), nullable=False
    )
    title = db.Column(db.String(150), nullable=False)
    value = db.Column(db.Float, nullable=False)
    stage = db.Column(db.String(40), nullable=False)
    close_date = db.Column(db.Date, nullable=True)
    probability = db.Column(db.Integer, default=50)

    reminders = db.relationship(
        "DealReminder", backref="deal", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def forecast_value(self):
        return round(self.value * (self.probability / 100), 2)


class DealReminder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    deal_id = db.Column(
        db.Integer, db.ForeignKey("deal.id", ondelete="CASCADE"), nullable=False
    )
    reminder_date = db.Column(db.Date, nullable=False)
    note = db.Column(db.String(255), nullable=False)
    is_done = db.Column(db.Boolean, default=False)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customer.id", ondelete="SET NULL"), nullable=True
    )
    title = db.Column(db.String(150), nullable=False)
    task_type = db.Column(db.String(40), nullable=False)
    assigned_to = db.Column(db.String(80), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    due_time = db.Column(db.Time, nullable=True)
    reminder_channel = db.Column(db.String(40), default="Email")
    status = db.Column(db.String(30), default="Pending")
    notes = db.Column(db.Text, nullable=True)
    last_notified_at = db.Column(db.DateTime, nullable=True)

    customer = db.relationship("Customer", backref=db.backref("tasks", lazy=True))

    @property
    def is_due_today(self):
        return self.due_date == date.today()

    @property
    def reminder_label(self):
        if self.status == "Completed":
            return "Completed"
        if self.is_due_today:
            return f"Auto reminder ready via {self.reminder_channel}"
        return f"Scheduled via {self.reminder_channel}"

    @property
    def is_overdue(self):
        return self.status != "Completed" and self.due_date < date.today()


class CommunicationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customer.id", ondelete="SET NULL"), nullable=True
    )
    channel = db.Column(db.String(30), nullable=False)
    direction = db.Column(db.String(20), nullable=False)
    subject = db.Column(db.String(150), nullable=True)
    message = db.Column(db.Text, nullable=False)
    contact_address = db.Column(db.String(120), nullable=True)
    status = db.Column(db.String(30), default="Logged")
    template_name = db.Column(db.String(80), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    extra_meta = db.Column(db.String(150), nullable=True)

    customer = db.relationship(
        "Customer", backref=db.backref("communications", lazy=True)
    )


class Interaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer, db.ForeignKey("customer.id", ondelete="CASCADE"), nullable=False
    )
    interaction_type = db.Column(db.String(40), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    interaction_date = db.Column(db.Date, nullable=False)
