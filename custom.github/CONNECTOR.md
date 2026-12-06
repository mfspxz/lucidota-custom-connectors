# GitHub (vault PAT) — custom.github

The estate's GitHub personal access token, stored in the Secure Vault via the
`custom.github` API-key connection (operator-supplied 2026-12-02, replacing
the dead file-based PAT at ~/workspace/keys/GITHUB_PAT, which returns 401).

## Helper

`bin/github_api.py` — calls api.github.com with the vault token through the
connector surrogate (`dynamic_credentials.add_surrogate_to_request`); the real
token never appears in the process, arguments, or output.

- `github_api.py auth-check` — GET /user; on 200 prints login/id/type only.
- `github_api.py get <path>` — GET any api.github.com path.
- `github_api.py api <METHOD> <path> [--json '<body>']` — arbitrary call.

Prints `{"http_status": int, "payload": ...}`; exit 0 when the API answered
(any status) — the caller classifies.

## Verified state (2026-12-02)

- Credential: STORED in the vault (connection confirmed by the runtime).
- Live verification: **NOT ESTABLISHED from this sandbox.** Both urllib and
  curl fail to reach api.github.com here (egress proxy: tunnel 403 / connect
  failure) — the same hard block recorded since November 2026. This is a
  transport block, not a credential rejection: no request carrying the token
  has reached GitHub yet, so the token's validity is UNKNOWN until a call
  lands from an unblocked route.
- The GitHub MCP connector (system) is a separate OAuth path and remains the
  working write transport from this estate; it does not use this token.
