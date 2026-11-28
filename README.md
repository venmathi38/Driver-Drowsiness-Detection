# Real-Time Driver Drowsiness Detection and Vehicle Safety Alert System

## Project Overview

This project is designed to detect driver drowsiness and provide safety alerts using computer vision and IoT technology.

The system uses a camera to monitor the driver's eyes and an ultrasonic sensor to detect nearby obstacles. When drowsiness or a close obstacle is detected, the system activates warning alerts.

## Features

- Real-time face and eye monitoring
- Driver drowsiness detection using Python
- Critical drowsiness alert
- Ultrasonic obstacle distance measurement
- Distance-based warning and critical alerts
- ESP32-based hardware alert system
- WiFi and MQTT communication
- Buzzer and LED warning system
- Flask monitoring dashboard


## Project Screenshots

### Driver Drowsiness Detection
![Driver Drowsiness Detection](screenshots/drowsiness-detection.png)

### ESP32 Wokwi Simulation
![Wokwi Circuit](screenshots/wokwi-circuit.png)

### Flask Dashboard
![Monitoring Dashboard](screenshots/dashboard.png)

## Software

- Python
- OpenCV
- Flask
- MQTT
- VS Code

## Hardware and Simulation

- ESP32
- Ultrasonic Sensor
- Buzzer
- LEDs
- OLED Display
- Servo Motor
- Wokwi Simulation

## System Architecture

```text
Camera
  |
  v
Python Drowsiness Detection
  |
  v
MQTT over WiFi
  |
  v
ESP32
  |
  +---- Ultrasonic Sensor
  |
  +---- Buzzer
  |
  +---- LEDs
```

## Alert Logic

| Condition | System Response |
|---|---|
| Distance above 30 cm | Safe |
| Distance from 15 cm to 30 cm | Warning |
| Distance below 15 cm | Critical Alert |
| Drowsiness detected | Drowsiness Warning |

## Implementation

The software component was developed and tested using Python in VS Code.

The hardware alert logic was simulated using Wokwi. WiFi and MQTT connectivity were established, and distance-based alert behavior was tested using the ultrasonic sensor simulation.

## Future Enhancements

- Physical hardware implementation
- Vehicle speed reduction mechanism
- Improved driver safety features

## Disclaimer

This project is an academic prototype developed for educational and demonstration purposes. It is not a certified automotive safety system.
