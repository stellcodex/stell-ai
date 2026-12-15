# Adaptive communication requirements

Use authenticated tenant and user identifiers from the server, never model-supplied identity. Store explicit preferences separately from shared verified engineering knowledge. Require opt-in for persistent personalization; support review, correction, deletion and disabling. Do not infer sensitive traits or share one user's history with another. Personalization must not change authorization or factual standards.

Voice pipeline: speech recognition, dialogue, response generation, speech synthesis; support Turkish and English, interruption, text fallback and explicit microphone permission. Audio retention must be configurable and minimized. No voice impersonation.

Agent tools: least privilege, scoped credentials, bounded execution, audit logs, approval for consequential actions, prompt-injection resistance and independent evaluation.

Acceptance tests: cross-user isolation, consent withdrawal, preference correction, deletion, factual consistency across users, multilingual comprehension, speech transcription accuracy, interruption and tool authorization. This document defines requirements, not an implemented voice or personalization service.
