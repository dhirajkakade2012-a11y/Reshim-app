import streamlit as st
from supabase import create_client
import pandas as pd
import time

# --- SUPABASE CONNECTION (Streamlit Secrets se surakshit) ---
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Dhotra Reshim Sheti", page_icon="🐛", layout="wide")

# --- SESSION STATE ---
if "user" not in st.session_state:
    st.session_state.user = None
if "privacy_mode" not in st.session_state:
    st.session_state.privacy_mode = False

# --- LOGIN SCREEN ---
if st.session_state.user is None:
    st.title("🐛 Dhotra Reshim Sheti — Management Portal")
    st.subheader("Login karein")
    
    col1, col2 = st.columns([1, 2])
    with col1:
        username = st.text_input("User Name", placeholder="e.g. Dhiraj / Nikhil")
        pin = st.text_input("Login PIN", type="password", max_chars=6)
        if st.button("Login", type="primary", use_container_width=True):
            try:
                res = supabase.table("app_users").select("*").eq("username", username.strip()).eq("pin", pin.strip()).eq("is_active", True).execute()
                if res.data:
                    st.session_state.user = res.data[0]
                    st.rerun()
                else:
                    st.error("❌ Galat Username ya PIN (ya account blocked hai).")
            except Exception as e:
                st.error(f"Database connection error: {e}")
    st.stop()

# --- LOGGED IN USER DETAILS ---
user = st.session_state.user

# Top Bar
top1, top2, top3 = st.columns([3, 1, 1])
with top1:
    st.markdown(f"### 🐛 Dhotra Reshim Sheti | User: **{user['username']}** (`{user['role'].upper()}`)")
with top2:
    st.session_state.privacy_mode = st.toggle("🔒 Hide ₹ (Office Mode)", value=st.session_state.privacy_mode)
with top3:
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()

st.divider()

# Dynamic Tabs based on Admin Permissions
tab_names = ["📊 Dashboard"]
if user["can_add_log"]:
    tab_names.append("📝 Daily Update & Photo")
if user["can_add_expense"] or user["can_view_hisab"]:
    tab_names.append("💰 Hisab-Kitab")
if user["can_view_cctv"]:
    tab_names.append("📹 Live CCTV")
if user["role"] == "admin":
    tab_names.append("⚙️ Admin Control")

tabs = st.tabs(tab_names)
tab_idx = 0

# ================= TAB 1: DASHBOARD =================
with tabs[tab_idx]:
    tab_idx += 1
    if user["can_view_temp"]:
        st.subheader("🌡️ Live Shed Climate (Amravati Shed)")
        climate = supabase.table("shed_climate").select("*").order("id", desc=True).limit(1).execute()
        if climate.data:
            temp = float(climate.data[0]["temperature"])
            hum = float(climate.data[0]["humidity"])
            rec_time = climate.data[0]["recorded_at"][:16].replace("T", " ")
            
            c1, c2, c3 = st.columns(3)
            temp_status = "✅ Ideal (24-28°C)" if 24 <= temp <= 28 else "⚠️ Alert! Check Cooler/Heater"
            hum_status = "✅ Ideal (70-85%)" if 70 <= hum <= 85 else "⚠️ Alert! Adjust Humidity"
            
            c1.metric("Temperature", f"{temp} °C", temp_status)
            c2.metric("Humidity", f"{hum} %", hum_status)
            c3.metric("Last Sensor Sync", rec_time, "ESP32 Online")
    
    st.subheader("📸 Latest Farm / Rearing Updates")
    logs = supabase.table("daily_logs").select("*").order("id", desc=True).limit(5).execute()
    if logs.data:
        for item in logs.data:
            with st.container(border=True):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(f"**{item['log_date']}** | Batch: **{item['batch_name']}** ({item['instar_stage']})")
                    st.write(f"**Kaam:** {item['activity']} — {item['notes']}")
                    st.caption(f"Updated by: {item['updated_by']}")
                with col_b:
                    if item.get("photo_url"):
                        st.image(item["photo_url"], width=150)
    else:
        st.info("Abhi tak koi daily update nahi dala gaya hai.")

