 import streamlit as st
import requests, urllib.parse, datetime

URL = "https://pjfxfjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V2"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
ADMIN_PASSWORD = "admin123"
ADMIN_PHONE = "0761156354"

class FakeResp:
    def json(self): return []
    status_code = 200
    text = ""
def get(table, q="select=*"):
    try: return requests.get(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, timeout=15)
    except: return FakeResp()
def safe_json(resp):
    try:
        j = resp.json()
        if isinstance(j, list): return j
        if isinstance(j, dict): return [j]
        return []
    except: return []
def insert(table, data):
    try: return requests.post(f"{URL}/rest/v1/{table}", headers=HEADERS, json=data, timeout=15)
    except: return FakeResp()
def patch(table, q, data):
    try: return requests.patch(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, json=data, timeout=15)
    except: return FakeResp()
def delete(table, q):
    try: return requests.delete(f"{URL}/rest/v1/{table}?{q}", headers=HEADERS, timeout=15)
    except: return FakeResp()

st.set_page_config(page_title="TavernPro SA", page_icon="🍺", layout="wide")
st.markdown("# 🍺 TavernPro SA")
if "role" not in st.session_state: st.session_state.role = None
if "tavern" not in st.session_state: st.session_state.tavern = None
if "staff" not in st.session_state: st.session_state.staff = None

if not st.session_state.role:
    tab1, tab2, tab3, tab4 = st.tabs(["👤 Owner Login", "👥 Staff Login", "🆕 Register Tavern", "🛡️ Admin Login"])
    with tab1:
        st.markdown("### Owner Login")
        phone = st.text_input("Tavern Phone", key="o_phone")
        pwd = st.text_input("Owner Password", type="password", key="o_pwd")
        if st.button("Login as Owner"):
            lst = safe_json(get("taverns", f"phone=eq.{urllib.parse.quote(phone)}&password=eq.{urllib.parse.quote(pwd)}&select=*"))
            if lst:
                if not lst[0].get("is_active", True): st.error("⛔ LOCKED. Pay R199 Token.")
                else: st.session_state.tavern = lst[0]; st.session_state.role = "owner"; st.rerun()
            else: st.error("Wrong Phone or Password.")
        msg = urllib.parse.quote(f"Hi Admin, I forgot my Owner Password. My tavern is {phone}.")
        st.markdown(f"[📲 WhatsApp Admin](https://wa.me/27{ADMIN_PHONE[1:]}?text={msg})")
    with tab2:
        st.markdown("### Staff Login")
        tphone = st.text_input("Tavern Phone Number", key="s_tphone")
        s_name = st.text_input("Your Name", key="s_name")
        s_pin = st.text_input("Staff PIN", type="password", max_chars=4, key="s_pin")
        if st.button("Login as Staff"):
            tav_list = safe_json(get("taverns", f"phone=eq.{urllib.parse.quote(tphone)}&select=*"))
            if not tav_list: st.error("Tavern not found.")
            else:
                tav = tav_list[0]
                if not tav.get("is_active", True): st.error("⛔ Tavern LOCKED.")
                else:
                    staff_list = safe_json(get("staff", f"tavern_id=eq.{tav['id']}&select=*"))
                    found = None
                    for s in staff_list:
                        if str(s.get("name","")).strip().lower() == s_name.strip().lower() and str(s.get("pin","")).strip() == s_pin.strip(): found = s; break
                    if found: st.session_state.tavern = tav; st.session_state.staff = found; st.session_state.role = "staff"; st.rerun()
                    else: st.error("Wrong Name or PIN.")
    with tab3:
        st.markdown("### Register New Tavern - R199 Token")
        st.info("Step 1: Pay R199 to Capitec 1436442859. Step 2: Enter Token from Admin. Step 3: Fill form. Your tavern WILL appear in Admin list.")
        # NO FORM - so we can show real error
        tn = st.text_input("Tavern Name", key="reg_tn")
        on = st.text_input("Owner Name", key="reg_on")
        ph = st.text_input("Phone (will be login)", key="reg_ph")
        pw = st.text_input("Create Owner Password", type="password", key="reg_pw")
        loc = st.text_input("Location", key="reg_loc")
        token = st.text_input("Token / Proof Code (from Admin after payment) - MUST MATCH", key="reg_token")
        if st.button("✅ Register Tavern - SAVE TO DATABASE"):
            if not tn or not on or not ph or not pw or not token:
                st.error("❌ Fill ALL fields including TOKEN!")
            else:
                # 1. CHECK TOKEN EXISTS
                tok_list = safe_json(get("invite_tokens", f"code=eq.{urllib.parse.quote(token.strip().upper())}&select=*"))
                if not tok_list:
                    st.error(f"❌ TOKEN '{token.strip().upper()}' NOT FOUND! Ask Admin to create it first. Check spelling - must be same as Admin created.")
                    st.write(f"DEBUG: Checked invite_tokens for code={token.strip().upper()}, found 0")
                elif tok_list[0].get("used") == True:
                    st.error(f"❌ TOKEN '{token}' ALREADY USED! Each token can be used ONCE. Ask Admin for new token.")
                else:
                    # 2. SAVE TAVERN
                    st.write("Token found! Saving tavern...")
                    r = insert("taverns", {"tavern_name": tn.strip(), "owner_name": on.strip(), "phone": ph.strip(), "password": pw.strip(), "location": loc.strip(), "is_active": True})
                    st.write(f"DEBUG Tavern Save Status: {getattr(r,'status_code','?')}")
                    st.write(f"DEBUG Tavern Reply: {getattr(r,'text','')[:600]}")
                    if getattr(r, "status_code", 0) in [200,201]:
                        st.success(f"✅ SUCCESS! Tavern '{tn}' SAVED in Database! Now login as Owner.")
                        # 3. MARK TOKEN AS USED
                        patch("invite_tokens", f"code=eq.{urllib.parse.quote(token.strip().upper())}", {"used": True})
                        st.info("Token marked as USED - cannot be reused.")
                    else:
                        st.error("❌ TAVERN NOT SAVED! See DEBUG above. Screenshot this to me!")
                        st.error("Common fix: Run the SQL in STEP 1 to disable RLS and add columns.")
    with tab4:
        st.markdown("### Admin Login")
        apwd = st.text_input("Admin Password", type="password", key="a_pwd")
        if st.button("Login as Admin"):
            if apwd == ADMIN_PASSWORD: st.session_state.role = "admin"; st.rerun()
            else: st.error("Wrong Admin Password")
    st.stop()

