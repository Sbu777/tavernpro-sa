import streamlit as st
import pandas as pd
import requests
from datetime import date, timedelta
import urllib.parse

URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

def get(table, params=""):
    return requests.get(f"{URL}/rest/v1/{table}?{params}", headers=HEADERS)
def insert(table, data):
    return requests.post(f"{URL}/rest/v1/{table}", headers=HEADERS, json=data)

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
                    st.error("⛔ LOCKED. Pay R199 subscription to unlock. Call 076 115 6354")
                else:
                    st.session_state.tavern = t; st.session_state.role = "owner"; st.rerun()
            else:
                st.error("Wrong phone or password")
    with tab2:
        st.info("Staff can SELL only. They cannot see profit or stock cost.")
        s_phone = st.text_input("Tavern Phone Number", key="s_phone")
        s_name = st.text_input("Your Name", key="s_name")
        s_pin = st.text_input("Staff PIN (4 digits)", type="password", key="s_pin")
        if st.button("LOGIN AS STAFF", use_container_width=True):
            # Find tavern first
            q = f"phone=eq.{urllib.parse.quote(s_phone)}&select=*"
            tr = get("taverns", q)
            try: taverns = tr.json()
            except: taverns = []
            if not taverns:
                st.error("Tavern not found")
            else:
                tav = taverns[0]
                if not tav.get("is_active", True):
                    st.error("⛔ Tavern LOCKED")
                else:
                    # Check staff PIN
                    sq = f"tavern_id=eq.{tav['id']}&name=eq.{urllib.parse.quote(s_name)}&pin=eq.{urllib.parse.quote(s_pin)}"
                    sr = get("staff", sq)
                    try: staff_list = sr.json()
                    except: staff_list = []
                    if staff_list:
                        st.session_state.tavern = tav; st.session_state.staff = staff_list[0]; st.session_state.role = "staff"; st.rerun()
                    else:
                        st.error("Wrong Name or PIN. Ask owner to add you in Staff tab.")
    with tab3:
        name = st.text_input("Tavern Name")
        owner = st.text_input("Owner Name")
        r_phone = st.text_input("Phone Number", key="r_phone")
        r_pwd = st.text_input("Create Password", type="password", key="r_pwd")
        if st.button("CREATE MY TAVERN - FREE 7 DAYS", use_container_width=True):
            if name and r_phone and r_pwd:
                r = insert("taverns", {"tavern_name": name, "owner_name": owner, "phone": r_phone, "password": r_pwd, "is_active": True})
                if r.status_code in [200,201]:
                    st.success("✅ Tavern created! Go to Owner Login.")
                else:
                    st.error("Failed to create. Try again.")
            else:
                st.error("Fill all fields")
    with tab4:
        st.write("**This is for the OWNER of TavernPro only. Not for tavern owners.**")
        st.write("You can see ALL taverns, lock/unlock them when they pay or don't pay.")
        apwd = st.text_input("Admin Password", type="password")
        if st.button("ADMIN LOGIN"):
            if apwd == "admin123":
                st.session_state.admin = True; st.rerun()
            else:
                st.error("Wrong admin password")
    st.stop()

# ---------- ADMIN SCREEN ----------
if st.session_state.admin:
    st.markdown("### 👑 ADMIN - You are the Boss")
    st.write("All taverns using your app. Lock = they didn't pay. Unlock = they paid R199.")
    if st.button("Logout Admin"):
        st.session_state.admin = False; st.rerun()
    r = get("taverns", "select=*")
    try: all_t = r.json()
    except: all_t = []
    st.metric("Total Taverns", len(all_t))
    for t in all_t:
        col1, col2, col3 = st.columns([3, 1, 1])
        col1.write(f"**{t['tavern_name']}** - {t['phone']} - Owner: {t.get('owner_name','')}")
        col2.write("🟢 ACTIVE" if t.get("is_active") else "🔴 LOCKED")
        if col3.button("Lock/Unlock", key=f"lock_{t['id']}"):
            requests.patch(f"{URL}/rest/v1/taverns?id=eq.{t['id']}", headers=HEADERS, json={"is_active": not t.get("is_active", True)})
            st.rerun()
    st.stop()

