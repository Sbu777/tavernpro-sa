import streamlit as st
import pandas as pd
import requests
from datetime import date, timedelta
import urllib.parse, random, string
import streamlit.components.v1 as components

URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

BANK_NAME = "Capitec Bank"
ACCOUNT_NUMBER = "1436442859"
ADMIN_WHATSAPP = "076 115 6354"
ADMIN_PASSWORD = "admin123"
PRICE_PER_TOKEN = 199

def get(table, params=""):
    return requests.get(f"{URL}/rest/v1/{table}?{params}", headers=HEADERS)
def insert(table, data):
    return requests.post(f"{URL}/rest/v1/{table}", headers=HEADERS, json=data)
def gen_code():
    return "TAV-" + ''.join(random.choices(string.digits, k=4))

st.set_page_config(page_title="TavernPro SA", page_icon="🍺", layout="wide")
st.markdown("<h1 style='text-align:center;color:#FF6B00;'>🍺 TAVERNPRO SA</h1>", unsafe_allow_html=True)

if "tavern" not in st.session_state: st.session_state.tavern = None
if "admin" not in st.session_state: st.session_state.admin = False
if "staff" not in st.session_state: st.session_state.staff = None
if "role" not in st.session_state: st.session_state.role = None
if "offline_queue" not in st.session_state: st.session_state.offline_queue = []

# ---------- LOGIN ----------
if not st.session_state.tavern and not st.session_state.admin and not st.session_state.staff:
    tab1, tab2, tab3, tab4 = st.tabs(["Owner Login", "Staff Login", "Register New Tavern", "Admin 👑"])
    with tab1:
        phone = st.text_input("Phone Number", key="l_phone")
        pwd = st.text_input("Password", type="password", key="l_pwd")
        if st.button("LOGIN AS OWNER", use_container_width=True):
            q = f"phone=eq.{urllib.parse.quote(phone)}&password=eq.{urllib.parse.quote(pwd)}"
            r = get("taverns", q)
            try: res = r.json()
            except: res = []
            if res:
                t = res[0]
                if not t.get("is_active", True):
                    st.error(f"⛔ LOCKED. Pay R199 to {BANK_NAME} {ACCOUNT_NUMBER} to unlock. Call {ADMIN_WHATSAPP}")
                else:
                    st.session_state.tavern = t; st.session_state.role = "owner"; st.rerun()
            else: st.error("Wrong phone or password")
    with tab2:
        st.info("Staff can SELL only. They cannot see profit or credit.")
        s_phone = st.text_input("Tavern Phone Number", key="s_phone")
        s_name = st.text_input("Your Name", key="s_name")
        s_pin = st.text_input("Staff PIN", type="password", key="s_pin")
        if st.button("LOGIN AS STAFF", use_container_width=True):
            tr = get("taverns", f"phone=eq.{urllib.parse.quote(s_phone)}&select=*")
            try: taverns = tr.json()
            except: taverns = []
            if not taverns: st.error("Tavern not found")
            else:
                tav = taverns[0]
                if not tav.get("is_active", True): st.error("⛔ Tavern LOCKED")
                else:
                    sq = f"tavern_id=eq.{tav['id']}&name=eq.{urllib.parse.quote(s_name)}&pin=eq.{urllib.parse.quote(s_pin)}"
                    sr = get("staff", sq)
                    try: staff_list = sr.json()
                    except: staff_list = []
                    if staff_list:
                        st.session_state.tavern = tav; st.session_state.staff = staff_list[0]; st.session_state.role = "staff"; st.rerun()
                    else: st.error("Wrong Name or PIN.")
    with tab3:
        st.markdown("### 🔑 Register - Token Required")
        st.warning(f"**How to get a Token:** 1) Pay R199 to {BANK_NAME} - Account: {ACCOUNT_NUMBER} - Ref: Your Tavern Name. 2) WhatsApp proof to {ADMIN_WHATSAPP}. 3) We send you your Token.")
        token_input = st.text_input("Enter Your Registration Token (e.g. TAV-4821)")
        name = st.text_input("Tavern Name")
        owner = st.text_input("Owner Name")
        r_phone = st.text_input("Phone Number", key="r_phone")
        r_pwd = st.text_input("Create Password", type="password", key="r_pwd")
        if st.button("CREATE MY TAVERN WITH TOKEN", use_container_width=True):
            if not token_input or not name or not r_phone or not r_pwd:
                st.error("Fill ALL fields including Token")
            else:
                tq = f"code=eq.{urllib.parse.quote(token_input.strip().upper())}&is_used=eq.false&select=*"
                tr = get("invite_tokens", tq)
                try: tokens = tr.json()
                except: tokens = []
                if not tokens: st.error("❌ Invalid Token or Already Used!")
                else:
                    tok = tokens[0]
                    r = insert("taverns", {"tavern_name": name, "owner_name": owner, "phone": r_phone, "password": r_pwd, "is_active": True})
                    if r.status_code in [200,201]:
                        requests.patch(f"{URL}/rest/v1/invite_tokens?id=eq.{tok['id']}", headers=HEADERS, json={"is_used": True, "used_by": name})
                        st.success("✅ Tavern created! Go to Owner Login.")
                    else: st.error("Failed. Phone maybe already used.")
    with tab4:
        apwd = st.text_input("Admin Password", type="password")
        if st.button("ADMIN LOGIN"):
            if apwd == ADMIN_PASSWORD:
                st.session_state.admin = True; st.rerun()
            else: st.error("Wrong admin password")
    st.stop()

