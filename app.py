import streamlit as st
import requests, urllib.parse, datetime

# ===== CONFIG - PUT YOUR SUPABASE HERE =====
URL = "https://YOUR-PROJECT.supabase.co"
KEY = "YOUR-ANON-KEY"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
ADMIN_PASSWORD = "admin123"
ADMIN_PHONE = "0761156354"

def get(table, q="select=*"):
    try:
        r = requests.get(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, timeout=10)
        return r
    except Exception as e:
        return type('obj', (object,), {'json': lambda: []})()

def insert(table, data):
    return requests.post(f"{URL}/rest/v1/{table}", headers=HEADERS, json=data, timeout=10)

def patch(table, q, data):
    return requests.patch(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, json=data, timeout=10)

def delete(table, q):
    return requests.delete(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, timeout=10)

st.set_page_config(page_title="TavernPro SA", page_icon="🍺", layout="wide")
st.markdown("# 🍺 TavernPro SA")

if "role" not in st.session_state:
    st.session_state.role = None
if "tavern" not in st.session_state:
    st.session_state.tavern = None
if "staff" not in st.session_state:
    st.session_state.staff = None

# ============ LOGIN SCREEN ============
if not st.session_state.role:
    tab1, tab2, tab3, tab4 = st.tabs(["👤 Owner Login", "👥 Staff Login", "🆕 Register Tavern", "🛡️ Admin Login"])
    
    with tab1:
        st.markdown("### Owner Login")
        phone = st.text_input("Tavern Phone", key="o_phone")
        pwd = st.text_input("Owner Password", type="password", key="o_pwd")
        if st.button("Login as Owner"):
            r = get("taverns", f"phone=eq.{urllib.parse.quote(phone)}&password=eq.{urllib.parse.quote(pwd)}&select=*")
            try: lst = r.json()
            except: lst = []
            if lst:
                if not lst[0].get("is_active", True):
                    st.error("⛔ This tavern is LOCKED. Pay R199 Token to unlock. Contact Admin.")
                else:
                    st.session_state.tavern = lst[0]; st.session_state.role = "owner"; st.rerun()
            else:
                st.error("Wrong Phone or Password.")
        st.warning("Forgot Password? Ask TavernPro Admin. Only Admin can reset it.")
        msg = urllib.parse.quote(f"Hi Admin, I forgot my Owner Password. My tavern is {phone}. Please reset it for me.")
        st.markdown(f"[📲 WhatsApp Admin to Reset My Password](https://wa.me/27{ADMIN_PHONE[1:]}?text={msg})")

    with tab2:
        st.markdown("### Staff Login")
        tphone = st.text_input("Tavern Phone Number", key="s_tphone")
        s_name = st.text_input("Your Name", key="s_name")
        s_pin = st.text_input("Staff PIN", type="password", max_chars=4, key="s_pin")
        st.warning("Forgot PIN? Ask your BOSS (Owner). Only Boss can see PINs. Do NOT ask Admin.")
        if st.button("Login as Staff"):
            tr = get("taverns", f"phone=eq.{urllib.parse.quote(tphone)}&select=*")
            try: tav_list = tr.json()
            except: tav_list = []
            if not tav_list:
                st.error("Tavern not found. Check phone.")
            else:
                tav = tav_list[0]
                if not tav.get("is_active", True):
                    st.error("⛔ Tavern LOCKED. Ask Boss to pay Token.")
                else:
                    # FIXED: fetch all staff, compare in Python - fixes 0000 bug + spaces + capitals
                    sr = get("staff", f"tavern_id=eq.{tav['id']}&select=*")
                    try: staff_list = sr.json()
                    except: staff_list = []
                    found = None
                    for s in staff_list if isinstance(staff_list, list) else []:
                        if str(s.get("name","")).strip().lower() == s_name.strip().lower() and str(s.get("pin","")).strip() == s_pin.strip():
                            found = s
                            break
                    if found:
                        st.session_state.tavern = tav; st.session_state.staff = found; st.session_state.role = "staff"; st.rerun()
                    else:
                        st.error("Wrong Name or PIN. Ask Boss for your PIN.")

    with tab3:
        st.markdown("### Register New Tavern - R199 Token")
        st.info("Step 1: Pay R199 to Capitec 1436442859 - Ref: Your Tavern Name. Step 2: Fill this form. Step 3: Send proof to Admin on WhatsApp.")
        with st.form("reg"):
            tn = st.text_input("Tavern Name")
            on = st.text_input("Owner Name")
            ph = st.text_input("Phone (will be login)")
            pw = st.text_input("Create Owner Password", type="password")
            loc = st.text_input("Location")
            token = st.text_input("Token / Proof Code (from Admin after payment)")
            if st.form_submit_button("Register Tavern"):
                if tn and on and ph and pw:
                    # Check token if provided - for now allow if token exists, admin activates
                    r = insert("taverns", {"tavern_name": tn.strip(), "owner_name": on.strip(), "phone": ph.strip(), "password": pw.strip(), "location": loc.strip(), "is_active": True})
                    if r.status_code in [200,201]:
                        st.success("Registered! Now login as Owner.")
                    else:
                        st.error(f"Failed: {r.text[:200]}")
                else:
                    st.error("Fill all fields")

    with tab4:
        st.markdown("### Admin Login")
        apwd = st.text_input("Admin Password", type="password", key="a_pwd")
        if st.button("Login as Admin"):
            if apwd == ADMIN_PASSWORD:
                st.session_state.role = "admin"; st.rerun()
            else:
                st.error("Wrong Admin Password")
    st.stop()

