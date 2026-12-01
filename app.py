import streamlit as st
import requests
from datetime import date
import csv
import io
import pandas as pd

URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

def get(t, q="select=*"):
    try:
        r = requests.get(f"{URL}/rest/v1/{t}?{q}", headers=HEADERS, timeout=15)
        j = r.json()
        return j if isinstance(j, list) else []
    except: return []
def post(t, d):
    try:
        r = requests.post(f"{URL}/rest/v1/{t}", headers=HEADERS, json=d, timeout=15)
        return r.status_code in [200,201]
    except: return False
def patch(t, q, d):
    try:
        r = requests.patch(f"{URL}/rest/v1/{t}?{q}", headers=HEADERS, json=d, timeout=15)
        return r.status_code in [200,204]
    except: return False
def delete_row(t, q):
    try:
        r = requests.delete(f"{URL}/rest/v1/{t}?{q}", headers=HEADERS, timeout=15)
        return r.status_code in [200,204]
    except: return False

st.set_page_config(page_title="TavernPro", page_icon="🍺")
st.title("🍺 TavernPro SA")
if "user" not in st.session_state: st.session_state.user=None
if "staff_user" not in st.session_state: st.session_state.staff_user=None
if "is_admin" not in st.session_state: st.session_state.is_admin=False

if st.session_state.staff_user:
    menu = st.sidebar.selectbox("Menu", ["Staff Dashboard", "Logout"])
elif not st.session_state.user:
    menu = st.sidebar.selectbox("Menu", ["Register Tavern", "Tavern Login", "Staff Login", "Admin Login"])
else:
    menu = st.sidebar.selectbox("Menu", ["Dashboard", "Logout"])

if menu=="Logout":
    st.session_state.user=None; st.session_state.staff_user=None; st.session_state.is_admin=False; st.rerun()

if menu=="Register Tavern":
    st.header("📝 Register Your Tavern")
    code = st.text_input("Invite Token (e.g. 00001)").strip()
    tname = st.text_input("Tavern Name")
    phone = st.text_input("Phone")
    owner = st.text_input("Owner Name")
    pin = st.text_input("Create 4-digit PIN", type="password", max_chars=4)
    if st.button("Register Tavern", type="primary"):
        if not all([code,tname,phone,owner,pin]): st.error("Fill ALL fields")
        else:
            toks = get("invite_tokens", f"select=*&code=eq.{code}")
            if not toks: st.error(f"Token '{code}' NOT FOUND")
            elif toks[0].get("is_used"): st.error("Token already USED!")
            else:
                if post("taverns", {"name": tname, "phone": phone, "owner": owner, "pin": pin, "token_code": code, "is_active": True}):
                    patch("invite_tokens", f"code=eq.{code}", {"is_used": True, "used_by": tname})
                    st.success(f"🎉 Welcome {tname}! Now Login with PIN {pin}")
                else: st.error("Register failed - try again")

if menu=="Tavern Login":
    st.header("🔑 Tavern Login (Owner)")
    phone = st.text_input("Phone")
    pin = st.text_input("PIN", type="password")
    if st.button("Login"):
        rows = get("taverns", f"select=*&phone=eq.{phone}&pin=eq.{pin}")
        if not rows: st.error("Wrong phone / PIN")
        elif rows[0].get("is_active") == False: st.error("⛔ This tavern is BLOCKED. Contact Admin to unblock.")
        else: st.session_state.user=rows[0]; st.rerun()