# ---------- ADMIN - YOUR MONEY DASHBOARD ----------
if st.session_state.admin:
    st.markdown("### 👑 ADMIN - YOUR MONEY DASHBOARD")
    if st.button("Logout Admin"):
        st.session_state.admin = False; st.rerun()

    # Fetch all data for dashboard
    all_t = get("taverns", "select=*").json() if get("taverns", "select=*").status_code==200 else []
    try: all_t = get("taverns", "select=*").json()
    except: all_t = []
    try: all_tokens = get("invite_tokens", "select=*").json()
    except: all_tokens = []
    try: all_sales = get("sales", "select=*&limit=1000").json()
    except: all_sales = []
    try: all_credits = get("credits", "select=*").json()
    except: all_credits = []

    used_tokens = [t for t in all_tokens if t.get("is_used")] if isinstance(all_tokens, list) else []
    active_taverns = [t for t in all_t if t.get("is_active")] if isinstance(all_t, list) else []
    locked_taverns = [t for t in all_t if not t.get("is_active")] if isinstance(all_t, list) else []
    total_token_money = len(used_tokens) * PRICE_PER_TOKEN

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("💰 Token Money (You)", f"R{total_token_money}")
    c2.metric("🍺 Total Taverns", len(all_t) if isinstance(all_t, list) else 0)
    c3.metric("🟢 Active", len(active_taverns))
    c4.metric("🔴 Locked (Not Paid)", len(locked_taverns))

    if isinstance(all_sales, list) and all_sales:
        sdf = pd.DataFrame(all_sales)
        c1, c2 = st.columns(2)
        c1.metric("🛒 ALL Taverns Sales (Total)", f"R{sdf['total'].sum():.2f}")
        c2.metric("📈 ALL Taverns Profit (Theirs)", f"R{sdf['profit'].sum():.2f}")
        st.markdown("**Sales Per Tavern:**")
        per_tav = sdf.groupby("tavern_id")["total"].sum().reset_index()
        # Map tavern_id to name
        name_map = {t['id']: t['tavern_name'] for t in all_t} if isinstance(all_t, list) else {}
        per_tav['Tavern'] = per_tav['tavern_id'].map(name_map)
        st.dataframe(per_tav[["Tavern", "total"]].sort_values("total", ascending=False))

    st.markdown("---")
    st.markdown("#### 🔑 Create Registration Tokens")
    if st.button("GENERATE NEW TOKEN (R199)"):
        code = gen_code()
        insert("invite_tokens", {"code": code, "is_used": False})
        st.success(f"New Token: **{code}** - Send to customer!")
        st.rerun()
    if isinstance(all_tokens, list):
        for tk in all_tokens:
            status = "✅ USED by " + str(tk.get("used_by","")) if tk.get("is_used") else "🟢 AVAILABLE"
            st.write(f"**{tk['code']}** - {status}")
    st.markdown("---")
    st.markdown("#### All Taverns - Lock / Unlock")
    if isinstance(all_t, list):
        for t in all_t:
            col1, col2, col3 = st.columns([3,1,1])
            col1.write(f"**{t['tavern_name']}** - {t['phone']} - {t.get('owner_name','')}")
            col2.write("🟢 ACTIVE" if t.get("is_active") else "🔴 LOCKED")
            if col3.button("Lock/Unlock", key=f"lock_{t['id']}"):
                requests.patch(f"{URL}/rest/v1/taverns?id=eq.{t['id']}", headers=HEADERS, json={"is_active": not t.get("is_active", True)})
                st.rerun()
    st.stop()

