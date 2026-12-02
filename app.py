import streamlit as st
import requests
import hashlib
import csv
import io
import pandas as pd
from datetime import date, datetime
import streamlit.components.v1 as components

URL = st.secrets["SUPABASE_URL"]
KEY = st.secrets["SUPABASE_KEY"]
ADMIN_PW = st.secrets["ADMIN_PASSWORD"]

H = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
COPYRIGHT = "© 2026 TavernPro SA by Sbusiso Malambe."
PAY_INFO = "Pay to: TavernPro SA | WhatsApp: 0761156354 | Pay R199 to get Token."

def hash_pin(p):
    return hashlib.sha256(str(p or "").strip().encode()).hexdigest()

def check_pin(inp, stored):
    a = str(inp or "").strip()
    b = str(stored or "").strip()
    return b == hash_pin(a) or b == a

def get(t, q="select=*"):
    try:
        r = requests.get(f"{URL}/rest/v1/{t}?{q}", headers=H, timeout=15)
        j = r.json()
        if isinstance(j, list):
            return j
        return []
    except:
        return []

def post(t, d):
    try:
        r = requests.post(f"{URL}/rest/v1/{t}", headers=H, json=d, timeout=15)
        return r.status_code in [200, 201]
    except:
        return False

def patch(t, q, d):
    try:
        r = requests.patch(f"{URL}/rest/v1/{t}?{q}", headers=H, json=d, timeout=15)
        return r.status_code in [200, 204]
    except:
        return False

def dele(t, q):
    try:
        r = requests.delete(f"{URL}/rest/v1/{t}?{q}", headers=H, timeout=15)
        return r.status_code in [200, 204]
    except:
        return False

def make_slip(tavern, staff, items, total, cash, change):
    lines = []
    lines.append("=" * 32)
    lines.append(str(tavern))
    lines.append("TAVERNPRO SA - TILL SLIP")
    lines.append("=" * 32)
    lines.append("Date: " + datetime.now().strftime("%d/%m/%Y %H:%M"))
    lines.append("Served by: " + str(staff))
    lines.append("-" * 32)
    for b in items:
        txt = str(b["item"]) + " x" + str(b["qty"]) + " = R" + str(round(b["total"], 2))
        lines.append(txt)
    lines.append("-" * 32)
    lines.append("TOTAL: R" + str(round(total, 2)))
    lines.append("CASH: R" + str(round(cash, 2)))
    lines.append("CHANGE: R" + str(round(change, 2)))
    lines.append("=" * 32)
    lines.append("Thank you! Come again!")
    return "\n".join(lines)

