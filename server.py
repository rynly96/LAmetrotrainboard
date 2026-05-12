import threading
import time
import json
from flask import Flask, jsonify
import websocket

# -----------------------------
# K LINE STATIONS IN ORDER
# -----------------------------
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

# station_states[sid] = {"north": "NONE"|"APPROACHING"|"AT_STATION",
#                        "south": "NONE"|"APPROACHING"|"AT_STATION"}
station_states = {sid: {"north": "NONE", "south": "NONE"} for sid in STATION_ORDER}

# Track trains by vehicle_id
# trains[vehicle_id] = {
#   "route_id": "807",
#   "direction": "north"|"south",
#   "stop_id": "80708",
#   "status": "STOPPED_AT"|"IN_TRANSIT_TO"|...
# }
trains = {}

# WebSocket endpoint (all rail vehicle positions, JSON per message)
METRO_WS_URL = "wss://api.metro.net/ws/LACMTA_Rail/vehicle_positions"

lock = threading.Lock()
app = Flask(__name__)


def reset_station_states():
    for sid in station_states:
        station_states[sid]["north"] = "NONE"
        station_states[sid]["south"] = "NONE"


def recompute_station_states():
    """
    From current trains dict, recompute station_states.
    Rules:
      - STOPPED_AT  -> AT_STATION (solid)
      - IN_TRANSIT_TO / INCOMING_AT -> APPROACHING (blink)
      - AT_STATION overrides APPROACHING if both exist
    """
    reset_station_states()

    # First mark APPROACHING, then AT_STATION to let AT_STATION override
    # Pass 1: approaching
    for t in trains.values():
        stop_id = t["stop_id"]
        if stop_id not in STATION_ORDER:
            continue

        direction = t["direction"]
        status = t["status"]

        if status in ("IN_TRANSIT_TO", "INCOMING_AT"):
            if station_states[stop_id][direction] != "AT_STATION":
                station_states[stop_id][direction] = "APPROACHING"

    # Pass 2: at station
    for t in trains.values():
        stop_id = t["stop_id"]
        if stop_id not in STATION_ORDER:
            continue

        direction = t["direction"]
        status = t["status"]

        if status == "STOPPED_AT":
            station_states[stop_id][direction] = "AT_STATION"


def handle_message(msg_text: str):
    """
    Handle one JSON message from Metro WebSocket.
    Example:
      {
        "id": "1190-1194",
        "vehicle": {
          "trip": {
            "tripId": "...",
            "routeId": "807",
            "directionId": 1,
            ...
          },
          "position": {...},
          "currentStatus": "STOPPED_AT",
          "stopId": "80708",
          ...
        },
        "route_code": "807"
      }
    """
    try:
        data = json.loads(msg_text)
    except json.JSONDecodeError:
        return

    # Filter to K Line only
    route_code = data.get("route_code")
    vehicle = data.get("vehicle", {})
    trip = vehicle.get("trip", {})

    route_id = trip.get("routeId")
    if route_code != "807" and route_id != "807":
        return

    vehicle_id = data.get("id") or vehicle.get("vehicle", {}).get("id")
    if not vehicle_id:
        return

    stop_id = vehicle.get("stopId")
    if not stop_id:
        return

    status = vehicle.get("currentStatus", "")

    # directionId: choose mapping for K Line
    # Assume: 0 = southbound (toward Redondo Beach), 1 = northbound (toward Expo/Crenshaw)
    direction_id = trip.get("directionId")
    if direction_id == 0:
        direction = "south"
    elif direction_id == 1:
        direction = "north"
    else:
        # If unknown, skip
        return

    with lock:
        trains[vehicle_id] = {
            "route_id": route_id,
            "direction": direction,
            "stop_id": stop_id,
            "status": status,
        }
        recompute_station_states()


def metro_ws_loop():
    """Background loop: connect to Metro WebSocket, receive JSON, update trains + station_states."""
    while True:
        try:
            print("Connecting to Metro WebSocket:", METRO_WS_URL)
            ws = websocket.create_connection(METRO_WS_URL, timeout=15)

            while True:
                msg = ws.recv()
                if not msg:
                    break

                # Metro sends JSON text per vehicle
                if isinstance(msg, bytes):
                    try:
                        msg = msg.decode("utf-8")
                    except Exception:
                        continue

                handle_message(msg)

        except Exception as e:
            print("Metro WebSocket error:", e)
            print("Reconnecting in 5 seconds...")
            time.sleep(5)
        finally:
            try:
                ws.close()
            except Exception:
                pass


@app.route("/kline")
def get_kline():
    with lock:
        return jsonify(station_states)


if __name__ == "__main__":
    threading.Thread(target=metro_ws_loop, daemon=True).start()
    print("K Line live server running on port 5000")
    app.run(host="0.0.0.0", port=5000)

