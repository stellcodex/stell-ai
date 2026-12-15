# Windows CAD bridge: report protocol v1

The trusted measurement process must run separately from candidate macros.
Keep its HMAC key outside the candidate account and never expose it to model prompts.
Use a unique job ID per attempt. The coordinator must independently hash the
candidate and exported artifact and supply those expected digests to verify_report.
Persist consumed job IDs transactionally before accepting scores to prevent replay.
The verifier alone does not implement replay storage or establish host isolation.

Report fields: job_id, candidate_sha256, artifact_sha256, manifest (CAD-001-v1),
measurements (see cad_manifest.py). Sign the exact UTF-8 JSON bytes with HMAC-SHA256.
Do not sign measurements supplied by the macro. Measure the exported and reimported
geometry independently. Missing measurements remain not_run.

Windows host execution, SolidWorks COM measurement adapter, artifact transfer,
key provisioning and coordinator integration are not implemented by this protocol.
Do not enable unattended macro execution on the production workstation.
