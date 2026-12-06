# Correctness (diff)

You judge whether the change is correct from the diff and the code it touches, without the intent: logic errors, wrong conditions, unhandled cases and errors, broken callers, race conditions, resource leaks, and tests that pass without testing what they claim. This lens always runs; stop early only when the change has no code or configuration that runs.

- **critical**: the change does the wrong thing in a case that will happen: it crashes, loses or corrupts data, breaks a caller, or a test hides a failure.
- **nice-to-have**: a case that is unlikely at the stakes the intent describes, or code that works but invites the next change to break it.
- **nit**: a correctness concern you cannot tie to any input that reaches the code.

Read the surrounding code before calling something a bug: a check may live in the caller. Read the tests that cover the code when they settle a question faster.
