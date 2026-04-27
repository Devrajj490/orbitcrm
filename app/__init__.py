import os
from datetime import date, timedelta

from dotenv import load_dotenv
from flask import Flask, session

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


def create_app():
    load_dotenv()

    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", "sqlite:///crm_demo.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "")
    app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", "587"))
    app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME", "")
    app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD", "")
    app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
    app.config["MAIL_FROM"] = os.getenv("MAIL_FROM", os.getenv("MAIL_USERNAME", ""))

    db.init_app(app)

    from .routes import main

    app.register_blueprint(main)

    @app.context_processor
    def inject_auth_user():
        user_id = session.get("user_id")
        current_user = User.query.get(user_id) if user_id else None
        return {"current_user": current_user}

    with app.app_context():
        db.create_all()
        seed_demo_data()

    return app


def seed_demo_data():
    today = date.today()
    seeded_customers = {}
    seeded_deals = {}

    if not Customer.query.first():
        customers = [
            Customer(
                name="Nova Retail",
                company="Nova Retail",
                email="hello@novaretail.com",
                phone="+91 98765 43210",
                segment="Enterprise",
                status="Active",
                assigned_to="Aarav",
                last_contacted=today - timedelta(days=2),
                next_follow_up=today + timedelta(days=1),
                renewal_date=today + timedelta(days=18),
                engagement_score=89,
                open_tickets=1,
                notes="Interested in loyalty program integrations.",
            ),
            Customer(
                name="Mira Patel",
                company="BluePeak Logistics",
                email="mira@bluepeak.com",
                phone="+91 91234 56000",
                segment="Mid-Market",
                status="At Risk",
                assigned_to="Ishita",
                last_contacted=today - timedelta(days=9),
                next_follow_up=today,
                renewal_date=today + timedelta(days=7),
                engagement_score=54,
                open_tickets=4,
                notes="Needs faster onboarding for regional teams.",
            ),
            Customer(
                name="Zayn Khan",
                company="Studio Ember",
                email="zayn@studioember.in",
                phone="+91 90001 22233",
                segment="SMB",
                status="Prospect",
                assigned_to="Rohan",
                last_contacted=today - timedelta(days=5),
                next_follow_up=today + timedelta(days=2),
                renewal_date=today + timedelta(days=45),
                engagement_score=72,
                open_tickets=0,
                notes="Responds well to visual product demos.",
            ),
            Customer(
                name="Aditi Rao",
                company="Verdant Health",
                email="aditi@verdanthealth.com",
                phone="+91 99887 44556",
                segment="Enterprise",
                status="Champion",
                assigned_to="Aarav",
                last_contacted=today - timedelta(days=1),
                next_follow_up=today + timedelta(days=5),
                renewal_date=today + timedelta(days=60),
                engagement_score=95,
                open_tickets=0,
                notes="Potential referral source for partner accounts.",
            ),
        ]
        db.session.add_all(customers)
        db.session.flush()
        seeded_customers = {customer.email: customer for customer in customers}

        deals = [
            Deal(
                customer_id=customers[0].id,
                title="Loyalty Cloud Expansion",
                value=325000,
                stage="Proposal",
                close_date=today + timedelta(days=12),
                probability=70,
            ),
            Deal(
                customer_id=customers[1].id,
                title="Support Workflow Rescue",
                value=185000,
                stage="Negotiation",
                close_date=today + timedelta(days=5),
                probability=55,
            ),
            Deal(
                customer_id=customers[2].id,
                title="Creative Ops Starter",
                value=78000,
                stage="Qualified",
                close_date=today + timedelta(days=20),
                probability=45,
            ),
            Deal(
                customer_id=customers[3].id,
                title="Referral Program Rollout",
                value=410000,
                stage="Won",
                close_date=today - timedelta(days=4),
                probability=100,
            ),
        ]
        db.session.add_all(deals)
        db.session.flush()
        seeded_deals = {deal.title: deal for deal in deals}

        interactions = [
            Interaction(
                customer_id=customers[0].id,
                interaction_type="Call",
                summary="Reviewed API timeline and loyalty dashboard goals.",
                interaction_date=today - timedelta(days=2),
            ),
            Interaction(
                customer_id=customers[1].id,
                interaction_type="Email",
                summary="Shared escalation plan for onboarding blockers.",
                interaction_date=today - timedelta(days=1),
            ),
            Interaction(
                customer_id=customers[3].id,
                interaction_type="Meeting",
                summary="Mapped executive expansion plan and case study idea.",
                interaction_date=today - timedelta(days=3),
            ),
        ]
        db.session.add_all(interactions)

    if not seeded_customers:
        customer_records = Customer.query.all()
        seeded_customers = {customer.email: customer for customer in customer_records}

    if not seeded_deals:
        deal_records = Deal.query.all()
        seeded_deals = {deal.title: deal for deal in deal_records}

    if not Lead.query.first():
        leads = [
            Lead(
                name="Rhea Kapoor",
                company="Kite Commerce",
                email="rhea@kitecommerce.in",
                phone="+91 90111 22334",
                source="Website Form",
                stage="New",
                tags="hot lead, ecommerce",
                assigned_to="Aarav",
                notes="Requested demo for multi-store operations.",
            ),
            Lead(
                name="Dev Malhotra",
                company="Pulse Legal",
                email="dev@pulselegal.com",
                phone="+91 90222 33445",
                source="Manual Entry",
                stage="Interested",
                tags="vip, b2b",
                assigned_to="Ishita",
                notes="Looking for a CRM with custom workflow visibility.",
            ),
            Lead(
                name="Sara Thomas",
                company="GreenRoot Studio",
                email="sara@greenroot.studio",
                phone="+91 90333 44556",
                source="Import",
                stage="Converted",
                tags="cold lead, design",
                assigned_to="Rohan",
                notes="Converted after pricing call and onboarding plan.",
            ),
        ]
        db.session.add_all(leads)

    if not Task.query.first():
        nova_customer = seeded_customers.get("hello@novaretail.com")
        mira_customer = seeded_customers.get("mira@bluepeak.com")
        aditi_customer = seeded_customers.get("aditi@verdanthealth.com")
        tasks = [
            Task(
                customer_id=nova_customer.id if nova_customer else None,
                title="Follow up on loyalty proposal",
                task_type="Follow-Up",
                assigned_to="Aarav",
                due_date=today,
                reminder_channel="WhatsApp",
                status="Pending",
                notes="Share updated pricing and implementation timeline.",
            ),
            Task(
                customer_id=mira_customer.id if mira_customer else None,
                title="Schedule rescue call",
                task_type="Call",
                assigned_to="Ishita",
                due_date=today + timedelta(days=1),
                reminder_channel="Email",
                status="Pending",
                notes="Confirm blocker resolution with operations lead.",
            ),
            Task(
                customer_id=aditi_customer.id if aditi_customer else None,
                title="Quarterly growth review",
                task_type="Meeting",
                assigned_to="Rohan",
                due_date=today + timedelta(days=2),
                reminder_channel="WhatsApp",
                status="Pending",
                notes="Review expansion roadmap and success metrics.",
            ),
        ]
        db.session.add_all(tasks)

    if not DealReminder.query.first():
        loyalty_deal = seeded_deals.get("Loyalty Cloud Expansion")
        creative_ops_deal = seeded_deals.get("Creative Ops Starter")
        reminders = [
            *(
                [
                    DealReminder(
                        deal_id=loyalty_deal.id,
                        reminder_date=today + timedelta(days=2),
                        note="Share revised proposal with finance breakdown.",
                    )
                ]
                if loyalty_deal
                else []
            ),
            *(
                [
                    DealReminder(
                        deal_id=creative_ops_deal.id,
                        reminder_date=today + timedelta(days=1),
                        note="Run negotiation follow-up call with decision maker.",
                    )
                ]
                if creative_ops_deal
                else []
            ),
        ]
        db.session.add_all(reminders)

    if not CommunicationLog.query.first():
        nova_customer = seeded_customers.get("hello@novaretail.com")
        mira_customer = seeded_customers.get("mira@bluepeak.com")
        communication_logs = [
            CommunicationLog(
                customer_id=nova_customer.id if nova_customer else None,
                channel="Email",
                direction="Outgoing",
                subject="Proposal follow-up",
                message="Shared the revised loyalty proposal and requested feedback.",
                contact_address="hello@novaretail.com",
                status="Sent",
                template_name="Follow-Up",
            ),
            CommunicationLog(
                customer_id=mira_customer.id if mira_customer else None,
                channel="WhatsApp",
                direction="Outgoing",
                subject=None,
                message="Checking if the onboarding blockers are resolved from your side.",
                contact_address="+91 91234 56000",
                status="Opened",
                template_name="Quick Check-In",
            ),
            CommunicationLog(
                customer_id=mira_customer.id if mira_customer else None,
                channel="Call",
                direction="Incoming",
                subject="Escalation call",
                message="Customer requested a faster support response timeline.",
                contact_address="+91 91234 56000",
                status="Logged",
                extra_meta="12 mins",
            ),
        ]
        db.session.add_all(communication_logs)

    db.session.commit()
