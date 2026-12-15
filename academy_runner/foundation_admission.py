"""Single-worker exam admission using a trusted host telemetry callback."""
from runtime_app.academy_resources import admission
from academy_runner.foundation_resume import resume_exam

def guarded_exam(db, session_id, model_digest, candidate, telemetry):
    reason = "eligible"
    def eligible():
        nonlocal reason
        try:
            reason = admission(telemetry())
        except Exception:
            reason = "missing_telemetry"
        return reason == "eligible"
    result = resume_exam(db, session_id, model_digest, candidate, eligible)
    return {**result, "admission": reason}