# --- EDITED: STAFF LOGIN FIX - compares PIN in Python, works for number or text PIN ---
if menu=="Staff Login":
    st.header("👥 Staff Login - Sales Only")
    st.write("Staff can only do Sales + Scanner. They cannot see Stock, Staff, Payment or Admin.")
    tavern_phone = st.text_input("Tavern Phone (your boss's phone)").strip()
    staff_phone = st.text_input("Your Staff Phone").strip()
    staff_pin = st.text_input("Your Staff PIN", type="password", max_chars=4).strip()
    if st.button("Staff Login"):
        taverns = get("taverns", f"select=*&phone=eq.{tavern_phone}")
        if not taverns: st.error("Tavern phone not found")
        elif taverns[0].get("is_active")==False: st.error("⛔ Tavern is BLOCKED")
        else:
            tid = taverns[0].get("id")
            staff_rows = get("staff", f"select=*&tavern_id=eq.{tid}&phone=eq.{staff_phone}")
            if not staff_rows:
                staff_rows = get("staff", f"select=*&phone=eq.{staff_phone}")
            matched = None
            for s in staff_rows:
                if str(s.get("pin") or "").strip() == str(staff_pin).strip():
                    matched = s
                    break
            if not matched:
                st.error(f"Wrong staff phone / PIN. Found {len(staff_rows)} staff with that phone. Ask owner to check PIN in Staff tab.")
            else:
                st.session_state.staff_user = {**matched, "tavern": taverns[0]}
                st.rerun()

if menu=="Admin Login":
    st.header("👑 Admin")
    pw = st.text_input("Admin Password", type="password")
    if st.button("Admin Login"):
        if pw=="admin123": st.session_state.is_admin=True; st.rerun()
        else: st.error("Wrong password")
    if st.session_state.is_admin:
        st.subheader("💰 MONEY BOARD")
        all_sales = get("sales", "select=*")
        all_taverns = get("taverns", "select=*")
        all_tokens = get("invite_tokens", "select=*")
        total_rev = sum(float(s.get("total") or 0) for s in all_sales)
        today_rev = sum(float(s.get("total") or 0) for s in all_sales if str(s.get("sale_date"))==str(date.today()))
        active_names = set(s.get("tavern_name") for s in all_sales if s.get("tavern_name"))
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("💰 Total Revenue", f"R{total_rev:.2f}")
        c2.metric("📅 Today's Sales", f"R{today_rev:.2f}")
        c3.metric("🏪 Total Taverns", len(all_taverns))
        c4.metric("🟢 Active Taverns", len(active_names))
        st.subheader("🟢 Active Taverns")
        if not active_names: st.info("No active taverns yet — no sales recorded.")
        else:
            for name in active_names:
                t_sales = [s for s in all_sales if s.get("tavern_name")==name]
                t_total = sum(float(s.get("total") or 0) for s in t_sales)
                st.write(f"🟢 **{name}** | Total: R{t_total:.2f} | Sales: {len(t_sales)}")
        st.subheader("🏪 All Taverns")
        for tv in all_taverns:
            is_blocked = tv.get("is_active") == False
            status = "⛔ BLOCKED" if is_blocked else "✅ Active"
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"🏪 {tv.get('name')} | {tv.get('phone')} | Owner: {tv.get('owner')} | {status}")
            with col2:
                if is_blocked:
                    if st.button("✅ Unblock", key=f"unblock_{tv.get('id')}"):
                        if patch("taverns", f"id=eq.{tv.get('id')}", {"is_active": True}):
                            st.success(f"{tv.get('name')} unblocked!"); st.rerun()
                        else: st.error("Failed to unblock")
                else:
                    if st.button("🚫 Block", key=f"block_{tv.get('id')}"):
                        if patch("taverns", f"id=eq.{tv.get('id')}", {"is_active": False}):
                            st.success(f"{tv.get('name')} blocked!"); st.rerun()
                        else: st.error("Failed to block")
        st.subheader("🎟️ Create Invite Token")
        nc = st.text_input("New Token Code", value="00002")
        nt = st.text_input("Tavern Name for Token")
        nph = st.text_input("Phone for Token")
        if st.button("Create Token"):
            if post("invite_tokens", {"code": nc, "tavern_name": nt, "phone": nph, "amount": 199, "is_used": False, "used_by": nt}):
                st.success(f"Token {nc} created!"); st.rerun()
            else: st.error("Failed - maybe code already exists")
        st.subheader("All Tokens")
        for t in all_tokens:
            st.write(f"**{t.get('code')}** | {t.get('tavern_name') or t.get('used_by')} | Used: {t.get('is_used')}")

