import csv
import io
import smtplib
from collections import defaultdict
from datetime import date, datetime
from email.message import EmailMessage
from functools import wraps
from urllib.parse import quote

from flask import Blueprint, Response, current_app, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from .models import (
    CommunicationLog,
    Customer,
    Deal,
    DealReminder,
    Interaction,
    Lead,
    Task,
    User,
    db,
)

main = Blueprint("main", __name__)

TEAM_MEMBERS = ["Aarav", "Ishita", "Rohan", "Meera"]
LEAD_STAGES = ["New", "Interested", "Converted"]
DEAL_STAGES = ["Proposal", "Negotiation", "Closing", "Won"]
TASK_TYPES = ["Follow-Up", "Call", "Meeting"]
TASK_STATUSES = ["Pending", "Completed"]
REMINDER_CHANNELS = ["WhatsApp", "Email"]
COMMUNICATION_TEMPLATES = {
    "Follow-Up": {
        "subject": "Quick follow-up from OrbitCRM",
        "message": "Hi, just following up on our last conversation. Let me know a good time to continue.",
    },
    "Proposal Nudge": {
        "subject": "Proposal review check-in",
        "message": "Hi, sharing a quick check-in on the proposal. Happy to clarify any open points.",
    },
    "Meeting Reminder": {
        "subject": "Reminder for our scheduled meeting",
        "message": "Hi, this is a reminder for our scheduled meeting. Looking forward to speaking with you.",
    },
    "Quick Check-In": {
        "subject": "Checking in",
        "message": "Hi, checking in from our side. Let us know if you need anything before the next step.",
    },
}
LEAD_FIELD_ALIASES = {
    "name": ["name", "lead_name", "full_name"],
    "company": ["company", "company_name", "organization"],
    "email": ["email", "email_address", "mail"],
    "phone": ["phone", "phone_number", "mobile", "number"],
    "source": ["source", "lead_source"],
    "stage": ["stage", "lead_stage", "status"],
    "tags": ["tags", "tag", "segment", "segmentation"],
    "assigned_to": ["assigned_to", "owner", "assignee"],
    "notes": ["notes", "history", "remarks", "comment"],
}


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to access the CRM portal.", "error")
            return redirect(url_for("main.login"))
        return view(*args, **kwargs)

    return wrapped_view


@main.route("/")
def home():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("main.login"))


