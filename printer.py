import time
from datetime import datetime, timedelta, timezone

CANCELLED = 0x0300400C   # print_error when someone cancels a print (50348044)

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
        self.start_time = None
        self.last_seen = None
        self.data = {}      # this printer's memory

    def status(self):
        """The dashboard status, using both gcode_state and print_error."""
        base_status = simplify_state(self.data.get("gcode_state"))
        if base_status == "error" and self.data.get("print_error", 0) in (0, CANCELLED):
            return "stopped"
        return base_status

    def update(self, changes):
        """Merge a partial message into self.data."""
        old_state = self.data.get("gcode_state")
        self.data.update(changes)
        new_state = self.data.get("gcode_state")
        if old_state not in ("PREPARE", "RUNNING", "PAUSE", None) and new_state in ("PREPARE", "RUNNING"):
            self.start_time = time.time()
        self.last_seen = time.time()   # update timestamp whenever we get a message

    def is_online(self, timeout=120):
        """True if a message arrived in the last `timeout` seconds."""
        if self.last_seen is None:
            return False
        return time.time() - self.last_seen < timeout

    def finish_time(self):
        """Return e.g. '2023-10-01T14:30:00Z', or None if not printing."""
        minutes = self.data.get("mc_remaining_time")
        if self.status() != "printing" or minutes is None:
            return None
        return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()

    def error(self):
        """Return an error message, or None if there's no error, or the stop was cancelled or cleared."""
        code = self.data.get("print_error", 0)
        if code in (0, CANCELLED):
            return None
        return f"Error {code}"

    def start_time_iso(self):
        """Return start_time as an ISO timestamp, or None if never seen."""
        if self.start_time is None:
            return None
        return datetime.fromtimestamp(self.start_time, timezone.utc).isoformat()

    def last_seen_iso(self):
        """Return last_seen as an ISO timestamp, or None if never seen."""
        if self.last_seen is None:
            return None
        return datetime.fromtimestamp(self.last_seen, timezone.utc).isoformat()

    def summary(self):
        """Return a dict: name, status, start_time, minutes_left, finish_time, error, last_seen.""" 
        if self.is_online():
            return {
                "name": self.name,
                "status": self.status(),
                "start_time": self.start_time_iso(),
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
                "start_time": self.start_time_iso(),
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
    
    c = Printer("Cancel-Code-Test", "SN1")
    c.update({"gcode_state": "FAILED", "print_error": 50348044})
    print(c.summary())    # status "stopped", error None

    d = Printer("Stopped-Test", "SN3")
    d.update({"gcode_state": "FAILED", "print_error": 0})
    print(d.summary())    # status "stopped", error None

    f = Printer("Failed-Test", "SN2")
    f.update({"gcode_state": "FAILED", "print_error": 12345})
    print(f.summary())    # status "error", error "Error 12345"

    r = Printer("Already-Running-Test", "SN5")
    r.update({"gcode_state": "RUNNING"})
    print(r.start_time)                       # None: was already printing when we connected

    s = Printer("Start-Test", "SN4")
    s.update({"gcode_state": "IDLE"})
    print(s.start_time)                       # None
    s.update({"gcode_state": "PREPARE"})
    print(s.start_time)                       # a number: the print started
    first = s.start_time
    print(first is not None)
    s.update({"gcode_state": "PAUSE"})
    s.update({"gcode_state": "RUNNING"})
    print(s.start_time == first)              # True: resuming didn't reset it
    s.update({"gcode_state": "FINISH"})
    print(s.start_time == first)              # True: kept after finishing