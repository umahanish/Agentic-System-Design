# channels/

Where people reach the agent. Each channel calls the same `Agent.run(session_id, text)`.

| File | Channel | Run it (from `coding-agent/`) |
|---|---|---|
| `cli.py` | Your terminal | `python -m channels.cli` |
| `web.py` | A JSON web API, used by the UI and the smoke test | `python -m channels.web`, then open http://localhost:8080/health |

**Exercise: add Slack.** A Slack channel is one more file: receive Slack's event for a new message,
call `Agent.run(channel_id, text)`, and post the reply with Slack's `chat.postMessage` API. Keep the
Slack token in a secret (Kubernetes Secret or `.env`), never in the code.
