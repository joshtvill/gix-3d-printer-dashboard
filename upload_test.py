import json
from supabase import create_client

with open("database.json") as f:
    db = json.load(f)

supabase = create_client(db["url"], db["secret_key"])

row = {
    # A fake printer with these keys:
    # name, status, filename, minutes_left, finish_time, error, last_seen
    # Timestamps: ISO strings or None
    "name": "Test Printer",
    "status": "printing",
    "filename": "test.gcode",
    "minutes_left": 42,
    "finish_time": "2023-10-01T14:30:00Z",
    "error": None,
    "last_seen": None,
}

result = supabase.table("printers").upsert(row).execute()
print(result.data)