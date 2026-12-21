import json
import ssl
import time
import paho.mqtt.client as mqtt
from printer import Printer

with open("config.json") as f:
    configs = json.load(f)


def on_connect(client, userdata, flags, reason_code, properties):
    # userdata is this connection's Printer object
    # Print which printer connected, then subscribe and pushall
    # Hint: the topics need the serial number. Where can you store it?
    print(f"Connected to {userdata.name}")
    client.subscribe(f"device/{userdata.serial}/report")
    client.publish(f"device/{userdata.serial}/request", json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}}))


def on_message(client, userdata, msg):
    # Same as read_one.py, but update userdata instead of my_printer
    message = json.loads(msg.payload)
    changes = message.get("print", {})
    userdata.update(changes)
    # print(userdata.summary())
    # print("Fields received:", len(changes))

def make_client(cfg, printer):
    """Create, configure, and return an MQTT client for one printer."""
    # Same login and TLS lines as read_one.py, using cfg
    # Attach on_connect and on_message
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=printer)
    client.username_pw_set("bblp", cfg["access_code"])
    client.tls_set(cert_reqs=ssl.CERT_NONE)   # testing only
    client.tls_insecure_set(True)
    client.on_connect = on_connect
    client.on_message = on_message
    return client


printers = []
clients = []
for cfg in configs:
    printer = Printer(cfg["name"], cfg["serial"])
    client = make_client(cfg, printer)
    clients.append(client)
    try:
        client.connect(cfg["ip"], 8883)
    except Exception as e:
        print(f"Error connecting to {cfg['name']}: {e}")
    client.loop_start()             # listen in the background
    printers.append(printer)
    
try:
    while True:
        time.sleep(10)
        print("-" * 40)
        for printer in printers:
            print(printer.summary())
except KeyboardInterrupt:
    for client in clients:
        client.loop_stop()