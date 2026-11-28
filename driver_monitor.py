
import winsound
import cv2
import mediapipe as mp
import math
import time
import threading
import json
import os
from datetime import datetime
import requests
import config


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STATUS_PATH = os.path.join(BASE_DIR, "status.json")
ALARM_PATH = os.path.join(BASE_DIR, "alarm.wav")


# Face Mesh landmarks
LEFT_EYE = [33, 160, 158, 133, 153, 144]
RIGHT_EYE = [362, 385, 387, 263, 373, 380]

MOUTH_TOP = 13
MOUTH_BOTTOM = 14
MOUTH_LEFT = 78
MOUTH_RIGHT = 308

NOSE = 1
CHIN = 152
FOREHEAD = 10


def distance(a, b):
    return math.hypot(
        a[0] - b[0],
        a[1] - b[1]
    )


def eye_aspect_ratio(eye):
    horizontal = distance(eye[0], eye[3])

    if horizontal < 1e-6:
        return 0.0

    vertical1 = distance(eye[1], eye[5])
    vertical2 = distance(eye[2], eye[4])

    return (vertical1 + vertical2) / (2.0 * horizontal)


def safe_default():
    return {
        "camera_active": False,
        "face_detected": False,
        "status": "Ready",
        "emergency": False,
        "reason": "Waiting to start",
        "ear": 0.0,
        "mouth_ratio": 0.0,
        "head_down_ratio": 0.0,
        "eyes_closed_seconds": 0.0,
        "head_down_seconds": 0.0,
        "yawn_seconds": 0.0,
        "total_alerts": 0,
        "last_alert_time": ""
    }


