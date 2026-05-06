import machine
import utime

# Test GPIO pins 1 through 26
for gpio in range(0, 28):
    pin = machine.Pin(gpio, machine.Pin.OUT)
    print("Testing GPIO", gpio)
    pin.value(1)
    utime.sleep(0.5)
    pin.value(0)
    utime.sleep(0.2)