# ---------- TAVERN SCREEN ----------
tavern = st.session_state.tavern
tid = tavern["id"]
role = st.session_state.role
is_staff = (role == "staff")

if is_staff:
    st.markdown(f"### 👋 Hi {st.session_state.staff['name']} - {tavern['tavern_name']} (Staff Mode)")
    st.caption("You can sell only. Profit is hidden.")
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

# Tabs - Staff sees only SELL, Owner sees all
if is_staff:
    tabs = st.tabs(["🛒 SELL"])
else:
    tabs = st.tabs(["🛒 SELL", "📦 STOCK", "📊 TODAY", "📅 WEEKLY", "👥 STAFF"])

# SELL TAB (Both can use)
with tabs[0]:
    if not stock_res:
        st.info("No stock yet. Ask owner to add stock.")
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
    if sales_res:
        df = pd.DataFrame(sales_res)
        st.metric("Today's Sales (Total)", f"R{df['total'].sum():.2f}")

if not is_staff:
    # STOCK
    with tabs[1]:
        with st.form("add_stock"):
            prod = st.text_input("Product Name (e.g. Black Label 750ml)")
            q = st.number_input("Quantity", min_value=1, value=24)
            cost = st.number_input("Cost Price", min_value=0.0, value=20.0)
            sell = st.number_input("Sell Price", min_value=0.0, value=35.0)
            if st.form_submit_button("ADD STOCK"):
                insert("stock", {"tavern_id": tid, "product": prod, "qty": int(q), "cost_price": cost, "sell_price": sell})
                st.success("Stock added!"); st.rerun()
        if stock_res:
            st.dataframe(pd.DataFrame(stock_res)[["product", "qty", "cost_price", "sell_price"]])
    # TODAY
    with tabs[2]:
        if sales_res:
            df = pd.DataFrame(sales_res)
            c1, c2, c3 = st.columns(3)
            c1.metric("Today's Sales", f"R{df['total'].sum():.2f}")
            c2.metric("Today's Profit", f"R{df['profit'].sum():.2f}")
            c3.metric("Items Sold", int(df["qty"].sum()))
            st.dataframe(df[["product", "qty", "total", "profit", "payment", "staff"]])
        else:
            st.info("No sales today yet.")
    # WEEKLY
    with tabs[3]:
        st.markdown("### 📅 Last 7 Days")
        week_start = str(date.today() - timedelta(days=6))
        wr = get("sales", f"tavern_id=eq.{tid}&sale_date=gte.{week_start}&select=*")
        try: week_data = wr.json()
        except: week_data = []
        if week_data and isinstance(week_data, list):
            wdf = pd.DataFrame(week_data)
            # Group by date
            daily = wdf.groupby("sale_date")[["total", "profit", "qty"]].sum().reset_index().sort_values("sale_date")
            c1, c2, c3 = st.columns(3)
            c1.metric("7-Day Sales", f"R{wdf['total'].sum():.2f}")
            c2.metric("7-Day Profit", f"R{wdf['profit'].sum():.2f}")
            c3.metric("7-Day Items", int(wdf["qty"].sum()))
            st.bar_chart(daily.set_index("sale_date")["total"])
            st.dataframe(daily)
            st.caption("Best day is the tallest bar. If Sunday is low, do a promo on Sunday.")
        else:
            st.info("No sales in last 7 days yet.")
    # STAFF
    with tabs[4]:
        st.markdown("### 👥 Add Staff")
        st.write("Create a PIN for your worker. They login with: Tavern Phone + Their Name + PIN")
        with st.form("add_staff"):
            sname = st.text_input("Staff Name (e.g. Thabo)")
            spin = st.text_input("Staff PIN - 4 digits (e.g. 1234)", max_chars=4)
            if st.form_submit_button("ADD STAFF"):
                if sname and spin:
                    insert("staff", {"tavern_id": tid, "name": sname, "pin": spin})
                    st.success(f"Added {sname} - PIN {spin}")
                    st.rerun()
        sr = get("staff", f"tavern_id=eq.{tid}&select=*")
        try: staff_list = sr.json()
        except: staff_list = []
        if staff_list:
            st.write("Current Staff:")
            for s in staff_list:
                st.write(f"- {s['name']} - PIN: {s['pin']}")