# ---------- TAVERN ----------
tavern = st.session_state.tavern
tid = tavern["id"]
role = st.session_state.role
is_staff = (role == "staff")
if is_staff:
    st.markdown(f"### 👋 Hi {st.session_state.staff['name']} - {tavern['tavern_name']} (Staff)")
else:
    st.markdown(f"### Welcome, {tavern['tavern_name']} 👋 (Owner)")
if st.button("Logout"):
    st.session_state.tavern = None; st.session_state.staff = None; st.session_state.role = None; st.rerun()

stock_r = get("stock", f"tavern_id=eq.{tid}&select=*")
today = str(date.today())
sales_r = get("sales", f"tavern_id=eq.{tid}&sale_date=eq.{today}&select=*")
try: stock_res = stock_r.json()
except: stock_res = []
try: sales_res = sales_r.json()
except: sales_res = []
if not isinstance(stock_res, list): stock_res = []
if not isinstance(sales_res, list): sales_res = []

if is_staff:
    tabs = st.tabs(["📷 SCAN & SELL", "🛒 SELL", "📵 OFFLINE"])
else:
    tabs = st.tabs(["📷 SCAN & SELL", "🛒 SELL", "📦 STOCK", "📊 TODAY", "📅 WEEKLY", "📒 CREDIT BOOK", "👥 STAFF", "📵 OFFLINE"])

# SCAN TAB
with tabs[0]:
    st.markdown("### 📷 Scan With Phone Camera")
    st.info("Allow camera → Point at barcode → It copies → Paste below → SELL")
    scanner_html = """
    <script src="https://unpkg.com/html5-qrcode@2.3.8/html5-qrcode.min.js"></script>
    <div id="reader" style="width:100%;"></div>
    <div id="result" style="font-size:20px; font-weight:bold; color:green; padding:10px; text-align:center;">Point camera at barcode...</div>
    <script>
      function onScanSuccess(decodedText) {
        document.getElementById('result').innerHTML = "SCANNED: " + decodedText + "<br>Long-press to copy, then PASTE below!";
        navigator.clipboard.writeText(decodedText);
      }
      let html5QrcodeScanner = new Html5QrcodeScanner("reader", { fps: 10, qrbox: {width: 250, height: 150} });
      html5QrcodeScanner.render(onScanSuccess);
    </script>
    """
    components.html(scanner_html, height=450)
    st.markdown("---")
    barcode = st.text_input("Scan / Type Barcode Here", key="scan_barcode")
    if barcode:
        found = [s for s in stock_res if str(s.get("barcode","")) == str(barcode).strip()]
        if found:
            s = found[0]
            st.success(f"Found: **{s['product']}** - R{s['sell_price']:.2f} - Left: {s['qty']}")
            c1, c2 = st.columns([1,1])
            qty = c1.number_input("Qty to Sell", min_value=1, max_value=max(1, s["qty"]), value=1, key="scan_qty")
            pay = c2.selectbox("Payment", ["Cash", "Card", "EFT", "Credit 📒"], key="scan_pay")
            if st.button(f"SELL {qty} x {s['product']} - R{qty*s['sell_price']:.2f}", use_container_width=True):
                if pay == "Credit 📒":
                    st.warning("Go to CREDIT BOOK tab to record this as credit. Do not sell here as cash.")
                else:
                    seller = st.session_state.staff['name'] if is_staff else "Owner"
                    total = qty * s["sell_price"]
                    profit = qty * (s["sell_price"] - s["cost_price"])
                    insert("sales", {"tavern_id": tid, "product": s["product"], "qty": qty, "total": total, "profit": profit, "payment": pay, "staff": seller, "sale_date": today})
                    requests.patch(f"{URL}/rest/v1/stock?id=eq.{s['id']}", headers=HEADERS, json={"qty": s["qty"] - qty})
                    st.success("✅ Sold by Scan!"); st.rerun()
        else:
            st.error(f"No product with barcode {barcode}. Add barcode in STOCK first.")
    if sales_res:
        df = pd.DataFrame(sales_res)
        st.metric("Today's Sales", f"R{df['total'].sum():.2f}")

with tabs[1]:
    if not stock_res: st.info("No stock yet.")
    else:
        for s in stock_res:
            c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
            c1.write(f"**{s['product']}** - R{s['sell_price']:.2f} (Left: {s['qty']})")
            qty = c2.number_input("Qty", min_value=1, max_value=max(1, s["qty"]), key=f"q_{s['id']}")
            pay = c3.selectbox("Pay", ["Cash", "Card", "EFT"], key=f"p_{s['id']}")
            if c4.button("SELL", key=f"sell_{s['id']}"):
                seller = st.session_state.staff['name'] if is_staff else "Owner"
                total = qty * s["sell_price"]; profit = qty * (s["sell_price"] - s["cost_price"])
                insert("sales", {"tavern_id": tid, "product": s["product"], "qty": qty, "total": total, "profit": profit, "payment": pay, "staff": seller, "sale_date": today})
                requests.patch(f"{URL}/rest/v1/stock?id=eq.{s['id']}", headers=HEADERS, json={"qty": s["qty"] - qty})
                st.success(f"Sold {qty} x {s['product']} = R{total:.2f}"); st.rerun()

