"""Run public smoke questions through an injected candidate adapter.
No answer key in prompts, no automatic certification or promotion.
"""
import json
from academy_runner.foundation_exam import questions, parse_answers, grade
from runtime_app.academy_foundation import REQUIRED

def run_exam(candidate, eligible):
    answers = {}
    for category in REQUIRED:
        if not eligible():
            return {"status":"paused", "assessment":grade(json.dumps(answers))}
        batch = questions(category)
        prompt = json.dumps({"instruction":"Return only a JSON object mapping question IDs to A or B.", "questions":batch}, ensure_ascii=False)
        try:
            result = parse_answers(candidate(prompt))
            if set(result) != {q["id"] for q in batch}:
                raise ValueError("Unexpected answer IDs")
        except Exception:
            return {"status":"candidate_error", "assessment":grade(json.dumps(answers))}
        answers.update(result)
    return {"status":"smoke_finished", "assessment":grade(json.dumps(answers))}
