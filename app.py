import streamlit as st
from supabase import create_client
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# --- SUPABASE CONNECTION ---
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.set_page_config(page_title="Dhotra Reshim Sheti", page_icon="🐛", layout="wide")

# --- CUSTOM CSS FOR ZIVIAL-STYLE SMART DASHBOARD ---
st.markdown("""
<style>
    .top-banner {
        background-color: #1e242b;
        border: 1px solid #2e3742;
        border-radius: 12px;
        padding: 14px 20px;
        margin-bottom: 14px;
    }
    .sensor-card-main {
        background-color: #161b22;
        border: 2px solid #2ea043;
        border-radius: 14px;
        padding: 18px;
        text-align: center;
    }
    .sensor-card-hum {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 14px;
        padding: 18px;
        text-align: center;
    }
    .sub-pill {
        display: inline-block;
        background-color: #21262d;
        border: 1px solid #30363d;
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 12px;
        margin: 4px 4px 0 4px;
        color: #c9d1d9;
    }
    .thresh-card {
        border-radius: 10px;
        padding: 10px 8px;
        text-align: center;
        margin-top: 10px;
    }
    .equip-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 14px;
        text-align: center;
    }
    .fan-circle-on {
        display: inline-block;
        width: 48px;
        height: 48px;
        line-height: 44px;
        border-radius: 50%;
        border: 3px solid #2ea043;
        background-color: rgba(46, 160, 67, 0.2);
        color: #ffffff;
        font-weight: bold;
        text-align: center;
        margin: 4px;
    }
    .fan-circle-off {
        display: inline-block;
        width: 48px;
        height: 48px;
        line-height: 44px;
        border-radius: 50%;
        border: 2px solid #484f58;
        background-color: #21262d;
        color: #8b949e;
        font-weight: bold;
        text-align: center;
        margin: 4px;
    }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE ---
if "user" not in st.session_state:
    st.session_state.user = None
if "privacy_mode" not in st.session_state:
    st.session_state.privacy_mode = False
if "ctrl_mode" not in st.session_state:
    st.session_state.ctrl_mode = "AUTO"
if "fogger_state" not in st.session_state:
    st.session_state.fogger_state = False
if "heater_state" not in st.session_state:
    st.session_state.heater_state = False
if "light_state" not in st.session_state:
    st.session_state.light_state = False
if "fans_state" not in st.session_state:
    st.session_state.fans_state = [True, False, True, False]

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
tab_names = ["📊 Smart Climate Dashboard"]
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

# ================= TAB 1: ZIVIAL-STYLE SMART DASHBOARD =================
with tabs[tab_idx]:
    tab_idx += 1
    if user["can_view_temp"]:
        # Fetch live sensor rows from Supabase (if available)
        climate_res = supabase.table("shed_climate").select("*").order("id", desc=True).limit(24).execute()
        
        if climate_res.data:
            latest = climate_res.data[0]
            avg_temp = float(latest["temperature"])
            t1_temp = round(avg_temp - 0.3, 1)
            t2_temp = round(avg_temp + 0.3, 1)
            hum_val = float(latest["humidity"])
            sync_str = latest["recorded_at"][:16].replace("T", " ")
            sensor_badge = "🟢 ESP32 Live Online"
        else:
            # Demo values jab tak ESP32 hardware connect nahi hota
            t1_temp, t2_temp = 26.2, 26.8
            avg_temp = 26.5
            hum_val = 76.4
            sync_str = datetime.now().strftime("%d %b %Y - %H:%M")
            sensor_badge = "🟡 Demo Preview (ESP32 Ready)"

        target_temp = 25.5
        target_hum = 75.0

        # 1. TOP BATCH & OUTSIDE WEATHER BANNER
        b_col1, b_col2 = st.columns([3, 1])
        with b_col1:
            st.markdown(f"""
            <div class="top-banner">
                <div style="font-size:17px; font-weight:700; color:#f0f6fc;">📅 Batch-01 (2026) — 4th Instar (Day 2)</div>
                <div style="font-size:12px; color:#8b949e; margin-top:3px;">Shed: 22×60 ft Rearing Hall, Dhotra (Amravati) &nbsp;|&nbsp; {sensor_badge} ({sync_str})</div>
            </div>
            """, unsafe_allow_html=True)
        with b_col2:
            st.markdown("""
            <div class="top-banner" style="text-align:center;">
                <div style="font-size:12px; color:#8b949e;">☀️ Outside Weather (Dhotra)</div>
                <div style="font-size:20px; font-weight:700; color:#ffa657;">31.5 °C</div>
            </div>
            """, unsafe_allow_html=True)

        # 2. MAIN SENSOR CARDS (LEFT) + TEMPERATURE GRAPH (RIGHT)
        left_panel, right_panel = st.columns([1.15, 1.35])

        with left_panel:
            sc1, sc2 = st.columns(2)
            with sc1:
                st.markdown(f"""
                <div class="sensor-card-main">
                    <div style="font-size:13px; color:#8b949e;">🌡️ SHED TEMP</div>
                    <div style="font-size:36px; font-weight:800; color:#3fb950; margin:4px 0;">{avg_temp:.1f}°C</div>
                    <div style="font-size:14px; color:#8b949e;">Target: <b>{target_temp}°C</b></div>
                    <div style="margin-top:8px;">
                        <span class="sub-pill">T1 (Front): <b>{t1_temp}°</b></span>
                        <span class="sub-pill">T2 (Back): <b>{t2_temp}°</b></span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            with sc2:
                st.markdown(f"""
                <div class="sensor-card-hum">
                    <div style="font-size:13px; color:#8b949e;">💧 HUMIDITY</div>
                    <div style="font-size:36px; font-weight:800; color:#58a6ff; margin:4px 0;">{hum_val:.1f}%</div>
                    <div style="font-size:14px; color:#8b949e;">Target: <b>{target_hum:.0f}%</b></div>
                    <div style="margin-top:8px;">
                        <span class="sub-pill">Ideal: <b>70% – 85%</b></span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            # 4 COLOR-CODED ALARM / SETPOINT THRESHOLD CARDS
            th1, th2, th3, th4 = st.columns(4)
            th1.markdown("""
            <div class="thresh-card" style="background:rgba(56,139,253,0.15); border:1px solid #388bfd;">
                <div style="font-size:15px; font-weight:700; color:#58a6ff;">22.0°</div>
                <div style="font-size:11px; color:#8b949e;">Low Alarm</div>
            </div>""", unsafe_allow_html=True)
            th2.markdown("""
            <div class="thresh-card" style="background:rgba(210,153,34,0.15); border:1px solid #d29922;">
                <div style="font-size:15px; font-weight:700; color:#e3b341;">23.5°</div>
                <div style="font-size:11px; color:#8b949e;">Heater ON</div>
            </div>""", unsafe_allow_html=True)
            th3.markdown("""
            <div class="thresh-card" style="background:rgba(46,160,67,0.15); border:1px solid #2ea043;">
                <div style="font-size:15px; font-weight:700; color:#3fb950;">27.5°</div>
                <div style="font-size:11px; color:#8b949e;">Fogger ON</div>
            </div>""", unsafe_allow_html=True)
            th4.markdown("""
            <div class="thresh-card" style="background:rgba(248,81,73,0.15); border:1px solid #f85149;">
                <div style="font-size:15px; font-weight:700; color:#ff7b72;">30.0°</div>
                <div style="font-size:11px; color:#8b949e;">High Alarm</div>
            </div>""", unsafe_allow_html=True)

        with right_panel:
            # Build Plotly Air Temperature Chart
            if climate_res.data and len(climate_res.data) > 2:
                hist_df = pd.DataFrame(climate_res.data).iloc[::-1]
                times = [r[11:16] for r in hist_df["recorded_at"]]
                temps = [float(r) for r in hist_df["temperature"]]
            else:
                now = datetime.now()
                times = [(now - timedelta(hours=i)).strftime("%H:%M") for i in range(12, -1, -1)]
                temps = [27.8, 27.4, 27.0, 26.6, 26.1, 25.8, 25.6, 25.9, 26.2, 26.4, 26.7, 26.6, 26.5]

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=times, y=temps, mode="lines+markers", name="Shed Temp (°C)",
                line=dict(color="#3fb950", width=3), marker=dict(size=6)
            ))
            fig.add_trace(go.Scatter(
                x=times, y=[target_temp]*len(times), mode="lines", name="Target (25.5°C)",
                line=dict(color="#f85149", width=2, dash="dash")
            ))
            fig.update_layout(
                title="AIR TEMPERATURE (°C) — 24H TREND",
                height=250,
                margin=dict(l=10, r=10, t=35, b=10),
                paper_bgcolor="#161b22",
                plot_bgcolor="#161b22",
                font=dict(color="#c9d1d9", size=11),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                yaxis=dict(range=[22, 32], gridcolor="#21262d"),
                xaxis=dict(gridcolor="#21262d")
            )
            st.plotly_chart(fig, use_container_width=True)

        # 3. EQUIPMENT & RELAY STATUS ROW (FOGGER, HEATER, LIGHTS)
        eq1, eq2, eq3 = st.columns(3)
        fog_status = "🟢 RUNNING (Auto)" if st.session_state.fogger_state else "⚪ OFF (Standby)"
        heat_status = "🟠 RUNNING" if st.session_state.heater_state else "⚪ OFF"
        light_status = "🟡 ON" if st.session_state.light_state else "⚪ OFF"

        eq1.markdown(f"""<div class="equip-card"><div style="font-size:22px;">❄️💦</div><b>Cooling / Fogger</b><br><span style="color:#8b949e; font-size:13px;">{fog_status}</span></div>""", unsafe_allow_html=True)
        eq2.markdown(f"""<div class="equip-card"><div style="font-size:22px;">🔥</div><b>Brooder Heater</b><br><span style="color:#8b949e; font-size:13px;">{heat_status}</span></div>""", unsafe_allow_html=True)
        eq3.markdown(f"""<div class="equip-card"><div style="font-size:22px;">💡</div><b>Shed Lights</b><br><span style="color:#8b949e; font-size:13px;">{light_status}</span></div>""", unsafe_allow_html=True)

        st.write("")

        # 4. VENTILATION LEVEL & EXHAUST FAN STATUS ROW
        v_col1, v_col2 = st.columns([1, 1.5])
        active_fans = sum(st.session_state.fans_state)
        with v_col1:
            st.markdown(f"""
            <div class="equip-card">
                <div style="background:#2ea043; color:white; font-weight:700; padding:6px; border-radius:8px; margin-bottom:10px;">
                    VENTILATION LEVEL : {active_fans} / 4
                </div>
                <div style="display:flex; justify-content:space-around;">
                    <div style="background:rgba(46,160,67,0.15); border:1px solid #2ea043; border-radius:8px; padding:6px 14px;"><b>Safe</b><br>2</div>
                    <div style="background:rgba(210,153,34,0.15); border:1px solid #d29922; border-radius:8px; padding:6px 14px;"><b>Min</b><br>1</div>
                    <div style="background:rgba(248,81,73,0.15); border:1px solid #f85149; border-radius:8px; padding:6px 14px;"><b>Max</b><br>4</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with v_col2:
            fan_html = ""
            for idx, is_on in enumerate(st.session_state.fans_state, start=1):
                cls = "fan-circle-on" if is_on else "fan-circle-off"
                lbl = "ON" if is_on else "OFF"
                fan_html += f'<div style="display:inline-block; text-align:center; margin:0 8px;"><div class="{cls}">{idx}</div><div style="font-size:11px; color:#8b949e;">{lbl}</div></div>'
            st.markdown(f"""
            <div class="equip-card">
                <div style="font-size:12px; color:#58a6ff; font-weight:700; margin-bottom:6px;">🌀 EXHAUST & CIRCULATION FAN STATUS</div>
                {fan_html}
            </div>
            """, unsafe_allow_html=True)

        # 5. REMOTE MANUAL OVERRIDE CONTROLS (ADMIN / MANAGER ONLY)
        if user["role"] in ["admin", "manager"]:
            with st.expander("🎛️ Remote Controls & Manual Override (Thane se Shed Control Karein)"):
                rc1, rc2, rc3, rc4 = st.columns(4)
                st.session_state.fogger_state = rc1.toggle("💦 Fogger / Cooling", value=st.session_state.fogger_state)
                st.session_state.heater_state = rc2.toggle("🔥 Heater", value=st.session_state.heater_state)
                st.session_state.light_state = rc3.toggle("💡 Shed Lights", value=st.session_state.light_state)
                fan1_on = rc4.toggle("🌀 Exhaust Fan 1 & 3", value=st.session_state.fans_state[0])
                st.session_state.fans_state[0] = fan1_on
                st.session_state.fans_state[2] = fan1_on
                st.caption("ℹ️ Jab shed mein ESP32 Relay connect hoga, yeh toggles seedha motor/fogger ko ON/OFF karenge.")

    st.divider()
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