if not is_staff:
    with tabs[2]:
        with st.form("add_stock"):
            prod = st.text_input("Product Name (e.g. Black Label 750ml)")
            barcode_in = st.text_input("Barcode (number under barcode)")
            q = st.number_input("Quantity", min_value=1, value=24)
            cost = st.number_input("Cost Price", min_value=0.0, value=20.0)
            sell = st.number_input("Sell Price", min_value=0.0, value=35.0)
            if st.form_submit_button("ADD STOCK"):
                insert("stock", {"tavern_id": tid, "product": prod, "qty": int(q), "cost_price": cost, "sell_price": sell, "barcode": barcode_in})
                st.success("Stock added!"); st.rerun()
        if stock_res:
            st.dataframe(pd.DataFrame(stock_res)[["product", "barcode", "qty", "cost_price", "sell_price"]])
    with tabs[3]:
        if sales_res:
            df = pd.DataFrame(sales_res)
            c1, c2, c3 = st.columns(3)
            c1.metric("Today's Sales", f"R{df['total'].sum():.2f}")
            c2.metric("Today's Profit", f"R{df['profit'].sum():.2f}")
            c3.metric("Items Sold", int(df["qty"].sum()))
            st.dataframe(df[["product", "qty", "total", "profit", "payment", "staff"]])
        else: st.info("No sales today yet.")
    with tabs[4]:
        st.markdown("### 📅 Last 7 Days")
        week_start = str(date.today() - timedelta(days=6))
        wr = get("sales", f"tavern_id=eq.{tid}&sale_date=gte.{week_start}&select=*")
        try: week_data = wr.json()
        except: week_data = []
        if week_data and isinstance(week_data, list):
            wdf = pd.DataFrame(week_data)
            daily = wdf.groupby("sale_date")[["total", "profit", "qty"]].sum().reset_index().sort_values("sale_date")
            c1, c2, c3 = st.columns(3)
            c1.metric("7-Day Sales", f"R{wdf['total'].sum():.2f}")
            c2.metric("7-Day Profit", f"R{wdf['profit'].sum():.2f}")
            c3.metric("7-Day Items", int(wdf["qty"].sum()))
            st.bar_chart(daily.set_index("sale_date")["total"])
            st.dataframe(daily)
        else: st.info("No sales in last 7 days yet.")
    # CREDIT BOOK
    with tabs[5]:
        st.markdown("### 📒 Credit Book - Who Owes You?")
        st.info("When someone takes on credit, add here. When they pay, tap PAID. Never forget again.")
        # Fetch credits
        cr = get("credits", f"tavern_id=eq.{tid}&select=*&order=id.desc")
        try: credits = cr.json()
        except: credits = []
        if not isinstance(credits, list): credits = []
        unpaid = [c for c in credits if not c.get("is_paid")]
        paid = [c for c in credits if c.get("is_paid")]
        total_owed = sum([float(c.get("amount",0)) for c in unpaid])
        c1, c2 = st.columns(2)
        c1.metric("💸 Total People Owe You", f"R{total_owed:.2f}")
        c2.metric("👥 Unpaid People", len(unpaid))
        with st.form("add_credit"):
            cname = st.text_input("Customer Name (e.g. Thabo)")
            cphone = st.text_input("Customer Phone (optional)")
            cprod = st.text_input("What did they take? (e.g. 2x Black Label)")
            camount = st.number_input("Amount Owed (R)", min_value=0.0, value=70.0)
            if st.form_submit_button("ADD TO CREDIT BOOK"):
                if cname and camount>0:
                    insert("credits", {"tavern_id": tid, "customer_name": cname, "phone": cphone, "product": cprod, "amount": camount, "is_paid": False})
                    st.success(f"Added {cname} owes R{camount}"); st.rerun()
                else: st.error("Enter name and amount")
        st.markdown("#### 🔴 UNPAID - Still Owe You")
        if not unpaid: st.success("No one owes you! 🎉")
        for c in unpaid:
            col1, col2, col3 = st.columns([3,1,1])
            col1.write(f"**{c['customer_name']}** - {c.get('product','')} - R{float(c.get('amount',0)):.2f} - {c.get('phone','')}")
            if col2.button("WhatsApp Reminder", key=f"wa_{c['id']}"):
                msg = urllib.parse.quote(f"Hi {c['customer_name']}, this is {tavern['tavern_name']}. You owe R{float(c.get('amount',0)):.2f} for {c.get('product','')}. Please pay. Thank you.")
                st.markdown(f"[Click to send WhatsApp](https://wa.me/27{c.get('phone','').lstrip('0')}?text={msg})" if c.get('phone') else "Add phone number to send WhatsApp")
            if col3.button("✅ MARK PAID", key=f"paid_{c['id']}"):
                requests.patch(f"{URL}/rest/v1/credits?id=eq.{c['id']}", headers=HEADERS, json={"is_paid": True})
                st.success(f"{c['customer_name']} PAID!"); st.rerun()
        st.markdown("#### ✅ PAID - History")
        for c in paid:
            st.write(f"✅ {c['customer_name']} - R{float(c.get('amount',0)):.2f} - {c.get('product','')}")
    with tabs[6]:
        st.markdown("### 👥 Add Staff")
        with st.form("add_staff"):
            sname = st.text_input("Staff Name (e.g. Thabo)")
            spin = st.text_input("Staff PIN", max_chars=4)
            if st.form_submit_button("ADD STAFF"):
                if sname and spin:
                    insert("staff", {"tavern_id": tid, "name": sname, "pin": spin})
                    st.success(f"Added {sname}"); st.rerun()
        sr = get("staff", f"tavern_id=eq.{tid}&select=*")
        try: staff_list = sr.json()
        except: staff_list = []
        if staff_list:
            for s in staff_list:
                st.write(f"- {s['name']} - PIN: {s['pin']}")