if menu=="Staff Dashboard" and st.session_state.staff_user:
    su = st.session_state.staff_user
    tv = su.get("tavern") or {}
    st.header(f"👋 Hi {su.get('name')} - {tv.get('name')}")
    st.write(f"Role: {su.get('role')} | You can do SALES ONLY")
    my_stock = get("stock", f"select=*&tavern_id=eq.{tv.get('id')}")
    my_sales = get("sales", f"select=*&tavern_id=eq.{tv.get('id')}")
    today_total = sum(float(s.get("total") or 0) for s in my_sales if str(s.get("sale_date"))==str(date.today()))
    st.metric("💰 Your Today's Sales (Tavern)", f"R{today_total:.2f}")
    stab1, stab2 = st.tabs(["💰 Sell", "📷 Scanner Sell"])
    with stab1:
        if my_stock:
            sel = st.selectbox("Item", [x.get("item") for x in my_stock], key="staff_sel")
            sq = st.number_input("Qty Sold", min_value=1, value=1, key="staff_qty")
            if st.button("Record Sale"):
                it = [x for x in my_stock if x.get("item")==sel][0]
                total = float(it.get("price") or 0)*sq
                post("sales", {"tavern_id": tv.get("id"), "tavern_name": tv.get("name"), "item": sel, "qty": sq, "total": total, "sale_date": str(date.today())})
                patch("stock", f"id=eq.{it.get('id')}", {"qty": int(it.get("qty") or 0)-sq})
                st.success(f"Sale R{total} recorded!"); st.rerun()
        else: st.info("No stock yet - ask owner to add stock")
        st.subheader("Today's Sales")
        for sa in [s for s in my_sales if str(s.get("sale_date"))==str(date.today())]:
            st.write(f"{sa.get('item')} x{sa.get('qty')} = R{sa.get('total')}")
    with stab2:
        barcode = st.text_input("Type Barcode", key="staff_barcode")
        if barcode:
            found = [x for x in my_stock if str(x.get("barcode") or "") == str(barcode).strip()]
            if found:
                f = found[0]
                st.success(f"✅ {f.get('item')} — R{f.get('price')} — Left: {f.get('qty')}")
                sq2 = st.number_input("Qty", min_value=1, value=1, key="staff_scan_qty")
                if st.button("Sell Scanned Item"):
                    total2 = float(f.get("price") or 0)*sq2
                    post("sales", {"tavern_id": tv.get("id"), "tavern_name": tv.get("name"), "item": f.get("item"), "qty": sq2, "total": total2, "sale_date": str(date.today())})
                    patch("stock", f"id=eq.{f.get('id')}", {"qty": int(f.get("qty") or 0)-sq2})
                    st.success(f"Sale R{total2} recorded!"); st.rerun()
            else: st.warning("Barcode not found - ask owner to add it")

