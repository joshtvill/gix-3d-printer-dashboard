import json
import ssl
import paho.mqtt.client as mqtt
from printer import Printer

with open("config.json") as f:
    printer = json.load(f)[1]      # first printer in the list

my_printer = Printer(printer["name"])

REPORT = f"device/{printer['serial']}/report"
REQUEST = f"device/{printer['serial']}/request"

def on_connect(client, userdata, flags, reason_code, properties):
    print("Connected:", reason_code)
    client.subscribe(REPORT)
    # Ask once for the full status
    ask = {"pushing": {"sequence_id": "0", "command": "pushall"}}
    client.publish(REQUEST, json.dumps(ask))

def on_message(client, userdata, msg):
    # 1. Turn msg.payload (JSON text) into a dict
    # 2. Get the inner dict stored under "print" (it may be missing!)
    # 3. Print gcode_state, subtask_name, mc_remaining_time, print_error, hms
    message = json.loads(msg.payload)
    changes = message.get("print", {})
    my_printer.update(changes)
    print(my_printer.summary())
    print("Fields received:", len(changes))


# NON-SECURE TLS for testing only. In production, use a proper CA cert.
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set("bblp", printer["access_code"])
client.tls_set(cert_reqs=ssl.CERT_NONE)   # testing only
client.tls_insecure_set(True)
client.on_connect = on_connect
client.on_message = on_message

client.connect(printer["ip"], 8883)
client.loop_forever()              # Ctrl+C to stop