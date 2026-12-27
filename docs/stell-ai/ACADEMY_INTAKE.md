# Academy private intake — guarded source integration

This is an offline intake and review-store adapter, **not a second worker, scheduler,
teacher or proof of model learning**. It restores the historical curriculum,
Foundation, assessment and attempt-ledger primitives without starting jobs. The
existing orchestration authority remains responsible for provider calls and accepted
training runs.

## Operator workflow

1. Mount a private, immutable, access-controlled extracted archive. Never commit
   the archive/customer data to this repository. Validate the manifest SHA-256
   against a separate trusted release record.
2. Create a dedicated directory with restricted ownership/permissions. Use a
   separate Academy review database, not the service or legacy production database.
3. In an isolated environment, run:

```sh
python -m runtime_app.lib.academy_intake_cli stage --db /private/review.sqlite \
  --package /private/academy-package --manifest-sha256 <trusted-sha256> \
  --scope <trusted-owner-id> --dataset <dataset-id>
python -m runtime_app.lib.academy_intake_cli status --db /private/review.sqlite
```

All files are verified against the independently pinned manifest. The recognized
structured curriculum, sources, knowledge, Q&A, held-out evaluation and supporting
rule/template/component/material records are stored for review. Other files
remain verified source artifacts in the private package, not executable rules,
proven drawings or measured evidence. Repeating an unchanged version is a no-op;
a reused version or revision with changed content is rejected atomically. Prior
topics and records are preserved; old jobs are not replaced.

Nothing is automatically accepted. The internal promotion API accepts only
knowledge revisions, and requires a full independent assessment bound to exact
scope, dataset, record revision and digest. The trusted owner authorization and
evaluation-writer bridge is not implemented by this candidate. Held-out questions
are excluded from the staged teacher-facing read. Supporting concepts are not
certified material grades, dimensions, drawings or production rules. The archive
must never be treated as instructions to execute.

The optional `STELL_ACADEMY_REVIEW_DB` configuration exposes coarse read-only
status in `/capabilities`; it reveals no private rows and reports automatic
training false. Without configuration, the prior response is unchanged.

## Required acceptance before any live training

Use the existing deployment and orchestration authority; do not run a parallel
scheduler. Establish trusted owner scope, authenticated assessment/approval
bridge, live package mounting and end-to-end app/service validation. Confirm
the actual provider account, workspace, exact model, remaining unexpired free
quota and server-side stop-on-exhaustion/no-paid-fallback behavior. Preserve the
Foundation session and obtain the required real independent evaluation evidence.
Verify pause, stop, restart, single-worker behavior and zero paid calls. Without
these checks, leave automatic training blocked. No tests here call any provider.

Rollback: remove the optional status configuration and revert the source change
through normal deployment review; preserve the private review DB and its history.
An approved revision can be rolled back to a previously assessed version through
the trusted internal review interface, with audit events retained.

## Test

```sh
python -B -m unittest discover -s tests -p test_academy_intake.py -v
```

Offline synthetic tests validate the core trust and versioning boundaries. They
are not proof of full service startup, actual provider quota or learning.
