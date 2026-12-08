---
description: "Auto-start a durable preflight deployment when Claude Code or Copilot CLI sessions begin, via the bundled agent-hooks plugin."
---

# Agent Hooks

The bundled [`plugins/preflight-agent-hooks`](https://github.com/harisssikram/PreFlight/tree/main/plugins/preflight-agent-hooks) plugin exposes lightweight startup hooks for **Claude Code** and **GitHub Copilot CLI**. It ensures a matching durable `preflight init` deployment exists and starts it if needed — so agents never begin work against a dead proxy.

## What the hooks do

Each hook runs one hidden helper:

```bash
preflight init hook ensure
```

It checks for a matching durable `preflight init` deployment and starts it if needed. The plugin registers it at two moments (15s timeout each):

| Hook | Matcher | Effect |
|------|---------|--------|
| `SessionStart` | `startup\|resume` | deployment is ready before the first turn |
| `PreToolUse` | `Bash\|PowerShell` | shell tools always hit a live proxy |

## Install

- **Claude Code**: the plugin ships a `.claude-plugin/plugin.json` manifest — install it as a Claude Code plugin from the preflight repository.
- **GitHub Copilot CLI**: a matching `.github/plugin/plugin.json` manifest is included for Copilot's plugin mechanism.

Both paths use the same `hooks/hooks.json` definitions, so behavior is identical.
