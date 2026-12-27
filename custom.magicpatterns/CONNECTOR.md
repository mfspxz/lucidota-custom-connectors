# Magic Patterns

- `custom.magicpatterns` connects Muse to Magic Patterns through its hosted MCP server at `https://mcp.magicpatterns.com/mcp`. It authenticates with the registered `oauth2_code` credential and calls only `mcp.magicpatterns.com`.

- The helper is `~/workspace/custom-connectors/custom.magicpatterns/bin/client.py`. It offers `list-tools` and `call-tool` over Streamable HTTP and only runs tool names listed in its `ALLOWED_TOOLS`.

## Connect

- The connection was registered with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "magicpatterns",
  "auth_scheme": "oauth2_code",
  "issuer_domain": "oauth.magicpatterns.com",
  "authorization_url": "https://oauth.magicpatterns.com/oauth2/authorize",
  "token_url": "https://oauth.magicpatterns.com/oauth2/token",
  "token_endpoint_auth_method": "none",
  "scopes": "openid email profile offline_access",
  "resource": "https://mcp.magicpatterns.com/mcp",
  "revoke_url": "https://oauth.magicpatterns.com/oauth2/revoke",
  "registration_url": "https://oauth.magicpatterns.com/oauth2/register",
  "api_hosts": ["mcp.magicpatterns.com"]
}
```

- The canonical resource is `https://mcp.magicpatterns.com/mcp` from the path-specific protected-resource metadata. The root metadata names `https://mcp.magicpatterns.com` instead, and a link built with the root value failed with "Missing required parameters" during setup.

- Before the first change in a conversation, prove access with a harmless read:

```text
python3 ~/workspace/custom-connectors/custom.magicpatterns/bin/client.py list-tools
```

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host.

- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat.

- Keep redirects disabled on authenticated requests.

- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement and scopes match.

- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## List projects

- List the MagicOS projects on the account. This reads data and changes nothing.

```text
python3 ~/workspace/custom-connectors/custom.magicpatterns/bin/client.py call-tool --name list_os --arguments-file <json-with-empty-object>
```

- It returns one line per project with its osId, title and ownership. Verified 2026-12-08 against the user's account, which held seven projects including "On-Demand Intervention Network" (osId `skqBt2T3P2QNntU2L1JyZE`).

## List a project's files

- List the OS files in a project, or the files inside one OS file. This reads data and changes nothing.

```text
python3 ~/workspace/custom-connectors/custom.magicpatterns/bin/client.py call-tool --name list_files --arguments-file <json-with-osId>
```

- Pass `osId` alone to list the project's OS files and root project files. Add `osFile` to look inside one OS file, with optional `path`, `depth` and `filter`. Verified 2026-12-08 on the "On-Demand Intervention Network" project, which held one canvas OS file named "Page 1" and a root `package.json`.

## Read a design

- Read a MagicOS project or design file with `read_magic_patterns_design` or `read_file`. Both read data and change nothing, and both are in the helper allowlist along with `read_magic_patterns_design_files`, `grep_magic_patterns_design`, `grep` and `glob`. Their full input schemas come from `list-tools`. Untested so far.

## Recover from errors

- The client exits with status 1 when a tool result carries `isError` and reports a JSON-RPC error without replaying the call. Read the error text before deciding the next step.

- After a failed or timed-out change, check the current state with a read before trying again, because the first request may have completed.

## Limits

- The server exposes 47 tools. All 47 schemas were reviewed on 2026-12-08 and the user authorized enabling the write tools the same day. In the allowlist now: the reads named in this doc plus `list_magicos_threads`, `read_os_guide`, `check`, `search_threads`, `read_thread`, `preview_design`, and the writes `create_os`, `set_status`, `ask_magicos`, `write_file`, `edit_file`, `copy_files`, `create_os_file`, `delete_file`, `delete_os_file`, `generate_image`, `bash`, `done`, `import-claude-design-from-url`. Deliberately left out: `send_feedback_to_magic_patterns_team` (sends messages to the vendor's team — an external communication, not design work) and all eight `legacy_*` write tools (deprecated pre-MagicOS editor surface; new work belongs in MagicOS).

- Per the project's own guide (`read_os_guide`), new design work goes to the project's MagicOS agent via `ask_magicos`; direct file tools are for changes that are already specified. `bash` runs inside the Magic Patterns OS workspace, not on this machine. Verified 2026-12-08: `read_os_guide` and a first `set_status` write on the "On-Demand Intervention Network" project both succeeded, and the first Spotlight design brief was handed to MagicOS (thread `fc2dcd06-73a1-47ec-9771-e6184a312f61`).

- The legacy editor tools (names starting `legacy_`) cover pre-MagicOS designs at magicpatterns.com/c/<id>. New work belongs in a MagicOS project.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
