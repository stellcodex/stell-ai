"""Manual Windows smoke run; no deployment or certification."""
import argparse
import json
import sqlite3
import time
from academy_runner.foundation_service import service_tick
from academy_runner.foundation_ollama import candidate_adapter
from academy_runner.windows_telemetry import sample

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--db",required=True)
    parser.add_argument("--model",required=True)
    parser.add_argument("--model-digest",required=True,help="Operator supplied model identity; not attestation")
    parser.add_argument("--session",required=True)
    parser.add_argument("--confirm-idle",action="store_true",help="Confirm no CAD or interactive workload for this manual run")
    args=parser.parse_args()
    if not args.confirm_idle:
        parser.error("Explicit idle confirmation required")
    candidate=candidate_adapter("http://127.0.0.1:11434",args.model)
    with sqlite3.connect(args.db) as db:
        result=service_tick(db,time.time(),args.session,args.model_digest,candidate,
                            lambda:sample(lambda:(False,False)),lambda:True)
        print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    main()
