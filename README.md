# OrbitCRM

OrbitCRM is a modern CRM portal built with Flask and MySQL-ready configuration. It includes a polished dashboard, contact database, lead management, deal management, interaction logging, signup/login authentication, and four standout CRM features:

- Customer Health Spotlight
- Smart Follow-Up Queue
- Pipeline Pulse
- Renewal Radar

## Contact And Lead Management

- Customer database with name, phone, email, and relationship history
- Lead capture through form entry, manual entry, and CSV import
- Lead stages: `New`, `Interested`, `Converted`
- Tagging and segmentation like `VIP`, `hot lead`, and `cold lead`
- Auto lead assignment that distributes new leads to the team member with the lightest load

## Sales Pipeline And Deal Tracking

- Visual Kanban-style pipeline for premium deal movement
- Deal stages for `Proposal`, `Negotiation`, `Closing`, and `Won`
- Revenue forecasting using probability-weighted totals
- Deal reminders and follow-up tracking
- Drag and drop stage movement for a more user-friendly workflow

## Task And Activity Management

- Follow-up reminders for active customer work
- Call scheduling with due date and time
- Meeting tracking in a separate task workspace
- Daily task dashboard for today's activity
- Smart auto reminder idea using WhatsApp or Email reminder channels
- Task edit and delete actions
- Calendar-style task view
- Real SMTP email reminder sending when MAIL settings are configured
- Overdue tasks highlighted in red

## Communication Integration

- Email integration to send and track customer mails
- WhatsApp quick-open integration for India-first workflows
- Incoming and outgoing call log tracking
- Chat history with customers in one communication feed
- One-click message templates for repeated outreach

## Tech Stack

- Flask
- SQLAlchemy
- MySQL via PyMySQL
- HTML, CSS, JavaScript

## Project Structure

```text
crm/
|-- app/
|   |-- static/
|   |   |-- css/style.css
|   |   `-- js/app.js
|   |-- templates/
|   |   |-- auth.html
|   |   |-- base.html
|   |   |-- customers.html
|   |   |-- dashboard.html
|   |   |-- deals.html
|   |   |-- insights.html
|   |   |-- interactions.html
|   |   |-- login.html
|   |   `-- signup.html
|   |-- __init__.py
|   |-- models.py
|   `-- routes.py
|-- .env.example
|-- requirements.txt
|-- schema.sql
`-- run.py
```

## Setup

1. Create a MySQL database, for example `crm_portal`.
2. Copy `.env.example` to `.env` and update the credentials.
3. Install dependencies:

```bash
py -m pip install -r requirements.txt
```

4. Run the app:

```bash
py run.py
```

5. Open `http://127.0.0.1:5000`
6. Create your account on `/signup`
7. Use the same email and password on `/login`

## Notes

- If `DATABASE_URL` is not set, the app falls back to a local SQLite file so the UI can still be previewed quickly.
- Demo data is seeded automatically on first launch.
- `schema.sql` is included if you want to create the MySQL database and sample customer records manually.
