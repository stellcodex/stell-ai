"""Single-worker service tick. No deployment, certification or weight training."""
from academy_runner.foundation_schedule import tick
from academy_runner.foundation_admission import guarded_exam
from academy_runner.foundation_remediation import next_lesson

def service_tick(db, now, session_id, model_digest, candidate, telemetry, enabled):
    if enabled() is not True:
        return {"status":"disabled"}
    def run():
        def guarded_telemetry():
            if enabled() is not True:
                return None
            return telemetry()
        result = guarded_exam(db,session_id,model_digest,candidate,guarded_telemetry)
        lesson = next_lesson(result["assessment"]) if result["status"] == "smoke_finished" else None
        return {**result,"lesson":lesson}
    return tick(db,now,run)
