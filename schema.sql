CREATE DATABASE IF NOT EXISTS crm_portal;
USE crm_portal;

CREATE TABLE IF NOT EXISTS user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(40) DEFAULT 'CRM Manager'
);

CREATE TABLE IF NOT EXISTS customer (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    company VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(30) NOT NULL,
    segment VARCHAR(50) NOT NULL,
    status VARCHAR(30) NOT NULL,
    assigned_to VARCHAR(80) NOT NULL,
    last_contacted DATE NULL,
    next_follow_up DATE NULL,
    renewal_date DATE NULL,
    engagement_score INT DEFAULT 50,
    open_tickets INT DEFAULT 0,
    notes TEXT NULL
);

CREATE TABLE IF NOT EXISTS lead (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    company VARCHAR(120) NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    phone VARCHAR(30) NOT NULL,
    source VARCHAR(80) NOT NULL,
    stage VARCHAR(30) DEFAULT 'New',
    tags VARCHAR(200) NULL,
    assigned_to VARCHAR(80) NOT NULL,
    notes TEXT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS deal (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    value DECIMAL(12, 2) NOT NULL,
    stage VARCHAR(40) NOT NULL,
    close_date DATE NULL,
    probability INT DEFAULT 50,
    CONSTRAINT fk_deal_customer
        FOREIGN KEY (customer_id) REFERENCES customer(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS deal_reminder (
    id INT AUTO_INCREMENT PRIMARY KEY,
    deal_id INT NOT NULL,
    reminder_date DATE NOT NULL,
    note VARCHAR(255) NOT NULL,
    is_done BOOLEAN DEFAULT FALSE,
    CONSTRAINT fk_deal_reminder_deal
        FOREIGN KEY (deal_id) REFERENCES deal(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS task (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NULL,
    title VARCHAR(150) NOT NULL,
    task_type VARCHAR(40) NOT NULL,
    assigned_to VARCHAR(80) NOT NULL,
    due_date DATE NOT NULL,
    due_time TIME NULL,
    reminder_channel VARCHAR(40) DEFAULT 'Email',
    status VARCHAR(30) DEFAULT 'Pending',
    notes TEXT NULL,
    last_notified_at DATETIME NULL,
    CONSTRAINT fk_task_customer
        FOREIGN KEY (customer_id) REFERENCES customer(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS communication_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NULL,
    channel VARCHAR(30) NOT NULL,
    direction VARCHAR(20) NOT NULL,
    subject VARCHAR(150) NULL,
    message TEXT NOT NULL,
    contact_address VARCHAR(120) NULL,
    status VARCHAR(30) DEFAULT 'Logged',
    template_name VARCHAR(80) NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    extra_meta VARCHAR(150) NULL,
    CONSTRAINT fk_communication_customer
        FOREIGN KEY (customer_id) REFERENCES customer(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS interaction (
    id INT AUTO_INCREMENT PRIMARY KEY,
    customer_id INT NOT NULL,
    interaction_type VARCHAR(40) NOT NULL,
    summary TEXT NOT NULL,
    interaction_date DATE NOT NULL,
    CONSTRAINT fk_interaction_customer
        FOREIGN KEY (customer_id) REFERENCES customer(id)
        ON DELETE CASCADE
);

INSERT INTO customer (
    name, company, email, phone, segment, status, assigned_to,
    last_contacted, next_follow_up, renewal_date, engagement_score, open_tickets, notes
) VALUES
('Riya Sharma', 'Northstar Foods', 'riya@northstarfoods.com', '+91 98111 22334', 'Enterprise', 'Active', 'Aarav', CURDATE() - INTERVAL 3 DAY, CURDATE() + INTERVAL 2 DAY, CURDATE() + INTERVAL 21 DAY, 84, 1, 'Exploring multi-branch expansion.'),
('Kabir Mehta', 'ScaleGrid Tech', 'kabir@scalegrid.tech', '+91 98222 33445', 'Mid-Market', 'Prospect', 'Ishita', CURDATE() - INTERVAL 6 DAY, CURDATE() + INTERVAL 1 DAY, CURDATE() + INTERVAL 35 DAY, 68, 0, 'Interested in sales automation workflows.'),
('Ananya Iyer', 'Bloom Clinics', 'ananya@bloomclinics.in', '+91 98333 44556', 'SMB', 'At Risk', 'Rohan', CURDATE() - INTERVAL 10 DAY, CURDATE() - INTERVAL 1 DAY, CURDATE() + INTERVAL 8 DAY, 49, 3, 'Needs a smoother support handoff.');

INSERT INTO deal (customer_id, title, value, stage, close_date, probability) VALUES
(1, 'Regional Distribution Rollout', 240000.00, 'Proposal', CURDATE() + INTERVAL 10 DAY, 70),
(2, 'Sales Automation Setup', 125000.00, 'Qualified', CURDATE() + INTERVAL 16 DAY, 45),
(3, 'Retention Recovery Plan', 98000.00, 'Negotiation', CURDATE() + INTERVAL 6 DAY, 60);

INSERT INTO deal_reminder (deal_id, reminder_date, note, is_done) VALUES
(1, CURDATE() + INTERVAL 2 DAY, 'Share revised proposal with finance breakdown.', FALSE),
(3, CURDATE() + INTERVAL 1 DAY, 'Run negotiation follow-up call with decision maker.', FALSE);

INSERT INTO interaction (customer_id, interaction_type, summary, interaction_date) VALUES
(1, 'Call', 'Reviewed rollout phases and executive stakeholders.', CURDATE() - INTERVAL 2 DAY),
(2, 'Email', 'Sent pricing deck and onboarding snapshot.', CURDATE() - INTERVAL 1 DAY),
(3, 'Meeting', 'Discussed open issues affecting renewal confidence.', CURDATE() - INTERVAL 4 DAY);

INSERT INTO lead (name, company, email, phone, source, stage, tags, assigned_to, notes) VALUES
('Rhea Kapoor', 'Kite Commerce', 'rhea@kitecommerce.in', '+91 90111 22334', 'Website Form', 'New', 'hot lead, ecommerce', 'Aarav', 'Requested demo for multi-store operations.'),
('Dev Malhotra', 'Pulse Legal', 'dev@pulselegal.com', '+91 90222 33445', 'Manual Entry', 'Interested', 'vip, b2b', 'Ishita', 'Looking for a CRM with custom workflow visibility.'),
('Sara Thomas', 'GreenRoot Studio', 'sara@greenroot.studio', '+91 90333 44556', 'Import', 'Converted', 'cold lead, design', 'Rohan', 'Converted after pricing call and onboarding plan.');

INSERT INTO task (customer_id, title, task_type, assigned_to, due_date, due_time, reminder_channel, status, notes) VALUES
(1, 'Follow up on loyalty proposal', 'Follow-Up', 'Aarav', CURDATE(), '11:00:00', 'WhatsApp', 'Pending', 'Share updated pricing and implementation timeline.'),
(2, 'Schedule rescue call', 'Call', 'Ishita', CURDATE() + INTERVAL 1 DAY, '15:00:00', 'Email', 'Pending', 'Confirm blocker resolution with operations lead.'),
(3, 'Quarterly growth review', 'Meeting', 'Rohan', CURDATE() + INTERVAL 2 DAY, '12:30:00', 'WhatsApp', 'Pending', 'Review expansion roadmap and success metrics.');

INSERT INTO communication_log (customer_id, channel, direction, subject, message, contact_address, status, template_name, extra_meta) VALUES
(1, 'Email', 'Outgoing', 'Proposal follow-up', 'Shared the revised loyalty proposal and requested feedback.', 'riya@northstarfoods.com', 'Sent', 'Follow-Up', NULL),
(2, 'WhatsApp', 'Outgoing', NULL, 'Checking if the onboarding blockers are resolved from your side.', '+91 98222 33445', 'Opened', 'Quick Check-In', NULL),
(2, 'Call', 'Incoming', 'Escalation call', 'Customer requested a faster support response timeline.', '+91 98222 33445', 'Logged', NULL, '12 mins');
