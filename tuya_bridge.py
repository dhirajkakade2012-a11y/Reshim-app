import os
import random
from datetime import datetime
import streamlit as st

# Hardware aane ke baad isse False karein aur Streamlit Secrets mein Tuya keys dalein
SIMULATION_MODE = st.secrets.get("TUYA_SIMULATION_MODE", True)

# Silkworm Stage ke hisaab se ideal Temperature (°C) aur Humidity (%) targets
STAGE_TARGETS = {
    "1st Instar (Chawki)": {"temp_min": 26.5, "temp_max": 28.0, "hum_min": 80.0, "hum_max": 85.0},
    "2nd Instar (Chawki)": {"temp_min": 26.0, "temp_max": 27.5, "hum_min": 80.0, "hum_max": 85.0},
    "3rd Instar":          {"temp_min": 25.0, "temp_max": 26.5, "hum_min": 75.0, "hum_max": 80.0},
    "4th Instar":          {"temp_min": 24.0, "temp_max": 25.5, "hum_min": 70.0, "hum_max": 75.0},
    "5th Instar (Mature)": {"temp_min": 23.0, "temp_max": 25.0, "hum_min": 65.0, "hum_max": 70.0},
}

def get_live_climate():
    """Tuya Zigbee Temp/Humidity Sensor se reading leta hai (ya Simulation data deta hai)"""
    if SIMULATION_MODE:
        # Realistic Amravati shed simulation
        temp = round(random.uniform(23.5, 28.8), 1)
        hum = round(random.uniform(64.0, 84.0), 1)
        return {"temperature": temp, "humidity": hum, "source": "SIMULATION", "online": True}
    else:
        # Future Hardware Integration: Tuya Cloud OpenAPI call
        # pip install tuya-connector-python
        try:
            from tuya_connector import TuyaOpenAPI
            api = TuyaOpenAPI(
                st.secrets["TUYA_ENDPOINT"],     # e.g. "https://openapi.tuyain.com"
                st.secrets["TUYA_ACCESS_ID"],
                st.secrets["TUYA_ACCESS_KEY"]
            )
            api.connect()
            res = api.get(f"/v1.0/iot-03/devices/{st.secrets['TUYA_SENSOR_ID']}/status")
            status_map = {item["code"]: item["value"] for item in res.get("result", [])}
            # Tuya Zigbee sensors usually return temp*10 (e.g. 265 = 26.5°C)
            temp = status_map.get("va_temperature", 250) / 10.0
            hum = status_map.get("va_humidity", 750) / 10.0
            return {"temperature": temp, "humidity": hum, "source": "TUYA_ZIGBEE", "online": True}
        except Exception as e:
            return {"temperature": 0.0, "humidity": 0.0, "source": f"ERROR: {e}", "online": False}

def send_switch_command(dp_code: str, state: bool):
    """4-Gang Zigbee Switch Module ko ON/OFF command bhejta hai"""
    if SIMULATION_MODE:
        return True, f"[SIM] {dp_code} -> {'ON' if state else 'OFF'}"
    else:
        try:
            from tuya_connector import TuyaOpenAPI
            api = TuyaOpenAPI(
                st.secrets["TUYA_ENDPOINT"],
                st.secrets["TUYA_ACCESS_ID"],
                st.secrets["TUYA_ACCESS_KEY"]
            )
            api.connect()
            payload = {"commands": [{"code": dp_code, "value": state}]}
            res = api.post(f"/v1.0/iot-03/devices/{st.secrets['TUYA_SWITCH_ID']}/commands", payload)
            return res.get("success", False), str(res)
        except Exception as e:
            return False, str(e)

def evaluate_auto_rules(temp: float, hum: float, stage: str):
    """Custom Batch-Wise Silkworm Logic (Jo ready-made Tuya app mein nahi milta)"""
    target = STAGE_TARGETS[stage]
    decisions = {
        "switch_1": temp < target["temp_min"],  # Heater ON agar temp kam hai
        "switch_2": hum < target["hum_min"],    # Fogger ON agar humidity kam hai
        "switch_3": temp > target["temp_max"],  # Exhaust Fan ON agar garmi zyada hai
    }
    return decisions, target
