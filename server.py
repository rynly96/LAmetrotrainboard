import time
import threading
from flask import Flask, jsonify

# K LINE STATIONS IN ORDER
STATION_ORDER = [
    "80301",  # Redondo Beach
    "80302",
    "80303",
    "80304",
    "80701",
    "80702",
    "80703",
    "80704",
    "80705",
    "80706",
    "80707",
    "80708",
    "80709"   # Expo/Crenshaw
]

station_states = {sid: {"north": "NONE", "south": "NONE"} for sid in STATION_ORDER}

# Train positions + dwell timers
north_index = len(STATION_ORDER) - 1
south_index = 0

north_phase = "APPROACHING"   # APPROACHING → AT_STATION
south_phase = "APPROACHING"

north_timer = 0
south_timer = 0

APPROACH_TIME = 4   # seconds
DWELL_TIME = 4      # seconds

def simulation_loop():
    global north_index, south_index
    global north_phase, south_phase
    global north_timer, south_timer
    global station_states

    while True:
        # Reset all LEDs
        for sid in station_states:
            station_states[sid]["north"] = "NONE"
            station_states[sid]["south"] = "NONE"

        # -------------------------
        # NORTHBOUND TRAIN
        # -------------------------
        sid_n = STATION_ORDER[north_index]

        if north_phase == "APPROACHING":
            station_states[sid_n]["north"] = "APPROACHING"
            north_timer += 1
            if north_timer >= APPROACH_TIME:
                north_phase = "AT_STATION"
                north_timer = 0

        elif north_phase == "AT_STATION":
            station_states[sid_n]["north"] = "AT_STATION"
            north_timer += 1
            if north_timer >= DWELL_TIME:
                north_timer = 0
                north_phase = "APPROACHING"
                north_index -= 1
                if north_index < 0:
                    north_index = len(STATION_ORDER) - 1

        # -------------------------
        # SOUTHBOUND TRAIN
        # -------------------------
        sid_s = STATION_ORDER[south_index]

        if south_phase == "APPROACHING":
            station_states[sid_s]["south"] = "APPROACHING"
            south_timer += 1
            if south_timer >= APPROACH_TIME:
                south_phase = "AT_STATION"
                south_timer = 0

        elif south_phase == "AT_STATION":
            station_states[sid_s]["south"] = "AT_STATION"
            south_timer += 1
            if south_timer >= DWELL_TIME:
                south_timer = 0
                south_phase = "APPROACHING"
                south_index += 1
                if south_index >= len(STATION_ORDER):
                    south_index = 0

        print("STATION STATES:", station_states)
        time.sleep(1)

# Start simulation thread
threading.Thread(target=simulation_loop, daemon=True).start()

# Flask server
app = Flask(__name__)

@app.route("/kline")
def get_kline():
    return jsonify(station_states)

if __name__ == "__main__":
    print("Simulation server running on port 5000")
    app.run(host="0.0.0.0", port=5000)