tavern = st.session_state.tavern
role = st.session_state.role
if role in ["owner","staff"]:
    st.markdown(f"### 🏪 {tavern['tavern_name']} | {role.upper()} | Staff: {st.session_state.staff['name'] if st.session_state.staff else tavern.get('owner_name','')}")
    if st.button("Logout"): st.session_state.role = None; st.session_state.tavern = None; st.session_state.staff = None; st.rerun()
    tid = tavern['id']

if role == "admin":
    st.markdown("## 🛡️ MY MONEY DASHBOARD - Admin Only")
    if st.button("Logout Admin"): st.session_state.role = None; st.rerun()
    all_t = safe_json(get("taverns", "select=*"))
    all_sales = safe_json(get("sales", "select=*"))
    tokens_list = safe_json(get("invite_tokens", "select=*"))
    token_money = len(tokens_list)*199 if tokens_list else 0
    total_sales = sum(float(s.get("total",0) or 0) for s in all_sales) if all_sales else 0
    c1,c2,c3,c4,c5 = st.columns(5)
    c1.metric("💰 Token Money", f"R{token_money}"); c2.metric("🍺 Total Taverns", len(all_t)); c3.metric("🟢 Active", len([t for t in all_t if t.get("is_active")])); c4.metric("🔴 Locked", len([t for t in all_t if not t.get("is_active")])); c5.metric("🛒 All Sales", f"R{total_sales:.2f}")
    st.metric("📈 All Profit", f"R{total_sales*0.38:.2f}")
    st.markdown("---")
    st.markdown("#### 🎟️ TOKEN - Type Your Own Code")
    t_name_for_token = st.text_input("Tavern Name who paid", key="tok_name")
    t_phone_for_token = st.text_input("Tavern Phone who paid", key="tok_phone")
    my_code = st.text_input("TYPE YOUR OWN TOKEN CODE HERE (e.g. 00001)", key="tok_code")
    if st.button("💾 SAVE MY TOKEN - R199"):
        new_code = my_code.strip().upper()
        if not new_code: st.error("Please type a code first!")
        else:
            r = insert("invite_tokens", {"code": new_code, "tavern_name": t_name_for_token, "phone": t_phone_for_token, "amount": 199, "used": False})
            if getattr(r, "status_code", 0) in [200,201]:
                st.success(f"✅ TOKEN SAVED: {new_code} for {t_name_for_token}")
                msg = urllib.parse.quote(f"Hi {t_name_for_token}, your TavernPro Token is: {new_code}. Thank you for paying R199! - Admin")
                st.markdown(f"[📲 Send Token on WhatsApp](https://wa.me/27{ADMIN_PHONE[1:]}?text={msg})")
            else:
                st.error(f"❌ Save FAILED: {getattr(r,'text','')[:400]}")
                r2 = insert("invite_tokens", {"code": new_code})
                if getattr(r2, "status_code", 0) in [200,201]: st.success(f"✅ SAVED simple version: {new_code}")
    st.markdown("#### 📋 All Saved Tokens")
    all_tokens = safe_json(get("invite_tokens", "select=*&order=id.desc"))
    if not all_tokens: st.info("No tokens yet.")
    else:
        for tk in all_tokens:
            c1,c2,c3 = st.columns([3,1,1]); c1.write(f"**{tk.get('code')}** - {tk.get('tavern_name','')} - {tk.get('phone','')}"); c2.write("✅ USED" if tk.get('used') else "🆕 NEW")
            if c3.button("Delete Token", key=f"del_tok_{tk.get('id')}"): delete("invite_tokens", f"id=eq.{tk.get('id')}"); st.rerun()
    st.markdown("---")
    st.markdown("#### All Taverns - Lock / Unlock / Reset Owner Password")
    for t in all_t:
        col1, col2, col3, col4 = st.columns([3,1,1,2]); col1.write(f"**{t['tavern_name']}** - {t['phone']} - Owner: {t.get('owner_name','')} - PWD: **{t.get('password','')}**"); col2.write("🟢 ACTIVE" if t.get("is_active") else "🔴 LOCKED")
        if col3.button("Lock/Unlock", key=f"lock_{t['id']}"): patch("taverns", f"id=eq.{t['id']}", {"is_active": not t.get("is_active", True)}); st.rerun()
        new_pwd_admin = col4.text_input("New PWD", key=f"admin_pwd_{t['id']}", placeholder="Reset Owner PWD?")
        if col4.button("Reset PWD", key=f"reset_{t['id']}"):
            if new_pwd_admin: patch("taverns", f"id=eq.{t['id']}", {"password": new_pwd_admin.strip()}); st.success(f"Changed to {new_pwd_admin}"); st.rerun()
    st.stop()

