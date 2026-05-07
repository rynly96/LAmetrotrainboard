import urequests
import utime
from machine import Pin

SERVER_URL = "http://192.168.1.176:5000/kline"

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

# Initialize pins
pins = {}
for sid, mapping in GPIO_MAP.items():
    pins[mapping["south"]] = Pin(mapping["south"], Pin.OUT)
    pins[mapping["north"]] = Pin(mapping["north"], Pin.OUT)

def clear_all():
    for p in pins.values():
        p.value(0)

blink = False

while True:
    try:
        data = urequests.get(SERVER_URL).json()
    except:
        print("Server unreachable")
        utime.sleep(1)
        continue

    blink = not blink
    clear_all()

    for sid, states in data.items():
        south_state = states["south"]
        north_state = states["north"]

        south_pin = GPIO_MAP[sid]["south"]
        north_pin = GPIO_MAP[sid]["north"]

        # SOUTHBOUND LED
        if south_state == "AT_STATION":
            pins[south_pin].value(1)
        elif south_state == "APPROACHING":
            pins[south_pin].value(1 if blink else 0)

        # NORTHBOUND LED
        if north_state == "AT_STATION":
            pins[north_pin].value(1)
        elif north_state == "APPROACHING":
            pins[north_pin].value(1 if blink else 0)

    utime.sleep(0.5)
