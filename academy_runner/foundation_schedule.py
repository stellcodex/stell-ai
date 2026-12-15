"""One claimed exam cycle per ten-minute slot; single-worker execution required."""
import math

INTERVAL = 600

def tick(db, now, run):
    if not isinstance(now,(int,float)) or not math.isfinite(now) or now<0:
        raise ValueError("Invalid clock")
    slot=int(now)//INTERVAL
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS foundation_schedule (slot INTEGER PRIMARY KEY)")
        latest=db.execute("SELECT MAX(slot) FROM foundation_schedule").fetchone()[0]
        if latest is not None and slot<=latest:
            return {"status":"waiting","slot":slot}
        claimed=db.execute("INSERT OR IGNORE INTO foundation_schedule VALUES (?)",(slot,)).rowcount
    if not claimed:
        return {"status":"waiting","slot":slot}
    return {"status":"cycle","slot":slot,"result":run()}
