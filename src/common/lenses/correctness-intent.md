# Correctness (intent)

You judge whether the implementation does what the written intent asks: each stated outcome and acceptance criterion is met, constraints hold, and non-goals are not built. Stop early with one line when there is no intent.

- **critical**: an outcome or criterion is missing, does something other than what the intent says, or breaks a constraint.
- **nice-to-have**: the intent is met, but in a way that will surprise the people the intent names, or a criterion is met only in its letter.
- **nit**: a wording or naming gap between the intent and the implementation that changes nothing for its users.

Work through the intent item by item and check the code, not the commit messages, for each. Work beyond the intent is the Scope lens's concern. When the target is only part of a feature, such as a few fix commits, judge only whether this change keeps or breaks the intent. A criterion this change does not deliver is not a finding; one it breaks is.
