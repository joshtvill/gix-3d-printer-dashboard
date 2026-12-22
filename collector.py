import json
import time
import paho.mqtt.client as mqtt
from printer import Printer
from supabase import create_client
from bambu import BambuClient, make_ssl_context

with open("config.json") as f:
    configs = json.load(f)

with open("database.json") as f:
    db_config = json.load(f)

supabase = create_client(db_config["url"], db_config["secret_key"])

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected to {userdata.name}")
    client.subscribe(f"device/{userdata.serial}/report")
    client.publish(f"device/{userdata.serial}/request", json.dumps({"pushing": {"sequence_id": "0", "command": "pushall"}}))


def on_message(client, userdata, msg):
    message = json.loads(msg.payload)
    changes = message.get("print", {})
    userdata.update(changes)

def make_client(cfg, printer):
    """Create, configure, and return an MQTT client for one printer."""
    client = BambuClient(cfg["serial"], mqtt.CallbackAPIVersion.VERSION2, userdata=printer)
    client.username_pw_set("bblp", cfg["access_code"])
    client.tls_set_context(make_ssl_context())
    client.on_connect = on_connect
    client.on_message = on_message
    return client

def upload(db, printers):
    """Send every printer's summary to Supabase in one request."""
    rows = [printer.summary() for printer in printers]
    try:
        db.table("printers").upsert(rows).execute()
        print(f"{time.strftime('%H:%M:%S')} uploaded {len(rows)} printers")
    except Exception as e:
        print(f"{time.strftime('%H:%M:%S')} Error uploading printers: {e}")  # time and error, then carry on

printers = []
clients = []
for cfg in configs:
    printer = Printer(cfg["name"], cfg["serial"], cfg["bay"], cfg["position"])
    client = make_client(cfg, printer)
    clients.append(client)
    try:
        client.connect(cfg["ip"], 8883)
    except Exception as e:
        print(f"Error connecting to {cfg['name']}: {e}")
    client.loop_start()
    printers.append(printer)
    
try:
    while True:
        time.sleep(30)
        print("-" * 40)
        upload(supabase, printers)
except KeyboardInterrupt:
    for client in clients:
        client.loop_stop()