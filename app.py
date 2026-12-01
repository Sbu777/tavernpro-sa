import streamlit as st,requests
from datetime import date
import csv,io,pandas as pd
URL="https://pjfxffjktlfuygexnpoj.supabase.co";KEY="sb_publishable_rtt27KyRg4XbaoXGzj4EZA_S611-t2V";H={"apikey":KEY,"Authorization":f"Bearer {KEY}","Content-Type":"application/json","Prefer":"return=representation"}
def get(t,q="select=*"):
 try:
  r=requests.get(f"{URL}/rest/v1/{t}?{q}",headers=H,timeout=15);j=r.json();return j if isinstance(j,list) else []
 except:return []
def post(t,d):
 try:return requests.post(f"{URL}/rest/v1/{t}",headers=H,json=d,timeout=15).status_code in [200,201]
 except:return False
def patch(t,q,d):
 try:return requests.patch(f"{URL}/rest/v1/{t}?{q}",headers=H,json=d,timeout=15).status_code in [200,204]
 except:return False
def dele(t,q):
 try:return requests.delete(f"{URL}/rest/v1/{t}?{q}",headers=H,timeout=15).status_code in [200,204]
 except:return False
st.set_page_config(page_title="TavernPro",page_icon="🍺");st.title("🍺 TavernPro SA")
if "user" not in st.session_state:st.session_state.user=None
if "staff_user" not in st.session_state:st.session_state.staff_user=None
if "is_admin" not in st.session_state:st.session_state.is_admin=False
menu=st.sidebar.selectbox("Menu",["Staff Dashboard","Logout"] if st.session_state.staff_user else ["Dashboard","Logout"] if st.session_state.user else ["Register Tavern","Tavern Login","Staff Login","Admin Login"])
if menu=="Logout":st.session_state.user=None;st.session_state.staff_user=None;st.session_state.is_admin=False;st.rerun()
if menu=="Register Tavern":
 st.header("📝 Register Your Tavern");code=st.text_input("Invite Token").strip();tname=st.text_input("Tavern Name");phone=st.text_input("Phone");owner=st.text_input("Owner Name");pin=st.text_input("Create 4-digit PIN",type="password",max_chars=4)
 if st.button("Register Tavern",type="primary"):
  if not all([code,tname,phone,owner,pin]):st.error("Fill ALL fields")
  else:
   toks=get("invite_tokens",f"select=*&code=eq.{code}")
   if not toks:st.error("Token NOT FOUND")
   elif toks[0].get("is_used"):st.error("Token already USED!")
   elif post("taverns",{"name":tname,"phone":phone,"owner":owner,"pin":pin,"token_code":code,"is_active":True}):patch("invite_tokens",f"code=eq.{code}",{"is_used":True,"used_by":tname});st.success(f"🎉 Welcome {tname}! Login with PIN {pin}")
   else:st.error("Register failed")
if menu=="Tavern Login":
 st.header("🔑 Tavern Login (Owner)");phone=st.text_input("Phone");pin=st.text_input("PIN",type="password")
 if st.button("Login"):
  rows=get("taverns",f"select=*&phone=eq.{phone}&pin=eq.{pin}")
  if not rows:st.error("Wrong phone / PIN")
  elif rows[0].get("is_active")==False:st.error("⛔ BLOCKED")
  else:st.session_state.user=rows[0];st.rerun()
if menu=="Staff Login":
 st.header("👥 Staff Login - Sales Only");tp=st.text_input("Tavern Phone").strip();sp=st.text_input("Your Staff Phone").strip();spin=st.text_input("Your Staff PIN",type="password",max_chars=4).strip()
 if st.button("Staff Login"):
  taverns=get("taverns",f"select=*&phone=eq.{tp}")
  if not taverns:st.error("Tavern phone not found")
  else:
   matched=None;mt=None
   for tv in taverns:
    for s in get("staff",f"select=*&tavern_id=eq.{tv.get('id')}&phone=eq.{sp}"):
     if str(s.get("pin") or "").strip()==str(spin).strip():matched=s;mt=tv;break
    if matched:break
   if not matched:
    for s in get("staff",f"select=*&phone=eq.{sp}"):
     if str(s.get("pin") or "").strip()==str(spin).strip():matched=s;by=get("taverns",f"select=*&id=eq.{s.get('tavern_id')}");mt=by[0] if by else taverns[0];break
   if not matched:st.error("Wrong staff phone / PIN")
   else:st.session_state.staff_user={**matched,"tavern":mt};st.rerun()
