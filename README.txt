DRIVER DROWSINESS & YAWNING DETECTION — SETUP

Files:
  app.py                 Flask dashboard + API
  driver_monitor.py      Webcam + MediaPipe detection loop
  config.py              Thresholds and optional MacroDroid settings
  status.json             Live status snapshot
  templates/dashboard.html Web dashboard
  requirements.txt        Python packages

Recommended environment:
  Python 3.12 (MediaPipe 0.10.14 compatibility)
  Windows 10/11, webcam

1) Open this folder in VS Code.
2) Create a virtual environment:
     py -3.12 -m venv .venv
     .venv\Scripts\activate
3) Install:
     python -m pip install --upgrade pip
     pip install -r requirements.txt
4) Start:
     python app.py
5) Open in your browser:
     http://127.0.0.1:5000
6) Click Start monitoring. Stop the camera from the dashboard or press ESC in the camera window.

Thresholds:
  Eyes closed continuously: 6 seconds
  Head-down sustained: 7 seconds
  Yawn: 2.5 seconds (WARNING only; no emergency webhook)

MacroDroid:
  For privacy/safety, no personal webhook or phone number is embedded.
  Set environment variables before launching:
    set MACRODROID_WEBHOOK=YOUR_OWN_MACRODROID_TRIGGER_URL
    set ALERT_PHONE=YOUR_PHONE_NUMBER
  Then run python app.py.
  The app sends a GET request with event, reason and time. Configure the MacroDroid trigger/action to receive those query parameters.
  Test with a harmless test trigger first. Do not configure automatic emergency calling without checking the trigger and permissions.

Troubleshooting:
  - Camera unavailable: close Zoom/Teams/Camera app; change CAMERA_INDEX in config.py (0 -> 1).
  - MediaPipe installation errors: use Python 3.12, not 3.13; reinstall in a fresh venv.
  - No alarm.wav is bundled. This project uses on-screen state and optional MacroDroid webhook. Add a valid WAV and implement local playback if you want an audible alarm.
  - Tune EAR_THRESHOLD, YAWN_MAR_THRESHOLD and HEAD_DOWN_RATIO_THRESHOLD for your camera. Head-down ratio is an approximate heuristic, not robust 3D pose estimation.

IMPORTANT:
This is an academic prototype and is not medically or safety validated. It may miss drowsiness or produce false alerts. Never rely on it while driving; test only in a parked vehicle or controlled setting.
