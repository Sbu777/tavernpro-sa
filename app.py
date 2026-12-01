import streamlit as st
import requests
from datetime import date

URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
# 👇 PASTE THE SAME KEY THAT GAVE YOU 200 HERE 👇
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

st.set_page_config(page_title="TavernPro", page_icon="🍺")
st.title("🍺 TavernPro SA")

if "user" not in st.session_state: st.session_state.user=None
if "is_admin" not in st.session_state: st.session_state.is_admin=False

menu = st.sidebar.selectbox("Menu", ["Register Tavern", "Tavern Login", "Admin Login"] if not st.session_state.user else ["Dashboard", "Logout"])
if menu=="Logout":
    st.session_state.user=None; st.session_state.is_admin=False; st.rerun()

# --- REGISTER ---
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
                if post("taverns", {"name": tname, "phone": phone, "owner": owner, "pin": pin, "token_code": code}):
                    patch("invite_tokens", f"code=eq.{code}", {"is_used": True, "used_by": tname})
                    st.success(f"🎉 Welcome {tname}! Now Login with PIN {pin}")
                else: st.error("Register failed - try again")

# --- TAVERN LOGIN ---
if menu=="Tavern Login":
    st.header("🔑 Tavern Login")
    phone = st.text_input("Phone")
    pin = st.text_input("PIN", type="password")
    if st.button("Login"):
        rows = get("taverns", f"select=*&phone=eq.{phone}&pin=eq.{pin}")
        if rows: st.session_state.user=rows[0]; st.rerun()
        else: st.error("Wrong phone / PIN")

# --- ADMIN LOGIN ---
if menu=="Admin Login":
    st.header("👑 Admin")
    pw = st.text_input("Admin Password", type="password")
    if st.button("Admin Login"):
        if pw=="admin123": st.session_state.is_admin=True; st.rerun()
        else: st.error("Wrong password")
    if st.session_state.is_admin:
        st.success("Admin logged in!")
        st.subheader("🎟️ Create Invite Token")
        nc = st.text_input("New Token Code", value="00002")
        nt = st.text_input("Tavern Name for Token")
        nph = st.text_input("Phone for Token")
        if st.button("Create Token"):
            if post("invite_tokens", {"code": nc, "tavern_name": nt, "phone": nph, "amount": 199, "is_used": False, "used_by": nt}):
                st.success(f"Token {nc} created!"); st.rerun()
            else: st.error("Failed - maybe code already exists")
        st.subheader("All Tokens")
        toks = get("invite_tokens", "select=*&order=id.desc")
        if not toks: st.info("No tokens yet")
        for t in toks:
            st.write(f"**{t.get('code')}** | {t.get('tavern_name') or t.get('used_by')} | Used: {t.get('is_used')} | R{t.get('amount',199)}")
        st.subheader("All Taverns")
        for tv in get("taverns", "select=*&order=id.desc"):
            st.write(f"🏪 {tv.get('name')} | {tv.get('phone')} | Owner: {tv.get('owner')}")
        st.metric("Total Tokens", len(toks))

# --- DASHBOARD ---
if menu=="Dashboard" and st.session_state.user:
    u = st.session_state.user
    st.header(f"Welcome {u.get('name')} 🍻")
    tab1, tab2, tab3 = st.tabs(["📦 Stock", "💰 Sales", "👥 Staff"])
    with tab1:
        st.subheader("Add Stock")
        item = st.text_input("Item (e.g. Castle 750ml)")
        qty = st.number_input("Qty", min_value=1, value=12)
        cost = st.number_input("Cost Price R", min_value=0.0, value=0.0)
        price = st.number_input("Sell Price R", min_value=0.0, value=0.0)
        if st.button("Add Stock"):
            post("stock", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": item, "qty": qty, "cost": cost, "price": price})
            st.success("Added!"); st.rerun()
        for s in get("stock", f"select=*&tavern_id=eq.{u.get('id')}&order=id.desc"):
            st.write(f"{s.get('item')} — Qty: {s.get('qty')} | Sell: R{s.get('price')}")
    with tab2:
        st.subheader("Record Sale")
        items = get("stock", f"select=*&tavern_id=eq.{u.get('id')}")
        if items:
            sel = st.selectbox("Item", [x.get("item") for x in items])
            sq = st.number_input("Qty Sold", min_value=1, value=1)
            if st.button("Record Sale"):
                it = [x for x in items if x.get("item")==sel][0]
                total = float(it.get("price") or 0)*sq
                post("sales", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": sel, "qty": sq, "total": total, "sale_date": str(date.today())})
                patch("stock", f"id=eq.{it.get('id')}", {"qty": int(it.get("qty") or 0)-sq})
                st.success(f"Sale R{total} recorded!"); st.rerun()
        for sa in get("sales", f"select=*&tavern_id=eq.{u.get('id')}&order=id.desc"):
            st.write(f"{sa.get('sale_date')} — {sa.get('item')} x{sa.get('qty')} = R{sa.get('total')}")
    with tab3:
        st.subheader("Add Staff")
        sname = st.text_input("Staff Name")
        srole = st.text_input("Role")
        sphone = st.text_input("Staff Phone")
        if st.button("Add Staff"):
            post("staff", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "name": sname, "role": srole, "phone": sphone})
            st.success("Staff added!"); st.rerun()
        for sf in get("staff", f"select=*&tavern_id=eq.{u.get('id')}"):
            st.write(f"👤 {sf.get('name')} — {sf.get('role')} — {sf.get('phone')}")
