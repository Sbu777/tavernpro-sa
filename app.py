import streamlit as st
import pandas as pd
import requests
from datetime import date, timedelta
import urllib.parse, random, string
import streamlit.components.v1 as components

URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

# YOUR PAYMENT DETAILS
BANK_NAME = "Capitec Bank"
ACCOUNT_NUMBER = "1436442859"
ADMIN_WHATSAPP = "076 115 6354"
ADMIN_PASSWORD = "admin123"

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

# ---------- LOGIN SCREEN ----------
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
            else:
                st.error("Wrong phone or password")
    with tab2:
        st.info("Staff can SELL only. They cannot see profit.")
        s_phone = st.text_input("Tavern Phone Number", key="s_phone")
        s_name = st.text_input("Your Name", key="s_name")
        s_pin = st.text_input("Staff PIN", type="password", key="s_pin")
        if st.button("LOGIN AS STAFF", use_container_width=True):
            tr = get("taverns", f"phone=eq.{urllib.parse.quote(s_phone)}&select=*")
            try: taverns = tr.json()
            except: taverns = []
            if not taverns:
                st.error("Tavern not found")
            else:
                tav = taverns[0]
                if not tav.get("is_active", True):
                    st.error("⛔ Tavern LOCKED")
                else:
                    sq = f"tavern_id=eq.{tav['id']}&name=eq.{urllib.parse.quote(s_name)}&pin=eq.{urllib.parse.quote(s_pin)}"
                    sr = get("staff", sq)
                    try: staff_list = sr.json()
                    except: staff_list = []
                    if staff_list:
                        st.session_state.tavern = tav; st.session_state.staff = staff_list[0]; st.session_state.role = "staff"; st.rerun()
                    else:
                        st.error("Wrong Name or PIN. Ask owner to add you.")
    with tab3:
        st.markdown("### 🔑 Register - Token Required")
        st.warning(f"**How to get a Token:** 1) Pay R199 to {BANK_NAME} - Account: {ACCOUNT_NUMBER} - Ref: Your Tavern Name. 2) WhatsApp proof to {ADMIN_WHATSAPP}. 3) We send you your Token. 4) Enter it below.")
        st.info("No Token = No Register. This stops one person creating many fake taverns.")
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
                if not tokens:
                    st.error("❌ Invalid Token or Token Already Used! Pay R199 and ask Admin for new Token.")
                else:
                    tok = tokens[0]
                    r = insert("taverns", {"tavern_name": name, "owner_name": owner, "phone": r_phone, "password": r_pwd, "is_active": True})
                    if r.status_code in [200,201]:
                        requests.patch(f"{URL}/rest/v1/invite_tokens?id=eq.{tok['id']}", headers=HEADERS, json={"is_used": True, "used_by": name})
                        st.success("✅ Tavern created! Token used. Go to Owner Login.")
                    else:
                        st.error("Failed to create. Phone maybe already used.")
    with tab4:
        st.write("**For TavernPro Owner only.**")
        apwd = st.text_input("Admin Password", type="password")
        if st.button("ADMIN LOGIN"):
            if apwd == ADMIN_PASSWORD:
                st.session_state.admin = True; st.rerun()
            else:
                st.error("Wrong admin password")
    st.stop()

# ---------- ADMIN ----------
if st.session_state.admin:
    st.markdown("### 👑 ADMIN - Boss Panel")
    if st.button("Logout Admin"):
        st.session_state.admin = False; st.rerun()
    st.markdown("#### 🔑 Create Registration Tokens (After Payment)")
    st.write(f"Customer pays R199 to {BANK_NAME} {ACCOUNT_NUMBER} → You click here → Send them the code on WhatsApp.")
    if st.button("GENERATE NEW TOKEN (R199)"):
        code = gen_code()
        insert("invite_tokens", {"code": code, "is_used": False})
        st.success(f"New Token: **{code}** - Copy and send to customer!")
        st.rerun()
    tr = get("invite_tokens", "select=*&order=id.desc")
    try: toks = tr.json()
    except: toks = []
    if toks:
        for tk in toks:
            status = "✅ USED by " + str(tk.get("used_by","")) if tk.get("is_used") else "🟢 AVAILABLE"
            st.write(f"**{tk['code']}** - {status}")
    st.markdown("---")
    st.markdown("#### All Taverns")
    r = get("taverns", "select=*")
    try: all_t = r.json()
    except: all_t = []
    st.metric("Total Taverns", len(all_t))
    for t in all_t:
        col1, col2, col3 = st.columns([3, 1, 1])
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
    tabs = st.tabs(["📷 SCAN & SELL", "🛒 SELL"])