class DriverMonitor:

    def __init__(self):
        self.lock = threading.Lock()
        self.stop_event = threading.Event()

        self.thread = None
        self.cap = None
        self.face_mesh = None

        self.data = safe_default()

        # Detection timers
        self.eye_start = None
        self.head_start = None
        self.yawn_start = None

        # Prevent repeated alerts for the same event
        self.eye_event_sent = False
        self.head_event_sent = False

        # Prevent alarm from repeatedly playing
        # during one continuous critical event
        self.critical_alarm_sent = False

        # Webhook cooldown
        self.last_webhook = 0.0

        self.total_alerts = 0
        self.last_alert_time = ""

    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------

    def snapshot(self):
        with self.lock:
            return dict(self.data)

    def _update(self, **kwargs):
        with self.lock:
            self.data.update(kwargs)

            self.data["updated_at"] = datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

            try:
                with open(
                    STATUS_PATH,
                    "w",
                    encoding="utf-8"
                ) as f:
                    json.dump(
                        self.data,
                        f,
                        indent=2
                    )

            except OSError as exc:
                print("[STATUS] Error:", exc)

    # --------------------------------------------------
    # START / STOP
    # --------------------------------------------------

    def start(self):
        if self.thread and self.thread.is_alive():
            print("[MONITOR] Already running")
            return

        self.stop_event.clear()

        self.thread = threading.Thread(
            target=self._run,
            daemon=True
        )

        self.thread.start()

    def stop(self):
        self.stop_event.set()

        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=3)

        self._release_camera()

        self._update(
            camera_active=False,
            status="Stopped",
            emergency=False,
            reason="Monitoring stopped"
        )

    def _release_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

        if self.face_mesh is not None:
            self.face_mesh.close()
            self.face_mesh = None

    # --------------------------------------------------
    # ALARM SOUND
    # --------------------------------------------------

    def _play_alarm(self):
        if self.critical_alarm_sent:
            return

        if not os.path.exists(ALARM_PATH):
            print("[ALARM] alarm.wav not found:", ALARM_PATH)
            return

        try:
            winsound.PlaySound(
                ALARM_PATH,
                winsound.SND_FILENAME | winsound.SND_ASYNC
            )

            print("[ALARM] Critical drowsiness detected!")

            self.critical_alarm_sent = True

        except Exception as exc:
            print("[ALARM] Sound error:", exc)

    # --------------------------------------------------
    # MACRODROID WEBHOOK
    # --------------------------------------------------

    def _webhook_alert(self, reason):
        url = config.MACRODROID_WEBHOOK

        now = time.time()

        if not url:
            print("[MacroDroid] Webhook URL not configured")
            return

        if (
            now - self.last_webhook
            < config.ALERT_COOLDOWN_SECONDS
        ):
            print("[MacroDroid] Cooldown active")
            return

        payload = {
            "event": "driver_alert",
            "reason": reason,
            "time": datetime.now().isoformat(
                timespec="seconds"
            )
        }

        if config.ALERT_PHONE:
            payload["phone"] = config.ALERT_PHONE

        try:
            response = requests.get(
                url,
                params=payload,
                timeout=8
            )

            if response.ok:
                self.last_webhook = now

                self.total_alerts += 1

                self.last_alert_time = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                print("[MacroDroid] Webhook completed")

            else:
                print(
                    "[MacroDroid] HTTP status:",
                    response.status_code
                )

        except requests.RequestException as exc:
            print("[MacroDroid] Webhook error:", exc)

    # --------------------------------------------------
    # MAIN MONITORING
    # --------------------------------------------------

    def _run(self):

        self.cap = cv2.VideoCapture(
            config.CAMERA_INDEX,
            cv2.CAP_DSHOW
        )
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if not self.cap.isOpened():
            self._update(
                camera_active=False,
                status="Camera unavailable",
                emergency=False,
                reason="Could not open webcam"
            )

            self._release_camera()
            return

        mp_face_mesh = mp.solutions.face_mesh

        self.face_mesh = mp_face_mesh.FaceMesh(
           static_image_mode=False,
           max_num_faces=1,
           refine_landmarks=False,
           min_detection_confidence=0.35,
           min_tracking_confidence=0.35
        )

        self._update(
            camera_active=True,
            face_detected=False,
            status="SAFE",
            emergency=False,
            reason="Monitoring started"
        )

        print("[MONITOR] Started successfully")

        while not self.stop_event.is_set():

            ok, frame = self.cap.read()

            if not ok:
                self._update(
                    status="Camera frame error",
                    reason="Unable to read webcam"
                )

                time.sleep(0.1)
                continue

            frame = cv2.flip(frame, 1)

            h, w = frame.shape[:2]

            rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            result = self.face_mesh.process(rgb)

            now = time.time()

            # Default values
            values = {
                "face_detected": False,
                "status": "NO FACE",
                "emergency": False,
                "reason": "Face not visible",
                "ear": 0.0,
                "mouth_ratio": 0.0,
                "head_down_ratio": 0.0,
                "eyes_closed_seconds": 0.0,
                "head_down_seconds": 0.0,
                "yawn_seconds": 0.0,
                "total_alerts": self.total_alerts,
                "last_alert_time": self.last_alert_time
            }

            # --------------------------------------------------
            # FACE DETECTED
            # --------------------------------------------------

            if result.multi_face_landmarks:

                lm = result.multi_face_landmarks[0].landmark

                pts = [
                    (int(p.x * w), int(p.y * h))
                    for p in lm
                ]

                # Eye calculation
                left_eye = [
                    pts[i] for i in LEFT_EYE
                ]

                right_eye = [
                    pts[i] for i in RIGHT_EYE
                ]

                left_ear = eye_aspect_ratio(left_eye)
                right_ear = eye_aspect_ratio(right_eye)

                ear = (left_ear + right_ear) / 2.0

                # Mouth calculation
                mouth_width = distance(
                    pts[MOUTH_LEFT],
                    pts[MOUTH_RIGHT]
                )

                mouth_height = distance(
                    pts[MOUTH_TOP],
                    pts[MOUTH_BOTTOM]
                )

                mouth_ratio = (
                    mouth_height / max(mouth_width, 1.0)
                )

                # Head-down proxy
                face_height = distance(
                    pts[FOREHEAD],
                    pts[CHIN]
                )

                head_ratio = (
                    distance(
                        pts[NOSE],
                        pts[CHIN]
                    )
                    / max(face_height, 1.0)
                )

                # --------------------------------------------------
                # EYE CLOSURE TIMER
                # --------------------------------------------------

                if ear < config.EAR_THRESHOLD:

                    if self.eye_start is None:
                        self.eye_start = now

                    eye_secs = now - self.eye_start

                else:
                    self.eye_start = None
                    self.eye_event_sent = False
                    eye_secs = 0.0

                # --------------------------------------------------
                # HEAD DOWN TIMER
                # --------------------------------------------------

                if (
                    head_ratio
                    > config.HEAD_DOWN_RATIO_THRESHOLD
                ):

                    if self.head_start is None:
                        self.head_start = now

                    head_secs = now - self.head_start

                else:
                    self.head_start = None
                    self.head_event_sent = False
                    head_secs = 0.0

                # --------------------------------------------------
                # YAWN TIMER
                # --------------------------------------------------

                if (
                    mouth_ratio
                    > config.YAWN_MAR_THRESHOLD
                ):

                    if self.yawn_start is None:
                        self.yawn_start = now

                    yawn_secs = now - self.yawn_start

                else:
                    self.yawn_start = None
                    yawn_secs = 0.0

                # --------------------------------------------------
                # ALERT REASONS
                # --------------------------------------------------

                reasons = []

                # Eyes closed continuously
                if (
                    eye_secs
                    >= config.EYE_CLOSED_SECONDS
                ):

                    reasons.append(
                        "Eyes closed continuously"
                    )

                    if not self.eye_event_sent:

                        self._webhook_alert(
                            "Eyes closed continuously"
                        )

                        self.eye_event_sent = True

                # Head down continuously
                if (
                    head_secs
                    >= config.HEAD_DOWN_SECONDS
                ):

                    reasons.append(
                        "Head down continuously"
                    )

                    if not self.head_event_sent:

                        self._webhook_alert(
                            "Head down continuously"
                        )

                        self.head_event_sent = True

                # --------------------------------------------------
                # STATUS
                # --------------------------------------------------

                if reasons:

                    if len(reasons) > 1:
                        state = "EMERGENCY"
                    else:
                        state = "CRITICAL"

                    reason = " + ".join(reasons)

                elif (
                    yawn_secs
                    >= config.YAWN_SECONDS
                ):

                    state = "WARNING"
                    reason = "Prolonged yawning"

                else:

                    state = "SAFE"
                    reason = "No prolonged drowsiness signs"

                # --------------------------------------------------
                # CRITICAL ALARM
                # --------------------------------------------------

                if state in (
                    "CRITICAL",
                    "EMERGENCY"
                ):

                    self._play_alarm()

                else:

                    # Reset alarm lock after recovery
                    self.critical_alarm_sent = False

                # --------------------------------------------------
                # UPDATE STATUS JSON
                # --------------------------------------------------

                values.update(
                    face_detected=True,
                    status=state,
                    emergency=state in (
                        "CRITICAL",
                        "EMERGENCY"
                    ),
                    reason=reason,
                    ear=round(ear, 3),
                    mouth_ratio=round(
                        mouth_ratio, 3
                    ),
                    head_down_ratio=round(
                        head_ratio, 3
                    ),
                    eyes_closed_seconds=round(
                        eye_secs, 1
                    ),
                    head_down_seconds=round(
                        head_secs, 1
                    ),
                    yawn_seconds=round(
                        yawn_secs, 1
                    ),
                    total_alerts=self.total_alerts,
                    last_alert_time=self.last_alert_time
                )

                # --------------------------------------------------
                # DRAW PREVIEW
                # --------------------------------------------------

                if state == "SAFE":
                    color = (0, 200, 0)

                elif state == "WARNING":
                    color = (0, 165, 255)

                else:
                    color = (0, 0, 255)

                cv2.putText(
                    frame,
                    f"STATE: {state}",
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    color,
                    2
                )

                cv2.putText(
                    frame,
                    f"EAR: {ear:.2f}  Closed: {eye_secs:.1f}s",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"Yawn: {yawn_secs:.1f}s  Head: {head_secs:.1f}s",
                    (20, 100),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    2
                )

            # --------------------------------------------------
            # FACE NOT DETECTED
            # --------------------------------------------------

            else:

                # Reset timers to avoid false alerts
                self.eye_start = None
                self.head_start = None
                self.yawn_start = None

                self.eye_event_sent = False
                self.head_event_sent = False

                self.critical_alarm_sent = False

                cv2.putText(
                    frame,
                    "FACE NOT TRACKED",
                    (20, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 165, 255),
                    2
                )

            # --------------------------------------------------
            # SAVE STATUS AND SHOW CAMERA
            # --------------------------------------------------

            self._update(**values)

            cv2.imshow(
                "Driver Drowsiness Detection",
                frame
            )

            # ESC to stop
            if cv2.waitKey(1) & 0xFF == 27:
                self.stop_event.set()
                break

        # --------------------------------------------------
        # CLEANUP
        # --------------------------------------------------

        self._release_camera()

        cv2.destroyAllWindows()

        self._update(
            camera_active=False,
            status="Stopped",
            emergency=False,
            reason="Monitoring stopped"
        )

        print("[MONITOR] Stopped")
