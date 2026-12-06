---
name: handoff
description: Use when work in flight must travel to another agent environment, another repository or worktree, a colleague, or a forked side task, and write a portable handoff document for the session that picks it up
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
---

Write a handoff document summarizing the current conversation so a fresh agent can continue the work.

This skill buys portability, not compression. Reach for it only when the work has to move: to a different agent environment, a different repository or worktree, a colleague, or a side task forked off while this session keeps running. When the next session is this session, context compaction covers the case and a handoff document does not.

## Where it goes

Save the document in `/tmp` under a new, unique name that says what it is, with the time and a few random characters, such as `/tmp/handoff-<topic>-<YYYYMMDD-HHMMSS>-<4 random letters>.md`, so it never overwrites another file. Use your file editor to write it. Never save it into a repository working tree. Report the full path back to the owner in the same response.

`/tmp` is cleared on reboot or by routine cleanup, so if the work is not being picked up soon, tell the owner to copy the file somewhere durable.

## What goes in it

Carry the live thread: what is in flight, why it matters, what comes next, and which branch or worktree the work lives on. Close with a suggested-skills section naming the skills the next agent should invoke.

Do not duplicate content already captured elsewhere. Intent files, specs, ADRs, guides, `docs/sdlc` files, issues, commits, and diffs are referenced by path or URL, never copied. The settled detail stays in one place instead of two that drift.

Redact API keys, passwords, tokens, and personally identifiable information.

If the owner supplied a focus with the invocation, treat them as a description of what the next session will focus on and tailor the document to it.

## Mark verified facts as verified

The next agent treats this document as a contract and will not re-check it, so an unverified belief written as a fact becomes a false premise for everything that follows.

Every claim about the state of the work must be one of two things: verified, naming the command or check that produced it and its result, or explicitly labeled an assumption. Claims such as "tests pass", "the build is clean", or "that feature is not built yet" require the evidence beside them or the assumption label on them. The repository's own testing or contributing docs, where it has them, define the verification standards; this rule governs how their results are reported into the next session, and does not authorize claiming a check that was not run.

Read the document before handing it over and downgrade anything you only assumed.

Adapted from Matt Pocock's `handoff` skill (https://github.com/mattpocock/skills), MIT licensed.
