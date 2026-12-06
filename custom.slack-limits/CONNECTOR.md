# Slack limits amendment

- The reviewed Slack tools have no operation that deletes or archives a message or a channel.

- Treat a channel create and a message send as irreversible through this connector, and do not create a channel or send a message on the assumption that you can remove it later.

- Before you create a channel or a conversation, run the status command and confirm the workspace the user named against the workspace that is currently connected, and do not create until the two match.

```text
/opt/hatch/bin/slack status
```

- If you cannot tell which workspace is currently connected from the status output, ask the user to name the workspace instead of creating in a workspace you have not confirmed.

- When a channel or message lands in the wrong workspace, tell the user it must be removed by them in Slack, because this connector cannot remove it.

## Related skills

- [Messaging Other People](/opt/muse/skills/messaging/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
