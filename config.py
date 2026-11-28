import os

# Detection thresholds. Tune with your own camera/light conditions.
EAR_THRESHOLD = float(os.getenv("EAR_THRESHOLD", "0.20"))
EYE_CLOSED_SECONDS = float(os.getenv("EYE_CLOSED_SECONDS", "6.0"))

YAWN_MAR_THRESHOLD = float(os.getenv("YAWN_MAR_THRESHOLD", "0.60"))
YAWN_SECONDS = float(os.getenv("YAWN_SECONDS", "2.5"))

# Approximate face-pose ratio; needs calibration for each camera position.
HEAD_DOWN_RATIO_THRESHOLD = float(os.getenv("HEAD_DOWN_RATIO_THRESHOLD", "0.64"))
HEAD_DOWN_SECONDS = float(os.getenv("HEAD_DOWN_SECONDS", "7.0"))

CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "45"))

# Keep empty until you configure your own MacroDroid trigger.
MACRODROID_WEBHOOK = os.getenv("MACRODROID_WEBHOOK", "").strip()
ALERT_PHONE = os.getenv("ALERT_PHONE", "").strip()