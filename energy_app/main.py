import network
import urequests
import time
import machine
import json

# ================= CONFIG =================
WIFI_SSID = "YOUR_WIFI"
WIFI_PASSWORD = "YOUR_PASSWORD"

BASE_URL = "http://YOUR_SERVER_IP:8000"

HARDWARE_ID = "ESP32_001"

RELAY_PIN = 5
relay = machine.Pin(RELAY_PIN, machine.Pin.OUT)

# ================= WIFI CONNECT =================
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if not wlan.isconnected():
        print("Connecting to WiFi...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)

        while not wlan.isconnected():
            time.sleep(1)

    print("Connected:", wlan.ifconfig())

# ================= GET COMMAND =================
def get_command():
    try:
        url = f"{BASE_URL}/api/hardware/command/{HARDWARE_ID}/"
        response = urequests.get(url)

        data = response.json()
        response.close()

        return data

    except Exception as e:
        print("Command error:", e)
        return None

# ================= SEND ENERGY DATA =================
def send_status(power, energy, actual_status, has_power=True):

    try:
        url = f"{BASE_URL}/api/hardware/status/"

        payload = {
            "hardware_id": HARDWARE_ID,
            "power_usage": power,
            "energy_consumed": energy,
            "actual_status": actual_status,
            "has_power": has_power
        }

        headers = {"Content-Type": "application/json"}

        response = urequests.post(url, data=json.dumps(payload), headers=headers)
        response.close()

    except Exception as e:
        print("Status send error:", e)

# ================= HEARTBEAT =================
def send_heartbeat():
    try:
        url = f"{BASE_URL}/api/hardware/heartbeat/"

        payload = {
            "hardware_id": HARDWARE_ID
        }

        urequests.post(url, json=payload).close()

    except Exception as e:
        print("Heartbeat error:", e)

# ================= MOCK SENSOR =================
def read_power():
    # Replace later with PZEM-004T reading
    return 120.0

def read_energy():
    # simple simulation
    return 0.02

# ================= MAIN LOOP =================
def run():

    connect_wifi()

    last_heartbeat = time.time()

    while True:

        # 1. Get command from Django
        data = get_command()

        if data:
            command = data.get("command", "OFF")
            has_power = data.get("has_power", True)

            # 2. Control relay
            if command == "ON" and has_power:
                relay.value(1)
                actual_status = True
            else:
                relay.value(0)
                actual_status = False

            # 3. Read sensors
            power = read_power() if actual_status else 0
            energy = read_energy() if actual_status else 0

            # 4. Send telemetry to Django
            send_status(power, energy, actual_status, has_power)

        # 5. Heartbeat every 10 seconds
        if time.time() - last_heartbeat > 10:
            send_heartbeat()
            last_heartbeat = time.time()

        time.sleep(3)

# ================= START =================
run()