# ============ LOGGED IN HEADER ============
tavern = st.session_state.tavern
role = st.session_state.role
if role in ["owner","staff"]:
    st.markdown(f"### 🏪 {tavern['tavern_name']} | {role.upper()} | Staff: {st.session_state.staff['name'] if st.session_state.staff else tavern.get('owner_name','')}")
    if st.button("Logout"):
        st.session_state.role = None; st.session_state.tavern = None; st.session_state.staff = None; st.rerun()
    tid = tavern['id']

# ============ ADMIN DASHBOARD ============
if role == "admin":
    st.markdown("## 🛡️ MY MONEY DASHBOARD - Admin Only")
    if st.button("Logout Admin"):
        st.session_state.role = None; st.rerun()
    # Fetch all
    all_t = get("taverns", "select=*").json()
    all_sales = get("sales", "select=*").json() if True else []
    # Token money: count taverns with token_paid? Use taverns count * 199 for demo, but show real
    # Try tokens table
    try:
        tokens = get("tokens", "select=*").json()
        token_money = len(tokens)*199 if isinstance(tokens, list) else 0
    except:
        token_money = 0
    total_sales = sum(float(s.get("total",0) or 0) for s in all_sales) if isinstance(all_sales, list) else 0
    # Profit calc: assume 30% margin if no cost stored
    total_profit = sum(float(s.get("profit",0) or 0) for s in all_sales) if isinstance(all_sales, list) and all_sales and "profit" in all_sales[0] else total_sales*0.38

    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("💰 Token Money", f"R{token_money}")
    c2.metric("🍺 Total Taverns", len(all_t) if isinstance(all_t, list) else 0)
    c3.metric("🟢 Active", len([t for t in all_t if t.get("is_active")]) if isinstance(all_t, list) else 0)
    c4.metric("🔴 Locked", len([t for t in all_t if not t.get("is_active")]) if isinstance(all_t, list) else 0)
    c5.metric("🛒 All Sales", f"R{total_sales:.2f}")
    st.metric("📈 All Profit", f"R{total_profit:.2f}")

    st.markdown("#### All Taverns - Lock / Unlock / Reset Owner Password")
    if isinstance(all_t, list):
        for t in all_t:
            col1, col2, col3, col4 = st.columns([3,1,1,2])
            col1.write(f"**{t['tavern_name']}** - {t['phone']} - Owner: {t.get('owner_name','')} - Owner PWD: **{t.get('password','')}**")
            col2.write("🟢 ACTIVE" if t.get("is_active") else "🔴 LOCKED")
            if col3.button("Lock/Unlock", key=f"lock_{t['id']}"):
                patch("taverns", f"id=eq.{t['id']}", {"is_active": not t.get("is_active", True)})
                st.rerun()
            new_pwd_admin = col4.text_input("New PWD", key=f"admin_pwd_{t['id']}", placeholder="Reset Owner PWD?")
            if col4.button("Reset PWD", key=f"reset_{t['id']}"):
                if new_pwd_admin:
                    patch("taverns", f"id=eq.{t['id']}", {"password": new_pwd_admin.strip()})
                    st.success(f"Password for {t['tavern_name']} changed to {new_pwd_admin}"); st.rerun()
    st.markdown("#### Sales Per Tavern")
    if isinstance(all_sales, list) and all_sales:
        # Group by tavern_id
        from collections import defaultdict
        agg = defaultdict(float)
        for s in all_sales:
            agg[s.get("tavern_id")] += float(s.get("total",0) or 0)
        for t in all_t:
            st.write(f"**{t['tavern_name']}**: R{agg.get(t['id'],0):.2f}")
    st.stop()

