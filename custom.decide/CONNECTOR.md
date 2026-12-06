# Decide

- `custom.decide` connects Muse to Decide through its REST API at `api.trydecide.ai`. It authenticates with the registered `api_key` credential, sent as a Bearer token.

- The helper lives at `~/workspace/custom-connectors/custom.decide/bin/decide_api.py`. It submits and polls spreadsheet conversions, document extractions, and image extractions, and it prints one JSON object with `http_status` and `payload` per call.

- The estate audit runner at `~/workspace/decide-auditor/decide_audit.py` uses this helper whenever `DECIDE_API_KEY` is not in the environment. Read `~/workspace/decide-auditor/AUDIT-RFC.md` before changing anything about the audit flow.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "decide",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.trydecide.ai"]
}
```

- Before the first change in a conversation, prove access with the harmless auth check. A valid credential returns HTTP 400 with a `missing_source` error body, because the empty request is authenticated but malformed:

```text
python3 ~/workspace/custom-connectors/custom.decide/bin/decide_api.py auth-check
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Submit a spreadsheet conversion

- Use this to upload a file with an audit or report prompt and get a conversion id back. It changes data on the Decide side and consumes account credits:

```text
python3 ~/workspace/custom-connectors/custom.decide/bin/decide_api.py submit-spreadsheet <file> --prompt-file <path> --output-format both
```

- Read the conversion id from the payload under `conversionId`, `id`, or `job_id`. Keep it, because polling and the audit log both need it.

## Poll a spreadsheet conversion

- Use this to read a conversion until its status reaches a terminal state:

```text
python3 ~/workspace/custom-connectors/custom.decide/bin/decide_api.py get-spreadsheet <conversionId>
```

- Terminal success states are `complete`, `completed`, `done`, `succeeded`, `success`, and `finished`. Terminal failure states are `failed`, `error`, `cancelled`, and `canceled`.

## Extract a document

- Use this to submit a document for structured extraction and to poll the result:

```text
python3 ~/workspace/custom-connectors/custom.decide/bin/decide_api.py submit-document <file> --schema <name> --return-sources true
python3 ~/workspace/custom-connectors/custom.decide/bin/decide_api.py get-document <extractionId>
```

- The submission returns an extraction id under `extractionId` or `id`. This workflow is wired in the helper and in `decide_client.py`, and it is untested against the live API.

## Extract an image

- Use this to get structured JSON from one image:

```text
python3 ~/workspace/custom-connectors/custom.decide/bin/decide_api.py extract-image <file>
```

- This workflow is wired in the helper and covered by mock-server tests. It is untested against the live API.

## Recover from errors

- HTTP 400 with `missing_source` on the auth check means the credential works and the request was empty. Treat it as a pass.

- HTTP 401 or 403 means the credential was rejected. Follow the credential checks above before reconnecting.

- HTTP 402 or an error body naming credits or balance means the Decide account is out of credits. Stop submitting and report it, because retries cannot fix it.

- HTTP 429 and 5xx responses are safe to retry with backoff. The audit runner and `decide_client.py` already do this.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- Snapshot zips from the estate checkpoint run near 210 MB. Whether Decide accepts uploads that large is untested against the live API, and the first audited checkpoint will prove it one way or the other.

- The full client library with batch support, schedules, and typed errors lives at `~/workspace/decide-auditor/decide_client.py`, with tests at `~/workspace/decide-auditor/tests/test_decide_client.py`. It takes its key from the environment and is the fallback path when a key is provided that way.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
