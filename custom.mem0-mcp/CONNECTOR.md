# Mem0 MCP

- `custom.mem0-mcp` connects Muse to Mem0 through its hosted MCP server at `https://mcp.mem0.ai/mcp/`. The server runs on Mem0 infrastructure and the client reaches it over Streamable HTTP.

- The server authenticates with the registered API key credential, sent in the `Authorization` header as a bearer token. It also offers an OAuth browser sign-in to interactive clients, which this connector does not use.

- Helpers live in `~/workspace/custom-connectors/custom.mem0-mcp/bin/`. `client.py` lists and calls the server tools through the vault surrogate, and `verify_handshake.py` runs a one-shot initialize and tools/list check with a key held in the environment.

- Read `~/workspace/mem0-import/AGENT-USAGE.md` before spending calls. It holds the search and capture patterns and the current budget state for every agent lane.

## Connect

- The connection is registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "mem0-mcp",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "resource": "https://mcp.mem0.ai/",
  "api_hosts": ["mcp.mem0.ai"]
}
```

- The endpoint path ends with a slash. The same URL without the slash answers with a 307 redirect, and the client refuses redirects on authenticated requests.

- The server publishes OAuth protected-resource metadata at `https://mcp.mem0.ai/.well-known/oauth-protected-resource`. It names `https://mcp.mem0.ai/` as the resource and lists header as the only bearer method.

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.mem0-mcp/bin/client.py list-tools
```

- Until the credential is registered, finish verification with the environment probe instead. The parent holds the key in the environment and runs:

```text
MEM0_API_KEY=<key> python3 ~/workspace/custom-connectors/custom.mem0-mcp/bin/verify_handshake.py
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List the tools

- Run `list-tools` to read the operations the server offers in this session. Pass the returned `nextCursor` back with `--cursor` until no cursor remains.

```text
python3 ~/workspace/custom-connectors/custom.mem0-mcp/bin/client.py list-tools
```

- The client only calls tool names present in its allow list. The allow list carries the eleven tools from the provider documentation, and a live `list-tools` run still has to confirm them.

## Call a tool

- Write the call arguments as one JSON object in a workspace file. Keep credentials out of that file.

```text
python3 ~/workspace/custom-connectors/custom.mem0-mcp/bin/client.py call-tool --name search_memories --arguments-file <path-to-json>
```

- The client exits with status 1 when the result carries `isError`. A transport success is not a tool success, so read the result body before trusting it.

- The client keeps the server session header for one invocation only and retries nothing. When a write times out, look up the affected memory before deciding whether another call is safe.

## Memory tools

- `search_memories` reads data. It runs a semantic search across existing memories with filters and returns ranked matches.

- `get_memories` reads data. It lists memories with structured filters and pagination.

- `get_memory` reads data. It retrieves one memory by its `memory_id`.

- `list_entities` reads data. It enumerates the users, agents, apps and runs stored in Mem0.

- `list_events` reads data. It lists memory operation events with filters and pagination.

- `get_event_status` reads data. It checks the status of an asynchronous memory operation by `event_id`.

- `add_memory` changes data. It saves text or conversation history for a user or agent, and the write runs through the asynchronous extraction pipeline.

- `update_memory` changes data. It overwrites a memory text and metadata after you confirm the ID.

- `delete_memory` changes data. It deletes a single memory by `memory_id` and needs the user authorization that covers destructive changes.

- `delete_all_memories` changes data. It bulk deletes every memory in scope and needs the user authorization that covers destructive changes.

- `delete_entities` changes data. It deletes a user, agent, app or run entity with its memories and needs the user authorization that covers destructive changes.

- Every tool above is untested against the live account. The tool names and descriptions come from the provider documentation snapshot of 2026-11-23.

## Recover from errors

- A 401 with the body `Authentication required` means the request reached the server without a usable credential. Check the registration and the placement before anything else.

- A JSON-RPC error means the server rejected the call itself. The client reports it without replaying the call.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- This connector reaches only the hosted server. The editor plugins ship a separate local tool that exposes read-only search, and it is not part of this connector.

- The REST API at `api.mem0.ai` is a different surface with a different header shape. The connector does not cover it, and `~/workspace/mem0-import/AGENT-USAGE.md` documents the calls that were proven against it.

- The plan meters requests and retrievals per billing cycle. The usage pattern doc holds the current numbers and the rationing rules.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