# ============ OWNER / STAFF TABS ============
tabs = st.tabs(["🛒 Sell", "📦 Stock", "📊 Sales", "💰 Money", "🧾 Expenses", "👥 Staff", "⚙️ Settings"])

# SELL TAB
with tabs[0]:
    st.markdown("### 🛒 Sell")
    stock = get("stock", f"tavern_id=eq.{tid}&select=*").json()
    if isinstance(stock, list):
        for item in stock:
            col1, col2, col3 = st.columns([3,1,1])
            col1.write(f"**{item['item_name']}** - R{item['price']} - Stock: {item['quantity']}")
            qty = col2.number_input("Qty", min_value=1, max_value=int(item['quantity'] or 1), key=f"qty_{item['id']}")
            if col3.button("Sell", key=f"sell_{item['id']}"):
                total = float(item['price'])*qty
                insert("sales", {"tavern_id": tid, "item_name": item['item_name'], "quantity": qty, "price": float(item['price']), "total": total, "staff_name": st.session_state.staff['name'] if st.session_state.staff else "Owner", "date": str(datetime.date.today())})
                patch("stock", f"id=eq.{item['id']}", {"quantity": int(item['quantity'])-qty})
                st.success(f"Sold {qty} x {item['item_name']} = R{total}"); st.rerun()
    else:
        st.info("No stock yet. Add stock in Stock tab.")

# STOCK TAB
with tabs[1]:
    st.markdown("### 📦 Stock")
    with st.form("add_stock"):
        iname = st.text_input("Item Name")
        iprice = st.number_input("Selling Price R", min_value=0.0)
        icost = st.number_input("Cost Price R", min_value=0.0)
        iqty = st.number_input("Quantity", min_value=0)
        if st.form_submit_button("Add Stock"):
            insert("stock", {"tavern_id": tid, "item_name": iname, "price": iprice, "cost": icost, "quantity": int(iqty)})
            st.success("Stock added"); st.rerun()
    stock = get("stock", f"tavern_id=eq.{tid}&select=*").json()
    if isinstance(stock, list):
        for item in stock:
            c1,c2,c3 = st.columns([3,1,1])
            c1.write(f"{item['item_name']} - R{item['price']} - Qty: {item['quantity']}")
            if c3.button("Delete", key=f"delstock_{item['id']}"):
                delete("stock", f"id=eq.{item['id']}"); st.rerun()

# SALES TAB
with tabs[2]:
    st.markdown("### 📊 Sales")
    sales = get("sales", f"tavern_id=eq.{tid}&select=*&order=date.desc").json()
    if isinstance(sales, list) and sales:
        tot = sum(float(s.get("total",0) or 0) for s in sales)
        st.metric("Total Sales", f"R{tot:.2f}")
        for s in sales[:50]:
            st.write(f"{s.get('date','')} - {s.get('item_name')} x{s.get('quantity')} = R{s.get('total')} - by {s.get('staff_name','')}")
    else:
        st.info("No sales yet.")

# MONEY TAB
with tabs[3]:
    st.markdown("### 💰 Money")
    sales = get("sales", f"tavern_id=eq.{tid}&select=*").json()
    tot = sum(float(s.get("total",0) or 0) for s in sales) if isinstance(sales, list) else 0
    st.metric("Total Sales", f"R{tot:.2f}")
    st.metric("Estimated Profit (38%)", f"R{tot*0.38:.2f}")
    st.info("Profit = Sales - Cost. Add cost price in Stock to get exact profit.")