# ================= TAB 2: DAILY UPDATE & PHOTO =================
if user["can_add_log"]:
    with tabs[tab_idx]:
        tab_idx += 1
        st.subheader("📝 Naya Rearing / Farm Update Dalein")
        with st.form("daily_log_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            batch_name = c1.text_input("Batch Name", value="Batch-01 (2026)")
            instar_stage = c2.selectbox("Stage / Instar", ["1st Instar (Chawki)", "2nd Instar", "3rd Instar", "4th Instar", "5th Instar", "Spinning (Chandrika)", "Cocoon Harvest", "Mulberry Farm Work"])
            activity = st.selectbox("Aaj Ka Mukhya Kaam", ["Mulberry Feeding", "Bed Cleaning", "Lime / Vijetha Dusting", "Disinfection Spray", "Irrigation / Fertilizer", "Health / Disease Check", "Other"])
            notes = st.text_area("Details / Notes", placeholder="Keedon ki growth kaisi hai, kitne kg patte diye, etc.")
            photo = st.file_uploader("📷 Shed ya Keedon ki Photo Upload Karein (Optional)", type=["jpg", "jpeg", "png"])
            
            if st.form_submit_button("Save Update", type="primary"):
                photo_url = None
                if photo is not None:
                    file_name = f"{int(time.time())}_{photo.name}"
                    supabase.storage.from_("shed_photos").upload(file_name, photo.getvalue(), {"content-type": photo.type})
                    photo_url = supabase.storage.from_("shed_photos").get_public_url(file_name)
                
                supabase.table("daily_logs").insert({
                    "batch_name": batch_name,
                    "instar_stage": instar_stage,
                    "activity": activity,
                    "notes": notes,
                    "photo_url": photo_url,
                    "updated_by": user["username"]
                }).execute()
                st.success("✅ Daily Update aur Photo save ho gayi!")
                time.sleep(1)
                st.rerun()

# ================= TAB 3: HISAB-KITAB =================
if user["can_add_expense"] or user["can_view_hisab"]:
    with tabs[tab_idx]:
        tab_idx += 1
        st.subheader("💰 Reshim Sheti Hisab-Kitab")
        
        if user["can_add_expense"]:
            with st.expander("➕ Nayi Kharcha / Aamdani Entry Dalein", expanded=True):
                with st.form("hisab_form", clear_on_submit=True):
                    c1, c2, c3 = st.columns(3)
                    h_batch = c1.text_input("Batch Name", value="Batch-01 (2026)")
                    h_type = c2.selectbox("Type", ["Expense", "Income"] if user["can_view_hisab"] else ["Expense"])
                    h_cat = c3.selectbox("Category", ["DFLs (Eggs)", "Labour Wages", "Mulberry Fertilizer/Spray", "Disinfectant/Lime", "Electricity/Diesel", "Transport", "Cocoon Sale (Income)", "Other"])
                    
                    c4, c5 = st.columns([1, 2])
                    h_amt = c4.number_input("Amount (₹)", min_value=0.0, step=50.0)
                    h_note = c5.text_input("Details / Bill Note", placeholder="Kisko diya ya kitne kg cocoon bika")
                    
                    if st.form_submit_button("Save Hisab Entry", type="primary"):
                        if h_amt > 0:
                            supabase.table("hisab_ledger").insert({
                                "batch_name": h_batch,
                                "entry_type": h_type,
                                "category": h_cat,
                                "amount": h_amt,
                                "notes": h_note,
                                "added_by": user["username"]
                            }).execute()
                            st.success("✅ Entry save ho gayi!")
                            time.sleep(1)
                            st.rerun()
        
        if user["can_view_hisab"]:
            hisab_res = supabase.table("hisab_ledger").select("*").order("id", desc=True).execute()
            if hisab_res.data:
                df = pd.DataFrame(hisab_res.data)
                total_exp = df[df["entry_type"] == "Expense"]["amount"].sum()
                total_inc = df[df["entry_type"] == "Income"]["amount"].sum()
                net_profit = total_inc - total_exp
                
                m1, m2, m3 = st.columns(3)
                if st.session_state.privacy_mode:
                    m1.metric("Total Kharcha", "₹ ****")
                    m2.metric("Total Aamdani", "₹ ****")
                    m3.metric("Net Profit / Balance", "₹ ****")
                else:
                    m1.metric("Total Kharcha", f"₹ {total_exp:,.0f}")
                    m2.metric("Total Aamdani", f"₹ {total_inc:,.0f}")
                    m3.metric("Net Profit / Balance", f"₹ {net_profit:,.0f}")
                
                st.dataframe(df[["entry_date", "batch_name", "entry_type", "category", "amount", "notes", "added_by"]], use_container_width=True)
        else:
            st.info("ℹ️ Aapko sirf kharcha entry karne ka access hai. Total Hisab Admin ne hide rakha hai.")

# ================= TAB 4: LIVE CCTV =================
if user["can_view_cctv"]:
    with tabs[tab_idx]:
        tab_idx += 1
        st.subheader("📹 Amravati Shed Live CCTV View")
        cctv_url = st.text_input("CCTV Stream / Cloud Link", placeholder="Yahan apne camera ka HTTP/RTSP web link paste karein")
        if cctv_url:
            st.components.v1.iframe(cctv_url, height=450)
        else:
            st.info("Agle step mein hum aapke shed ke 4G CCTV camera ka live link yahan permanent set kar denge.")

# ================= TAB 5: ADMIN CONTROL PANEL =================
if user["role"] == "admin":
    with tabs[tab_idx]:
        st.subheader("⚙️ Admin Control — User & Permission Manager")
        
        with st.expander("➕ Naya User Banayein (Mobile / Staff Access)"):
            with st.form("new_user_form", clear_on_submit=True):
                u_name = st.text_input("User Name")
                u_pin = st.text_input("Login PIN (4-6 digits)", max_chars=6)
                u_role = st.selectbox("Role", ["manager", "staff", "admin"])
                
                c1, c2, c3 = st.columns(3)
                p_temp = c1.checkbox("View Live Temp", value=True)
                p_cctv = c1.checkbox("View CCTV", value=False)
                p_log = c2.checkbox("Add Daily Log/Photo", value=True)
                p_exp = c2.checkbox("Add Expense Entry", value=True)
                p_hisab = c3.checkbox("View Total Hisab & Profit", value=False)
                p_del = c3.checkbox("Delete Entries", value=False)
                
                if st.form_submit_button("Create User", type="primary"):
                    if u_name and u_pin:
                        supabase.table("app_users").insert({
                            "username": u_name.strip(), "pin": u_pin.strip(), "role": u_role,
                            "can_view_temp": p_temp, "can_view_cctv": p_cctv, "can_add_log": p_log,
                            "can_add_expense": p_exp, "can_view_hisab": p_hisab, "can_delete": p_del
                        }).execute()
                        st.success(f"✅ User '{u_name}' ban gaya!")
                        time.sleep(1)
                        st.rerun()

        st.markdown("### 👥 Existing Users & Live Permissions")
        all_users = supabase.table("app_users").select("*").order("id").execute()
        for u in all_users.data:
            with st.container(border=True):
                cols = st.columns([2, 1, 1, 1, 1, 1, 1, 1])
                cols[0].markdown(f"**{u['username']}** (`{u['role']}`)\nPIN: `{u['pin']}`")
                new_temp = cols[1].checkbox("Temp", value=u["can_view_temp"], key=f"t_{u['id']}")
                new_cctv = cols[2].checkbox("CCTV", value=u["can_view_cctv"], key=f"c_{u['id']}")
                new_log = cols[3].checkbox("Log", value=u["can_add_log"], key=f"l_{u['id']}")
                new_exp = cols[4].checkbox("AddExp", value=u["can_add_expense"], key=f"e_{u['id']}")
                new_hisab = cols[5].checkbox("ViewHisab", value=u["can_view_hisab"], key=f"h_{u['id']}")
                new_active = cols[6].checkbox("Active", value=u["is_active"], key=f"a_{u['id']}")
                
                if cols[7].button("Save", key=f"btn_{u['id']}"):
                    supabase.table("app_users").update({
                        "can_view_temp": new_temp, "can_view_cctv": new_cctv, "can_add_log": new_log,
                        "can_add_expense": new_exp, "can_view_hisab": new_hisab, "is_active": new_active
                    }).eq("id", u["id"]).execute()
                    st.toast(f"✅ {u['username']} ki permissions update ho gayi!")

        st.divider()
        st.markdown("### 🔑 Change User PIN (Admin Only)")
        with st.form("change_pin_form"):
            pin_col1, pin_col2, pin_col3 = st.columns(3)
            with pin_col1:
                target_user = st.selectbox("User Chunein", [u["username"] for u in all_users.data])
            with pin_col2:
                new_pin = st.text_input("Naya PIN (4-6 Digit)", type="password", max_chars=6)
            with pin_col3:
                confirm_pin = st.text_input("Naya PIN Dobara Dalein", type="password", max_chars=6)

            if st.form_submit_button("🔒 PIN Update Karein"):
                if not new_pin.isdigit() or len(new_pin) < 4:
                    st.error("❌ PIN kam se kam 4 digits ka number hona chahiye.")
                elif new_pin != confirm_pin:
                    st.error("❌ Dono PIN match nahi ho rahe hain!")
                else:
                    supabase.table("app_users").update({"pin": new_pin}).eq("username", target_user).execute()
                    st.success(f"✅ {target_user} ka PIN safaltapoorvak badal gaya hai!")
                    time.sleep(1)
                    st.rerun()