@main.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        full_name = request.form["full_name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("main.signup"))

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return redirect(url_for("main.signup"))

        user = User(
            full_name=full_name,
            email=email,
            password_hash=generate_password_hash(password),
        )
        db.session.add(user)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("That email is already registered. Please log in instead.", "error")
            return redirect(url_for("main.signup"))

        session["user_id"] = user.id
        flash("Your account is ready. Welcome to OrbitCRM.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("signup.html")


@main.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid email or password.", "error")
            return redirect(url_for("main.login"))

        session["user_id"] = user.id
        flash(f"Welcome back, {user.full_name}.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("login.html")


@main.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.login"))


@main.route("/dashboard")
@login_required
def dashboard():
    context = build_shared_context()
    return render_template("dashboard.html", **context)


@main.route("/customers")
@login_required
def customers_page():
    context = build_shared_context()
    edit_customer_id = request.args.get("edit_customer_id", type=int)
    context["selected_customer"] = (
        Customer.query.get_or_404(edit_customer_id) if edit_customer_id else None
    )
    return render_template("customers.html", **context)


@main.route("/leads")
@login_required
def leads_page():
    context = build_shared_context()
    return render_template("leads.html", **context)


@main.route("/leads/template")
@login_required
def leads_template():
    sample_csv = (
        "name,company,email,phone,source,stage,tags,assigned_to,notes\n"
        "Aman Verma,Prime Labs,aman@primelabs.com,+91 9876543210,Website Form,New,\"hot lead, vip\",,Asked for a demo\n"
        "Neha Singh,Urban Nest,neha@urbannest.in,+91 9123456780,Manual Entry,Interested,cold lead,Ishita,Follow up next week\n"
    )
    return Response(
        sample_csv,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=lead_import_template.csv"},
    )


@main.route("/deals")
@login_required
def deals_page():
    context = build_shared_context()
    return render_template("deals.html", **context)


@main.route("/interactions")
@login_required
def interactions_page():
    context = build_shared_context()
    return render_template("interactions.html", **context)


@main.route("/communications")
@login_required
def communications_page():
    context = build_shared_context()
    return render_template("communications.html", **context)


@main.route("/tasks")
@login_required
def tasks_page():
    context = build_shared_context()
    edit_task_id = request.args.get("edit_task_id", type=int)
    context["selected_task"] = Task.query.get_or_404(edit_task_id) if edit_task_id else None
    return render_template("tasks.html", **context)


@main.route("/insights")
@login_required
def insights_page():
    context = build_shared_context()
    return render_template("insights.html", **context)


@main.route("/customers/add", methods=["POST"])
@login_required
def add_customer():
    customer = Customer(**build_customer_payload(request.form))
    db.session.add(customer)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("This email already exists. Please use a different customer email.", "error")
        return redirect(url_for("main.customers_page"))

    flash("Customer added to the CRM portal.", "success")
    return redirect(url_for("main.customers_page"))


@main.route("/customers/<int:customer_id>/update", methods=["POST"])
@login_required
def update_customer(customer_id):
    customer = Customer.query.get_or_404(customer_id)

    for field, value in build_customer_payload(request.form).items():
        setattr(customer, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("That email is already used by another customer.", "error")
        return redirect(url_for("main.customers_page", edit_customer_id=customer_id))

    flash("Customer updated successfully.", "success")
    return redirect(url_for("main.customers_page"))


@main.route("/customers/<int:customer_id>/delete", methods=["POST"])
@login_required
def delete_customer(customer_id):
    customer = Customer.query.get_or_404(customer_id)
    db.session.delete(customer)
    db.session.commit()
    flash("Customer deleted from the CRM portal.", "success")
    return redirect(url_for("main.customers_page"))


@main.route("/leads/add", methods=["POST"])
@login_required
def add_lead():
    assigned_to = request.form.get("assigned_to") or auto_assign_lead()
    lead = Lead(
        name=request.form["name"],
        company=request.form.get("company"),
        email=request.form["email"].strip().lower(),
        phone=request.form["phone"],
        source=request.form["source"],
        stage=request.form["stage"],
        tags=request.form.get("tags"),
        assigned_to=assigned_to,
        notes=request.form.get("notes"),
    )
    db.session.add(lead)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("This lead email already exists.", "error")
        return redirect(url_for("main.leads_page"))

    flash(f"Lead captured and assigned to {lead.assigned_to}.", "success")
    return redirect(url_for("main.leads_page"))


@main.route("/leads/import", methods=["POST"])
@login_required
def import_leads():
    csv_text = request.form.get("csv_text", "").strip()
    upload = request.files.get("lead_file")

    if upload and upload.filename:
        try:
            csv_text = upload.stream.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            flash("Only UTF-8 CSV files are supported for lead import.", "error")
            return redirect(url_for("main.leads_page"))

    if not csv_text:
        flash("Choose a CSV file or paste CSV data to import leads.", "error")
        return redirect(url_for("main.leads_page"))

    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        flash("CSV headers were not found. Use the sample template and try again.", "error")
        return redirect(url_for("main.leads_page"))

    imported, skipped = import_leads_from_reader(reader)

    db.session.commit()
    flash(f"Imported {imported} leads. Skipped {skipped}.", "success")
    return redirect(url_for("main.leads_page"))


@main.route("/leads/<int:lead_id>/stage", methods=["POST"])
@login_required
def update_lead_stage(lead_id):
    lead = Lead.query.get_or_404(lead_id)
    lead.stage = normalize_lead_stage(request.form.get("stage"))
    db.session.commit()
    flash("Lead stage updated.", "success")
    return redirect(url_for("main.leads_page"))


@main.route("/leads/<int:lead_id>/convert", methods=["POST"])
@login_required
def convert_lead(lead_id):
    lead = Lead.query.get_or_404(lead_id)
    existing_customer = Customer.query.filter_by(email=lead.email).first()
    if existing_customer:
        lead.stage = "Converted"
        db.session.commit()
        flash("Lead marked as converted. Customer already exists.", "success")
        return redirect(url_for("main.leads_page"))

    customer = Customer(
        name=lead.name,
        company=lead.company or lead.name,
        email=lead.email,
        phone=lead.phone,
        segment="Lead Conversion",
        status="Converted",
        assigned_to=lead.assigned_to,
        last_contacted=date.today(),
        next_follow_up=date.today(),
        renewal_date=None,
        engagement_score=70,
        open_tickets=0,
        notes=f"Converted from lead. Source: {lead.source}. Tags: {lead.tags or 'None'}. Notes: {lead.notes or 'None'}",
    )
    db.session.add(customer)
    lead.stage = "Converted"
    db.session.commit()
    flash("Lead converted into a customer record.", "success")
    return redirect(url_for("main.customers_page"))


@main.route("/deals/add", methods=["POST"])
@login_required
def add_deal():
    deal = Deal(
        customer_id=int(request.form["customer_id"]),
        title=request.form["title"],
        value=float(request.form["value"]),
        stage=normalize_deal_stage(request.form["stage"]),
        close_date=parse_date(request.form.get("close_date")),
        probability=int(request.form.get("probability") or 50),
    )
    db.session.add(deal)
    db.session.commit()
    flash("Deal added to the pipeline.", "success")
    return redirect(url_for("main.deals_page"))


@main.route("/deals/<int:deal_id>/stage", methods=["POST"])
@login_required
def update_deal_stage(deal_id):
    deal = Deal.query.get_or_404(deal_id)
    next_stage = normalize_deal_stage(request.form.get("stage"))
    deal.stage = next_stage

    if request.is_json:
        payload = request.get_json(silent=True) or {}
        deal.stage = normalize_deal_stage(payload.get("stage"))

    if deal.stage == "Won":
        deal.probability = 100

    db.session.commit()

    if request.is_json:
        return jsonify({"ok": True, "stage": deal.stage})

    flash("Deal stage updated.", "success")
    return redirect(url_for("main.deals_page"))


@main.route("/deals/<int:deal_id>/reminders/add", methods=["POST"])
@login_required
def add_deal_reminder(deal_id):
    deal = Deal.query.get_or_404(deal_id)
    reminder_date = parse_date(request.form.get("reminder_date"))
    note = (request.form.get("note") or "").strip()

    if not reminder_date or not note:
        flash("Reminder date and note are required.", "error")
        return redirect(url_for("main.deals_page"))

    db.session.add(DealReminder(deal_id=deal.id, reminder_date=reminder_date, note=note))
    db.session.commit()
    flash("Deal reminder added.", "success")
    return redirect(url_for("main.deals_page"))


@main.route("/deals/reminders/<int:reminder_id>/done", methods=["POST"])
@login_required
def complete_deal_reminder(reminder_id):
    reminder = DealReminder.query.get_or_404(reminder_id)
    reminder.is_done = True
    db.session.commit()
    flash("Reminder marked as done.", "success")
    return redirect(url_for("main.deals_page"))


@main.route("/tasks/add", methods=["POST"])
@login_required
def add_task():
    due_date = parse_date(request.form.get("due_date"))
    if not due_date:
        flash("Task due date is required.", "error")
        return redirect(url_for("main.tasks_page"))

    due_time_value = request.form.get("due_time")
    due_time = parse_time(due_time_value) if due_time_value else None
    customer_id_value = request.form.get("customer_id")

    task = Task(
        customer_id=int(customer_id_value) if customer_id_value else None,
        title=request.form["title"],
        task_type=normalize_task_type(request.form.get("task_type")),
        assigned_to=request.form.get("assigned_to") or TEAM_MEMBERS[0],
        due_date=due_date,
        due_time=due_time,
        reminder_channel=normalize_reminder_channel(request.form.get("reminder_channel")),
        status="Pending",
        notes=request.form.get("notes"),
    )
    db.session.add(task)
    db.session.commit()
    flash("Task scheduled successfully.", "success")
    return redirect(url_for("main.tasks_page"))


@main.route("/tasks/<int:task_id>/update", methods=["POST"])
@login_required
def update_task(task_id):
    task = Task.query.get_or_404(task_id)
    due_date = parse_date(request.form.get("due_date"))
    if not due_date:
        flash("Task due date is required.", "error")
        return redirect(url_for("main.tasks_page", edit_task_id=task_id))

    customer_id_value = request.form.get("customer_id")
    task.customer_id = int(customer_id_value) if customer_id_value else None
    task.title = request.form["title"]
    task.task_type = normalize_task_type(request.form.get("task_type"))
    task.assigned_to = request.form.get("assigned_to") or TEAM_MEMBERS[0]
    task.due_date = due_date
    task.due_time = parse_time(request.form.get("due_time")) if request.form.get("due_time") else None
    task.reminder_channel = normalize_reminder_channel(request.form.get("reminder_channel"))
    task.notes = request.form.get("notes")
    db.session.commit()
    flash("Task updated successfully.", "success")
    return redirect(url_for("main.tasks_page"))


@main.route("/tasks/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("main.tasks_page"))


@main.route("/tasks/<int:task_id>/status", methods=["POST"])
@login_required
def update_task_status(task_id):
    task = Task.query.get_or_404(task_id)
    task.status = normalize_task_status(request.form.get("status"))
    if task.status == "Completed":
        task.last_notified_at = datetime.utcnow()
    db.session.commit()
    flash("Task status updated.", "success")
    return redirect(url_for("main.tasks_page"))


@main.route("/tasks/<int:task_id>/send-reminder", methods=["POST"])
@login_required
def send_task_reminder(task_id):
    task = Task.query.get_or_404(task_id)
    current_user = User.query.get(session.get("user_id"))
    recipient = current_user.email if current_user else None

    if not recipient:
        flash("No recipient email found for the current user.", "error")
        return redirect(url_for("main.tasks_page"))

    try:
        send_email_reminder(task, recipient)
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("main.tasks_page"))
    except smtplib.SMTPAuthenticationError:
        flash("Email login failed. Recheck Gmail app password and 2-Step Verification.", "error")
        return redirect(url_for("main.tasks_page"))
    except smtplib.SMTPException as exc:
        flash(f"SMTP error: {exc}", "error")
        return redirect(url_for("main.tasks_page"))
    except Exception as exc:
        flash(f"Email send failed: {exc}", "error")
        return redirect(url_for("main.tasks_page"))

    task.last_notified_at = datetime.utcnow()
    db.session.commit()
    flash(f"Reminder email sent to {recipient}.", "success")
    return redirect(url_for("main.tasks_page"))


@main.route("/communications/email", methods=["POST"])
@login_required
def send_customer_email():
    customer = Customer.query.get_or_404(int(request.form["customer_id"]))
    subject = (request.form.get("subject") or "").strip()
    message = (request.form.get("message") or "").strip()
    template_name = (request.form.get("template_name") or "").strip() or None

    if not subject or not message:
        flash("Email subject and message are required.", "error")
        return redirect(url_for("main.communications_page"))

    try:
        send_email_message(customer.email, subject, message)
        status = "Sent"
        flash(f"Email sent to {customer.email}.", "success")
    except Exception as exc:
        status = f"Failed: {exc}"
        flash(f"Email send failed: {exc}", "error")

    db.session.add(
        CommunicationLog(
            customer_id=customer.id,
            channel="Email",
            direction="Outgoing",
            subject=subject,
            message=message,
            contact_address=customer.email,
            status=status,
            template_name=template_name,
        )
    )
    db.session.commit()
    return redirect(url_for("main.communications_page"))


@main.route("/communications/whatsapp", methods=["POST"])
@login_required
def open_whatsapp_message():
    customer = Customer.query.get_or_404(int(request.form["customer_id"]))
    message = (request.form.get("message") or "").strip()
    template_name = (request.form.get("template_name") or "").strip() or None

    if not message:
        flash("WhatsApp message cannot be empty.", "error")
        return redirect(url_for("main.communications_page"))

    phone = normalize_whatsapp_phone(customer.phone)
    db.session.add(
        CommunicationLog(
            customer_id=customer.id,
            channel="WhatsApp",
            direction="Outgoing",
            subject=None,
            message=message,
            contact_address=customer.phone,
            status="Opened",
            template_name=template_name,
        )
    )
    db.session.commit()
    return redirect(f"https://wa.me/{phone}?text={quote(message)}")


@main.route("/communications/call-log", methods=["POST"])
@login_required
def add_call_log():
    customer = Customer.query.get_or_404(int(request.form["customer_id"]))
    direction = normalize_direction(request.form.get("direction"))
    summary = (request.form.get("message") or "").strip()
    duration = (request.form.get("duration") or "").strip()

    if not summary:
        flash("Call summary is required.", "error")
        return redirect(url_for("main.communications_page"))

    db.session.add(
        CommunicationLog(
            customer_id=customer.id,
            channel="Call",
            direction=direction,
            subject="Call log",
            message=summary,
            contact_address=customer.phone,
            status="Logged",
            extra_meta=duration or None,
        )
    )
    db.session.commit()
    flash("Call log added.", "success")
    return redirect(url_for("main.communications_page"))


@main.route("/communications/chat-log", methods=["POST"])
@login_required
def add_chat_log():
    customer = Customer.query.get_or_404(int(request.form["customer_id"]))
    direction = normalize_direction(request.form.get("direction"))
    message = (request.form.get("message") or "").strip()

    if not message:
        flash("Chat message is required.", "error")
        return redirect(url_for("main.communications_page"))

    db.session.add(
        CommunicationLog(
            customer_id=customer.id,
            channel="Chat",
            direction=direction,
            subject="Chat history",
            message=message,
            contact_address=customer.phone,
            status="Logged",
        )
    )
    db.session.commit()
    flash("Chat history updated.", "success")
    return redirect(url_for("main.communications_page"))


@main.route("/interactions/add", methods=["POST"])
@login_required
def add_interaction():
    interaction = Interaction(
        customer_id=int(request.form["customer_id"]),
        interaction_type=request.form["interaction_type"],
        summary=request.form["summary"],
        interaction_date=parse_date(request.form.get("interaction_date")) or date.today(),
    )
    db.session.add(interaction)
    customer = Customer.query.get(int(request.form["customer_id"]))
    if customer:
        customer.last_contacted = interaction.interaction_date
    db.session.commit()
    flash("Interaction logged successfully.", "success")
    return redirect(url_for("main.interactions_page"))


def build_shared_context():
    customers = Customer.query.order_by(Customer.company).all()
    communications = CommunicationLog.query.order_by(CommunicationLog.created_at.desc()).all()
    leads = Lead.query.order_by(Lead.created_at.desc()).all()
    deals = Deal.query.order_by(Deal.close_date.asc()).all()
    tasks = Task.query.order_by(Task.due_date.asc(), Task.due_time.asc()).all()
    interactions = Interaction.query.order_by(Interaction.interaction_date.desc()).all()
    reminders = (
        DealReminder.query.filter_by(is_done=False)
        .order_by(DealReminder.reminder_date.asc())
        .all()
    )

    metrics = {
        "customers": len(customers),
        "leads": len(leads),
        "tasks_today": len([task for task in tasks if task.due_date == date.today()]),
        "active_pipeline": sum(deal.value for deal in deals if deal.stage != "Won"),
        "won_revenue": sum(deal.value for deal in deals if deal.stage == "Won"),
        "avg_health": round(
            sum(customer.health_score for customer in customers) / max(len(customers), 1)
        ),
    }

    follow_up_queue = sorted(
        customers, key=lambda customer: customer.follow_up_priority, reverse=True
    )[:5]
    renewals = sorted(
        [customer for customer in customers if customer.renewal_date],
        key=lambda customer: customer.renewal_date,
    )[:5]
    spotlight = sorted(customers, key=lambda customer: customer.health_score)[:3]

    stage_counts = defaultdict(int)
    deal_board = {stage: [] for stage in DEAL_STAGES}
    for deal in deals:
        normalized_stage = normalize_deal_stage(deal.stage)
        stage_counts[normalized_stage] += 1
        deal_board[normalized_stage].append(deal)

    lead_stage_counts = defaultdict(int)
    assigned_load = defaultdict(int)
    for lead in leads:
        lead_stage_counts[lead.stage] += 1
        assigned_load[lead.assigned_to] += 1

    forecast_total = round(sum(deal.forecast_value for deal in deals if deal.stage != "Won"), 2)
    closing_soon = [
        deal
        for deal in deals
        if deal.close_date and 0 <= (deal.close_date - date.today()).days <= 14
    ]
    tasks_today = [task for task in tasks if task.due_date == date.today()]
    pending_tasks = [task for task in tasks if task.status != "Completed"]
    auto_reminders = [
        task
        for task in pending_tasks
        if task.due_date <= date.today()
    ]
    task_type_counts = defaultdict(int)
    for task in tasks:
        task_type_counts[task.task_type] += 1
    calendar_tasks = defaultdict(list)
    for task in tasks:
        calendar_tasks[task.due_date].append(task)
    communication_counts = defaultdict(int)
    for log in communications:
        communication_counts[log.channel] += 1

    return {
        "communications": communications,
        "customers": customers,
        "leads": leads,
        "deals": deals,
        "tasks": tasks,
        "interactions": interactions,
        "metrics": metrics,
        "follow_up_queue": follow_up_queue,
        "renewals": renewals,
        "spotlight": spotlight,
        "stage_counts": dict(stage_counts),
        "lead_stage_counts": dict(lead_stage_counts),
        "assigned_load": dict(assigned_load),
        "team_members": TEAM_MEMBERS,
        "lead_stages": LEAD_STAGES,
        "deal_stages": DEAL_STAGES,
        "deal_board": deal_board,
        "deal_reminders": reminders,
        "forecast_total": forecast_total,
        "closing_soon": closing_soon,
        "tasks_today_list": tasks_today,
        "pending_tasks": pending_tasks,
        "auto_reminders": auto_reminders,
        "task_types": TASK_TYPES,
        "task_statuses": TASK_STATUSES,
        "reminder_channels": REMINDER_CHANNELS,
        "task_type_counts": dict(task_type_counts),
        "calendar_tasks": dict(calendar_tasks),
        "communication_templates": COMMUNICATION_TEMPLATES,
        "communication_counts": dict(communication_counts),
        "today": date.today(),
    }


def auto_assign_lead():
    counts = {member: 0 for member in TEAM_MEMBERS}
    for lead in Lead.query.all():
        if lead.assigned_to in counts:
            counts[lead.assigned_to] += 1
    return min(counts, key=counts.get)


def normalize_lead_stage(value):
    value = (value or "New").strip().title()
    return value if value in LEAD_STAGES else "New"


def normalize_deal_stage(value):
    value = (value or "Proposal").strip().title()
    return value if value in DEAL_STAGES else "Proposal"


def normalize_task_type(value):
    value = (value or "Follow-Up").strip().title()
    return value if value in TASK_TYPES else "Follow-Up"


def normalize_task_status(value):
    value = (value or "Pending").strip().title()
    return value if value in TASK_STATUSES else "Pending"


def normalize_reminder_channel(value):
    value = (value or "Email").strip().title()
    return value if value in REMINDER_CHANNELS else "Email"


def import_leads_from_reader(reader):
    imported = 0
    skipped = 0

    for row in reader:
        normalized_row = {
            key.strip().lower(): (value.strip() if isinstance(value, str) else value)
            for key, value in row.items()
            if key
        }

        email = get_csv_value(normalized_row, "email").lower()
        name = get_csv_value(normalized_row, "name")
        phone = get_csv_value(normalized_row, "phone")
        source = get_csv_value(normalized_row, "source") or "Import"

        if not email or not name or not phone:
            skipped += 1
            continue
        if Lead.query.filter_by(email=email).first():
            skipped += 1
            continue

        lead = Lead(
            name=name,
            company=get_csv_value(normalized_row, "company") or None,
            email=email,
            phone=phone,
            source=source,
            stage=normalize_lead_stage(get_csv_value(normalized_row, "stage")),
            tags=get_csv_value(normalized_row, "tags") or None,
            assigned_to=get_csv_value(normalized_row, "assigned_to") or auto_assign_lead(),
            notes=get_csv_value(normalized_row, "notes") or None,
        )
        db.session.add(lead)
        imported += 1

    return imported, skipped


def get_csv_value(row, field_name):
    for alias in LEAD_FIELD_ALIASES[field_name]:
        value = row.get(alias)
        if value:
            return value.strip()
    return ""


def parse_date(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def parse_time(value):
    if not value:
        return None
    return datetime.strptime(value, "%H:%M").time()


def send_email_reminder(task, recipient):
    mail_server = (current_app.config.get("MAIL_SERVER") or "").strip()
    mail_username = (current_app.config.get("MAIL_USERNAME") or "").strip()
    mail_password = (current_app.config.get("MAIL_PASSWORD") or "").strip().replace(" ", "")
    mail_from = (current_app.config.get("MAIL_FROM") or "").strip()

    if not mail_server or not mail_username or not mail_password or not mail_from:
        raise ValueError("Email settings are incomplete. Update MAIL_* values in .env.")

    message = EmailMessage()
    message["Subject"] = f"OrbitCRM Reminder: {task.title}"
    message["From"] = mail_from
    message["To"] = recipient
    message.set_content(
        "\n".join(
            [
                f"Task: {task.title}",
                f"Type: {task.task_type}",
                f"Assigned To: {task.assigned_to}",
                f"Due Date: {task.due_date}",
                f"Due Time: {task.due_time.strftime('%H:%M') if task.due_time else 'Not set'}",
                f"Customer: {task.customer.company if task.customer else 'Not linked'}",
                f"Notes: {task.notes or 'No notes'}",
            ]
        )
    )

    with smtplib.SMTP(mail_server, current_app.config.get("MAIL_PORT", 587), timeout=20) as server:
        server.ehlo()
        if current_app.config.get("MAIL_USE_TLS", True):
            server.starttls()
            server.ehlo()
        server.login(mail_username, mail_password)
        server.send_message(message)


def send_email_message(recipient, subject, body):
    mail_server = (current_app.config.get("MAIL_SERVER") or "").strip()
    mail_username = (current_app.config.get("MAIL_USERNAME") or "").strip()
    mail_password = (current_app.config.get("MAIL_PASSWORD") or "").strip().replace(" ", "")
    mail_from = (current_app.config.get("MAIL_FROM") or "").strip()

    if not mail_server or not mail_username or not mail_password or not mail_from:
        raise ValueError("Email settings are incomplete. Update MAIL_* values in .env.")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = mail_from
    message["To"] = recipient
    message.set_content(body)

    with smtplib.SMTP(mail_server, current_app.config.get("MAIL_PORT", 587), timeout=20) as server:
        server.ehlo()
        if current_app.config.get("MAIL_USE_TLS", True):
            server.starttls()
            server.ehlo()
        server.login(mail_username, mail_password)
        server.send_message(message)


def build_customer_payload(form):
    return {
        "name": form["name"],
        "company": form["company"],
        "email": form["email"],
        "phone": form["phone"],
        "segment": form["segment"],
        "status": form["status"],
        "assigned_to": form["assigned_to"],
        "last_contacted": parse_date(form.get("last_contacted")),
        "next_follow_up": parse_date(form.get("next_follow_up")),
        "renewal_date": parse_date(form.get("renewal_date")),
        "engagement_score": int(form.get("engagement_score") or 50),
        "open_tickets": int(form.get("open_tickets") or 0),
        "notes": form.get("notes"),
    }


def normalize_whatsapp_phone(phone):
    digits = "".join(character for character in phone if character.isdigit())
    if digits.startswith("0"):
        digits = digits[1:]
    if not digits.startswith("91") and len(digits) == 10:
        digits = f"91{digits}"
    return digits


def normalize_direction(value):
    value = (value or "Outgoing").strip().title()
    return value if value in {"Incoming", "Outgoing"} else "Outgoing"
