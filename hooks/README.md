# Hooks

## Claude Code
Merge `claude-code-settings.json` into `~/.claude/settings.json`
(remove the `_comment` key). Mochi types on PreToolUse, waves on
Notification, celebrates on Stop. Hook commands never fail your session
(`|| true`) and only touch localhost / `~/.agent-pet/state.json`.

## Anything else (Codex, scripts, CI)
```bash
agent-pet set working
curl -X POST localhost:8765/state -d '{"state":"sleeping"}'   # quota out
```
