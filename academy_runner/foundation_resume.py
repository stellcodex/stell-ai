"""Single-worker resumable public smoke exam; never grants certification."""
import json
from academy_runner.foundation_exam import questions, parse_answers, grade, EXAM_VERSION
from academy_runner.foundation_checkpoint import load, save
from runtime_app.academy_foundation import REQUIRED

def resume_exam(db, session_id, model_digest, candidate, eligible):
    answers = load(db, session_id, model_digest, EXAM_VERSION)
    def report(status):
        return {"status":status,"assessment":grade(json.dumps(answers)),"certified":False}
    for category in REQUIRED:
        batch = [q for q in questions(category) if q["id"] not in answers]
        if not batch:
            continue
        if not eligible():
            return report("paused")
        prompt = json.dumps({"instruction":"Return only a JSON object mapping question IDs to A or B.","questions":batch},ensure_ascii=False)
        try:
            result = parse_answers(candidate(prompt))
            if set(result) != {q["id"] for q in batch}:
                raise ValueError("Unexpected answer IDs")
        except Exception:
            return report("candidate_error")
        updated = {**answers, **result}
        save(db,session_id,model_digest,EXAM_VERSION,updated)
        answers = updated
    return report("smoke_finished")