# EXPENSES TAB
with tabs[4]:
    st.markdown("### 🧾 Expenses")
    with st.form("exp"):
        ename = st.text_input("Expense Name")
        eamt = st.number_input("Amount R", min_value=0.0)
        if st.form_submit_button("Add Expense"):
            insert("expenses", {"tavern_id": tid, "name": ename, "amount": eamt, "date": str(datetime.date.today())})
            st.success("Expense added"); st.rerun()
    exps = get("expenses", f"tavern_id=eq.{tid}&select=*").json()
    if isinstance(exps, list):
        for e in exps:
            st.write(f"{e.get('date')} - {e.get('name')} - R{e.get('amount')}")

# STAFF TAB - BOSS ONLY FULL VERSION
with tabs[5]:
    if role != "owner":
        st.error("Only Owner (Boss) can see Staff. Staff cannot see other staff PINs.")
    else:
        st.markdown("### 👥 Staff Management - BOSS ONLY")
        st.info("You are the boss. Only YOU can see PINs. If staff forgets PIN, they must ask YOU. Never share this screen.")
        with st.form("add_staff"):
            sname = st.text_input("Staff Name (e.g. Thabo)")
            spin = st.text_input("Staff PIN (4 numbers)", max_chars=4)
            if st.form_submit_button("ADD STAFF"):
                if sname and spin:
                    insert("staff", {"tavern_id": tid, "name": sname.strip(), "pin": spin.strip()})
                    st.success(f"Added {sname} - PIN: {spin}"); st.rerun()
                else:
                    st.error("Enter name and PIN")
        st.markdown("---")
        st.markdown("#### 📋 All Your Staff + Their PINs (Boss Only)")
        sr = get("staff", f"tavern_id=eq.{tid}&select=*")
        try: staff_list = sr.json()
        except: staff_list = []
        if not staff_list:
            st.info("No staff yet. Add your first staff above.")
        else:
            for s in staff_list:
                col1, col2, col3, col4 = st.columns([2,1,1,1])
                col1.write(f"**{s['name']}**")
                col2.write(f"🔑 PIN: **{s['pin']}**")
                new_pin = col3.text_input("New PIN", key=f"newpin_{s['id']}", max_chars=4, placeholder="Change?")
                if col3.button("Update PIN", key=f"upd_{s['id']}"):
                    if new_pin:
                        patch("staff", f"id=eq.{s['id']}", {"pin": new_pin.strip()})
                        st.success(f"PIN for {s['name']} changed to {new_pin}"); st.rerun()
                if col4.button("🗑️ REMOVE", key=f"del_{s['id']}"):
                    delete("staff", f"id=eq.{s['id']}")
                    st.success(f"Removed {s['name']} - They can NO LONGER login!"); st.rerun()
            st.markdown("---")
            st.warning("⚠️ If you REMOVE a staff member, they are blocked INSTANTLY. They cannot sell anymore.")
            st.markdown("#### 📲 Send PIN to Staff via WhatsApp")
            for s in staff_list:
                if st.button(f"Send PIN to {s['name']} on WhatsApp", key=f"wa_pin_{s['id']}"):
                    msg = urllib.parse.quote(f"Hi {s['name']}, your TavernPro Staff PIN for {tavern['tavern_name']} is: {s['pin']}. Don't share it. - Boss")
                    st.markdown(f"[Click here to send WhatsApp](https://wa.me/?text={msg})")
        st.markdown("---")
        st.markdown("#### 🔐 YOUR Owner Password - Change It Here")
        st.write(f"Your Tavern: **{tavern['tavern_name']}**")
        st.write(f"Your Phone (Login): **{tavern['phone']}**")
        st.write(f"Your Current Password: **{tavern['password']}** - Keep this secret!")
        new_owner_pwd = st.text_input("New Owner Password", type="password", key="new_owner_pwd")
        if st.button("CHANGE MY OWNER PASSWORD"):
            if new_owner_pwd:
                patch("taverns", f"id=eq.{tid}", {"password": new_owner_pwd.strip()})
                st.success(f"Your Owner Password changed to: {new_owner_pwd} - Write it down!"); st.rerun()
            else:
                st.error("Type a new password first")
        st.warning("Forgot Owner Password? Call TavernPro Admin - Only Admin can reset it for you.")

# SETTINGS TAB
with tabs[6]:
    st.markdown("### ⚙️ Settings")
    st.write(f"Tavern: {tavern['tavern_name']}")
    st.write(f"Phone: {tavern['phone']}")
    st.write(f"Owner: {tavern.get('owner_name','')}")
    st.write(f"Location: {tavern.get('location','')}")
    st.info("To change tavern name/location, contact Admin.")
