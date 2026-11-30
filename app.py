import streamlit as st
import pandas as pd
from datetime import date

st.set_page_config(page_title="TavernPro SA - Badplaas", page_icon="🍺", layout="wide")

st.title("🍺 TavernPro SA - Badplaas Edition")
st.caption("Stock • Sales • Cash-Up • Profit | Made for Taverns in eManzana")

# --- DEFAULT STOCK FOR BADPLAAS ---
if "stock" not in st.session_state:
    st.session_state.stock = pd.DataFrame([
        ["Castle Lager 750ml", 24, 22.00, 35.00],
        ["Black Label 750ml", 24, 22.00, 35.00],
        ["Amstel 750ml", 18, 21.00, 33.00],
        ["Hansa Pilsener 750ml", 12, 20.00, 32.00],
        ["Savanna Dry 330ml", 24, 18.00, 30.00],
        ["Brutal Fruit 275ml", 18, 16.00, 28.00],
        ["Smirnoff Spin 750ml", 6, 95.00, 150.00],
        ["Klipdrift Brandy 750ml", 4, 130.00, 200.00],
        ["Gordon's Gin 750ml", 3, 120.00, 185.00],
        ["Coke 500ml", 24, 12.00, 20.00],
        ["Chips Simba", 20, 10.00, 18.00],
    ], columns=["Product", "Qty", "Cost Price (R)", "Sell Price (R)"])

if "sales" not in st.session_state:
    st.session_state.sales = []

# --- SIDEBAR ---
menu = st.sidebar.radio("MENU", ["🛒 SELL", "📦 STOCK", "💰 CASH-UP", "📊 PROFIT REPORT"])
tavern_name = st.sidebar.text_input("Tavern Name", "My Tavern - Badplaas")
staff = st.sidebar.text_input("Staff on Duty", "Sbusiso")
today = date.today()

# --- SELL PAGE ---
if menu == "🛒 SELL":
    st.header("🛒 Sell a Drink")
    col1, col2 = st.columns(2)
    with col1:
        product = st.selectbox("Choose Product", st.session_state.stock["Product"].tolist())
        qty_sell = st.number_input("How many?", 1, 24, 1)
        pay = st.selectbox("Payment", ["Cash", "Card", "E-Wallet / Zapper", "Credit (Mkhulu)"])
    with col2:
        row = st.session_state.stock[st.session_state.stock["Product"] == product].iloc[0]
        st.metric("Price Each", f"R{row['Sell Price (R)']:.2f}")
        st.metric("Total", f"R{row['Sell Price (R)'] * qty_sell:.2f}")
        st.metric("In Stock", f"{row['Qty']} left")

    if st.button("✅ COMPLETE SALE", use_container_width=True):
        if row["Qty"] >= qty_sell:
            idx = st.session_state.stock[st.session_state.stock["Product"] == product].index[0]
            st.session_state.stock.at[idx, "Qty"] -= qty_sell
            profit = (row["Sell Price (R)"] - row["Cost Price (R)"]) * qty_sell
            st.session_state.sales.append({
                "Date": str(today), "Product": product, "Qty": qty_sell,
                "Total": row["Sell Price (R)"] * qty_sell, "Profit": profit,
                "Payment": pay, "Staff": staff
            })
            st.success(f"Sold {qty_sell} x {product} = R{row['Sell Price (R)']*qty_sell:.2f} | Profit R{profit:.2f}")
        else:
            st.error("Not enough stock! Add stock first.")

    st.subheader("Today's Sales")
    if st.session_state.sales:
        st.dataframe(pd.DataFrame(st.session_state.sales), use_container_width=True)
    else:
        st.info("No sales yet today.")

# --- STOCK PAGE ---
elif menu == "📦 STOCK":
    st.header("📦 Stock - Add / Check")
    st.dataframe(st.session_state.stock, use_container_width=True)

    st.subheader("⚠️ Low Stock Alert")
    low = st.session_state.stock[st.session_state.stock["Qty"] <= 6]
    if len(low) > 0:
        for _, r in low.iterrows():
            st.warning(f"{r['Product']} - ONLY {r['Qty']} LEFT! Order now.")
    else:
        st.success("All stock OK!")

    st.subheader("➕ Add New Stock")
    c1, c2, c3, c4 = st.columns(4)
    with c1: new_name = st.text_input("Product Name")
    with c2: new_qty = st.number_input("Qty", 0, 500, 12)
    with c3: new_cost = st.number_input("Cost Price R", 0.0, 500.0, 20.0)
    with c4: new_sell = st.number_input("Sell Price R", 0.0, 500.0, 35.0)
    if st.button("Add Stock"):
        new_row = pd.DataFrame([[new_name, new_qty, new_cost, new_sell]], columns=st.session_state.stock.columns)
        st.session_state.stock = pd.concat([st.session_state.stock, new_row], ignore_index=True)
        st.success(f"Added {new_name}")

# --- CASH-UP PAGE ---
elif menu == "💰 CASH-UP":
    st.header("💰 Night Cash-Up - Catch Theft")
    sales_df = pd.DataFrame(st.session_state.sales)
    expected = sales_df["Total"].sum() if len(sales_df) > 0 else 0
    st.metric("Expected in Till (From Sales)", f"R{expected:.2f}")
    cash_counted = st.number_input("Cash Counted in Till (R)", 0.0, 100000.0, 0.0)
    diff = cash_counted - expected
    if st.button("Do Cash-Up"):
        if diff == 0:
            st.success("✅ PERFECT! Till balances.")
        elif diff < 0:
            st.error(f"🚨 SHORTAGE: R{abs(diff):.2f} MISSING! Check staff: {staff}")
        else:
            st.info(f"Surplus: R{diff:.2f} extra in till.")

# --- PROFIT PAGE ---
else:
    st.header("📊 Profit Report")
    sales_df = pd.DataFrame(st.session_state.sales)
    if len(sales_df) > 0:
        total_sales = sales_df["Total"].sum()
        total_profit = sales_df["Profit"].sum()
        c1, c2, c3 = st.columns(3)
        c1.metric("Total Sales Today", f"R{total_sales:.2f}")
        c2.metric("Total Profit Today", f"R{total_profit:.2f}")
        c3.metric("Items Sold", f"{sales_df['Qty'].sum()}")
        st.subheader("Best Seller")
        best = sales_df.groupby("Product")["Qty"].sum().sort_values(ascending=False)
        st.bar_chart(best)
        st.dataframe(sales_df, use_container_width=True)
    else:
        st.info("No sales yet. Go to SELL page.")
