# Security

Current controls:

- API keys are never required for local demo mode.
- Common bearer tokens, GitHub tokens, AWS access keys, JWTs, private keys and password-like values are redacted before trace storage.
- Tool actions can be evaluated with deterministic risk scoring. It covers credential paths, dangerous shell commands,
  cloud metadata addresses, lookalike local hosts and secrets in tool arguments.
- Unknown high-risk actions default to ask or deny.

Current limitations:

- Human approval is not implemented yet.
- Demo tools are not executable yet.
- Attack scenarios test the policy engine, not how a model reacts to an injection.
- External GET requests are allowed by default. Only credentials are detected in them, so other data can leave this way.
- Shell commands are matched against patterns, which a determined attacker can obfuscate. Shell access always needs approval.
- Do not run untrusted commands through future tool adapters without sandboxing.

