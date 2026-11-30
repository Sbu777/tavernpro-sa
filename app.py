import streamlit as st
import pandas as pd
from datetime import date
from supabase import create_client

# --- CONNECT TO SUPABASE ---
URL = "https://pjfxfjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V"
supabase = create_client(URL, KEY)

st.set_page_config(page_title="TavernPro SA", page_icon="🍺", layout="wide")
st.markdown("<h1 style='text-align:center;color:#FF6B00;'>🍺 TAVERNPRO SA</h1>", unsafe_allow_html=True)

if "tavern" not in st.session_state:
    st.session_state.tavern = None
if "admin" not in st.session_state:
    st.session_state.admin = False

# --- LOGIN / REGISTER ---
if not st.session_state.tavern and not st.session_state.admin:
    st.markdown("### 🔐 Login to Your Tavern")
    tab1, tab2, tab3 = st.tabs(["Login", "Register New Tavern", "Admin"])
    with tab1:
        phone = st.text_input("Phone Number", key="l_phone")
        pwd = st.text_input("Password", type="password", key="l_pwd")
        if st.button("LOGIN", use_container_width=True):
            res = supabase.table("taverns").select("*").eq("phone", phone).eq("password", pwd).execute()
            if res.data:
                t = res.data[0]
                if not t["is_active"]:
                    st.error("⛔ This tavern is LOCKED. Pay subscription to unlock. Call Admin: 082 123 4567")
                else:
                    st.session_state.tavern = t
                    st.rerun()
            else:
                st.error("Wrong phone or password")
    with tab2:
        name = st.text_input("Tavern Name")
        owner = st.text_input("Owner Name")
        r_phone = st.text_input("Phone Number", key="r_phone")
        r_pwd = st.text_input("Create Password", type="password", key="r_pwd")
        if st.button("CREATE MY TAVERN - FREE 7 DAYS", use_container_width=True):
            if name and r_phone and r_pwd:
                supabase.table("taverns").insert({"tavern_name": name, "owner_name": owner, "phone": r_phone, "password": r_pwd, "is_active": True}).execute()
                st.success("✅ Tavern created! Now go to Login tab and login.")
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

# --- ADMIN PANEL ---
if st.session_state.admin:
    st.markdown("### 👑 ADMIN - All Taverns")
    if st.button("Logout Admin"):
        st.session_state.admin = False
        st.rerun()
    all_t = supabase.table("taverns").select("*").execute().data
    for t in all_t:
        col1, col2, col3 = st.columns([3, 1, 1])
        col1.write(f"**{t['tavern_name']}** - {t['phone']} - {t['owner_name']}")
        status = "🟢 ACTIVE" if t["is_active"] else "🔴 LOCKED"
        col2.write(status)
        if col3.button("Lock/Unlock", key=f"lock_{t['id']}"):
            supabase.table("taverns").update({"is_active": not t["is_active"]}).eq("id", t["id"]).execute()
            st.rerun()
    st.stop()

# --- TAVERN APP ---
tavern = st.session_state.tavern
tid = tavern["id"]
st.markdown(f"### Welcome, {tavern['tavern_name']} 👋")
if st.button("Logout"):
    st.session_state.tavern = None
    st.rerun()

# Load stock
stock_res = supabase.table("stock").select("*").eq("tavern_id", tid).execute().data
sales_res = supabase.table("sales").select("*").eq("tavern_id", tid).eq("sale_date", str(date.today())).execute().data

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
                supabase.table("sales").insert({"tavern_id": tid, "product": s["product"], "qty": qty, "total": total, "profit": profit, "payment": pay, "staff": "Owner", "sale_date": str(date.today())}).execute()
                supabase.table("stock").update({"qty": s["qty"] - qty}).eq("id", s["id"]).execute()
                st.success(f"Sold {qty} x {s['product']} = R{total:.2f}")
                st.rerun()

with tab_b:
    st.markdown("#### Add New Stock")
    with st.form("add_stock"):
        prod = st.text_input("Product Name (e.g. Black Label 750ml)")
        q = st.number_input("Quantity", min_value=1, value=24)
        cost = st.number_input("Cost Price (what you paid)", min_value=0.0, value=20.0)
        sell = st.number_input("Sell Price (what customer pays)", min_value=0.0, value=35.0)
        if st.form_submit_button("ADD STOCK"):
            supabase.table("stock").insert({"tavern_id": tid, "product": prod, "qty": int(q), "cost_price": cost, "sell_price": sell}).execute()
            st.success("Stock added!")
            st.rerun()
    st.markdown("#### Current Stock")
    if stock_res:
        st.dataframe(pd.DataFrame(stock_res)[["product", "qty", "cost_price", "sell_price"]])
    else:
        st.write("No stock")

with tab_c:
    if sales_res:
        df = pd.DataFrame(sales_res)
        total_sales = df["total"].sum()
        total_profit = df["profit"].sum()
        c1, c2, c3 = st.columns(3)
        c1.metric("Today's Sales", f"R{total_sales:.2f}")
        c2.metric("Today's Profit", f"R{total_profit:.2f}")
        c3.metric("Items Sold", int(df["qty"].sum()))
        st.dataframe(df[["product", "qty", "total", "profit", "payment"]])
    else:
        st.info("No sales today yet. Go sell!")
