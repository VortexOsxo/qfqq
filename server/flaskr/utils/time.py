from datetime import datetime, timezone
from zoneinfo import ZoneInfo

MONTREAL = ZoneInfo("America/Montreal")

def time_now_to_string()-> str:
    return datetime.now(timezone.utc).isoformat()

def string_to_time(time: str) -> datetime | None:
    try:
        return datetime.fromisoformat(time)
    except:
        return None

def  time_to_json(timestamp):
    return timestamp.astimezone(timezone.utc).isoformat() if timestamp else None