tabs = st.tabs(["🛒 Sell", "📦 Stock", "📊 Sales", "💰 Money", "🧾 Expenses", "👥 Staff", "⚙️ Settings"])
with tabs[0]:
    st.markdown("### 🛒 Sell")
    stock = safe_json(get("stock", f"tavern_id=eq.{tid}&select=*"))
    for item in stock:
        col1, col2, col3 = st.columns([3,1,1]); col1.write(f"**{item['item_name']}** - R{item['price']} - Stock: {item['quantity']}")
        qty = col2.number_input("Qty", min_value=1, max_value=int(item['quantity'] or 1), key=f"qty_{item['id']}")
        if col3.button("Sell", key=f"sell_{item['id']}"):
            total = float(item['price'])*qty; insert("sales", {"tavern_id": tid, "item_name": item['item_name'], "quantity": qty, "price": float(item['price']), "total": total, "staff_name": st.session_state.staff['name'] if st.session_state.staff else "Owner", "date": str(datetime.date.today())}); patch("stock", f"id=eq.{item['id']}", {"quantity": int(item['quantity'])-qty}); st.success(f"Sold {qty} x {item['item_name']} = R{total}"); st.rerun()
    if not stock: st.info("No stock yet.")
with tabs[1]:
    st.markdown("### 📦 Stock")
    with st.form("add_stock"):
        iname = st.text_input("Item Name"); iprice = st.number_input("Selling Price R", min_value=0.0); icost = st.number_input("Cost Price R", min_value=0.0); iqty = st.number_input("Quantity", min_value=0)
        if st.form_submit_button("Add Stock"): insert("stock", {"tavern_id": tid, "item_name": iname, "price": iprice, "cost": icost, "quantity": int(iqty)}); st.success("Stock added"); st.rerun()
    stock = safe_json(get("stock", f"tavern_id=eq.{tid}&select=*"))
    for item in stock:
        c1,c2,c3 = st.columns([3,1,1]); c1.write(f"{item['item_name']} - R{item['price']} - Qty: {item['quantity']}")
        if c3.button("Delete", key=f"delstock_{item['id']}"): delete("stock", f"id=eq.{item['id']}"); st.rerun()
