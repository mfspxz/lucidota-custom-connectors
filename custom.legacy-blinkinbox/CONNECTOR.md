

# BlinkInbox

## Purpose
BlinkInbox (https://blinkinbox.club) — disposable receive-only email inboxes
with automatic OTP / verification-link extraction. REST API at
`https://api.blinkinbox.club/api/v1`, Bearer `bb_live_...` auth, plus one
HMAC-signed webhook (`email.received` events). Used for signup-flow testing,
agent browsing identities, and privacy-preserving signups.

Use BlinkInbox with the user-connected `custom.blinkinbox` credential.

## Tooling
CLI lives at `~/workspace/custom-connectors/custom.legacy-blinkinbox/bin/bb`:

```
bb me                        # plan, limits, usage  (GET /me)
bb create [--prefix X] [--ttl 30] [--label X]   # POST /inboxes
bb list                      # GET /inboxes
bb get <inbox>               # GET /inboxes/{inbox}
bb delete <inbox>            # DELETE /inboxes/{inbox}
bb messages <inbox> [--from X] [--subject X] [--unread]
bb wait <inbox> [--timeout 45] [--from X] [--subject X] [--otp]
bb otp <inbox> [--timeout 30]
bb webhooks                  # list
bb webhook-test <id>         # POST /webhooks/{id}/test
```

Python CLIs must import
`/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py` and call
`add_surrogate_to_request(...)` before authenticated requests. They must send
only `hsurr:*` values, and only to the hosts below. Egress note (verified
2026-10-11): `blinkinbox.club` (www) is reachable from this VM but
`api.blinkinbox.club` currently times out at the egress proxy (3 attempts,
0 bytes). If API calls fail, re-check reachability before blaming auth.

## Auth
The credential is already stored; nothing here collects one. Never ask the
user to paste a raw key in chat, set a secret environment variable, pass a
secret flag, or write an auth file.

A 401 or 403 is a question about the request before it is a question about
the key. Check that the credential was attached at all: a request built
without the helpers named under Tooling carries nothing, and that looks
exactly like a wrong or under-scoped token. Only once a request that did
carry the credential is still rejected, call
`credentials.request_api_access` with `reconnect` to replace it. The
connector is stored as `custom.blinkinbox`.

The **webhook secret** (returned once at `POST /webhooks`) is a different
secret from the API key. It goes to the vault immediately at creation and
is deployed as the Worker secret `BLINKINBOX_WEBHOOK_SECRET` — never into
chat, logs, or the repo.

## Operating Rules
1. Use this skill when the user asks for BlinkInbox or disposable inboxes.
2. Restrict authenticated requests to: `api.blinkinbox.club`.
3. **Daily quota: 3 inboxes/day on Developer** (10 Pro, unlimited Scale).
   `bb` tracks creations in `usage.json` and refuses to burn the quota
   silently — every create prints remaining quota. Respect 429s: back off,
   do not retry-loop the quota.
4. Inboxes are receive-only and auto-expire (30 min browser / up to 60 min
   API on Developer). Mail is deleted 24h after expiry. Do not treat an
   inbox as durable storage.
5. `email.received` webhook events land in the ledger via the drain at
   `~/workspace/blinkinbox-webhook/` — read there before re-implementing.
6. Do not print, log, or persist raw credentials or the webhook secret.
7. If auth is missing or rejected, follow the Auth section rather than
   asking for a key.
