"""One bounded smoke assessment cycle, not certification or weight training."""
from academy_runner.foundation_session import run_exam
from academy_runner.foundation_remediation import next_lesson

def cycle(candidate, eligible):
    result = run_exam(candidate, eligible)
    assessment = result["assessment"]
    if result["status"] != "smoke_finished":
        return {"status":result["status"],"assessment":assessment,"lesson":None,"certified":False}
    lesson = next_lesson(assessment)
    return {"status":"guidance_pending" if lesson else "holdout_required",
            "assessment":assessment,"lesson":lesson,"certified":False}