if menu=="Admin Login":
 st.header("👑 Admin");pw=st.text_input("Admin Password",type="password")
 if st.button("Admin Login"):
  if pw=="admin123":st.session_state.is_admin=True;st.rerun()
  else:st.error("Wrong password")
 if st.session_state.is_admin:
  st.subheader("💰 MONEY BOARD");alls=get("sales","select=*");allt=get("taverns","select=*");alltok=get("invite_tokens","select=*");tr=sum(float(s.get("total") or 0) for s in alls);td=sum(float(s.get("total") or 0) for s in alls if str(s.get("sale_date"))==str(date.today()));an=set(s.get("tavern_name") for s in alls if s.get("tavern_name"));c1,c2,c3,c4=st.columns(4);c1.metric("💰 Total Revenue",f"R{tr:.2f}");c2.metric("📅 Today's Sales",f"R{td:.2f}");c3.metric("🏪 Total Taverns",len(allt));c4.metric("🟢 Active Taverns",len(an))
  for name in an:
   ts=[s for s in alls if s.get("tavern_name")==name];st.write(f"🟢 **{name}** | Total: R{sum(float(s.get('total') or 0) for s in ts):.2f} | Sales: {len(ts)}")
  st.subheader("🏪 All Taverns")
  for tv in allt:
   b=tv.get("is_active")==False;col1,col2=st.columns([3,1]);col1.write(f"🏪 {tv.get('name')} | {tv.get('phone')} | {tv.get('owner')} | {'⛔ BLOCKED' if b else '✅ Active'}")
   if col2.button("✅ Unblock" if b else "🚫 Block",key=f"blk_{tv.get('id')}"):patch("taverns",f"id=eq.{tv.get('id')}",{"is_active":not b});st.rerun()
  st.subheader("🎟️ Create Invite Token");nc=st.text_input("New Token Code",value="00002");nt=st.text_input("Tavern Name for Token");nph=st.text_input("Phone for Token")
  if st.button("Create Token"):
   if post("invite_tokens",{"code":nc,"tavern_name":nt,"phone":nph,"amount":199,"is_used":False,"used_by":nt}):st.success(f"Token {nc} created!");st.rerun()
   else:st.error("Failed")
  for t in alltok:st.write(f"**{t.get('code')}** | {t.get('tavern_name') or t.get('used_by')} | Used: {t.get('is_used')}")
