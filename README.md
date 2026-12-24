# IoT-based-Flood-Monitoring-and-Alert-System
Raspberry Pi system that monitors water level, temperature and
humidity, shows readings on a 16x2 LCD, sounds a buzzer and sends
SMS alerts through Twilio.

## Hardware
Raspberry Pi, HC-SR04 ultrasonic sensor, DHT11, 16x2 LCD, buzzer

## Setup
pip install RPi.GPIO Adafruit_DHT twilio

export TWILIO_SID=your_sid
export TWILIO_TOKEN=your_token
export TWILIO_FROM=your_twilio_number
export ALERT_TO=recipient_number

python3 flood_monitor.py