else:
    tabs = st.tabs(["📷 SCAN & SELL", "🛒 SELL", "📦 STOCK", "📊 TODAY", "📅 WEEKLY", "👥 STAFF"])

# SCAN TAB - PHONE CAMERA
with tabs[0]:
    st.markdown("### 📷 Scan With Phone Camera")
    st.info("Tap ALLOW when phone asks for camera → Point at bottle barcode → It shows SCANNED number → Copy it → Paste below → SELL")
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
    st.write("**Step 2: Paste / Type Scanned Number Here:**")
    barcode = st.text_input("Scan / Type Barcode Here", key="scan_barcode", help="After camera scans, long-press here and PASTE")
    if barcode:
        found = [s for s in stock_res if str(s.get("barcode","")) == str(barcode).strip()]
        if found:
            s = found[0]
            st.success(f"Found: **{s['product']}** - R{s['sell_price']:.2f} - Left: {s['qty']}")
            c1, c2 = st.columns([1,1])
            qty = c1.number_input("Qty to Sell", min_value=1, max_value=max(1, s["qty"]), value=1, key="scan_qty")
            pay = c2.selectbox("Payment", ["Cash", "Card", "EFT"], key="scan_pay")
            if st.button(f"SELL {qty} x {s['product']} - R{qty*s['sell_price']:.2f}", use_container_width=True):
                seller = st.session_state.staff['name'] if is_staff else "Owner"
                total = qty * s["sell_price"]
                profit = qty * (s["sell_price"] - s["cost_price"])
                insert("sales", {"tavern_id": tid, "product": s["product"], "qty": qty, "total": total, "profit": profit, "payment": pay, "staff": seller, "sale_date": today})
                requests.patch(f"{URL}/rest/v1/stock?id=eq.{s['id']}", headers=HEADERS, json={"qty": s["qty"] - qty})
                st.success("✅ Sold by Scan!")
                st.rerun()
        else:
            st.error(f"No product with barcode {barcode}. Go to STOCK tab and add barcode first.")
            st.write("Tip: Look under barcode on bottle - e.g. 6001234567890")
    if sales_res:
        df = pd.DataFrame(sales_res)
        st.metric("Today's Sales", f"R{df['total'].sum():.2f}")
        if not is_staff:
            st.metric("Today's Profit", f"R{df['profit'].sum():.2f}")

with tabs[1]:
    if not stock_res:
        st.info("No stock yet.")
    else:
        for s in stock_res:
            c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
            c1.write(f"**{s['product']}** - R{s['sell_price']:.2f} (Left: {s['qty']})")
            qty = c2.number_input("Qty", min_value=1, max_value=max(1, s["qty"]), key=f"q_{s['id']}")
            pay = c3.selectbox("Pay", ["Cash", "Card", "EFT"], key=f"p_{s['id']}")
            if c4.button("SELL", key=f"sell_{s['id']}"):
                seller = st.session_state.staff['name'] if is_staff else "Owner"
                total = qty * s["sell_price"]
                profit = qty * (s["sell_price"] - s["cost_price"])
                insert("sales", {"tavern_id": tid, "product": s["product"], "qty": qty, "total": total, "profit": profit, "payment": pay, "staff": seller, "sale_date": today})
                requests.patch(f"{URL}/rest/v1/stock?id=eq.{s['id']}", headers=HEADERS, json={"qty": s["qty"] - qty})
                st.success(f"Sold {qty} x {s['product']} = R{total:.2f}")
                st.rerun()

if not is_staff:
    with tabs[2]:
        with st.form("add_stock"):
            prod = st.text_input("Product Name (e.g. Black Label 750ml)")
            barcode_in = st.text_input("Barcode (Scan bottle or type number under barcode)")
            q = st.number_input("Quantity", min_value=1, value=24)
            cost = st.number_input("Cost Price", min_value=0.0, value=20.0)
            sell = st.number_input("Sell Price", min_value=0.0, value=35.0)
            if st.form_submit_button("ADD STOCK"):
                insert("stock", {"tavern_id": tid, "product": prod, "qty": int(q), "cost_price": cost, "sell_price": sell, "barcode": barcode_in})
                st.success("Stock added with barcode!"); st.rerun()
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
        else:
            st.info("No sales today yet.")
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
        else:
            st.info("No sales in last 7 days yet.")
    with tabs[5]:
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
