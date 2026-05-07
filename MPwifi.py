import network, time

ssid = "WIFI-ID"
password = "WIFI-PASSWORD"

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

print("Connecting to WiFi...")
wlan.connect(ssid, password)

# Wait until connected
for _ in range(20):
    if wlan.isconnected():
        break
    print("Waiting...")
    time.sleep(1)

print("Connected:", wlan.isconnected())
print("IP:", wlan.ifconfig())

