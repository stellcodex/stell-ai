# Foundation checkpoint: one resumable evaluation (review only)

Depends on the guarded-intake draft PR #15, exact parent
`3b45c2b53cfd9fd4f6298be312ec392835c41015`. Restores two unchanged public
historical primitives, `academy_runner/foundation_exam.py` and
`foundation_checkpoint.py`, from `e0d04a0387d4dc273c6528d61f490637f0a09c00`.
The answer key was already repository-visible: these questions are smoke
fixtures, not secret held-out engineering/evaluation data.

## Contract
- An existing SQLite `foundation_checkpoints` row must exist, with the original
  session ID, original measured model identity and exact `foundation-smoke-v1`
  exam version. Missing row, schema, corrupt content or mismatch blocks.
  No new session, reset, identity rewrite or automatic schema creation.
  Only the 64-character lowercase SHA-256 representation accepted by the
  companion backend is supported. Other historical representations require
  separately reviewed identity mapping, not silent normalization.
- `prepare_evidence_schema` is an explicit candidate migration; **do not run
  on production before backup, schema validation, release approval and exclusive
  writer cutover**. Existing database and answers remain intact. The old
  `resume_exam`, manual runner and scheduler are not started or restored.
- `read_next_plan` computes exactly one next unfinished category and a digest
  covering original identity, exam fixture manifest and before-state answers.
  It may return no plan (public smoke complete, NOT Foundation certification).
- `execute_one` requires an established Orchestra/backend inflight reservation,
  a runtime-owned verified original local model digest reader, and a reviewed,
  bounded local-only candidate callable. These are trusted dependency ports,
  not authenticated by this module; there is deliberately no default or fake
  production authority, signer, provider client, scheduler, API endpoint or
  automatic composition. The caller must ensure freshness, single bounded
  invocation, local endpoint ownership, immutable model identity through the
  call, and prohibit remote endpoints/retry. Simple configured tags are not
  attestation.
- The attempted row commits **before** the single candidate invocation. An
  interruption leaves attempted/unknown; no replay, automatic timeout reset,
  delete, new reservation or new session. Only question choices go to the
  candidate, never the key. The independent deterministic historical grader
  checks answers; evidence is staged and canonical-hashed privately.
- `pending_attempt` exposes the minimal reconciliation metadata, not answers.
  On restart a staged receipt is recovered without re-invoking the model.
  `accept_staged` invokes the existing authority's independently verified
  durable acknowledgement resolver bound to exact reservation, plan and
  digest; it atomically commits new answers with evidence acceptance. It
  cannot certify or promote learning. Hashes detect accidental corruption;
  the private writer/access boundary must prevent coordinated tampering.
- SQLite permits one writer during each transaction, not across the external
  invocation. Stop every historical writer and verify exclusive authorized
  ownership before activation. Concurrent new attempts are blocked by the
  persistent journal. Old writer conflict is detected before staging/accept,
  but that is not a substitute for stopping old runners.

## Required companion integration (not implemented here)
The prior backend PR #180 and Orchestra PR #7 receipt accepts positive
`actual_tokens` under the Qwen free-quota reservation. This **cannot** stand
for the local Foundation candidate: this adapter's receipt has
`kind=foundation-local-smoke`, `provider_tokens=0` by the local-only contract,
and no provider usage claim. Do not invent tokens, substitute Qwen for the
original local model, or use a fake provider receipt. The reviewed existing
authority protocol must support explicit local evidence type, zero provider
consumption, bound durable acknowledgement lookup and deny cross-kind
receipts. Preserve free-only remote-Qwen checks and ten-minute Orchestra
dispatch authority; an externally verified quota is still required by owner
policy prior to automatic training. No model inference for CI.

Then establish actual runtime checkpoint location/identity and original
local model service, real signed admission authority, verified provider quota
broker and protected network composition; prove state/CONTEXT_OK and end-to-end
acceptance. Do not overwrite or reconstruct an absent historical session.
A smoke score does not unlock specialist learning: independent held-out
verification and explicit owner-reviewed promotion remain required.

## Validation
`python -B -m unittest discover -s tests -p test_foundation_step.py -v`
uses synthetic candidates/authority and disposable real SQLite files; includes
real child-process termination prior to evidence commit, restart recovery,
competing connection, stale checkpoint, model digest mismatch, malformed
answers, tamper rejection, and atomic rollback. No actual model calls,
provider verification, production migration or training.
