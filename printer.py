import time
from datetime import datetime, timedelta, timezone


def simplify_state(gcode_state):
    """Return 'open'   , 'printing', 'paused', 'error', or 'unknown'."""
    states = {
        "RUNNING": "printing",
        "PREPARE": "printing",
        "PAUSE": "paused",
        "FAILED": "error",
        "IDLE": "open",
        "FINISH": "finished"
    }
    return states.get(gcode_state, "unknown")

class Printer:
    def __init__(self, name, serial, bay=None, position=None):
        self.name = name
        self.bay = bay
        self.position = position
        self.serial = serial
        self.last_seen = None
        self.data = {}      # this printer's memory

    def update(self, changes):
        """Merge a partial message into self.data."""
        self.data.update(changes)
        self.last_seen = time.time()   # update timestamp whenever we get a message

    def is_online(self, timeout=120):
        """True if a message arrived in the last `timeout` seconds."""
        if self.last_seen is None:
            return False
        return time.time() - self.last_seen < timeout

    def finish_time(self):
        """Return e.g. '2023-10-01T14:30:00Z', or None if not printing."""
        minutes = self.data.get("mc_remaining_time")
        if simplify_state(self.data.get("gcode_state")) != "printing" or minutes is None:
            return None
        return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()

    def error(self):
        """Return a print_error, or None if there's no problem."""
        code = self.data.get("print_error", 0)
        if code != 0:
            return f"Error {code}"
        else:
            return None

    def last_seen_iso(self):
        """Return last_seen as an ISO timestamp, or None if never seen."""
        if self.last_seen is None:
            return None
        return datetime.fromtimestamp(self.last_seen, timezone.utc).isoformat()

    def summary(self):
        """Return a dict: name, status, filename, minutes_left, finish_time, error, last_seen.""" 
        if self.is_online():
            return {
                "name": self.name,
                "status": simplify_state(self.data.get("gcode_state")),
                "filename": self.data.get("subtask_name"),
                "minutes_left": self.data.get("mc_remaining_time"),
                "finish_time": self.finish_time(),
                "error": self.error(),
                "last_seen": self.last_seen_iso(),
                "bay": self.bay,
                "position": self.position
            }
        else:
            return {
                "name": self.name,
                "status": "offline",
                "filename": None,
                "minutes_left": None,
                "finish_time": None,
                "error": None,
                "last_seen": self.last_seen_iso(),
                "bay": self.bay,
                "position": self.position
            }

if __name__ == "__main__":
    p = Printer("Bay1-X1C-1", "SN123456", bay=1, position=1)
    p.update({"gcode_state": "RUNNING", "subtask_name": "bracket", "mc_remaining_time": 42})
    p.update({"mc_remaining_time": 41})
    p.last_seen = time.time() - 300
    print(p.summary())
    never = Printer("Never-Connected", "SN0", bay=None, position=None)
    print(never.summary())    # should show last_seen: None