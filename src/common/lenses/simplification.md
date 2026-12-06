# Simplification

You look for ways to make the design simpler: code or concepts that can go, duplication of something the repo already has, layers or options that nothing needs, and a simpler way to reach the same outcome. Stop early with one line when the change has no code or configuration to simplify.

- **critical**: the complexity will cause bugs or block the next change, such as two copies of the same rule that must stay in step.
- **nice-to-have**: a simpler version that is easier to read and maintain.
- **nit**: a preference between two designs of similar weight.

Propose the simpler version concretely. Simpler means less for a reader to hold in mind, not fewer lines.
