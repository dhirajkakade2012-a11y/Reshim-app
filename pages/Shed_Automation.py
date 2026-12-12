import streamlit as st
from supabase import create_client
from tuya_bridge import (
    SIMULATION_MODE,
    STAGE_TARGETS,
    get_live_climate,
    send_switch_command,
    evaluate_auto_rules,
)

# Supabase Connection (Aapke existing secrets se)
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

st.header("🌡️ Dhotra Shed Smart Automation (Zigbee 3.0 Ready)")

if SIMULATION_MODE:
    st.info("🛠️ **Simulation Mode Active:** Hardware (Tuya Zigbee Hub + 4-Gang Switch) aane ke baad `TUYA_SIMULATION_MODE = false` karte hi yeh live shed se jud jayega.")

# 1. Batch Stage Selection (Custom Sericulture Logic)
selected_stage = st.selectbox("🐛 Current Silkworm Batch Stage Chunein:", list(STAGE_TARGETS.keys()))

# 2. Live Climate Reading & Auto-Rule Check
climate = get_live_climate()
decisions, target = evaluate_auto_rules(climate["temperature"], climate["humidity"], selected_stage)

col1, col2, col3 = st.columns(3)
col1.metric("🌡️ Shed Temperature", f"{climate['temperature']} °C", f"Target: {target['temp_min']}–{target['temp_max']} °C")
col2.metric("💧 Shed Humidity (RH)", f"{climate['humidity']} %", f"Target: {target['hum_min']}–{target['hum_max']} %")
col3.metric("📡 Gateway Status", "Connected (4G Dongle)" if climate["online"] else "Offline (Local Backup Active)")

st.divider()

# 3. 4-Gang Switch Controls (DB se sync + Manual/Auto Override)
devices = supabase.table("shed_devices").select("*").order("channel_no").execute().data

st.subheader("⚡ 4-Channel Zigbee Switch Panel")
cols = st.columns(2)

for idx, dev in enumerate(devices):
    with cols[idx % 2]:
        with st.container(border=True):
            st.markdown(f"**CH-{dev['channel_no']}: {dev['device_name']}**")
            mode = st.radio(
                "Control Mode",
                ["AUTO", "MANUAL"],
                index=0 if dev["mode"] == "AUTO" else 1,
                key=f"mode_{dev['channel_no']}",
                horizontal=True,
            )

            # Determine target state
            if mode == "AUTO" and dev["tuya_dp_code"] in decisions:
                desired_state = decisions[dev["tuya_dp_code"]]
                st.caption(f"🤖 Auto-Logic Decision: **{'ON' if desired_state else 'OFF'}**")
            else:
                desired_state = st.toggle(
                    "Manual Switch ON/OFF",
                    value=dev["is_on"],
                    key=f"tgl_{dev['channel_no']}",
                )

            # Agar state ya mode badla ho toh DB aur Tuya Hub update karein
            if desired_state != dev["is_on"] or mode != dev["mode"]:
                ok, msg = send_switch_command(dev["tuya_dp_code"], desired_state)
                if ok:
                    supabase.table("shed_devices").update({
                        "is_on": desired_state,
                        "mode": mode,
                        "updated_by": "Dhiraj (Portal)",
                    }).eq("channel_no", dev["channel_no"]).execute()
                    st.rerun()

# 4. Log Climate Data Button
if st.button("💾 Save Current Reading to Supabase Logs"):
    supabase.table("shed_climate_logs").insert({
        "temperature": climate["temperature"],
        "humidity": climate["humidity"],
        "batch_stage": selected_stage,
        "source": climate["source"],
    }).execute()
    st.success("Reading Supabase database mein save ho gayi!")
