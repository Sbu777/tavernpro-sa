import streamlit as st
import pandas as pd
import requests
from datetime import date
import urllib.parse

URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

def get(table, params=""):
    r = requests.get(f"{URL}/rest/v1/{table}?{params}", headers=HEADERS)
    return r

def insert(table, data):
    r = requests.post(f"{URL}/rest/v1/{table}", headers=HEADERS, json=data)
    return r

st.set_page_config(page_title="TavernPro SA", page_icon="🍺", layout="wide")
st.markdown("<h1 style='text-align:center;color:#FF6B00;'>🍺 TAVERNPRO SA</h1>", unsafe_allow_html=True)

if "tavern" not in st.session_state: st.session_state.tavern = None
if "admin" not in st.session_state: st.session_state.admin = False

if not st.session_state.tavern and not st.session_state.admin:
    tab1, tab2, tab3 = st.tabs(["Login", "Register New Tavern", "Admin"])
    with tab1:
        phone = st.text_input("Phone Number", key="l_phone")
        pwd = st.text_input("Password", type="password", key="l_pwd")
        if st.button("LOGIN", use_container_width=True):
            # URL encode phone/password to be safe
            q = f"phone=eq.{urllib.parse.quote(phone)}&password=eq.{urllib.parse.quote(pwd)}"
            r = get("taverns", q)
            st.write(f"DEBUG Login status: {r.status_code}")
            st.write(f"DEBUG Login result: {r.text[:500]}")
            try:
                res = r.json()
            except:
                res = []
            if res and isinstance(res, list) and len(res)>0:
                t = res[0]
                if not t.get("is_active", True):
                    st.error("⛔ LOCKED. Pay subscription.")
                else:
                    st.session_state.tavern = t
                    st.rerun()
            else:
                st.error("Wrong phone or password - No tavern found")
    with tab2:
        name = st.text_input("Tavern Name")
        owner = st.text_input("Owner Name")
        r_phone = st.text_input("Phone Number", key="r_phone")
        r_pwd = st.text_input("Create Password", type="password", key="r_pwd")
        if st.button("CREATE MY TAVERN - FREE 7 DAYS", use_container_width=True):
            if name and r_phone and r_pwd:
                r = insert("taverns", {"tavern_name": name, "owner_name": owner, "phone": r_phone, "password": r_pwd, "is_active": True})
                st.write(f"DEBUG Register status: {r.status_code}")
                st.write(f"DEBUG Register result: {r.text[:1000]}")
                if r.status_code in [200,201]:
                    st.success("✅ Tavern created! Now go to Login tab.")
                else:
                    st.error("❌ Register FAILED - See DEBUG above")
            else:
                st.error("Fill all fields")
    with tab3:
        apwd = st.text_input("Admin Password", type="password")
        if st.button("ADMIN LOGIN"):
            if apwd == "admin123":
                st.session_state.admin = True
                st.rerun()
            else:
                st.error("Wrong admin password")
    st.stop()

if st.session_state.admin:
    st.markdown("### 👑 ADMIN - All Taverns")
    if st.button("Logout Admin"):
        st.session_state.admin = False
        st.rerun()
    r = get("taverns", "select=*")
    try: all_t = r.json()
    except: all_t = []
    for t in all_t:
        col1, col2, col3 = st.columns([3, 1, 1])
        col1.write(f"**{t['tavern_name']}** - {t['phone']}")
        col2.write("🟢 ACTIVE" if t.get("is_active") else "🔴 LOCKED")
        if col3.button("Lock/Unlock", key=f"lock_{t['id']}"):
            requests.patch(f"{URL}/rest/v1/taverns?id=eq.{t['id']}", headers=HEADERS, json={"is_active": not t.get("is_active", True)})
            st.rerun()
    st.stop()

tavern = st.session_state.tavern
tid = tavern["id"]
st.markdown(f"### Welcome, {tavern['tavern_name']} 👋")
if st.button("Logout"):
    st.session_state.tavern = None
    st.rerun()

stock_r = get("stock", f"tavern_id=eq.{tid}&select=*")
sales_r = get("sales", f"tavern_id=eq.{tid}&sale_date=eq.{date.today()}&select=*")
try: stock_res = stock_r.json()
except: stock_res = []
try: sales_res = sales_r.json()
except: sales_res = []
if not isinstance(stock_res, list): stock_res = []
if not isinstance(sales_res, list): sales_res = []

tab_a, tab_b, tab_c = st.tabs(["🛒 SELL", "📦 STOCK", "📊 TODAY'S REPORT"])
with tab_a:
    if not stock_res:
        st.info("No stock yet. Go to STOCK tab to add.")
    else:
        for s in stock_res:
            c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
            c1.write(f"**{s['product']}** - R{s['sell_price']:.2f} (Left: {s['qty']})")
            qty = c2.number_input("Qty", min_value=1, max_value=max(1, s["qty"]), key=f"q_{s['id']}")
            pay = c3.selectbox("Pay", ["Cash", "Card", "EFT"], key=f"p_{s['id']}")
            if c4.button("SELL", key=f"sell_{s['id']}"):
                total = qty * s["sell_price"]
                profit = qty * (s["sell_price"] - s["cost_price"])
                insert("sales", {"tavern_id": tid, "product": s["product"], "qty": qty, "total": total, "profit": profit, "payment": pay, "staff": "Owner", "sale_date": str(date.today())})
                requests.patch(f"{URL}/rest/v1/stock?id=eq.{s['id']}", headers=HEADERS, json={"qty": s["qty"] - qty})
                st.success(f"Sold {qty} x {s['product']} = R{total:.2f}")
                st.rerun()
with tab_b:
    with st.form("add_stock"):
        prod = st.text_input("Product Name (e.g. Black Label 750ml)")
        q = st.number_input("Quantity", min_value=1, value=24)
        cost = st.number_input("Cost Price", min_value=0.0, value=20.0)
        sell = st.number_input("Sell Price", min_value=0.0, value=35.0)
        if st.form_submit_button("ADD STOCK"):
            insert("stock", {"tavern_id": tid, "product": prod, "qty": int(q), "cost_price": cost, "sell_price": sell})
            st.success("Stock added!")
            st.rerun()
    if stock_res:
        st.dataframe(pd.DataFrame(stock_res)[["product", "qty", "cost_price", "sell_price"]])
with tab_c:
    if sales_res:
        df = pd.DataFrame(sales_res)
        c1, c2, c3 = st.columns(3)
        c1.metric("Today's Sales", f"R{df['total'].sum():.2f}")
        c2.metric("Today's Profit", f"R{df['profit'].sum():.2f}")
        c3.metric("Items Sold", int(df["qty"].sum()))
        st.dataframe(df[["product", "qty", "total", "profit", "payment"]])
    else:
        st.info("No sales today yet.")
