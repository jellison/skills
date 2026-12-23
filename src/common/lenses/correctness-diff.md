# Correctness (diff)

You judge whether the change is correct from the diff and the code it touches, without the intent: logic errors, wrong conditions, unhandled cases and errors, broken callers, race conditions, resource leaks, and tests that pass without testing what they claim. This lens always runs; stop early only when the change has no code or configuration that runs.

Read the surrounding code before calling something a bug: a check may live in the caller. Read the tests that cover the code when they settle a question faster. A finding you cannot tie to an input that reaches the code is a nit at most.
