import streamlit as st
import requests, urllib.parse, datetime

# ===== YOUR REAL SUPABASE - DO NOT CHANGE =====
URL = "https://pjfxfjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V2"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
ADMIN_PASSWORD = "admin123"
ADMIN_PHONE = "0761156354"

# ===== HELPERS =====
class FakeResp:
    def json(self):
        return []
    status_code = 200
    text = ""

def get(table, q="select=*"):
    try:
        r = requests.get(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, timeout=15)
        return r
    except Exception as e:
        return FakeResp()

def safe_json(resp):
    try:
        j = resp.json()
        if isinstance(j, list):
            return j
        if isinstance(j, dict):
            return [j]
        return []
    except:
        return []

def insert(table, data):
    try:
        return requests.post(f"{URL}/rest/v1/{table}", headers=HEADERS, json=data, timeout=15)
    except:
        return FakeResp()

def patch(table, q, data):
    try:
        return requests.patch(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, json=data, timeout=15)
    except:
        return FakeResp()

def delete(table, q):
    try:
        return requests.delete(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, timeout=15)
    except:
        return FakeResp()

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
            lst = safe_json(get("taverns", f"phone=eq.{urllib.parse.quote(phone)}&password=eq.{urllib.parse.quote(pwd)}&select=*"))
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
            tav_list = safe_json(get("taverns", f"phone=eq.{urllib.parse.quote(tphone)}&select=*"))
            if not tav_list:
                st.error("Tavern not found. Check phone.")
            else:
                tav = tav_list[0]
                if not tav.get("is_active", True):
                    st.error("⛔ Tavern LOCKED. Ask Boss to pay Token.")
                else:
                    staff_list = safe_json(get("staff", f"tavern_id=eq.{tav['id']}&select=*"))
                    found = None
                    for s in staff_list:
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
                    r = insert("taverns", {"tavern_name": tn.strip(), "owner_name": on.strip(), "phone": ph.strip(), "password": pw.strip(), "location": loc.strip(), "is_active": True})
                    if getattr(r, "status_code", 0) in [200,201]:
                        st.success("Registered! Now login as Owner.")
                    else:
                        st.error(f"Failed: {getattr(r,'text','')[:200]}")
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
    all_t = safe_json(get("taverns", "select=*"))
    all_sales = safe_json(get("sales", "select=*"))
    try:
        tokens_list = safe_json(get("invite_tokens", "select=*"))
        token_money = len(tokens_list)*199 if tokens_list else 0
    except:
        token_money = 0
        tokens_list = []
    total_sales = sum(float(s.get("total",0) or 0) for s in all_sales) if all_sales else 0
    total_profit = total_sales*0.38

    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("💰 Token Money", f"R{token_money}")
    c2.metric("🍺 Total Taverns", len(all_t))
    c3.metric("🟢 Active", len([t for t in all_t if t.get("is_active")]))
    c4.metric("🔴 Locked", len([t for t in all_t if not t.get("is_active")]))
    c5.metric("🛒 All Sales", f"R{total_sales:.2f}")
    st.metric("📈 All Profit", f"R{total_profit:.2f}")

    # ===== 🎟️ TOKEN - YOU TYPE YOUR OWN CODE =====
    st.markdown("---")
    st.markdown("#### 🎟️ TOKEN - Type Your Own Code")
    st.info("You decide the code. Example: JAZZ199, MAMA123, THABO1. Type it below, save it, send it to the tavern.")
    
    with st.form("gen_token"):
        t_name_for_token = st.text_input("Tavern Name who paid")
        t_phone_for_token = st.text_input("Tavern Phone who paid")
        my_code = st.text_input("TYPE YOUR OWN TOKEN CODE HERE (e.g. JAZZ199)")
        if st.form_submit_button("💾 SAVE MY TOKEN - R199"):
            new_code = my_code.strip().upper()
            if not new_code:
                st.error("Please type a code first! E.g. JAZZ199")
            else:
                r = insert("invite_tokens", {"code": new_code, "tavern_name": t_name_for_token, "phone": t_phone_for_token, "amount": 199, "used": False})
                if getattr(r, "status_code", 0) in [200,201]:
                    st.success(f"✅ TOKEN SAVED: **{new_code}** for {t_name_for_token}")
                    st.code(new_code)
                    msg = urllib.parse.quote(f"Hi {t_name_for_token}, your TavernPro Token is: {new_code}. Enter it when you Register. Thank you for paying R199! - Admin")
                    st.markdown(f"[📲 Send Token on WhatsApp](https://wa.me/27{ADMIN_PHONE[1:]}?text={msg})")
                else:
                    st.error(f"Failed to save: {getattr(r,'text','')[:300]}")
                    st.code(new_code)
                    st.info("Copy this code manually and send it.")
                st.rerun()
    
    st.markdown("#### 📋 All Saved Tokens")
    all_tokens = safe_json(get("invite_tokens", "select=*&order=id.desc"))
    if not all_tokens:
        st.info("No tokens yet. Save your first one above.")
    else:
        for tk in all_tokens:
            c1,c2,c3 = st.columns([3,1,1])
            c1.write(f"**{tk.get('code')}** - {tk.get('tavern_name','')} - {tk.get('phone','')} - R{tk.get('amount',199)}")
            c2.write("✅ USED" if tk.get('used') else "🆕 NEW")
            if c3.button("Delete Token", key=f"del_tok_{tk.get('id')}"):
                delete("invite_tokens", f"id=eq.{tk.get('id')}"); st.rerun()
    st.markdown("---")

    st.markdown("#### All Taverns - Lock / Unlock / Reset Owner Password")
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
    if all_sales:
        from collections import defaultdict
        agg = defaultdict(float)
        for s in all_sales:
            agg[s.get("tavern_id")] += float(s.get("total",0) or 0)
        for t in all_t:
            st.write(f"**{t['tavern_name']}**: R{agg.get(t['id'],0):.2f}")
    st.stop()

