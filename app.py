import uuid
from datetime import date
import pandas as pd
import streamlit as st
from db import connect, apply_migration, DB_PATH

st.set_page_config(page_title="Udyogkart CRM", page_icon="🏭", layout="wide")

def uid(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:12]}"

def qdf(sql, params=()):
    with connect() as conn:
        return pd.read_sql_query(sql, conn, params=params)

def execute(sql, params=()):
    with connect() as conn:
        conn.execute(sql, params)
        conn.commit()

try:
    apply_migration()
except Exception as e:
    st.error(f"Database setup failed: {e}")
    st.info("Set UDYOGKART_DB to the path of your existing udyogkart.db file.")
    st.stop()

st.title("🏭 Udyogkart CRM")
st.caption(f"SQLite database: {DB_PATH}")

companies_count = qdf("SELECT COUNT(*) n FROM companies")["n"][0]
leads_count = qdf("SELECT COUNT(*) n FROM crm_leads")["n"][0]
open_tasks = qdf("SELECT COUNT(*) n FROM crm_tasks WHERE task_status IN ('pending','in_progress')")["n"][0]
open_opps = qdf("SELECT COUNT(*) n FROM crm_opportunities WHERE status='open'")["n"][0]

c1,c2,c3,c4 = st.columns(4)
c1.metric("Companies", int(companies_count))
c2.metric("CRM leads", int(leads_count))
c3.metric("Open tasks", int(open_tasks))
c4.metric("Open opportunities", int(open_opps))

tabs = st.tabs(["Company Explorer", "Lead Pipeline", "Tasks", "Activity Log", "Opportunities"])

# Company Explorer
with tabs[0]:
    st.subheader("Company Explorer")
    search = st.text_input("Search company, website, city, PIN code or product", key="company_search")
    where = ""
    params = []
    if search:
        like = f"%{search}%"
        where = """WHERE c.company_name LIKE ? OR c.website LIKE ?
                   OR l.city LIKE ? OR l.area LIKE ? OR l.pin_code LIKE ?
                   OR p.product_name LIKE ?"""
        params = [like, like, like, like, like, like]
    companies = qdf(f"""
        SELECT c.company_id, c.company_name, c.website, c.status,
               GROUP_CONCAT(DISTINCT l.city) city,
               GROUP_CONCAT(DISTINCT l.pin_code) pin_codes,
               GROUP_CONCAT(DISTINCT p.product_name) products,
               cl.lead_status
        FROM companies c
        LEFT JOIN locations l ON l.company_id=c.company_id
        LEFT JOIN company_products cp ON cp.company_id=c.company_id
        LEFT JOIN products p ON p.product_id=cp.product_id
        LEFT JOIN crm_leads cl ON cl.company_id=c.company_id
        {where}
        GROUP BY c.company_id
        ORDER BY c.company_name
        LIMIT 1000
    """, params)
    st.dataframe(companies, use_container_width=True, hide_index=True)
    st.caption("Search results capped at 1,000 rows. Refine your query for larger datasets.")

    st.markdown("#### Promote a company to a CRM lead")
    unconverted = qdf("""
        SELECT c.company_id, c.company_name
        FROM companies c
        LEFT JOIN crm_leads l ON l.company_id=c.company_id
        WHERE l.company_id IS NULL
        ORDER BY c.company_name LIMIT 2000
    """)
    if len(unconverted):
        options = {f"{r.company_name} ({r.company_id})": r.company_id for r in unconverted.itertuples()}
        chosen = st.selectbox("Company", list(options.keys()))
        source = st.text_input("Lead source (optional)", value="Directory")
        if st.button("Create lead"):
            execute("""INSERT INTO crm_leads(lead_id,company_id,lead_source)
                       VALUES(?,?,?)""", (uid("lead"), options[chosen], source or None))
            st.success("Lead created.")
            st.rerun()
    else:
        st.info("All companies in the current database already have a lead record.")

# Pipeline
with tabs[1]:
    st.subheader("Lead Pipeline")
    leads = qdf("""
        SELECT l.lead_id,c.company_name,l.lead_status,l.lead_score,l.assigned_to,
               l.next_followup,l.lead_source,l.notes
        FROM crm_leads l JOIN companies c ON c.company_id=l.company_id
        ORDER BY CASE l.lead_status WHEN 'new' THEN 1 WHEN 'qualified' THEN 2
          WHEN 'contacted' THEN 3 WHEN 'interested' THEN 4 WHEN 'converted' THEN 5 ELSE 6 END,
          c.company_name
    """)
    st.dataframe(leads, use_container_width=True, hide_index=True)
    st.markdown("#### Update lead")
    if len(leads):
        lead_labels = {f"{r.company_name} — {r.lead_status}": r.lead_id for r in leads.itertuples()}
        selected_label = st.selectbox("Lead", list(lead_labels.keys()))
        new_status = st.selectbox("New status", ["new","qualified","contacted","interested","converted","lost"])
        score = st.slider("Lead score", 0, 100, 30)
        followup = st.date_input("Next follow-up", value=None)
        owner = st.text_input("Assigned to")
        if st.button("Save lead update"):
            f = followup.isoformat() if followup else None
            execute("""UPDATE crm_leads SET lead_status=?,lead_score=?,next_followup=?,assigned_to=?
                       WHERE lead_id=?""", (new_status,score,f,owner or None,lead_labels[selected_label]))
            st.success("Lead updated.")
            st.rerun()

