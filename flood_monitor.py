"""Raspberry Pi flood monitoring and SMS alert system.

Set these before running (never write them into the code):
  export TWILIO_SID=...  TWILIO_TOKEN=...  TWILIO_FROM=+1...  ALERT_TO=+91...
"""
import os
import time

import Adafruit_DHT
import RPi.GPIO as GPIO
from twilio.rest import Client

# Pins (BCM numbering)
LCD_RS, LCD_E = 11, 9
LCD_D4, LCD_D5, LCD_D6, LCD_D7 = 10, 22, 27, 17
BUZ, TRIG, ECHO = 18, 23, 24
DHT_PIN = 4

LCD_WIDTH = 16
LCD_LINE_1, LCD_LINE_2 = 0x80, 0xC0

TEMP_LIMIT = 38      # deg C
HUM_LIMIT = 75       # percent
LEVEL_LIMIT = 8      # cm from sensor to water


def lcd_nibble(value):
    for bit, pin in enumerate((LCD_D4, LCD_D5, LCD_D6, LCD_D7)):
        GPIO.output(pin, bool(value & (1 << bit)))
    time.sleep(0.0005)
    GPIO.output(LCD_E, True)
    time.sleep(0.0005)
    GPIO.output(LCD_E, False)
    time.sleep(0.0005)


def lcd_byte(value, is_data):
    GPIO.output(LCD_RS, is_data)
    lcd_nibble(value >> 4)
    lcd_nibble(value & 0x0F)


def lcd_init():
    for cmd in (0x33, 0x32, 0x06, 0x0C, 0x28, 0x01):
        lcd_byte(cmd, False)
    time.sleep(0.005)


def lcd_string(text, line):
    lcd_byte(line, False)
    for char in text.ljust(LCD_WIDTH)[:LCD_WIDTH]:
        lcd_byte(ord(char), True)


def wait_for(level, timeout=0.05):
    """Wait until ECHO reaches level. Return the time, or None on timeout."""
    end = time.monotonic() + timeout
    while GPIO.input(ECHO) != level:
        if time.monotonic() > end:
            return None
    return time.monotonic()


def read_distance():
    GPIO.output(TRIG, False)
    time.sleep(0.07)
    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)
    start = wait_for(1)
    stop = wait_for(0) if start else None
    if stop is None:
        return None
    return round((stop - start) * 17150, 2)


def send_sms(client, body):
    try:
        client.messages.create(to=os.environ["ALERT_TO"],
                               from_=os.environ["TWILIO_FROM"],
                               body=body)
    except Exception as err:   # keep monitoring if the network fails
        print("SMS failed:", err)
        return False
    return True


def main():
    client = Client(os.environ["TWILIO_SID"], os.environ["TWILIO_TOKEN"])
    GPIO.setmode(GPIO.BCM)
    for pin in (LCD_RS, LCD_E, LCD_D4, LCD_D5, LCD_D6, LCD_D7, BUZ, TRIG):
        GPIO.setup(pin, GPIO.OUT)
    GPIO.setup(ECHO, GPIO.IN)

    lcd_init()
    lcd_string("RaspberryPi Flood", LCD_LINE_1)
    lcd_string("Monitor & Alert", LCD_LINE_2)
    time.sleep(2)

    sent = set()   # alerts already texted and still active

    while True:
        distance = read_distance()
        humidity, temp = Adafruit_DHT.read_retry(Adafruit_DHT.DHT11, DHT_PIN,
                                                 retries=3, delay_seconds=1)

        active = []
        if temp is not None and temp > TEMP_LIMIT:
            active.append("High Temperature")
        if humidity is not None and humidity > HUM_LIMIT:
            active.append("High Humidity")
        if distance is not None and distance <= LEVEL_LIMIT:
            active.append("Water Level High")

        line1 = "Sensor error" if distance is None else f"Dist:{distance} cm"
        if temp is None or humidity is None:
            line2 = "DHT error"
        else:
            line2 = f"{temp:.1f}C {humidity:.1f}%"
        print(line1, "|", line2, "|", active)

        lcd_string(line1, LCD_LINE_1)
        lcd_string(active[-1] if active else line2, LCD_LINE_2)
        GPIO.output(BUZ, bool(active))

        sent &= set(active)   # re-arm alerts that have cleared
        for alert in active:
            if alert not in sent and send_sms(client, f"***ALERT*** {alert}"):
                sent.add(alert)

        time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    finally:
        GPIO.cleanup()
