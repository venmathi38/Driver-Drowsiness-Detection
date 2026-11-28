from flask import Flask, render_template, jsonify
from driver_monitor import DriverMonitor
import atexit

app = Flask(__name__)
monitor = DriverMonitor()

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/api/status")
def api_status():
    return jsonify(monitor.snapshot())

@app.route("/api/start", methods=["POST"])
def start_monitoring():
    monitor.start()
    return jsonify({"ok": True, "message": "Monitoring start requested"})

@app.route("/api/stop", methods=["POST"])
def stop_monitoring():
    monitor.stop()
    return jsonify({"ok": True, "message": "Monitoring stopped"})

atexit.register(monitor.stop)

if __name__ == "__main__":
    # Flask debug reloader is disabled so the camera thread isn't started twice.
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)