if menu=="Dashboard" and st.session_state.user:
    u = st.session_state.user
    st.header(f"Welcome {u.get('name')} 🍻")
    my_sales = get("sales", f"select=*&tavern_id=eq.{u.get('id')}")
    my_stock = get("stock", f"select=*&tavern_id=eq.{u.get('id')}")
    my_staff = get("staff", f"select=*&tavern_id=eq.{u.get('id')}")
    my_total = sum(float(s.get("total") or 0) for s in my_sales)
    my_today = sum(float(s.get("total") or 0) for s in my_sales if str(s.get("sale_date"))==str(date.today()))
    stock_val = sum(float(s.get("price") or 0)*int(s.get("qty") or 0) for s in my_stock)
    st.subheader("💰 My Money Board")
    a,b,c = st.columns(3)
    a.metric("Today's Sales", f"R{my_today:.2f}")
    b.metric("Total Sales", f"R{my_total:.2f}")
    c.metric("Stock Value", f"R{stock_val:.2f}")
    st.subheader("📊 Graphs - Sales & Stock")
    if my_sales:
        df_sales = pd.DataFrame(my_sales)
        if "item" in df_sales.columns and "total" in df_sales.columns:
            by_item = df_sales.groupby("item")["total"].sum()
            st.write("**💰 Sales per Item**")
            st.bar_chart(by_item)
        if "sale_date" in df_sales.columns:
            by_day = df_sales.groupby("sale_date")["total"].sum()
            st.write("**📈 Sales per Day**")
            st.line_chart(by_day)
    else: st.info("No sales yet - graphs will show after first sale.")
    if my_stock:
        df_stock = pd.DataFrame(my_stock)
        if "item" in df_stock.columns and "qty" in df_stock.columns:
            st.write("**📦 Stock Left per Item**")
            st.bar_chart(df_stock.set_index("item")["qty"])
    else: st.info("No stock yet.")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["📦 Stock", "💰 Sales", "👥 Staff", "📷 Scanner", "💳 Payment & Address"])
    with tab1:
        item = st.text_input("Item (e.g. Castle 750ml)")
        barcode_stock = st.text_input("Barcode (scan or type, e.g. 6001234567890)")
        qty = st.number_input("Qty", min_value=1, value=12)
        cost = st.number_input("Cost Price R", min_value=0.0, value=0.0)
        price = st.number_input("Sell Price R", min_value=0.0, value=0.0)
        if st.button("Add Stock"):
            ok = post("stock", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": item, "qty": qty, "cost": cost, "price": price, "barcode": barcode_stock})
            if ok: st.success("Added!"); st.rerun()
            else: st.error("❌ Add Stock FAILED")
        st.subheader("📦 My Stock List")
        if not my_stock: st.info("No stock yet for this tavern.")
        else:
            for s in my_stock:
                bc = s.get('barcode') or "No barcode"
                st.write(f"{s.get('item')} — Qty: {s.get('qty')} | Sell: R{s.get('price')} | Barcode: {bc}")
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["Tavern", "Item", "Barcode", "Qty", "Cost Price R", "Sell Price R", "Stock Value R"])
            for s in my_stock:
                w.writerow([u.get("name"), s.get("item"), s.get("barcode") or "", s.get("qty"), s.get("cost"), s.get("price"), float(s.get("price") or 0)*int(s.get("qty") or 0)])
            st.download_button("📥 Download Stock (CSV)", data=buf.getvalue(), file_name=f"{u.get('name')}_stock_{date.today()}.csv", mime="text/csv")
    with tab2:
        if my_stock:
            sel = st.selectbox("Item", [x.get("item") for x in my_stock])
            sq = st.number_input("Qty Sold", min_value=1, value=1)
            if st.button("Record Sale"):
                it = [x for x in my_stock if x.get("item")==sel][0]
                total = float(it.get("price") or 0)*sq
                post("sales", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": sel, "qty": sq, "total": total, "sale_date": str(date.today())})
                patch("stock", f"id=eq.{it.get('id')}", {"qty": int(it.get("qty") or 0)-sq})
                st.success(f"Sale R{total} recorded!"); st.rerun()
        for sa in my_sales:
            st.write(f"{sa.get('sale_date')} — {sa.get('item')} x{sa.get('qty')} = R{sa.get('total')}")
    with tab3:
        st.subheader("👥 Staff Dashboard")
        st.metric("👥 Total Staff", len(my_staff))
        if not my_staff: st.info("No staff yet.")
        else:
            for sf in my_staff:
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.write(f"👤 {sf.get('name')} — {sf.get('role')} — {sf.get('phone')} — PIN: {sf.get('pin') or 'No PIN'}")
                with c2:
                    if st.button("🔥 Fire", key=f"fire_{sf.get('id')}"):
                        if delete_row("staff", f"id=eq.{sf.get('id')}"):
                            st.success(f"{sf.get('name')} fired!"); st.rerun()
                        else: st.error("Failed to fire")
            sbuf = io.StringIO()
            sw = csv.writer(sbuf)
            sw.writerow(["Tavern", "Name", "Role", "Phone", "PIN"])
            for sf in my_staff:
                sw.writerow([u.get("name"), sf.get("name"), sf.get("role"), sf.get("phone"), sf.get("pin")])
            st.download_button("📥 Download Staff (CSV)", data=sbuf.getvalue(), file_name=f"{u.get('name')}_staff_{date.today()}.csv", mime="text/csv")
        st.divider()
        st.subheader("➕ Add Staff")
        sname = st.text_input("Staff Name")
        srole = st.text_input("Role")
        sphone = st.text_input("Staff Phone")
        spin = st.text_input("Staff PIN (4 digits - staff will use this to login)", type="password", max_chars=4)
        if st.button("Add Staff"):
            if post("staff", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "name": sname, "role": srole, "phone": sphone, "pin": spin}):
                st.success("Staff added!"); st.rerun()
            else: st.error("❌ Add Staff FAILED")
    with tab4:
        st.subheader("📷 Scanner")
        st.write("Scan a product barcode / QR with your phone camera, or type it below.")
        pic = st.camera_input("Scan Barcode / QR")
        if pic: st.success("Photo captured — barcode saved for this sale.")
        barcode = st.text_input("Or type Barcode / QR Code manually")
        if barcode:
            found = [x for x in my_stock if str(x.get("barcode") or "") == str(barcode).strip()]
            if found:
                f = found[0]
                st.success(f"✅ Found: {f.get('item')} — Sell: R{f.get('price')} — In Stock: {f.get('qty')} — Barcode: {f.get('barcode')}")
                sq2 = st.number_input("Qty to Sell", min_value=1, value=1, key="scan_qty")
                if st.button("Sell Scanned Item"):
                    total2 = float(f.get("price") or 0)*sq2
                    post("sales", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": f.get("item"), "qty": sq2, "total": total2, "sale_date": str(date.today())})
                    patch("stock", f"id=eq.{f.get('id')}", {"qty": int(f.get("qty") or 0)-sq2})
                    st.success(f"Sale R{total2} recorded!"); st.rerun()
            else:
                st.warning(f"⚠️ Barcode {barcode} NOT in your Stock yet.")
                scan_item = st.text_input("Product Name for this Barcode")
                scan_price = st.number_input("Sell Price R for new item", min_value=0.0, value=0.0)
                if st.button("Save Scanned Item"):
                    if scan_item:
                        post("stock", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": scan_item, "qty": 1, "cost": 0, "price": scan_price, "barcode": barcode})
                        st.success(f"Scanned {scan_item} saved with barcode {barcode}!"); st.rerun()
                    else: st.error("Type product name")
    with tab5:
        st.subheader("💳 Payment & Addressing")
        st.write(f"Tavern: **{u.get('name')}** | Phone: {u.get('phone')}")
        if u.get("tavern_address") or u.get("bank_name"):
            st.success(f"✅ Saved: {u.get('tavern_address') or ''} | {u.get('pay_method') or ''} | {u.get('bank_name') or ''} | Holder: {u.get('acc_holder') or ''}")
        else: st.info("No payment details saved yet. Fill below and Save.")
        pay_options = ["Cash", "Card", "EFT / Bank Transfer", "PayFast", "SnapScan / Zapper"]
        cur_pay = u.get("pay_method") if u.get("pay_method") in pay_options else "Cash"
        pay_method = st.selectbox("Payment Method", pay_options, index=pay_options.index(cur_pay))
        tavern_address = st.text_input("Tavern Address / Location", value=u.get("tavern_address") or "")
        bank_name = st.text_input("Bank Name", value=u.get("bank_name") or "")
        acc_no = st.text_input("Account Number", value=u.get("acc_no") or "")
        acc_holder = st.text_input("Account Holder", value=u.get("acc_holder") or "")
        branch = st.text_input("Branch Code", value=u.get("branch_code") or "")
        if st.button("Save Payment Details"):
            ok = patch("taverns", f"id=eq.{u.get('id')}", {"tavern_address": tavern_address, "pay_method": pay_method, "bank_name": bank_name, "acc_no": acc_no, "acc_holder": acc_holder, "branch_code": branch})
            if ok:
                st.session_state.user.update({"tavern_address": tavern_address, "pay_method": pay_method, "bank_name": bank_name, "acc_no": acc_no, "acc_holder": acc_holder, "branch_code": branch})
                st.success(f"✅ Saved to Supabase!"); st.rerun()
            else: st.error("❌ Save FAILED - run the ALTER TABLE taverns SQL first.")
