PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS crm_leads (
    lead_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL UNIQUE REFERENCES companies(company_id) ON DELETE CASCADE,
    lead_status TEXT NOT NULL DEFAULT 'new'
        CHECK (lead_status IN ('new','qualified','contacted','interested','converted','lost')),
    lead_score INTEGER NOT NULL DEFAULT 0 CHECK (lead_score BETWEEN 0 AND 100),
    lead_source TEXT,
    assigned_to TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    next_followup TEXT,
    loss_reason TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS crm_activities (
    activity_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    contact_id TEXT REFERENCES contacts(contact_id) ON DELETE SET NULL,
    activity_type TEXT NOT NULL,
    activity_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    outcome TEXT,
    notes TEXT,
    created_by TEXT
);

CREATE TABLE IF NOT EXISTS crm_tasks (
    task_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    task_title TEXT NOT NULL,
    task_description TEXT,
    assigned_to TEXT,
    due_date TEXT,
    task_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (task_status IN ('pending','in_progress','completed','cancelled')),
    priority TEXT NOT NULL DEFAULT 'medium'
        CHECK (priority IN ('low','medium','high')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crm_opportunities (
    opportunity_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES companies(company_id) ON DELETE CASCADE,
    product_id TEXT REFERENCES products(product_id) ON DELETE SET NULL,
    opportunity_name TEXT NOT NULL,
    estimated_value REAL,
    quantity REAL,
    stage TEXT NOT NULL DEFAULT 'discovery'
        CHECK (stage IN ('discovery','qualification','proposal','negotiation','closed_won','closed_lost')),
    expected_close_date TEXT,
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open','won','lost')),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_crm_leads_status ON crm_leads(lead_status);
CREATE INDEX IF NOT EXISTS idx_crm_leads_followup ON crm_leads(next_followup);
CREATE INDEX IF NOT EXISTS idx_crm_tasks_due_status ON crm_tasks(task_status, due_date);
CREATE INDEX IF NOT EXISTS idx_crm_activities_company_date ON crm_activities(company_id, activity_date);
CREATE INDEX IF NOT EXISTS idx_crm_opportunities_company ON crm_opportunities(company_id);