# Tasks
with tabs[2]:
    st.subheader("Tasks and follow-ups")
    tasks = qdf("""
        SELECT t.task_id,c.company_name,t.task_title,t.due_date,t.priority,t.task_status,t.assigned_to
        FROM crm_tasks t JOIN companies c ON c.company_id=t.company_id
        ORDER BY CASE t.task_status WHEN 'pending' THEN 1 WHEN 'in_progress' THEN 2 ELSE 3 END,
                 t.due_date
    """)
    st.dataframe(tasks, use_container_width=True, hide_index=True)
    company_df = qdf("SELECT company_id,company_name FROM companies ORDER BY company_name")
    if len(company_df):
        company_map = {f"{r.company_name} ({r.company_id})":r.company_id for r in company_df.itertuples()}
        with st.form("new_task"):
            st.markdown("#### Add task")
            company_label = st.selectbox("Company", list(company_map))
            title = st.text_input("Task title", placeholder="Call purchasing manager")
            desc = st.text_area("Description")
            due = st.date_input("Due date", value=date.today())
            priority = st.selectbox("Priority", ["low","medium","high"], index=1)
            assigned = st.text_input("Assigned to")
            submitted = st.form_submit_button("Create task")
            if submitted:
                if not title.strip():
                    st.warning("Enter a task title.")
                else:
                    execute("""INSERT INTO crm_tasks(task_id,company_id,task_title,task_description,
                               due_date,priority,assigned_to) VALUES(?,?,?,?,?,?,?)""",
                            (uid("task"),company_map[company_label],title.strip(),desc,due.isoformat(),priority,assigned or None))
                    st.success("Task created.")
                    st.rerun()
    if len(tasks):
        task_ids = {f"{r.task_title} — {r.company_name} — {r.task_status}":r.task_id for r in tasks.itertuples()}
        task_label = st.selectbox("Task to mark completed", list(task_ids))
        if st.button("Mark task completed"):
            execute("UPDATE crm_tasks SET task_status='completed' WHERE task_id=?", (task_ids[task_label],))
            st.rerun()

# Activity
with tabs[3]:
    st.subheader("Interaction history")
    activities = qdf("""
        SELECT a.activity_date,c.company_name,ct.contact_person,a.activity_type,a.outcome,a.notes,a.created_by
        FROM crm_activities a JOIN companies c ON c.company_id=a.company_id
        LEFT JOIN contacts ct ON ct.contact_id=a.contact_id
        ORDER BY a.activity_date DESC LIMIT 500
    """)
    st.dataframe(activities, use_container_width=True, hide_index=True)
    company_df = qdf("SELECT company_id,company_name FROM companies ORDER BY company_name")
    if len(company_df):
        company_map = {f"{r.company_name} ({r.company_id})":r.company_id for r in company_df.itertuples()}
        with st.form("activity_form"):
            st.markdown("#### Log an interaction")
            co = st.selectbox("Company", list(company_map))
            typ = st.selectbox("Activity type", ["call","email","whatsapp","meeting","website enquiry","other"])
            outcome = st.text_input("Outcome")
            notes = st.text_area("Notes", key="activity_notes")
            created_by = st.text_input("Logged by")
            submit = st.form_submit_button("Log activity")
            if submit:
                execute("""INSERT INTO crm_activities(activity_id,company_id,activity_type,outcome,notes,created_by)
                           VALUES(?,?,?,?,?,?)""",
                        (uid("act"),company_map[co],typ,outcome,notes,created_by or None))
                st.success("Activity saved.")
                st.rerun()

# Opportunities
with tabs[4]:
    st.subheader("Sales opportunities")

    opps = qdf("""
        SELECT o.opportunity_id,c.company_name,p.product_name,o.opportunity_name,
               o.estimated_value,o.quantity,o.stage,o.expected_close_date,o.status
        FROM crm_opportunities o
        JOIN companies c ON c.company_id=o.company_id
        LEFT JOIN products p ON p.product_id=o.product_id
        ORDER BY o.rowid DESC
    """)

    st.dataframe(opps, use_container_width=True, hide_index=True)
    company_df = qdf("SELECT company_id,company_name FROM companies ORDER BY company_name")
    product_df = qdf("SELECT product_id,product_name FROM products ORDER BY product_name")
    if len(company_df):
        company_map = {f"{r.company_name} ({r.company_id})":r.company_id for r in company_df.itertuples()}
        product_map = {"(not specified)":None}
        product_map.update({r.product_name:r.product_id for r in product_df.itertuples()})
        with st.form("opp_form"):
            st.markdown("#### Add opportunity")
            co = st.selectbox("Company", list(company_map))
            name = st.text_input("Opportunity name", placeholder="MS angles supply enquiry")
            product = st.selectbox("Product", list(product_map))
            value = st.number_input("Estimated value (₹)", min_value=0.0, step=1000.0)
            qty = st.number_input("Quantity", min_value=0.0, step=1.0)
            stage = st.selectbox("Stage", ["discovery","qualification","proposal","negotiation","closed_won","closed_lost"])
            close = st.date_input("Expected close date", value=None)
            submitted = st.form_submit_button("Create opportunity")
            if submitted:
                if not name.strip():
                    st.warning("Enter an opportunity name.")
                else:
                    status = "won" if stage=="closed_won" else "lost" if stage=="closed_lost" else "open"
                    execute("""INSERT INTO crm_opportunities(opportunity_id,company_id,product_id,
                               opportunity_name,estimated_value,quantity,stage,expected_close_date,status)
                               VALUES(?,?,?,?,?,?,?,?,?)""",
                            (uid("opp"),company_map[co],product_map[product],name.strip(),value or None,
                             qty or None,stage,close.isoformat() if close else None,status))
                    st.success("Opportunity created.")
                    st.rerun()