with tabs[2]:
    st.markdown("### 📊 Sales")
    sales = safe_json(get("sales", f"tavern_id=eq.{tid}&select=*&order=date.desc"))
    if sales:
        tot = sum(float(s.get("total",0) or 0) for s in sales); st.metric("Total Sales", f"R{tot:.2f}")
        for s in sales[:50]: st.write(f"{s.get('date','')} - {s.get('item_name')} x{s.get('quantity')} = R{s.get('total')} - by {s.get('staff_name','')}")
    else: st.info("No sales yet.")
with tabs[3]:
    st.markdown("### 💰 Money")
    sales = safe_json(get("sales", f"tavern_id=eq.{tid}&select=*")); tot = sum(float(s.get("total",0) or 0) for s in sales) if sales else 0; st.metric("Total Sales", f"R{tot:.2f}"); st.metric("Estimated Profit (38%)", f"R{tot*0.38:.2f}")
with tabs[4]:
    st.markdown("### 🧾 Expenses")
    with st.form("exp"):
        ename = st.text_input("Expense Name"); eamt = st.number_input("Amount R", min_value=0.0)
        if st.form_submit_button("Add Expense"): insert("expenses", {"tavern_id": tid, "name": ename, "amount": eamt, "date": str(datetime.date.today())}); st.success("Expense added"); st.rerun()
    exps = safe_json(get("expenses", f"tavern_id=eq.{tid}&select=*"))
    for e in exps: st.write(f"{e.get('date')} - {e.get('name')} - R{e.get('amount')}")
with tabs[5]:
    if role != "owner": st.error("Only Owner (Boss) can see Staff.")
    else:
        st.markdown("### 👥 Staff Management - BOSS ONLY")
        with st.form("add_staff"):
            sname = st.text_input("Staff Name"); spin = st.text_input("Staff PIN (4 numbers)", max_chars=4)
            if st.form_submit_button("ADD STAFF"):
                if sname and spin: insert("staff", {"tavern_id": tid, "name": sname.strip(), "pin": spin.strip()}); st.success(f"Added {sname} - PIN: {spin}"); st.rerun()
                else: st.error("Enter name and PIN")
        staff_list = safe_json(get("staff", f"tavern_id=eq.{tid}&select=*"))
        for s in staff_list:
            col1, col2, col3, col4 = st.columns([2,1,1,1]); col1.write(f"**{s['name']}**"); col2.write(f"🔑 PIN: **{s['pin']}**")
            new_pin = col3.text_input("New PIN", key=f"newpin_{s['id']}", max_chars=4, placeholder="Change?")
            if col3.button("Update PIN", key=f"upd_{s['id']}"):
                if new_pin: patch("staff", f"id=eq.{s['id']}", {"pin": new_pin.strip()}); st.success(f"PIN changed to {new_pin}"); st.rerun()
            if col4.button("🗑️ REMOVE", key=f"del_{s['id']}"): delete("staff", f"id=eq.{s['id']}"); st.success(f"Removed {s['name']}"); st.rerun()
        st.markdown("#### 🔐 YOUR Owner Password"); st.write(f"Your Current Password: **{tavern['password']}**")
        new_owner_pwd = st.text_input("New Owner Password", type="password", key="new_owner_pwd")
        if st.button("CHANGE MY OWNER PASSWORD"):
            if new_owner_pwd: patch("taverns", f"id=eq.{tid}", {"password": new_owner_pwd.strip()}); st.success(f"Changed to: {new_owner_pwd}"); st.rerun()
with tabs[6]:
    st.markdown("### ⚙️ Settings"); st.write(f"Tavern: {tavern['tavern_name']}"); st.write(f"Phone: {tavern['phone']}"); st.write(f"Owner: {tavern.get('owner_name','')}"); st.write(f"Location: {tavern.get('location','')}")