# --- STAFF DASHBOARD WITH CASH / CHANGE CALCULATOR ---
if menu=="Staff Dashboard" and st.session_state.staff_user:
 su=st.session_state.staff_user;tv=su.get("tavern") or {};st.header(f"👋 Hi {su.get('name')} - {tv.get('name')}");st.write(f"Role: {su.get('role')} | SALES ONLY");ms=get("stock",f"select=*&tavern_id=eq.{tv.get('id')}");my=get("sales",f"select=*&tavern_id=eq.{tv.get('id')}");today_sales=[s for s in my if str(s.get("sale_date"))==str(date.today())];today_total=sum(float(s.get("total") or 0) for s in today_sales)
 # Small Cash Dashboard
 st.subheader("🧾 Cash Till Today")
 k1,k2,k3=st.columns(3);k1.metric("💰 Money IN (Sales)",f"R{today_total:.2f}");k2.metric("🧾 No. of Sales",len(today_sales));k3.metric("💵 Cash in Till",f"R{today_total:.2f}")
 t1,t2=st.tabs(["💰 Sell + Change","📷 Scanner Sell + Change"])
 with t1:
  if ms:
   sel=st.selectbox("Item",[x.get("item") for x in ms],key="ss");sq=st.number_input("Qty Sold",min_value=1,value=1,key="sq");it=[x for x in ms if x.get("item")==sel][0];tot=float(it.get("price") or 0)*sq
   st.info(f"💰 To Pay: R{tot:.2f}  |  Price each: R{float(it.get('price') or 0):.2f}")
   cash=st.number_input("💵 Cash Given by Customer (R)",min_value=0.0,value=float(tot),step=10.0,key="cash1")
   change=cash-tot
   c1,c2,c3=st.columns(3);c1.metric("💰 To Pay",f"R{tot:.2f}");c2.metric("💵 Cash Given",f"R{cash:.2f}");c3.metric("💸 CHANGE to Give Back",f"R{change:.2f}")
   if change<0:st.error(f"❌ Short R{abs(change):.2f} - ask for more money!")
   elif change==0:st.success("✅ Exact amount - No change!")
   else:st.success(f"✅ Give customer R{change:.2f} change")
   if st.button("✅ Record Sale + Change"):
    if cash<tot:st.error("Cash given is less than total!")
    else:post("sales",{"tavern_id":tv.get("id"),"tavern_name":tv.get("name"),"item":sel,"qty":sq,"total":tot,"sale_date":str(date.today())});patch("stock",f"id=eq.{it.get('id')}",{"qty":int(it.get("qty") or 0)-sq});st.success(f"✅ Sale R{tot:.2f} | Cash R{cash:.2f} | Change R{change:.2f}");st.rerun()
  else:st.info("No stock yet - ask owner to add stock")
  st.subheader("Today's Sales")
  for sa in today_sales:st.write(f"{sa.get('item')} x{sa.get('qty')} = R{sa.get('total')}")
 with t2:
  st.write("📷 Point camera at bottle barcode, OR type it below");pic=st.camera_input("📷 Scan Barcode",key="staff_cam")
  if pic:st.success("✅ Photo captured! Now type barcode numbers below.")
  bc=st.text_input("Type Barcode",key="sb")
  if bc:
   fnd=[x for x in ms if str(x.get("barcode") or "")==str(bc).strip()]
   if fnd:
    f=fnd[0];st.success(f"✅ {f.get('item')} — R{f.get('price')} — Left: {f.get('qty')}");q2=st.number_input("Qty",min_value=1,value=1,key="sq2");tot2=float(f.get("price") or 0)*q2;cash2=st.number_input("💵 Cash Given (R)",min_value=0.0,value=float(tot2),step=10.0,key="cash2");ch2=cash2-tot2;c1,c2,c3=st.columns(3);c1.metric("💰 To Pay",f"R{tot2:.2f}");c2.metric("💵 Cash Given",f"R{cash2:.2f}");c3.metric("💸 CHANGE",f"R{ch2:.2f}")
    if st.button("✅ Sell Scanned + Change"):
     if cash2<tot2:st.error("Cash given is less than total!")
     else:post("sales",{"tavern_id":tv.get("id"),"tavern_name":tv.get("name"),"item":f.get("item"),"qty":q2,"total":tot2,"sale_date":str(date.today())});patch("stock",f"id=eq.{f.get('id')}",{"qty":int(f.get("qty") or 0)-q2});st.success(f"✅ Sale R{tot2:.2f} | Change R{ch2:.2f}");st.rerun()
   else:st.warning("Barcode not found - ask owner to add it")
