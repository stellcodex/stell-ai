"""Explicit operator-only staging CLI. No remote APIs or automatic promotion."""
import argparse
import json
import sqlite3
from pathlib import Path
from contextlib import closing
from runtime_app.lib.academy_intake import init, read_package, import_package, runtime_status

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    stage=sub.add_parser("stage")
    for x in ("db","package","manifest-sha256","scope","dataset"):
        stage.add_argument("--"+x,required=True)
    status=sub.add_parser("status")
    status.add_argument("--db",required=True)
    a=parser.parse_args(argv)
    if a.action=="status":
        print(json.dumps(runtime_status(a.db)))
        return
    db_path=Path(a.db)
    if not db_path.is_absolute() or db_path.is_symlink() or not db_path.parent.is_dir():
        parser.error("absolute operator-controlled Academy review database path required")
    p=read_package(Path(a.package),a.manifest_sha256)
    # Package verification before touching DB. Existing legacy DB is not dropped.
    # Set filesystem ACL/ownership externally; never use a shared customer folder.
    with closing(sqlite3.connect(db_path,timeout=5)) as db:
        init(db)
        result=import_package(db,a.scope,a.dataset,p)
    print(json.dumps(result))

if __name__=="__main__":
    main()
