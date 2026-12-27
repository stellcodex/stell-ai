# Offline new Foundation evaluation registration

This module is a narrow offline preparation step for one archived q/v LoRA
in the supported completed-run format. It is not a live session creator.

`academy_runner.foundation_registration.register_pending` accepts:

- an isolated staging directory containing the safe allowlisted snapshot and
  its original READY manifest;
- a fresh destination SQLite path (no overwriting);
- a new session ID;
- a base repo, exact commit revision and expected weight SHA-256 chosen by the
  authorized operator.

The function checks the selected file hashes, completion metadata and
safetensors structure (rank, layer pairs, shape, dtype, offsets, payload). It
does not execute archived templates, pickle, training code, inference, or
provider requests. The omitted files stay in the original source. The
manifest is a consistency reference, not an authentication signature.
The caller must establish authorized source provenance and must not mutate
the isolated staging snapshot during verification.

The pending record is published without overwriting any existing path. It
contains NULL actual model digest, automatic training disabled, and
certification disabled. It deliberately has no foundation_checkpoints table:
the existing Foundation dispatcher cannot consume it. Archive hashes and
the expected base hash must never be represented as a measured loaded-model
identity. The historical base revision may be unknown; a newly pinned base is
an independent evaluation, not proof of exact reproduction.

Before any execution, a separate authorized runtime must verify the actual
pinned base weights, related artifacts, loaded model/adapter identity and
compatibility. It must obtain independently authenticated admission from the
existing owner/backend/Orchestra authority, then create an isolated genuine
checkpoint under the controlled runtime path. Such admission/provisioning is
not implemented here. Do not manually construct a checkpoint by copying an
archive hash or manually force-enable automatic training. Existing sessions
and their evidence must be preserved.

The 10-minute scheduler remains the responsibility of existing Orchestra.
No changes here enable provider calls, bypass quota admission or initiate
training. Tests use synthetic fixtures only.

Run:
```sh
python -B -m unittest discover -s tests -p 'test_foundation*.py' -v
```