if menu=="Dashboard" and st.session_state.user:
 u=st.session_state.user;st.header(f"Welcome {u.get('name')} 🍻");my_sales=get("sales",f"select=*&tavern_id=eq.{u.get('id')}");my_stock=get("stock",f"select=*&tavern_id=eq.{u.get('id')}");my_staff=get("staff",f"select=*&tavern_id=eq.{u.get('id')}");mt=sum(float(s.get("total") or 0) for s in my_sales);mtd=sum(float(s.get("total") or 0) for s in my_sales if str(s.get("sale_date"))==str(date.today()));sv=sum(float(s.get("price") or 0)*int(s.get("qty") or 0) for s in my_stock);a,b,c=st.columns(3);a.metric("Today's Sales",f"R{mtd:.2f}");b.metric("Total Sales",f"R{mt:.2f}");c.metric("Stock Value",f"R{sv:.2f}")
 st.subheader("📊 Graphs - Sales & Stock")
 if my_sales:
  df=pd.DataFrame(my_sales);st.write("**💰 Sales per Item**");st.bar_chart(df.groupby("item")["total"].sum());st.write("**📈 Sales per Day**");st.line_chart(df.groupby("sale_date")["total"].sum())
 else:st.info("No sales yet.")
 if my_stock:
  df2=pd.DataFrame(my_stock);st.write("**📦 Stock Left per Item**");st.bar_chart(df2.set_index("item")["qty"])
 tab1,tab2,tab3,tab4,tab5=st.tabs(["📦 Stock","💰 Sales","👥 Staff","📷 Scanner","💳 Payment & Address"])
 with tab1:
  item=st.text_input("Item");bc2=st.text_input("Barcode");qty=st.number_input("Qty",min_value=1,value=12);cost=st.number_input("Cost Price R",min_value=0.0,value=0.0);price=st.number_input("Sell Price R",min_value=0.0,value=0.0)
  if st.button("Add Stock"):
   if post("stock",{"tavern_id":u.get("id"),"tavern_name":u.get("name"),"item":item,"qty":qty,"cost":cost,"price":price,"barcode":bc2}):st.success("Added!");st.rerun()
   else:st.error("Add Stock FAILED")
  for s in my_stock:st.write(f"{s.get('item')} — Qty: {s.get('qty')} | Sell: R{s.get('price')} | Barcode: {s.get('barcode') or 'No barcode'}")
  buf=io.StringIO();w=csv.writer(buf);w.writerow(["Tavern","Item","Barcode","Qty","Cost","Sell","Value"])
  for s in my_stock:w.writerow([u.get("name"),s.get("item"),s.get("barcode") or "",s.get("qty"),s.get("cost"),s.get("price"),float(s.get("price") or 0)*int(s.get("qty") or 0)])
  st.download_button("📥 Download Stock (CSV)",data=buf.getvalue(),file_name=f"{u.get('name')}_stock_{date.today()}.csv",mime="text/csv")
 with tab2:
  if my_stock:
   sel=st.selectbox("Item",[x.get("item") for x in my_stock]);sq=st.number_input("Qty Sold",min_value=1,value=1)
   if st.button("Record Sale"):
    it=[x for x in my_stock if x.get("item")==sel][0];tot=float(it.get("price") or 0)*sq;post("sales",{"tavern_id":u.get("id"),"tavern_name":u.get("name"),"item":sel,"qty":sq,"total":tot,"sale_date":str(date.today())});patch("stock",f"id=eq.{it.get('id')}",{"qty":int(it.get("qty") or 0)-sq});st.success(f"Sale R{tot} recorded!");st.rerun()
  for sa in my_sales:st.write(f"{sa.get('sale_date')} — {sa.get('item')} x{sa.get('qty')} = R{sa.get('total')}")
 with tab3:
  st.subheader("👥 Staff Dashboard");st.metric("👥 Total Staff",len(my_staff))
  for sf in my_staff:
   c1,c2=st.columns([3,1]);c1.write(f"👤 {sf.get('name')} — {sf.get('role')} — {sf.get('phone')} — PIN: {sf.get('pin') or 'No PIN'}")
   if c2.button("🔥 Fire",key=f"fire_{sf.get('id')}"):dele("staff",f"id=eq.{sf.get('id')}");st.success(f"{sf.get('name')} fired!");st.rerun()
  sb=io.StringIO();sw=csv.writer(sb);sw.writerow(["Tavern","Name","Role","Phone","PIN"])
  for sf in my_staff:sw.writerow([u.get("name"),sf.get("name"),sf.get("role"),sf.get("phone"),sf.get("pin")])
  st.download_button("📥 Download Staff (CSV)",data=sb.getvalue(),file_name=f"{u.get('name')}_staff_{date.today()}.csv",mime="text/csv")
  st.divider();st.subheader("➕ Add Staff");sn=st.text_input("Staff Name");sr=st.text_input("Role");sph=st.text_input("Staff Phone");spn=st.text_input("Staff PIN",type="password",max_chars=4)
  if st.button("Add Staff"):
   if post("staff",{"tavern_id":u.get("id"),"tavern_name":u.get("name"),"name":sn,"role":sr,"phone":sph,"pin":spn}):st.success("Staff added!");st.rerun()
   else:st.error("Add Staff FAILED")
 with tab4:
  st.subheader("📷 Scanner");pic=st.camera_input("Scan Barcode / QR")
  if pic:st.success("Photo captured.")
  bc=st.text_input("Or type Barcode / QR Code manually")
  if bc:
   fnd=[x for x in my_stock if str(x.get("barcode") or "")==str(bc).strip()]
   if fnd:
    f=fnd[0];st.success(f"✅ {f.get('item')} — R{f.get('price')} — Left: {f.get('qty')}");q2=st.number_input("Qty to Sell",min_value=1,value=1,key="scan_qty")
    if st.button("Sell Scanned Item"):
     tot=float(f.get("price") or 0)*q2;post("sales",{"tavern_id":u.get("id"),"tavern_name":u.get("name"),"item":f.get("item"),"qty":q2,"total":tot,"sale_date":str(date.today())});patch("stock",f"id=eq.{f.get('id')}",{"qty":int(f.get("qty") or 0)-q2});st.success(f"Sale R{tot} recorded!");st.rerun()
   else:
    st.warning("Barcode NOT in Stock yet.");si=st.text_input("Product Name for this Barcode");spr=st.number_input("Sell Price R",min_value=0.0,value=0.0)
    if st.button("Save Scanned Item") and si:post("stock",{"tavern_id":u.get("id"),"tavern_name":u.get("name"),"item":si,"qty":1,"cost":0,"price":spr,"barcode":bc});st.success("Scanned saved!");st.rerun()
 with tab5:
  st.subheader("💳 Payment & Addressing");st.write(f"Tavern: **{u.get('name')}** | Phone: {u.get('phone')}")
  if u.get("tavern_address") or u.get("bank_name"):st.success(f"✅ Saved: {u.get('tavern_address') or ''} | {u.get('pay_method') or ''} | {u.get('bank_name') or ''} | {u.get('acc_holder') or ''}")
  else:st.info("No payment details saved yet.")
  opts=["Cash","Card","EFT / Bank Transfer","PayFast","SnapScan / Zapper"];pm=st.selectbox("Payment Method",opts,index=opts.index(u.get("pay_method")) if u.get("pay_method") in opts else 0);addr=st.text_input("Tavern Address / Location",value=u.get("tavern_address") or "");bn=st.text_input("Bank Name",value=u.get("bank_name") or "");an=st.text_input("Account Number",value=u.get("acc_no") or "");ah=st.text_input("Account Holder",value=u.get("acc_holder") or "");br=st.text_input("Branch Code",value=u.get("branch_code") or "")
  if st.button("Save Payment Details"):
   if patch("taverns",f"id=eq.{u.get('id')}",{"tavern_address":addr,"pay_method":pm,"bank_name":bn,"acc_no":an,"acc_holder":ah,"branch_code":br}):st.session_state.user.update({"tavern_address":addr,"pay_method":pm,"bank_name":bn,"acc_no":an,"acc_holder":ah,"branch_code":br});st.success("✅ Saved!");st.rerun()
   else:st.error("Save FAILED - run ALTER TABLE SQL")
 