# OFFLINE TAB - Last tab for both Owner and Staff
offline_tab = tabs[-1]
with offline_tab:
    st.markdown("### 📵 Offline Mode - Sell When Network is Down")
    st.info("Bushbuckridge network goes down? No problem. Sell here, it saves in OFFLINE QUEUE. When network comes back, tap SYNC ALL.")
    if stock_res:
        prod_names = [s['product'] for s in stock_res]
        o_prod = st.selectbox("Product", prod_names, key="off_prod")
        o_qty = st.number_input("Qty", min_value=1, value=1, key="off_qty")
        o_pay = st.selectbox("Payment", ["Cash", "Card", "EFT"], key="off_pay")
        # Find price
        sel = [s for s in stock_res if s['product']==o_prod][0]
        st.write(f"Price: R{sel['sell_price']:.2f} each = Total R{sel['sell_price']*o_qty:.2f}")
        if st.button("SAVE OFFLINE SALE (No Network Needed)", use_container_width=True):
            seller = st.session_state.staff['name'] if is_staff else "Owner"
            st.session_state.offline_queue.append({
                "tavern_id": tid, "product": o_prod, "qty": int(o_qty),
                "total": float(sel['sell_price']*o_qty),
                "profit": float((sel['sell_price']-sel['cost_price'])*o_qty),
                "payment": o_pay, "staff": seller, "sale_date": today,
                "stock_id": sel['id'], "stock_qty": sel['qty']
            })
            st.success(f"Saved offline: {o_qty} x {o_prod}. Will sync later.")
            st.rerun()
    else:
        st.info("No stock to sell offline.")
    st.markdown("---")
    st.markdown(f"#### 📦 Offline Queue: {len(st.session_state.offline_queue)} sales waiting")
    if st.session_state.offline_queue:
        for i, o in enumerate(st.session_state.offline_queue):
            st.write(f"{i+1}. {o['qty']} x {o['product']} = R{o['total']:.2f} - {o['payment']} - {o['staff']}")
        if st.button("🔄 SYNC ALL NOW (Network is Back)", use_container_width=True):
            for o in st.session_state.offline_queue:
                insert("sales", {"tavern_id": o["tavern_id"], "product": o["product"], "qty": o["qty"], "total": o["total"], "profit": o["profit"], "payment": o["payment"], "staff": o["staff"], "sale_date": o["sale_date"]})
                requests.patch(f"{URL}/rest/v1/stock?id=eq.{o['stock_id']}", headers=HEADERS, json={"qty": o["stock_qty"] - o["qty"]})
            st.session_state.offline_queue = []
            st.success("✅ All offline sales synced! Stock updated.")
            st.rerun()
        if st.button("Clear Queue"):
            st.session_state.offline_queue = []; st.rerun()
    else:
        st.write("Queue is empty. Good!")
