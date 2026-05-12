import urequests
import utime
from machine import Pin

SERVER_BASE = "http://ip-address"

GPIO_MAP = {
    "80301": {"south": 0, "north": 5},
    "80302": {"south": 1, "north": 4},
    "80303": {"south": 2, "north": 6},
    "80304": {"south": 7, "north": 11},
    "80701": {"south": 8, "north": 12},
    "80702": {"south": 10, "north": 13},
    "80703": {"south": 20, "north": 14},
    "80704": {"south": 18, "north": 22},
    "80705": {"south": 17, "north": 21},
    "80706": {"south": 19, "north": 15},
    "80707": {"south": 26, "north": 28},
    "80708": {"south": 16, "north": 27},
    "80709": {"south": 9,  "north": 3}
}

STATION_NAMES = {
    "80301": "Redondo Beach",
    "80302": "Marine",
    "80303": "El Segundo",
    "80304": "Mariposa",
    "80701": "Aviation/Century",
    "80702": "Westchester/Veterans",
    "80703": "Station 80703",
    "80704": "Station 80704",
    "80705": "Station 80705",
    "80706": "Station 80706",
    "80707": "Station 80707",
    "80708": "Station 80708",
    "80709": "Expo/Crenshaw",
}

# Initialize pins
pins = {}
for sid, mapping in GPIO_MAP.items():
    if mapping["south"] not in pins:
        pins[mapping["south"]] = Pin(mapping["south"], Pin.OUT)
    if mapping["north"] not in pins:
        pins[mapping["north"]] = Pin(mapping["north"], Pin.OUT)

# -----------------------------
# NEW: last known LED states
# -----------------------------
last_states = {sid: {"north": "NONE", "south": "NONE"} for sid in GPIO_MAP}

blink = False

while True:
    new_data_received = False

    # Try to fetch new LED states
    try:
        resp = urequests.get(SERVER_BASE + "/kline")
        kline = resp.json()
        resp.close()
        new_data_received = True
    except:
        # No new data → KEEP LAST STATES
        kline = last_states

    # Try to fetch train info
    try:
        resp2 = urequests.get(SERVER_BASE + "/kline_trains")
        trains = resp2.json()
        resp2.close()
    except:
        trains = {}

    blink = not blink

    # -----------------------------
    # UPDATE LEDS ONLY IF NEW DATA
    # -----------------------------
    if new_data_received:
        last_states = kline  # store new snapshot

    # Drive LEDs using last known states
    for sid, states in last_states.items():
        south_state = states["south"]
        north_state = states["north"]

        south_pin = GPIO_MAP[sid]["south"]
        north_pin = GPIO_MAP[sid]["north"]

        # SOUTH LED
        if south_state == "AT_STATION":
            pins[south_pin].value(1)
        elif south_state == "APPROACHING":
            pins[south_pin].value(1 if blink else 0)

        # NORTH LED
        if north_state == "AT_STATION":
            pins[north_pin].value(1)
        elif north_state == "APPROACHING":
            pins[north_pin].value(1 if blink else 0)

    # -----------------------------
    # DEBUG PRINTS
    # -----------------------------
    for vid, t in trains.items():
        sid = t["stop_id"]
        station = STATION_NAMES.get(sid, sid)
        direction = t["direction"].upper()
        status = t["status"]

        if status == "STOPPED_AT":
            print("Train", vid, "ARRIVED at", station, "(", direction, ")")
        elif status in ("IN_TRANSIT_TO", "INCOMING_AT"):
            print("Train", vid, "APPROACHING", station, "(", direction, ")")

    utime.sleep(0.5)

