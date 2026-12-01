import streamlit as st
import requests
URL = "https://pjfxffjktlfuygexnpoj.supabase.co"
KEY = "sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V2"
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}

st.title("🔍 CONNECTION TEST")
st.write("Testing...")

try:
    r = requests.get(f"{URL}/rest/v1/invite_tokens?select=*", headers=HEADERS, timeout=15)
    st.write("STATUS CODE:", r.status_code)
    st.write("RAW REPLY:")
    st.write(r.text[:2000])
except Exception as e:
    st.write("ERROR:", str(e))