# ============ OWNER / STAFF TABS ============
tabs = st.tabs(["🛒 Sell", "📦 Stock", "📊 Sales", "💰 Money", "🧾 Expenses", "👥 Staff", "⚙️ Settings"])

with tabs[0]:
    st.markdown("### 🛒 Sell")
    stock = safe_json(get("stock", f"tavern_id=eq.{tid}&select=*"))
    for item in stock:
        col1, col2, col3 = st.columns([3,1,1])
        col1.write(f"**{item['item_name']}** - R{item['price']} - Stock: {item['quantity']}")
        qty = col2.number_input("Qty", min_value=1, max_value=int(item['quantity'] or 1), key=f"qty_{item['id']}")
        if col3.button("Sell", key=f"sell_{item['id']}"):
            total = float(item['price'])*qty
            insert("sales", {"tavern_id": tid, "item_name": item['item_name'], "quantity": qty, "price": float(item['price']), "total": total, "staff_name": st.session_state.staff['name'] if st.session_state.staff else "Owner", "date": str(datetime.date.today())})
            patch("stock", f"id=eq.{item['id']}", {"quantity": int(item['quantity'])-qty})
            st.success(f"Sold {qty} x {item['item_name']} = R{total}"); st.rerun()
    if not stock:
        st.info("No stock yet. Add stock in Stock tab.")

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
    stock = safe_json(get("stock", f"tavern_id=eq.{tid}&select=*"))
    for item in stock:
        c1,c2,c3 = st.columns([3,1,1])
        c1.write(f"{item['item_name']} - R{item['price']} - Qty: {item['quantity']}")
        if c3.button("Delete", key=f"delstock_{item['id']}"):
            delete("stock", f"id=eq.{item['id']}"); st.rerun()

with tabs[2]:
    st.markdown("### 📊 Sales")
    sales = safe_json(get("sales", f"tavern_id=eq.{tid}&select=*&order=date.desc"))
    if sales:
        tot = sum(float(s.get("total",0) or 0) for s in sales)
        st.metric("Total Sales", f"R{tot:.2f}")
        for s in sales[:50]:
            st.write(f"{s.get('date','')} - {s.get('item_name')} x{s.get('quantity')} = R{s.get('total')} - by {s.get('staff_name','')}")
    else:
        st.info("No sales yet.")

with tabs[3]:
    st.markdown("### 💰 Money")
    sales = safe_json(get("sales", f"tavern_id=eq.{tid}&select=*"))
    tot = sum(float(s.get("total",0) or 0) for s in sales) if sales else 0
    st.metric("Total Sales", f"R{tot:.2f}")
    st.metric("Estimated Profit (38%)", f"R{tot*0.38:.2f}")
    st.info("Profit = Sales - Cost. Add cost price in Stock to get exact profit.")

with tabs[4]:
    st.markdown("### 🧾 Expenses")
    with st.form("exp"):
        ename = st.text_input("Expense Name")
        eamt = st.number_input("Amount R", min_value=0.0)
        if st.form_submit_button("Add Expense"):
            insert("expenses", {"tavern_id": tid, "name": ename, "amount": eamt, "date": str(datetime.date.today())})
            st.success("Expense added"); st.rerun()
    exps = safe_json(get("expenses", f"tavern_id=eq.{tid}&select=*"))
    for e in exps:
        st.write(f"{e.get('date')} - {e.get('name')} - R{e.get('amount')}")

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
        staff_list = safe_json(get("staff", f"tavern_id=eq.{tid}&select=*"))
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

with tabs[6]:
    st.markdown("### ⚙️ Settings")
    st.write(f"Tavern: {tavern['tavern_name']}")
    st.write(f"Phone: {tavern['phone']}")
    st.write(f"Owner: {tavern.get('owner_name','')}")
    st.write(f"Location: {tavern.get('location','')}")
    st.info("To change tavern name/location, contact Admin.")