# ===== PRINT SLIP - RECOMMENDED WAY =====
def print_slip_button(slip_text, key="print1"):
    if not slip_text:
        return
    safe = str(slip_text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    html = f"""
    <div style="text-align:center;font-family:Arial">
    <button onclick="printSlip_{key}()" style="background:#00C853;color:white;font-size:20px;padding:14px 28px;border:none;border-radius:12px;cursor:pointer;width:100%">🖨️ PRINT SLIP NOW</button>
    <p style="font-size:13px;color:#555">Press PRINT -> Choose Printer / Bluetooth Thermal Printer / Save as PDF</p>
    <div id="slip-{key}" style="font-family:monospace;font-size:16px;white-space:pre-wrap;border:2px dashed black;padding:15px;margin-top:10px;text-align:left;background:white;color:black">{safe}</div>
    </div>
    <script>
    function printSlip_{key}() {{
        var content = document.getElementById('slip-{key}').innerHTML;
        var w = window.open('', '_blank', 'width=400,height=600');
        w.document.write('<html><head><title>Slip</title><style>body{{font-family:monospace;font-size:18px;padding:15px}} @media print{{body{{margin:0}}}} </style></head><body>' + content + '<br><br><button onclick="window.print()">PRINT</button></body></html>');
        w.document.close();
        setTimeout(function(){{ w.print(); }}, 500);
    }}
    </script>
    """
    components.html(html, height=380)

def rating_stars(total, max_total):
    if max_total <= 0:
        return "⭐ NO SALES"
    pct = total / max_total
    if pct >= 0.9:
        return "⭐⭐⭐⭐⭐ TOP SELLER"
    if pct >= 0.6:
        return "⭐⭐⭐⭐ GOOD"
    if pct >= 0.3:
        return "⭐⭐⭐ OK"
    if pct > 0:
        return "⭐⭐ LOW"
    return "⭐ NO SALES"

def live_scanner(key):
    html = """
    <div style="background:#111;padding:12px;border-radius:12px;text-align:center;color:white">
    <h3>📷 LIVE SCAN - Camera OFF until START</h3>
    <button id="start-KEY" style="background:#00C853;color:white;font-size:18px;padding:12px 20px;border:none;border-radius:10px">▶️ START SCAN</button>
    <button id="stop-KEY" style="background:#FF3D00;color:white;font-size:18px;padding:12px 20px;border:none;border-radius:10px;margin-left:10px">⏹️ STOP SCAN</button>
    <div id="reader-KEY" style="width:100%;max-width:400px;margin:10px auto;background:white"></div>
    <h2 id="result-KEY" style="color:#00FF00">Camera OFF - Press START</h2>
    <p>Tip: If camera fails, use your phone Camera app to scan, COPY number and paste below.</p>
    </div>
    <script src="https://unpkg.com/html5-qrcode@2.3.8/html5-qrcode.min.js"></script>
    <script>
    let scannerKEY = null;
    document.getElementById('start-KEY').onclick = function() {
        if (scannerKEY) return;
        document.getElementById('result-KEY').innerText = 'Camera ON - Point at barcode...';
        scannerKEY = new Html5QrcodeScanner("reader-KEY", {fps:10, qrbox:250});
        scannerKEY.render(function(t) {
            document.getElementById('result-KEY').innerText = 'SCANNED: ' + t;
            try { navigator.clipboard.writeText(t); } catch(e) {}
        });
    };
    document.getElementById('stop-KEY').onclick = function() {
        if (scannerKEY) { scannerKEY.clear(); scannerKEY = null; }
        document.getElementById('result-KEY').innerText = 'Camera OFF';
    };
    </script>
    """
    html = html.replace("KEY", key)
    st.markdown(html, unsafe_allow_html=True)

st.set_page_config(page_title="TavernPro", page_icon="🍺")
st.title("🍺 TavernPro SA - MADE FOR TAVERNS")
st.caption(COPYRIGHT)

if "user" not in st.session_state:
    st.session_state.user = None
if "staff_user" not in st.session_state:
    st.session_state.staff_user = None
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False
if "basket" not in st.session_state:
    st.session_state.basket = []
if "basket_owner" not in st.session_state:
    st.session_state.basket_owner = []
if "last_slip" not in st.session_state:
    st.session_state.last_slip = ""
if "last_slip_owner" not in st.session_state:
    st.session_state.last_slip_owner = ""
if "add_item_text" not in st.session_state:
    st.session_state.add_item_text = ""
if "selected_topup_id" not in st.session_state:
    st.session_state.selected_topup_id = None

if st.session_state.staff_user:
    menu = st.sidebar.selectbox("Menu", ["Staff Dashboard", "Logout"])
elif st.session_state.user:
    menu = st.sidebar.selectbox("Menu", ["Dashboard", "Logout"])
else:
    menu = st.sidebar.selectbox("Menu", ["Register Tavern", "Tavern Login", "Staff Login", "Admin Login"])

st.sidebar.caption(COPYRIGHT)

if menu == "Logout":
    st.session_state.user = None
    st.session_state.staff_user = None
    st.session_state.is_admin = False
    st.session_state.basket = []
    st.session_state.basket_owner = []
    st.session_state.last_slip = ""
    st.session_state.last_slip_owner = ""
    st.session_state.add_item_text = ""
    st.session_state.selected_topup_id = None
    st.rerun()

if menu == "Register Tavern":
    st.header("📝 Register Your Tavern")
    st.warning("STEP 1 - PAY FIRST: Pay R199 to get Token.")
    st.info(PAY_INFO)
    st.subheader("STEP 2 - Register After Payment")
    code = st.text_input("Invite Token").strip()
    payref = st.text_input("Payment Reference").strip()
    tname = st.text_input("Tavern Name")
    phone = st.text_input("Phone")
    owner = st.text_input("Owner Name")
    pin = st.text_input("Create 4-digit PIN", type="password", max_chars=4)
    if st.button("Register Tavern", type="primary"):
        if not code or not payref or not tname or not phone or not owner or not pin:
            st.error("Fill ALL fields!")
        else:
            toks = get("invite_tokens", f"select=*&code=eq.{code}")
            if not toks:
                st.error("Token NOT FOUND")
            elif toks[0].get("is_used"):
                st.error("Token already USED!")
            else:
                ok = post("taverns", {"name": tname, "phone": phone, "owner": owner, "pin": hash_pin(pin), "token_code": code, "is_active": True})
                if ok:
                    patch("invite_tokens", f"code=eq.{code}", {"is_used": True, "used_by": tname})
                    st.success("Welcome " + tname + "! Login with PIN " + pin)
                else:
                    st.error("Register failed")

if menu == "Tavern Login":
    st.header("🔑 Tavern Login (Owner)")
    phone = st.text_input("Phone")
    pin = st.text_input("PIN", type="password")
    if st.button("Login"):
        rows = get("taverns", f"select=*&phone=eq.{phone}")
        ok = None
        for r in rows:
            if check_pin(pin, r.get("pin")):
                ok = r
                break
        if not ok:
            st.error("Wrong phone / PIN")
        elif ok.get("is_active") == False:
            st.error("BLOCKED - Pay R199 WhatsApp 0761156354")
        else:
            if str(ok.get("pin")) == str(pin).strip():
                patch("taverns", f"id=eq.{ok.get('id')}", {"pin": hash_pin(pin)})
            st.session_state.user = ok
            st.rerun()

if menu == "Staff Login":
    st.header("👥 Staff Login")
    tp = st.text_input("Tavern Phone").strip()
    sp = st.text_input("Your Staff Phone").strip()
    spin = st.text_input("Your Staff PIN", type="password", max_chars=4).strip()
    if st.button("Staff Login"):
        taverns = get("taverns", f"select=*&phone=eq.{tp}")
        if not taverns:
            st.error("Tavern phone not found")
        else:
            matched = None
            mt = None
            for tv in taverns:
                lst = get("staff", f"select=*&tavern_id=eq.{tv.get('id')}&phone=eq.{sp}")
                for s in lst:
                    if check_pin(spin, s.get("pin")):
                        matched = s
                        mt = tv
                        break
                if matched:
                    break
            if not matched:
                st.error("Wrong staff phone / PIN")
            else:
                if str(matched.get("pin")) == str(spin).strip():
                    patch("staff", f"id=eq.{matched.get('id')}", {"pin": hash_pin(spin)})
                st.session_state.staff_user = {**matched, "tavern": mt}
                st.rerun()

if menu == "Admin Login":
    st.header("👑 Admin - Boss of ALL Taverns")
    pw = st.text_input("Admin Password", type="password")
    if st.button("Admin Login"):
        if pw == ADMIN_PW:
            st.session_state.is_admin = True
            st.rerun()
        else:
            st.error("Wrong password")
    if st.session_state.is_admin:
        st.subheader("💰 MONEY BOARD - ALL TAVERNS")
        alls = get("sales", "select=*")
        allt = get("taverns", "select=*")
        alltok = get("invite_tokens", "select=*")
        tr = sum(float(s.get("total") or 0) for s in alls)
        td = 0
        for s in alls:
            if str(s.get("sale_date")) == str(date.today()):
                td = td + float(s.get("total") or 0)
        an = set()
        for s in alls:
            if s.get("tavern_name"):
                an.add(s.get("tavern_name"))
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Revenue", f"R{tr:.2f}")
        c2.metric("Today Sales", f"R{td:.2f}")
        c3.metric("Total Taverns", len(allt))
        c4.metric("Active Taverns", len(an))
        for name in an:
            ts = []
            for s in alls:
                if s.get("tavern_name") == name:
                    ts.append(s)
            tot = sum(float(s.get("total") or 0) for s in ts)
            st.write("🟢 " + str(name) + " | Total: R" + str(round(tot, 2)) + " | Sales: " + str(len(ts)))
        st.subheader("🏪 All Taverns")
        for tv in allt:
            b = tv.get("is_active") == False
            col1, col2, col3 = st.columns([3, 1, 1])
            status = "BLOCKED" if b else "Active"
            col1.write(str(tv.get("name")) + " | " + str(tv.get("phone")) + " | " + str(tv.get("owner")) + " | " + status)
            if col2.button("Unblock" if b else "Block", key=f"blk_{tv.get('id')}"):
                patch("taverns", f"id=eq.{tv.get('id')}", {"is_active": not b})
                st.rerun()
            if col3.button("Delete", key=f"del_{tv.get('id')}"):
                dele("taverns", f"id=eq.{tv.get('id')}")
                st.success("Deleted")
                st.rerun()
        st.subheader("🎟️ Create Invite Token - ONLY AFTER PAYMENT")
        nc = st.text_input("New Token Code", value="00002")
        nt = st.text_input("Tavern Name for Token")
        nph = st.text_input("Phone for Token")
        pay_conf = st.checkbox("I confirm this tavern PAID R199")
        if st.button("Create Token"):
            if not pay_conf:
                st.error("Tick payment confirmation first!")
            else:
                ok = post("invite_tokens", {"code": nc, "tavern_name": nt, "phone": nph, "amount": 199, "is_used": False, "used_by": nt})
                if ok:
                    st.success("Token " + nc + " created!")
                    st.rerun()
                else:
                    st.error("Failed")
        for t in alltok:
            st.write(str(t.get("code")) + " | " + str(t.get("tavern_name") or t.get("used_by")) + " | Used: " + str(t.get("is_used")))

if menu == "Staff Dashboard" and st.session_state.staff_user:
    su = st.session_state.staff_user
    tv = su.get("tavern") or {}
    st.header("Hi " + str(su.get("name")) + " - " + str(tv.get("name")))
    st.write("Role: " + str(su.get("role")) + " | Your sales are recorded under YOUR name")
    ms = get("stock", f"select=*&tavern_id=eq.{tv.get('id')}")
    my = get("sales", f"select=*&tavern_id=eq.{tv.get('id')}")
    my_sales = []
    for s in my:
        if str(s.get("staff_name") or "") == str(su.get("name")):
            my_sales.append(s)
    today_my = []
    for s in my_sales:
        if str(s.get("sale_date")) == str(date.today()):
            today_my.append(s)
    my_today_total = sum(float(s.get("total") or 0) for s in today_my)
    my_total = sum(float(s.get("total") or 0) for s in my_sales)
    st.subheader("MY RECORD - " + str(su.get("name")))
    k1, k2, k3 = st.columns(3)
    k1.metric("My Sales Today", f"R{my_today_total:.2f}")
    k2.metric("My Sales Count Today", len(today_my))
    k3.metric("My Total Ever", f"R{my_total:.2f}")
    stars = rating_stars(my_today_total, my_today_total if my_today_total > 0 else 1)
    st.info("Your Rating Today: " + stars)
    st.subheader("My Sales List")
    for s in today_my:
        st.write(str(s.get("item")) + " x" + str(s.get("qty")) + " = R" + str(s.get("total")) + " - by " + str(s.get("staff_name") or su.get("name")))
    if st.session_state.last_slip:
        st.subheader("🧾 LAST SLIP - PRINT IT")
        st.code(st.session_state.last_slip)
        print_slip_button(st.session_state.last_slip, key="staff1")
        st.download_button("Download Slip", data=st.session_state.last_slip, file_name="slip.txt", mime="text/plain")
    t1, t2, t3 = st.tabs(["BASKET", "Single Sell", "LIVE SCAN"])
    with t1:
        st.subheader("Basket - Scan first, Pay once")
        if ms:
            sel = st.selectbox("Pick Item", [x.get("item") for x in ms], key="b_sel")
            sq = st.number_input("Qty", min_value=1, value=1, key="b_qty")
            if st.button("Add to Basket"):
                it = [x for x in ms if x.get("item") == sel][0]
                found = False
                for b in st.session_state.basket:
                    if b["item"] == sel:
                        b["qty"] = b["qty"] + sq
                        b["total"] = b["qty"] * float(it.get("price") or 0)
                        found = True
                if not found:
                    newb = {"item": sel, "qty": sq, "price": float(it.get("price") or 0), "total": sq * float(it.get("price") or 0), "id": it.get("id"), "stock_qty": it.get("qty")}
                    st.session_state.basket.append(newb)
                st.rerun()
            if st.session_state.basket:
                for b in st.session_state.basket:
                    st.write(str(b["item"]) + " x" + str(b["qty"]) + " = R" + str(round(b["total"], 2)))
                btot = sum(b["total"] for b in st.session_state.basket)
                st.success("TOTAL: R" + str(round(btot, 2)))
                cash = st.number_input("Cash Given", min_value=0.0, value=float(btot), step=10.0, key="b_cash")
                ch = cash - btot
                st.metric("CHANGE", f"R{ch:.2f}")
                if st.button("PAY + SLIP - Recorded under MY NAME", type="primary"):
                    if cash < btot:
                        st.error("Cash less!")
                    else:
                        for b in st.session_state.basket:
                            post("sales", {"tavern_id": tv.get("id"), "tavern_name": tv.get("name"), "item": b["item"], "qty": b["qty"], "total": b["total"], "sale_date": str(date.today()), "staff_name": su.get("name")})
                        for b in st.session_state.basket:
                            new_qty = max(0, int(b["stock_qty"] or 0) - b["qty"])
                            patch("stock", f"id=eq.{b['id']}", {"qty": new_qty})
                        slip = make_slip(tv.get("name"), su.get("name"), st.session_state.basket, btot, cash, ch)
                        st.session_state.last_slip = slip
                        st.success("Paid! Recorded as " + str(su.get("name")))
                        st.session_state.basket = []
                        st.rerun()
                if st.button("Clear Basket"):
                    st.session_state.basket = []
                    st.rerun()
    with t2:
        if ms:
            sel = st.selectbox("Item", [x.get("item") for x in ms], key="ss")
            sq = st.number_input("Qty Sold", min_value=1, value=1, key="sq")
            it = [x for x in ms if x.get("item") == sel][0]
            tot = float(it.get("price") or 0) * sq
            cash = st.number_input("Cash Given", min_value=0.0, value=float(tot), step=10.0, key="cash1")
            change = cash - tot
            st.metric("CHANGE", f"R{change:.2f}")
            if st.button("Record Sale + Slip - MY NAME"):
                if cash < tot:
                    st.error("Cash less!")
                else:
                    post("sales", {"tavern_id": tv.get("id"), "tavern_name": tv.get("name"), "item": sel, "qty": sq, "total": tot, "sale_date": str(date.today()), "staff_name": su.get("name")})
                    new_qty = max(0, int(it.get("qty") or 0) - sq)
                    patch("stock", f"id=eq.{it.get('id')}", {"qty": new_qty})
                    slip = make_slip(tv.get("name"), su.get("name"), [{"item": sel, "qty": sq, "price": float(it.get("price") or 0), "total": tot}], tot, cash, change)
                    st.session_state.last_slip = slip
                    st.success("Recorded as " + str(su.get("name")))
                    st.rerun()
    with t3:
        st.subheader("LIVE SCAN - Scan, Add to Basket, Then Pay in Basket Tab")
        live_scanner("staff")
        bc = st.text_input("Scan here OR paste LIVE SCAN number", key="sb").strip()
        if bc:
            fnd = [x for x in ms if str(x.get("barcode") or "") == str(bc).strip()]
            if fnd:
                f = fnd[0]
                st.success("Found: " + str(f.get("item")) + " - R" + str(f.get("price")))
                q2 = st.number_input("Qty", min_value=1, value=1, key="sq2")
                if st.button("Add Scanned to Basket"):
                    found = False
                    for b in st.session_state.basket:
                        if b["item"] == f.get("item"):
                            b["qty"] = b["qty"] + q2
                            b["total"] = b["qty"] * float(f.get("price") or 0)
                            found = True
                    if not found:
                        newb = {"item": f.get("item"), "qty": q2, "price": float(f.get("price") or 0), "total": float(f.get("price") or 0) * q2, "id": f.get("id"), "stock_qty": f.get("qty")}
                        st.session_state.basket.append(newb)
                    st.success("Added! Go to BASKET tab to Pay.")
                    st.rerun()
            else:
                st.warning("Barcode not found - Add in Owner Stock")

if menu == "Dashboard" and st.session_state.user:
    u = st.session_state.user
    st.header("Welcome " + str(u.get("name")) + " - TAVERN OWNER")
    my_sales = get("sales", f"select=*&tavern_id=eq.{u.get('id')}")
    my_stock = get("stock", f"select=*&tavern_id=eq.{u.get('id')}")
    my_staff = get("staff", f"select=*&tavern_id=eq.{u.get('id')}")
    mt = sum(float(s.get("total") or 0) for s in my_sales)
    mtd = 0
    for s in my_sales:
        if str(s.get("sale_date")) == str(date.today()):
            mtd = mtd + float(s.get("total") or 0)
    sv = 0
    for s in my_stock:
        sv = sv + float(s.get("price") or 0) * max(0, int(s.get("qty") or 0))
    a, b, c = st.columns(3)
    a.metric("Today Sales", f"R{mtd:.2f}")
    b.metric("Total Sales", f"R{mt:.2f}")
    c.metric("Stock Value", f"R{sv:.2f}")
    if st.session_state.last_slip_owner:
        st.subheader("🧾 LAST SLIP - PRINT IT")
        st.code(st.session_state.last_slip_owner)
        print_slip_button(st.session_state.last_slip_owner, key="owner1")
    if my_sales:
        df = pd.DataFrame(my_sales)
        st.write("Sales per Item")
        st.bar_chart(df.groupby("item")["total"].sum())
        st.write("Sales per Day")
        st.line_chart(df.groupby("sale_date")["total"].sum())
    else:
        st.info("No sales yet.")
    if my_stock:
        df2 = pd.DataFrame(my_stock)
        st.write("Stock Left")
        st.bar_chart(df2.set_index("item")["qty"])
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(["Stock", "Basket Till", "Sales", "Staff + Rating", "LIVE SCAN", "Payment", "Staff Accountability"])
    with tab1:
        st.subheader("Add Stock - Type, TAP, Add On Top")
        st.info("Type 2-3 letters, TAP item, then type how many you bought - it ADDS on top of old stock. No duplicate.")
        item_typed = st.text_input("Item - Type 2-3 letters only", value=st.session_state.add_item_text, key="item_typing_box")
        st.session_state.add_item_text = item_typed
        topup_item = None
        if st.session_state.selected_topup_id:
            for x in my_stock:
                if str(x.get("id")) == str(st.session_state.selected_topup_id):
                    topup_item = x
                    break
        if topup_item:
            st.success(f"✅ You picked: {topup_item.get('item')} - Old Qty: {topup_item.get('qty')} | Sell: R{topup_item.get('price')} | Code: {topup_item.get('barcode') or ''}")
            st.write(f"**ADDITION: {topup_item.get('qty')} + New Qty = New Total**")
            add_qty = st.number_input("How many did you buy now? (to ADD ON TOP)", min_value=1, value=12, key="topup_qty")
            new_cost = st.number_input("New Cost Price R - PER 1 ITEM (optional, leave to keep old)", min_value=0.0, value=float(topup_item.get("cost") or 0), key="topup_cost")
            new_price = st.number_input("New Sell Price R - PER 1 ITEM (optional, leave to keep old)", min_value=0.0, value=float(topup_item.get("price") or 0), key="topup_price")
            st.info(f"Preview: {topup_item.get('qty')} + {add_qty} = **{int(topup_item.get('qty') or 0) + add_qty}**")
            c_top1, c_top2 = st.columns(2)
            if c_top1.button("➕ ADD ON TOP - Save", type="primary"):
                old_qty = int(topup_item.get("qty") or 0)
                if old_qty < 0:
                    old_qty = 0
                new_total_qty = old_qty + add_qty
                ok = patch("stock", f"id=eq.{topup_item.get('id')}", {"qty": new_total_qty, "cost": new_cost, "price": new_price})
                if ok:
                    st.session_state.add_item_text = ""
                    st.session_state.selected_topup_id = None
                    st.success(f"Done! {topup_item.get('item')}: {old_qty} + {add_qty} = {new_total_qty} in stock now!")
                    st.rerun()
                else:
                    st.error("Save failed")
            if c_top2.button("❌ Cancel Top-Up"):
                st.session_state.selected_topup_id = None
                st.session_state.add_item_text = ""
                st.rerun()
        elif item_typed.strip() == "":
            st.write("Start typing... e.g. type `swi` for Switch, `co` for Coke")
        else:
            matches = [x for x in my_stock if item_typed.strip().lower() in str(x.get("item") or "").lower() or item_typed.strip() in str(x.get("barcode") or "")]
            if matches:
                st.warning(f"⚠️ I found {len(matches)} - TAP one to ADD ON TOP, don't type more!")
                for m in matches:
                    if st.button(f"👉 TAP TO ADD ON TOP: {m.get('item')} - Old Qty: {m.get('qty')} | R{m.get('price')} | Code: {m.get('barcode') or ''}", key=f"tap_{m.get('id')}"):
                        st.session_state.selected_topup_id = str(m.get("id"))
                        st.session_state.add_item_text = str(m.get("item"))
                        st.rerun()
                st.write("If you want a DIFFERENT item, keep typing to make it different, or clear box.")
            else:
                st.success(f"✅ '{item_typed}' is NEW - safe to add as new item.")
                final_item = item_typed
                final_bc = st.text_input("Barcode - Scan with phone camera then paste here")
                final_qty = st.number_input("Qty - How many did you buy?", min_value=1, value=12)
                final_cost = st.number_input("Cost Price R - PER 1 ITEM, not for all", min_value=0.0, value=0.0)
                final_price = st.number_input("Sell Price R - PER 1 ITEM", min_value=0.0, value=0.0)
                if st.button("Add NEW Stock"):
                    item_clean = str(final_item or "").strip().lower()
                    bc_clean = str(final_bc or "").strip()
                    dup_item = [x for x in my_stock if str(x.get("item") or "").strip().lower() == item_clean]
                    dup_bc = [x for x in my_stock if str(x.get("barcode") or "").strip() == bc_clean and bc_clean != ""]
                    if not item_clean:
                        st.error("Type Item Name!")
                    elif dup_item:
                        st.error("Already exists - TAP it above to Add On Top instead!")
                    elif dup_bc:
                        st.error("⚠️ Barcode already used for: " + str(dup_bc[0].get("item")) + " - TAP that item to Add On Top!")
                    else:
                        ok = post("stock", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": final_item, "qty": final_qty, "cost": final_cost, "price": final_price, "barcode": final_bc})
                        if ok:
                            st.session_state.add_item_text = ""
                            st.success("Added NEW!")
                            st.rerun()
                        else:
                            st.error("Add failed - check Supabase")
        if st.button("🧹 Clear Typing Box"):
            st.session_state.add_item_text = ""
            st.session_state.selected_topup_id = None
            st.rerun()
        st.divider()
        st.subheader(f"Your Stock - {len(my_stock)} items")
        for s in my_stock:
            c1, c2, c3 = st.columns([3, 1, 1])
            c1.write(str(s.get("item")) + " - Qty: " + str(s.get("qty")) + " | Sell: R" + str(s.get("price")) + " | Barcode: " + str(s.get("barcode") or ""))
            if c2.button("➕ Top Up", key=f"topup_list_{s.get('id')}"):
                st.session_state.selected_topup_id = str(s.get("id"))
                st.session_state.add_item_text = str(s.get("item"))
                st.rerun()
            if c3.button("🗑️ Delete", key=f"delstock_{s.get('id')}"):
                dele("stock", f"id=eq.{s.get('id')}")
                st.success("Deleted!")
                st.rerun()
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Tavern", "Item", "Barcode", "Qty", "Cost", "Sell", "Value"])
        for s in my_stock:
            val = float(s.get("price") or 0) * max(0, int(s.get("qty") or 0))
            w.writerow([u.get("name"), s.get("item"), s.get("barcode") or "", s.get("qty"), s.get("cost"), s.get("price"), val])
        st.download_button("Download Stock CSV", data=buf.getvalue(), file_name="stock.csv", mime="text/csv")
    with tab2:
        st.subheader("Basket Till")
        st.info("Owner sales recorded as OWNER")
        if my_stock:
            sel = st.selectbox("Pick Item", [x.get("item") for x in my_stock], key="ob_sel")
            sq = st.number_input("Qty", min_value=1, value=1, key="ob_qty")
            if st.button("Add to Basket"):
                it = [x for x in my_stock if x.get("item") == sel][0]
                found = False
                for b in st.session_state.basket_owner:
                    if b["item"] == sel:
                        b["qty"] = b["qty"] + sq
                        b["total"] = b["qty"] * float(it.get("price") or 0)
                        found = True
                if not found:
                    newb = {"item": sel, "qty": sq, "price": float(it.get("price") or 0), "total": sq * float(it.get("price") or 0), "id": it.get("id"), "stock_qty": it.get("qty")}
                    st.session_state.basket_owner.append(newb)
                st.rerun()
            if st.session_state.basket_owner:
                for b in st.session_state.basket_owner:
                    st.write(str(b["item"]) + " x" + str(b["qty"]) + " = R" + str(round(b["total"], 2)))
                btot = sum(b["total"] for b in st.session_state.basket_owner)
                st.success("TOTAL: R" + str(round(btot, 2)))
                cash = st.number_input("Cash Given", min_value=0.0, value=float(btot), step=10.0, key="ob_cash")
                ch = cash - btot
                st.metric("CHANGE", f"R{ch:.2f}")
                if st.button("PAY + SLIP", type="primary"):
                    if cash < btot:
                        st.error("Cash less!")
                    else:
                        owner_name = str(u.get("owner")) + " (Owner)"
                        for b in st.session_state.basket_owner:
                            post("sales", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": b["item"], "qty": b["qty"], "total": b["total"], "sale_date": str(date.today()), "staff_name": owner_name})
                        for b in st.session_state.basket_owner:
                            new_qty = max(0, int(b["stock_qty"] or 0) - b["qty"])
                            patch("stock", f"id=eq.{b['id']}", {"qty": new_qty})
                        slip = make_slip(u.get("name"), u.get("owner"), st.session_state.basket_owner, btot, cash, ch)
                        st.session_state.last_slip_owner = slip
                        st.success("Paid!")
                        st.session_state.basket_owner = []
                        st.rerun()
                if st.button("Clear Basket"):
                    st.session_state.basket_owner = []
                    st.rerun()
    with tab3:
        for sa in my_sales:
            st.write(str(sa.get("sale_date")) + " - " + str(sa.get("item")) + " x" + str(sa.get("qty")) + " = R" + str(sa.get("total")) + " - by " + str(sa.get("staff_name") or "Unknown"))
    with tab4:
        st.subheader("Staff + Rating - WHO IS WORKING?")
        staff_totals = {}
        for s in my_sales:
            nm = s.get("staff_name") or "Unknown"
            staff_totals[nm] = staff_totals.get(nm, 0) + float(s.get("total") or 0)
        max_total = 0
        for v in staff_totals.values():
            if v > max_total:
                max_total = v
        for sf in my_staff:
            nm = sf.get("name")
            tot = staff_totals.get(nm, 0)
            cnt = 0
            for s in my_sales:
                if str(s.get("staff_name") or "") == str(nm):
                    cnt = cnt + 1
            stars = rating_stars(tot, max_total)
            st.write(str(nm) + " - " + str(sf.get("role")) + " - Sales: " + str(cnt) + " | Total: R" + str(round(tot, 2)) + " | " + stars)
            if st.button("Fire " + str(nm), key=f"fire_{sf.get('id')}"):
                dele("staff", f"id=eq.{sf.get('id')}")
                st.success(str(nm) + " fired!")
                st.rerun()
        for nm, tot in staff_totals.items():
            names = [s.get("name") for s in my_staff]
            if nm not in names:
                stars = rating_stars(tot, max_total)
                st.write(str(nm) + " - Sales Total: R" + str(round(tot, 2)) + " | " + stars)
        st.divider()
        st.subheader("Add Staff")
        sn = st.text_input("Staff Name")
        sr = st.text_input("Role")
        sph = st.text_input("Staff Phone")
        spn = st.text_input("Staff PIN", type="password", max_chars=4)
        if st.button("Add Staff"):
            ok = post("staff", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "name": sn, "role": sr, "phone": sph, "pin": hash_pin(spn)})
            if ok:
                st.success("Staff added! PIN: " + spn)
                st.rerun()
    with tab5:
        st.subheader("LIVE SCAN - Owner")
        live_scanner("owner")
        bc = st.text_input("Scan here - Paste number from phone camera", key="obc")
        if bc:
            fnd = [x for x in my_stock if str(x.get("barcode") or "") == str(bc).strip()]
            if fnd:
                f = fnd[0]
                st.success("Found: " + str(f.get("item")) + " - R" + str(f.get("price")))
                q2 = st.number_input("Qty", min_value=1, value=1, key="scan_qty")
                if st.button("Sell Scanned Item"):
                    tot = float(f.get("price") or 0) * q2
                    owner_name = str(u.get("owner")) + " (Owner)"
                    post("sales", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": f.get("item"), "qty": q2, "total": tot, "sale_date": str(date.today()), "staff_name": owner_name})
                    patch("stock", f"id=eq.{f.get('id')}", {"qty": max(0, int(f.get("qty") or 0) - q2)})
                    st.success("Sale recorded!")
                    st.rerun()
            else:
                st.warning("Barcode NOT in Stock")
    with tab6:
        st.subheader("Payment & Addressing")
        st.write("Tavern: " + str(u.get("name")) + " | Phone: " + str(u.get("phone")))
        opts = ["Cash", "Card", "EFT / Bank Transfer", "PayFast", "SnapScan / Zapper"]
        pm = st.selectbox("Payment Method", opts)
        addr = st.text_input("Tavern Address", value=u.get("tavern_address") or "")
        bn = st.text_input("Bank Name", value=u.get("bank_name") or "")
        an = st.text_input("Account Number", value=u.get("acc_no") or "")
        ah = st.text_input("Account Holder", value=u.get("acc_holder") or "")
        br = st.text_input("Branch Code", value=u.get("branch_code") or "")
        if st.button("Save Payment Details"):
            ok = patch("taverns", f"id=eq.{u.get('id')}", {"tavern_address": addr, "pay_method": pm, "bank_name": bn, "acc_no": an, "acc_holder": ah, "branch_code": br})
            if ok:
                st.success("Saved!")
                st.rerun()
            else:
                st.error("Save FAILED")
    with tab7:
        st.subheader("Staff Accountability - FULL RECORD")
        st.info("Every sale shows WHO sold it. If cash is short, check who was on till.")
        names = ["All"]
        for s in my_sales:
            nm = s.get("staff_name") or "Unknown"
            if nm not in names:
                names.append(nm)
        filt = st.selectbox("Filter by Staff", names)
        filt_sales = []
        for s in my_sales:
            if filt == "All" or str(s.get("staff_name") or "Unknown") == filt:
                filt_sales.append(s)
        for s in filt_sales:
            st.write(str(s.get("sale_date")) + " | " + str(s.get("staff_name") or "Unknown") + " sold " + str(s.get("item")) + " x" + str(s.get("qty")) + " = R" + str(s.get("total")))
        buf2 = io.StringIO()
        w2 = csv.writer(buf2)
        w2.writerow(["Date", "Staff", "Item", "Qty", "Total", "Tavern"])
        for s in filt_sales:
            w2.writerow([s.get("sale_date"), s.get("staff_name") or "Unknown", s.get("item"), s.get("qty"), s.get("total"), u.get("name")])
        st.download_button("Download Staff Records CSV", data=buf2.getvalue(), file_name="staff_records.csv", mime="text/csv")
        st.subheader("Rate Staff Yourself")
        for sf in my_staff:
            rate = st.selectbox("Rate " + str(sf.get("name")), ["⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"], key=f"rate_{sf.get('id')}")
            note = st.text_input("Note for " + str(sf.get("name")), key=f"note_{sf.get('id')}")
            if st.button("Save Rating for " + str(sf.get("name")), key=f"saverate_{sf.get('id')}"):
                st.success("Saved: " + str(sf.get("name")) + " = " + rate + " | Note: " + note)

st.caption(COPYRIGHT)
