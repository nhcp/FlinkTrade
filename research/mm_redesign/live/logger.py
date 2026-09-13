"""Structured event logging for Bot 1 live v3. JSONL file (one event per
line, machine-parseable) plus a human-readable mirror to stdout so fills
and adverse-selection checks can be watched live in a terminal.

Event types used elsewhere in this directory:
  quote_open, quote_reprice, quote_cancel, order_placed, order_rejected,
  fill, adverse_check, halt, kill_switch, error, connectivity_check
"""
import json
import time
from pathlib import Path

HERE = Path(__file__).parent
LOG_DIR = HERE / "logs"
LOG_DIR.mkdir(exist_ok=True)


def _log_path():
    return LOG_DIR / f"events_{time.strftime('%Y%m%d')}.jsonl"


def log_event(event_type, **fields):
    rec = {
        "ts": time.time(),
        "ts_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "type": event_type,
        **fields,
    }
    line = json.dumps(rec, default=str)
    with open(_log_path(), "a") as f:
        f.write(line + "\n")
    summary = " ".join(f"{k}={v}" for k, v in fields.items())
    print(f"[{rec['ts_iso']}] {event_type:18s} {summary}", flush=True)
    return rec


def tail_summary(n=20):
    """Quick human summary of the most recent events — for checking in on
    the bot without needing a dashboard. `python3 logger.py [n]`."""
    path = _log_path()
    if not path.exists():
        print(f"No events yet today ({path})")
        return
    lines = path.read_text().splitlines()[-n:]
    for line in lines:
        rec = json.loads(line)
        fields = {k: v for k, v in rec.items() if k not in ("ts", "ts_iso", "type")}
        print(f"[{rec['ts_iso']}] {rec['type']:18s} {fields}")


if __name__ == "__main__":
    import sys
    tail_summary(int(sys.argv[1]) if len(sys.argv) > 1 else 20)
