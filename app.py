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
VAT_RATE = 0.15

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

def vat_breakdown(total_incl):
    ex = total_incl / 1.15
    vat = total_incl - ex
    return ex, vat

def make_slip(tavern, staff, items, total, cash, change):
    ex, vat = vat_breakdown(total)
    lines = []
    lines.append("=" * 32)
    lines.append(str(tavern))
    lines.append("TAVERNPRO SA - TILL SLIP")
    lines.append("=" * 32)
    lines.append("Date: " + datetime.now().strftime("%d/%m/%Y %H:%M"))
    lines.append("Served by: " + str(staff))
    lines.append("-" * 32)
    for b in items:
        lines.append(str(b["item"]) + " x" + str(b["qty"]) + " = R" + str(round(b["total"], 2)))
    lines.append("-" * 32)
    lines.append(f"SUBTOTAL (ex VAT): R{ex:.2f}")
    lines.append(f"VAT 15%: R{vat:.2f}")
    lines.append("TOTAL (incl VAT): R" + str(round(total, 2)))
    lines.append("CASH: R" + str(round(cash, 2)))
    lines.append("CHANGE: R" + str(round(change, 2)))
    lines.append("=" * 32)
    lines.append("Thank you! Come again!")
    return "\n".join(lines)

def print_slip_button(slip_text, key="print1"):
    if not slip_text:
        return
    safe = str(slip_text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")
    html = f"""
    <div style="text-align:center;font-family:Arial">
    <button onclick="printSlip_{key}()" style="background:#00C853;color:white;font-size:22px;font-weight:800;padding:16px 28px;border:none;border-radius:14px;cursor:pointer;width:100%;box-shadow:0 4px 0 #009624">🖨️ PRINT SLIP NOW</button>
    <p style="font-size:13px;color:#333">Press PRINT -> Choose Printer / Bluetooth Thermal Printer / Save as PDF</p>
    <div id="slip-{key}" style="font-family:monospace;font-size:16px;white-space:pre-wrap;border:2px dashed black;padding:15px;margin-top:10px;text-align:left;background:white;color:black;border-radius:10px">{safe}</div>
    </div>
    <script>
    function printSlip_{key}() {{
        var content = document.getElementById('slip-{key}').innerHTML;
        var w = window.open('', '_blank', 'width=400,height=600');
        w.document.write('<html><head><title>Slip</title><style>body{{font-family:monospace;font-size:18px;padding:15px;color:black;background:white}} @media print{{body{{margin:0}}}} </style></head><body>' + content + '<br><br><button onclick="window.print()">PRINT</button></body></html>');
        w.document.close();
        setTimeout(function(){{ w.print(); }}, 500);
    }}
    </script>
    """
    components.html(html, height=380)

def print_day_report_button(tavern_name, sales_today, stock_list, total_today, key="dayrep"):
    rows_html = ""
    for s in sales_today:
        rows_html += f"<tr><td style='border:1px solid #000;padding:6px;color:black'> {s.get('sale_date')}</td><td style='border:1px solid #000;padding:6px;color:black'>{s.get('item')}</td><td style='border:1px solid #000;padding:6px;color:black'>{s.get('qty')}</td><td style='border:1px solid #000;padding:6px;color:black'>R{float(s.get('total') or 0):.2f}</td><td style='border:1px solid #000;padding:6px;color:black'>{s.get('staff_name') or ''}</td></tr>"
    stock_html = ""
    for s in stock_list:
        val = float(s.get("price") or 0) * max(0, int(s.get("qty") or 0))
        stock_html += f"<tr><td style='border:1px solid #000;padding:6px;color:black'>{s.get('item')}</td><td style='border:1px solid #000;padding:6px;color:black'>{s.get('qty')}</td><td style='border:1px solid #000;padding:6px;color:black'>R{float(s.get('price') or 0):.2f}</td><td style='border:1px solid #000;padding:6px;color:black'>R{val:.2f}</td></tr>"
    ex, vat = vat_breakdown(total_today)
    html_content = f"""
    <div style="font-family:Arial;color:black;background:white;padding:15px">
    <h2 style="text-align:center;color:black">🍺 {tavern_name} - DAILY REPORT</h2>
    <p style="text-align:center;color:black">Date: {date.today().strftime('%d/%m/%Y')} | Printed: {datetime.now().strftime('%d/%m/%Y %H:%M')} | TavernPro SA</p>
    <h3 style="color:black">🧾 SALES TODAY</h3>
    <table style="width:100%;border-collapse:collapse;color:black"><tr><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Date</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Item</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Qty</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Total</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Staff</th></tr>{rows_html}</table>
    <p style="color:black"><b>TOTAL SALES TODAY (incl VAT): R{total_today:.2f}</b><br>Subtotal ex VAT: R{ex:.2f} | VAT 15%: R{vat:.2f}</p>
    <h3 style="color:black">📦 STOCK LEFT</h3>
    <table style="width:100%;border-collapse:collapse;color:black"><tr><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Item</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Qty Left</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Sell Price</th><th style="border:1px solid #000;padding:6px;background:#eee;color:black">Value</th></tr>{stock_html}</table>
    <p style="text-align:center;color:black">--- End of Report ---<br>© 2026 TavernPro SA by Sbusiso Malambe</p>
    </div>
    """
    btn_html = f"""
    <div style="text-align:center">
    <button onclick="printDay_{key}()" style="background:#FF6D00;color:white;font-size:20px;font-weight:800;padding:16px 24px;border:none;border-radius:14px;cursor:pointer;width:100%">🖨️ PRINT TODAY'S REPORT - SALES + STOCK - PDF</button>
    <p style="color:#E0E0E0;font-size:13px">Press PRINT -> Save as PDF / Print</p>
    <div id="dayrep-{key}" style="display:none">{html_content}</div>
    </div>
    <script>
    function printDay_{key}() {{
        var content = document.getElementById('dayrep-{key}').innerHTML;
        var w = window.open('', '_blank', 'width=800,height=800');
        w.document.write('<html><head><title>Daily Report</title><style>body{{font-family:Arial;color:black;background:white;padding:20px}} @media print{{body{{margin:0}}}} </style></head><body>' + content + '<br><button onclick="window.print()">PRINT / SAVE PDF</button></body></html>');
        w.document.close();
        setTimeout(function(){{ w.print(); }}, 500);
    }}
    </script>
    """
    components.html(btn_html, height=110)

def print_invoice_button(invoice_text_html, key="inv1"):
    html = f"""
    <div style="text-align:center">
    <button onclick="printInv_{key}()" style="background:#00C853;color:white;font-size:20px;font-weight:800;padding:16px 24px;border:none;border-radius:14px;cursor:pointer;width:100%">🖨️ PRINT INVOICE - PDF</button>
    <p style="color:#E0E0E0;font-size:13px">Press PRINT -> Save as PDF / Print</p>
    <div id="inv-{key}" style="display:none">{invoice_text_html}</div>
    </div>
    <script>
    function printInv_{key}() {{
        var content = document.getElementById('inv-{key}').innerHTML;
        var w = window.open('', '_blank', 'width=700,height=800');
        w.document.write('<html><head><title>Invoice</title><style>body{{font-family:Arial;color:black;background:white;padding:20px}} @media print{{body{{margin:0}}}} </style></head><body>' + content + '<br><button onclick="window.print()">PRINT / SAVE PDF</button></body></html>');
        w.document.close();
        setTimeout(function(){{ w.print(); }}, 500);
    }}
    </script>
    """
    components.html(html, height=110)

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
    <div style="background:#111;padding:16px;border-radius:16px;text-align:center;color:white;border:2px solid #FFB300">
    <h3 style="color:#FFB300">📷 LIVE SCAN - Camera OFF until START</h3>
    <button id="start-KEY" style="background:#00C853;color:white;font-size:18px;font-weight:800;padding:14px 22px;border:none;border-radius:12px">▶️ START SCAN</button>
    <button id="stop-KEY" style="background:#FF3D00;color:white;font-size:18px;font-weight:800;padding:14px 22px;border:none;border-radius:12px;margin-left:10px">⏹️ STOP SCAN</button>
    <div id="reader-KEY" style="width:100%;max-width:400px;margin:10px auto;background:white;border-radius:12px;overflow:hidden"></div>
    <h2 id="result-KEY" style="color:#00FF00">Camera OFF - Press START</h2>
    <p style="color:#ccc">Tip: If camera fails, use your phone Camera app to scan, COPY number and paste below.</p>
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

# ===== FIXED THEME - NO GLOBAL WHITE TEXT BUG =====
st.set_page_config(page_title="TavernPro SA", page_icon="🍺", layout="wide")

st.markdown("""
<style>
/* Background only - DO NOT colour all divs */
.stApp { background-color: #1A120B !important; }
.main .block-container { padding-top: 10px; max-width: 1100px; }
header[data-testid="stHeader"] { background-color: #1A120B !important; }

/* Headings ONLY - gold */
h1, h2 { color: #FFB300 !important; }
h3 { color: #FFD54F !important; }
/* Normal text on dark background - light, but NOT inside white cards */
.stMarkdown p { color: #FFF8E1 !important; }
.stMarkdown li { color: #FFF8E1 !important; }

/* FIXED: Alerts - BLACK text on light bg, with !important on children */
div[data-testid="stAlert"] { background-color: #FFF3E0 !important; border-radius: 14px !important; }
div[data-testid="stAlert"] p, div[data-testid="stAlert"] span, div[data-testid="stAlert"] div { color: #111111 !important; font-weight: 600 !important; }
div[data-testid="stSuccess"] { background-color: #E8F5E9 !important; }
div[data-testid="stSuccess"] p, div[data-testid="stSuccess"] span { color: #111111 !important; }
div[data-testid="stError"] { background-color: #FFEBEE !important; }
div[data-testid="stError"] p, div[data-testid="stError"] span { color: #111111 !important; }
div[data-testid="stWarning"] { background-color: #FFF8E1 !important; }
div[data-testid="stWarning"] p, div[data-testid="stWarning"] span { color: #111111 !important; }
div[data-testid="stInfo"] { background-color: #E3F2FD !important; }
div[data-testid="stInfo"] p, div[data-testid="stInfo"] span { color: #111111 !important; }

/* Buttons - BIG */
.stButton > button {
    background: linear-gradient(135deg, #FF8F00, #FF6D00) !important;
    color: white !important;
    font-size: 18px !important;
    font-weight: 800 !important;
    padding: 14px 18px !important;
    border-radius: 14px !important;
    border: none !important;
    box-shadow: 0 4px 0 #BF360C !important;
    width: 100%;
}
.stButton > button:hover { filter: brightness(1.1); }
div[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #00C853, #00A843) !important;
    box-shadow: 0 4px 0 #00692E !important;
}
/* Button text - always white */
.stButton > button p, .stButton > button span { color: white !important; }

/* Inputs - LOGIN TAB FIX: White bg, BLACK text */
.stTextInput input, .stNumberInput input {
    background-color: white !important; color: #111111 !important;
    font-size: 18px !important; border-radius: 12px !important; min-height: 52px !important;
    -webkit-text-fill-color: #111111 !important;
}
.stTextInput label, .stNumberInput label, .stSelectbox label, .stDateInput label { color: #FFD54F !important; font-weight: 800 !important; font-size: 16px !important; }
div[data-baseweb="select"] { background-color: white !important; }
div[data-baseweb="select"] * { color: #111111 !important; }
div[data-baseweb="select"] input { color: #111111 !important; -webkit-text-fill-color: #111111 !important; }
/* Dropdown menu - white, black text */
div[data-baseweb="popover"] { background-color: white !important; }
div[data-baseweb="popover"] * { color: #111111 !important; }
div[data-baseweb="menu"] { background-color: white !important; }
div[data-baseweb="option"] { background-color: white !important; color: #111111 !important; }

/* Tabs */
.stTabs [data-baseweb="tab"] { font-size: 17px !important; font-weight: 800 !important; color: #FFD54F !important; padding: 12px 14px !important; }
.stTabs [aria-selected="true"] { background: #FF8F00 !important; color: white !important; border-radius: 12px 12px 0 0 !important; }
.stTabs [aria-selected="true"] span { color: white !important; }

/* Sidebar */
section[data-testid="stSidebar"] { background-color: #0D0906 !important; }
section[data-testid="stSidebar"] label { color: #FFD54F !important; }
/* Sidebar select - white */
section[data-testid="stSidebar"] div[data-baseweb="select"] { background-color: white !important; }
section[data-testid="stSidebar"] div[data-baseweb="select"] * { color: #111111 !important; }

/* Checkbox */
.stCheckbox label span { color: #FFF8E1 !important; }

/* Code block - black on white */
pre { background-color: white !important; }
pre code, pre span { color: #111111 !important; }

/* Charts - keep visible */
canvas { background-color: white !important; border-radius: 12px !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div style="background:linear-gradient(135deg,#0D0906 0%,#2B1A0A 60%,#FF6D00 130%);border:3px solid #FFB300;border-radius:20px;padding:18px 18px 14px;text-align:center;margin-bottom:12px;box-shadow:0 8px 30px rgba(0,0,0,0.5)">
  <div style="font-size:44px;line-height:1">🍺</div>
  <div style="font-size:38px;font-weight:900;color:#FFB300;letter-spacing:1px;line-height:1">TAVERNPRO <span style="color:white">SA</span></div>
  <div style="color:#FFE082;font-size:15px;font-weight:700;margin-top:6px">MADE FOR TAVERNS &nbsp;•&nbsp; SELL FAST &nbsp;•&nbsp; KNOW YOUR MONEY &nbsp;•&nbsp; NO PAPER</div>
  <div style="margin-top:10px;display:flex;gap:8px;justify-content:center;flex-wrap:wrap">
    <span style="background:#00C853;color:white;padding:6px 12px;border-radius:20px;font-size:13px;font-weight:800">✅ SELL IN 2 TAPS</span>
    <span style="background:white;color:#111;padding:6px 12px;border-radius:20px;font-size:13px;font-weight:800">📦 STOCK GUARD</span>
    <span style="background:#FFD600;color:#111;padding:6px 12px;border-radius:20px;font-size:13px;font-weight:800">🧾 PRINT SLIP + VAT</span>
  </div>
</div>
""", unsafe_allow_html=True)
st.markdown(f"<p style='text-align:center;color:#BCAAA4 !important;font-size:12px'>{COPYRIGHT} | WhatsApp: 0761156354</p>", unsafe_allow_html=True)

def kpi_card(label, value, color="#FF8F00", sub=""):
    # FIXED: All text inside white card is forced BLACK with inline style + span
    st.markdown(f"""
    <div style="background-color:#FFFFFF !important;border-radius:18px;padding:16px 14px;border-top:6px solid {color};box-shadow:0 4px 14px rgba(0,0,0,0.35);text-align:center">
      <div style="color:#666666 !important;font-size:13px;font-weight:800;letter-spacing:1px">{label}</div>
      <div style="color:#000000 !important;font-size:34px;font-weight:900;line-height:1.1;margin:6px 0">{value}</div>
      <div style="color:#888888 !important;font-size:12px">{sub}</div>
    </div>
    """, unsafe_allow_html=True)

def big_total_box(label, value, bg="#00C853"):
    st.markdown(f"""
    <div style="background-color:{bg};border-radius:16px;padding:16px;text-align:center;box-shadow:0 4px 0 rgba(0,0,0,0.25)">
      <div style="color:#FFFFFF !important;font-size:14px;font-weight:800;letter-spacing:1px">{label}</div>
      <div style="color:#FFFFFF !important;font-size:36px;font-weight:900">{value}</div>
    </div>
    """, unsafe_allow_html=True)

def alert_box(text, bg="#FFF3E0", border="#FF8F00"):
    # FIXED: text is BLACK, not yellow
    st.markdown(f"<div style='background-color:{bg} !important;border-left:6px solid {border};border-radius:12px;padding:14px;color:#000000 !important;font-size:16px;font-weight:700'><span style='color:#000000 !important'>{text}</span></div>", unsafe_allow_html=True)

def white_card(text):
    # FIXED: text is BLACK inside white card
    st.markdown(f"<div style='background-color:#FFFFFF !important;border-radius:12px;padding:12px;margin:6px 0;color:#000000 !important'><span style='color:#000000 !important'>{text}</span></div>", unsafe_allow_html=True)

def dark_text(text):
    st.markdown(f"<p style='color:#FFF8E1 !important'>{text}</p>", unsafe_allow_html=True)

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
if "invoice_items" not in st.session_state:
    st.session_state.invoice_items = []
if "invoice_no" not in st.session_state:
    st.session_state.invoice_no = 1001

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
    st.session_state.invoice_items = []
    st.rerun()

if menu == "Register Tavern":
    st.markdown("<h2 style='color:#FFB300'>📝 Register Your Tavern</h2>", unsafe_allow_html=True)
    alert_box("STEP 1 - PAY FIRST: Pay R199 to get Token.", bg="#FFF176", border="#FF6D00")
    alert_box(PAY_INFO, bg="#E3F2FD", border="#00BCD4")
    dark_text("STEP 2 - Register After Payment")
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
    st.markdown("<h2 style='color:#FFB300'>🔑 Tavern Login (Owner)</h2>", unsafe_allow_html=True)
    alert_box("Enter your Phone + PIN. PIN is 4 digits. Example: Phone 0761156354, PIN 1234", bg="#E3F2FD", border="#00BCD4")
    phone = st.text_input("Phone - e.g. 0761156354")
    pin = st.text_input("PIN - 4 digits", type="password")
    if st.button("Login", type="primary"):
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
    st.markdown("<h2 style='color:#FFB300'>👥 Staff Login</h2>", unsafe_allow_html=True)
    alert_box("Staff: Enter Tavern Phone + Your Phone + Your PIN", bg="#E3F2FD", border="#00BCD4")
    tp = st.text_input("Tavern Phone").strip()
    sp = st.text_input("Your Staff Phone").strip()
    spin = st.text_input("Your Staff PIN", type="password", max_chars=4).strip()
    if st.button("Staff Login", type="primary"):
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
    st.markdown("<h2 style='color:#FFB300'>👑 Admin - Boss of ALL Taverns</h2>", unsafe_allow_html=True)
    pw = st.text_input("Admin Password", type="password")
    if st.button("Admin Login", type="primary"):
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
        td = sum(float(s.get("total") or 0) for s in alls if str(s.get("sale_date")) == str(date.today()))
        an = set(s.get("tavern_name") for s in alls if s.get("tavern_name"))
        c1, c2, c3, c4 = st.columns(4)
        with c1: kpi_card("💰 TOTAL REVENUE", f"R{tr:.2f}", "#00C853")
        with c2: kpi_card("📅 TODAY SALES", f"R{td:.2f}", "#FF8F00")
        with c3: kpi_card("🏪 TOTAL TAVERNS", str(len(allt)), "#FFB300")
        with c4: kpi_card("🟢 ACTIVE TAVERNS", str(len(an)), "#00BCD4")
        for name in an:
            ts = [s for s in alls if s.get("tavern_name") == name]
            tot = sum(float(s.get("total") or 0) for s in ts)
            white_card(f"<b>🟢 {name}</b> | Total: <b>R{round(tot,2)}</b> | Sales: {len(ts)}")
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
        if st.button("Create Token", type="primary"):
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
    st.markdown(f"<h2 style='color:#FFB300'>Hi {su.get('name')} - {tv.get('name')}</h2>", unsafe_allow_html=True)
    dark_text("Role: " + str(su.get("role")) + " | Your sales are recorded under YOUR name")
    ms = get("stock", f"select=*&tavern_id=eq.{tv.get('id')}")
    my = get("sales", f"select=*&tavern_id=eq.{tv.get('id')}")
    my_sales = [s for s in my if str(s.get("staff_name") or "") == str(su.get("name"))]
    today_my = [s for s in my_sales if str(s.get("sale_date")) == str(date.today())]
    my_today_total = sum(float(s.get("total") or 0) for s in today_my)
    my_total = sum(float(s.get("total") or 0) for s in my_sales)
    st.subheader("MY RECORD - " + str(su.get("name")))
    k1, k2, k3 = st.columns(3)
    with k1: kpi_card("💰 MY SALES TODAY", f"R{my_today_total:.2f}", "#00C853")
    with k2: kpi_card("🧾 SALES TODAY", str(len(today_my)), "#FF8F00")
    with k3: kpi_card("🏆 MY TOTAL EVER", f"R{my_total:.2f}", "#FFB300")
    stars = rating_stars(my_today_total, my_today_total if my_today_total > 0 else 1)
    alert_box("Your Rating Today: " + stars, bg="#E3F2FD", border="#00BCD4")
    st.subheader("My Sales List")
    for s in today_my:
        white_card(f"{s.get('item')} x{s.get('qty')} = R{s.get('total')} - by {s.get('staff_name') or su.get('name')}")
    if st.session_state.last_slip:
        st.subheader("🧾 LAST SLIP - PRINT IT")
        st.code(st.session_state.last_slip)
        print_slip_button(st.session_state.last_slip, key="staff1")
        st.download_button("Download Slip", data=st.session_state.last_slip, file_name="slip.txt", mime="text/plain")
    t1, t2, t3 = st.tabs(["🛒 BASKET", "⚡ Single Sell", "📷 LIVE SCAN"])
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
                    white_card(f"{b['item']} x{b['qty']} = R{round(b['total'],2)}")
                btot = sum(b["total"] for b in st.session_state.basket)
                ex, vat = vat_breakdown(btot)
                big_total_box("🧾 TOTAL TO PAY (incl VAT)", f"R{btot:.2f}", "#FF6D00")
                dark_text(f"Subtotal ex VAT: R{ex:.2f} | VAT 15%: R{vat:.2f}")
                cash = st.number_input("Cash Given", min_value=0.0, value=float(btot), step=10.0, key="b_cash")
                ch = cash - btot
                big_total_box("💵 CHANGE", f"R{ch:.2f}", "#00C853")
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
            ex, vat = vat_breakdown(tot)
            dark_text(f"Subtotal ex VAT: R{ex:.2f} | VAT 15%: R{vat:.2f} | Total: R{tot:.2f}")
            cash = st.number_input("Cash Given", min_value=0.0, value=float(tot), step=10.0, key="cash1")
            change = cash - tot
            big_total_box("💵 CHANGE", f"R{change:.2f}", "#00C853")
            if st.button("Record Sale + Slip - MY NAME", type="primary"):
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
                if st.button("Add Scanned to Basket", type="primary"):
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
    st.markdown(f"<h2 style='color:#FFB300'>Welcome {u.get('name')} - TAVERN OWNER 👑</h2>", unsafe_allow_html=True)
    my_sales = get("sales", f"select=*&tavern_id=eq.{u.get('id')}")
    my_stock = get("stock", f"select=*&tavern_id=eq.{u.get('id')}")
    my_staff = get("staff", f"select=*&tavern_id=eq.{u.get('id')}")
    mt = sum(float(s.get("total") or 0) for s in my_sales)
    today_sales = [s for s in my_sales if str(s.get("sale_date")) == str(date.today())]
    mtd = sum(float(s.get("total") or 0) for s in today_sales)
    sv = sum(float(s.get("price") or 0) * max(0, int(s.get("qty") or 0)) for s in my_stock)
    a, b, c = st.columns(3)
    with a: kpi_card("📅 TODAY SALES", f"R{mtd:.2f}", "#00C853", "Money today")
    with b: kpi_card("💰 TOTAL SALES", f"R{mt:.2f}", "#FFB300", "All time")
    with c: kpi_card("📦 STOCK VALUE", f"R{sv:.2f}", "#FF6D00", "Stock in tavern")
    low = [s for s in my_stock if int(s.get("qty") or 0) <= 5]
    if low:
        # FIXED: BLACK text on YELLOW - visible
        alert_box(f"🚨 LOW STOCK - {len(low)} items running out: " + ", ".join([str(x.get('item')) for x in low]), bg="#FFF176", border="#FF6D00")
    st.markdown("<h3 style='color:#FFB300'>🖨️ Print Today's Report</h3>", unsafe_allow_html=True)
    print_day_report_button(u.get("name"), today_sales, my_stock, mtd, key="owner_day")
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
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs(["📦 Stock", "🛒 Basket Till", "🧾 Sales", "👥 Staff + Rating", "📷 LIVE SCAN", "💳 Payment", "👀 Staff Accountability", "🧾 INVOICE + VAT"])
    with tab1:
        st.subheader("Add Stock - Type, TAP, Add On Top")
        alert_box("Type 2-3 letters, TAP item, then type how many you bought - it ADDS on top of old stock. No duplicate.", bg="#E3F2FD", border="#00BCD4")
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
            dark_text(f"ADDITION: {topup_item.get('qty')} + New Qty = New Total")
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
            dark_text("Start typing... e.g. type `swi` for Switch, `co` for Coke")
        else:
            matches = [x for x in my_stock if item_typed.strip().lower() in str(x.get("item") or "").lower() or item_typed.strip() in str(x.get("barcode") or "")]
            if matches:
                st.warning(f"⚠️ I found {len(matches)} - TAP one to ADD ON TOP, don't type more!")
                for m in matches:
                    if st.button(f"👉 TAP TO ADD ON TOP: {m.get('item')} - Old Qty: {m.get('qty')} | R{m.get('price')} | Code: {m.get('barcode') or ''}", key=f"tap_{m.get('id')}"):
                        st.session_state.selected_topup_id = str(m.get("id"))
                        st.session_state.add_item_text = str(m.get("item"))
                        st.rerun()
                dark_text("If you want a DIFFERENT item, keep typing to make it different, or clear box.")
            else:
                st.success(f"✅ '{item_typed}' is NEW - safe to add as new item.")
                final_item = item_typed
                final_bc = st.text_input("Barcode - Scan with phone camera then paste here")
                final_qty = st.number_input("Qty - How many did you buy?", min_value=1, value=12)
                final_cost = st.number_input("Cost Price R - PER 1 ITEM, not for all", min_value=0.0, value=0.0)
                final_price = st.number_input("Sell Price R - PER 1 ITEM", min_value=0.0, value=0.0)
                if st.button("Add NEW Stock", type="primary"):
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
            qty = int(s.get("qty") or 0)
            color = "#C62828" if qty <= 5 else "#2E7D32"
            label = "🔴 LOW" if qty <= 5 else "🟢 OK"
            c1, c2, c3 = st.columns([3, 1, 1])
            c1.markdown(f"<div style='background-color:#FFFFFF !important;border-radius:12px;padding:10px;color:#000000 !important'><b style='color:#000000 !important'>{s.get('item')}</b> - Qty: <b style='color:{color}'>{qty} {label}</b> <span style='color:#000000 !important'>| Sell: R{s.get('price')} | Barcode: {s.get('barcode') or ''}</span></div>", unsafe_allow_html=True)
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
        alert_box("Owner sales recorded as OWNER", bg="#E8F5E9", border="#00C853")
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
                    white_card(f"{b['item']} x{b['qty']} = R{round(b['total'],2)}")
                btot = sum(b["total"] for b in st.session_state.basket_owner)
                ex, vat = vat_breakdown(btot)
                big_total_box("🧾 TOTAL TO PAY (incl VAT)", f"R{btot:.2f}", "#FF6D00")
                dark_text(f"Subtotal ex VAT: R{ex:.2f} | VAT 15%: R{vat:.2f}")
                cash = st.number_input("Cash Given", min_value=0.0, value=float(btot), step=10.0, key="ob_cash")
                ch = cash - btot
                big_total_box("💵 CHANGE", f"R{ch:.2f}", "#00C853")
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
        st.subheader("Sales - Today + All")
        print_day_report_button(u.get("name"), today_sales, my_stock, mtd, key="tab3_day")
        for sa in my_sales:
            white_card(f"{sa.get('sale_date')} - {sa.get('item')} x{sa.get('qty')} = R{sa.get('total')} - by {sa.get('staff_name') or 'Unknown'}")
    with tab4:
        st.subheader("Staff + Rating - WHO IS WORKING?")
        staff_totals = {}
        for s in my_sales:
            nm = s.get("staff_name") or "Unknown"
            staff_totals[nm] = staff_totals.get(nm, 0) + float(s.get("total") or 0)
        max_total = max(staff_totals.values()) if staff_totals else 0
        for sf in my_staff:
            nm = sf.get("name")
            tot = staff_totals.get(nm, 0)
            cnt = sum(1 for s in my_sales if str(s.get("staff_name") or "") == str(nm))
            stars = rating_stars(tot, max_total)
            white_card(f"<b>{nm}</b> - {sf.get('role')} - Sales: {cnt} | Total: <b>R{round(tot,2)}</b> | {stars}")
            if st.button("Fire " + str(nm), key=f"fire_{sf.get('id')}"):
                dele("staff", f"id=eq.{sf.get('id')}")
                st.success(str(nm) + " fired!")
                st.rerun()
        for nm, tot in staff_totals.items():
            names = [s.get("name") for s in my_staff]
            if nm not in names:
                stars = rating_stars(tot, max_total)
                dark_text(str(nm) + " - Sales Total: R" + str(round(tot, 2)) + " | " + stars)
        st.divider()
        st.subheader("Add Staff")
        sn = st.text_input("Staff Name")
        sr = st.text_input("Role")
        sph = st.text_input("Staff Phone")
        spn = st.text_input("Staff PIN", type="password", max_chars=4)
        if st.button("Add Staff", type="primary"):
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
                if st.button("Sell Scanned Item", type="primary"):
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
        dark_text("Tavern: " + str(u.get("name")) + " | Phone: " + str(u.get("phone")))
        opts = ["Cash", "Card", "EFT / Bank Transfer", "PayFast", "SnapScan / Zapper"]
        pm = st.selectbox("Payment Method", opts)
        addr = st.text_input("Tavern Address", value=u.get("tavern_address") or "")
        bn = st.text_input("Bank Name", value=u.get("bank_name") or "")
        an = st.text_input("Account Number", value=u.get("acc_no") or "")
        ah = st.text_input("Account Holder", value=u.get("acc_holder") or "")
        br = st.text_input("Branch Code", value=u.get("branch_code") or "")
        vat_no = st.text_input("VAT Number (if registered, else leave blank)", value=u.get("vat_no") or "")
        if st.button("Save Payment Details", type="primary"):
            ok = patch("taverns", f"id=eq.{u.get('id')}", {"tavern_address": addr, "pay_method": pm, "bank_name": bn, "acc_no": an, "acc_holder": ah, "branch_code": br, "vat_no": vat_no})
            if ok:
                st.success("Saved!")
                st.rerun()
            else:
                st.error("Save FAILED - VAT column may not exist yet, try again without VAT number")
    with tab7:
        st.subheader("Staff Accountability - FULL RECORD")
        alert_box("Every sale shows WHO sold it. If cash is short, check who was on till.", bg="#FFF8E1", border="#FFB300")
        names = ["All"] + list(dict.fromkeys([s.get("staff_name") or "Unknown" for s in my_sales]))
        filt = st.selectbox("Filter by Staff", names)
        filt_sales = [s for s in my_sales if filt == "All" or str(s.get("staff_name") or "Unknown") == filt]
        for s in filt_sales:
            white_card(f"{s.get('sale_date')} | {s.get('staff_name') or 'Unknown'} sold {s.get('item')} x{s.get('qty')} = R{s.get('total')}")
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
    with tab8:
        st.subheader("🧾 INVOICE + VAT - For Customers Who Need Invoice")
        alert_box("For customers who buy in bulk and need an invoice - e.g. stokvel, party, funeral. Prices include VAT 15%.", bg="#E3F2FD", border="#00BCD4")
        cust_name = st.text_input("Customer Name", value="")
        cust_phone = st.text_input("Customer Phone")
        inv_date = st.date_input("Invoice Date", value=date.today())
        if my_stock:
            sel_inv = st.selectbox("Pick Item for Invoice", [x.get("item") for x in my_stock], key="inv_sel")
            q_inv = st.number_input("Qty for Invoice", min_value=1, value=1, key="inv_qty")
            if st.button("Add to Invoice"):
                it = [x for x in my_stock if x.get("item") == sel_inv][0]
                found = False
                for b in st.session_state.invoice_items:
                    if b["item"] == sel_inv:
                        b["qty"] += q_inv
                        b["total"] = b["qty"] * float(it.get("price") or 0)
                        found = True
                if not found:
                    st.session_state.invoice_items.append({"item": sel_inv, "qty": q_inv, "price": float(it.get("price") or 0), "total": q_inv * float(it.get("price") or 0)})
                st.rerun()
            if st.session_state.invoice_items:
                for b in st.session_state.invoice_items:
                    white_card(f"{b['item']} x{b['qty']} @ R{b['price']:.2f} = R{b['total']:.2f}")
                inv_total = sum(b["total"] for b in st.session_state.invoice_items)
                inv_ex, inv_vat = vat_breakdown(inv_total)
                big_total_box("SUBTOTAL (ex VAT)", f"R{inv_ex:.2f}", "#FF8F00")
                big_total_box("VAT 15%", f"R{inv_vat:.2f}", "#00BCD4")
                big_total_box("TOTAL (incl VAT)", f"R{inv_total:.2f}", "#00C853")
                inv_no = st.session_state.invoice_no
                dark_text(f"Invoice No: INV-{inv_no} | Date: {inv_date} | Customer: {cust_name} | Phone: {cust_phone}")
                rows = ""
                for b in st.session_state.invoice_items:
                    rows += f"<tr><td style='border:1px solid #000;padding:8px;color:black'>{b['item']}</td><td style='border:1px solid #000;padding:8px;color:black'>{b['qty']}</td><td style='border:1px solid #000;padding:8px;color:black'>R{b['price']:.2f}</td><td style='border:1px solid #000;padding:8px;color:black'>R{b['total']:.2f}</td></tr>"
                inv_html = f"""
                <div style="font-family:Arial;color:black;background:white;padding:20px">
                <h2 style="text-align:center;color:black">🧾 TAX INVOICE</h2>
                <p style="color:black"><b>{u.get('name')}</b><br>Owner: {u.get('owner')} | Phone: {u.get('phone')} | Address: {u.get('tavern_address') or ''}<br>VAT No: {u.get('vat_no') or 'Not VAT Registered - VAT shown for record'}</p>
                <hr>
                <p style="color:black"><b>Invoice No:</b> INV-{inv_no} | <b>Date:</b> {inv_date}<br><b>Customer:</b> {cust_name} | <b>Phone:</b> {cust_phone}</p>
                <table style="width:100%;border-collapse:collapse;color:black"><tr><th style="border:1px solid #000;padding:8px;background:#eee;color:black">Item</th><th style="border:1px solid #000;padding:8px;background:#eee;color:black">Qty</th><th style="border:1px solid #000;padding:8px;background:#eee;color:black">Price (incl VAT)</th><th style="border:1px solid #000;padding:8px;background:#eee;color:black">Total</th></tr>{rows}</table>
                <p style="text-align:right;color:black"><b>Subtotal (ex VAT): R{inv_ex:.2f}</b><br><b>VAT 15%: R{inv_vat:.2f}</b><br><b style="font-size:20px">TOTAL (incl VAT): R{inv_total:.2f}</b></p>
                <p style="color:black">Payment Method: {u.get('pay_method') or 'Cash'} | Bank: {u.get('bank_name') or ''} | Acc: {u.get('acc_no') or ''}</p>
                <p style="text-align:center;color:black">Thank you! - TavernPro SA</p>
                </div>
                """
                print_invoice_button(inv_html, key="owner_inv")
                c_inv1, c_inv2 = st.columns(2)
                if c_inv1.button("✅ SAVE INVOICE + Reduce Stock", type="primary"):
                    for b in st.session_state.invoice_items:
                        post("sales", {"tavern_id": u.get("id"), "tavern_name": u.get("name"), "item": b["item"], "qty": b["qty"], "total": b["total"], "sale_date": str(inv_date), "staff_name": str(u.get("owner")) + " (Owner) - INVOICE INV-" + str(inv_no)})
                        st_item = [x for x in my_stock if x.get("item") == b["item"]]
                        if st_item:
                            patch("stock", f"id=eq.{st_item[0].get('id')}", {"qty": max(0, int(st_item[0].get("qty") or 0) - b["qty"])})
                    st.session_state.invoice_no += 1
                    st.session_state.invoice_items = []
                    st.success(f"Invoice INV-{inv_no} saved! Next invoice will be INV-{st.session_state.invoice_no}")
                    st.rerun()
                if c_inv2.button("Clear Invoice"):
                    st.session_state.invoice_items = []
                    st.rerun()

st.caption(COPYRIGHT)
