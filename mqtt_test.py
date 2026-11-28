
import time
import paho.mqtt.client as mqtt

BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC = "venmathi-driver-unique-7291"

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="python-driver-test-7291"
)

client.connect(BROKER, PORT, 60)
client.loop_start()

time.sleep(2)

print("Sending DROWSY...")
client.publish(TOPIC, "DROWSY")
time.sleep(5)

print("Sending SAFE...")
client.publish(TOPIC, "SAFE")
time.sleep(2)

client.loop_stop()
client.disconnect()

print("MQTT test completed!")
