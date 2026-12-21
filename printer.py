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
    def __init__(self, name, serial):
        self.name = name
        self.serial = serial
        self.data = {}      # this printer's memory

    def update(self, changes):
        """Merge a partial message into self.data."""
        self.data.update(changes)

    def summary(self):
        """Return a dict: name, status, filename, minutes_left."""
        return {
            "name": self.name,
            "status": simplify_state(self.data.get("gcode_state")),
            "filename": self.data.get("subtask_name"),
            "minutes_left": self.data.get("mc_remaining_time")
        }

if __name__ == "__main__":
    p = Printer("Bay1-X1C-1", "SN123456")
    p.update({"gcode_state": "RUNNING", "subtask_name": "bracket", "mc_remaining_time": 42})
    p.update({"mc_remaining_time": 41})
    print(p.summary())