---
description: "Route the official Claude Code extension through Preflight's local compression proxy."
---

# Use Preflight with Claude Code in VS Code

The official Claude Code extension for VS Code embeds Claude Code. Preflight can
route its Anthropic API requests through the same local compression proxy used by
`preflight wrap claude`, without changing your Anthropic sign-in or selected model.
Pass `--1m` when you want Preflight to persist Claude Code's client-owned 1M model
selector.

{% hint style="info" %}
**Using Claude Code in a terminal instead?**

Use `preflight wrap claude`. This page is specifically for Anthropic's official
Claude Code extension inside VS Code.
{% endhint %}

## Requirements

- VS Code 1.98 or newer
- Anthropic's official Claude Code extension, signed in and working
- Preflight with proxy dependencies: `pip install ".[proxy]"`
- Loopback access to `127.0.0.1` from the VS Code extension host

Confirm that Claude Code works normally in VS Code before adding Preflight. This
makes authentication or extension problems easier to distinguish from proxy
configuration problems.

## Quick start

1. Open a terminal in the project you use with Claude Code.
2. Start Preflight:

```bash
preflight wrap vscode-claude
```

Preflight starts its proxy and adds two entries under `env` in the Claude Code
user settings file:

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8787/p/your-project",
    "ENABLE_TOOL_SEARCH": "true"
  }
}
```

`ANTHROPIC_BASE_URL` changes the endpoint, not the selected model.
`ENABLE_TOOL_SEARCH` keeps Claude Code's on-demand tool loading enabled when it
uses a custom endpoint. Existing settings and prior values for both variables are
preserved for restoration. Preflight does not store or replace your Anthropic
credentials.

To opt into Claude Code's 1M context selector, run:

```bash
preflight wrap vscode-claude --1m
```

The command writes a top-level setting alongside `env`:

```json
{
  "model": "claude-opus-5[1m]"
}
```

The selected model is trimmed and receives one `[1m]` suffix. When no model is
selected, `PREFLIGHT_1M_MODEL` is used, followed by the built-in fallback. Preflight
stores the exact prior model presence and value in its sidecar, preserves that
snapshot across repeated runs, and restores it when you omit `--1m` or run
`preflight unwrap vscode-claude`.

3. After the first configuration, run **Developer: Reload Window** from the VS
Code Command Palette.
4. Keep the wrapper terminal running and use the Claude Code panel normally.

## Verify that it is working

While the wrapper is running:

1. Open `http://127.0.0.1:8787/health`; it should report a healthy proxy.
2. Send a message in the Claude Code panel.
3. Open the dashboard or proxy log whose locations are printed by the wrapper.
   Confirm that the request appears there; savings are recorded with each
   completed request.

If the health check succeeds but no request appears in the dashboard or proxy
log, reload the VS Code window and confirm that the extension host can reach the
same `127.0.0.1` as Preflight.

## Settings location

The default user settings file is `~/.claude/settings.json` on macOS and Linux,
or `%USERPROFILE%\.claude\settings.json` on Windows. `CLAUDE_CONFIG_DIR` is
respected when set. To target another profile explicitly:

```bash
preflight wrap vscode-claude --settings-file /path/to/.claude/settings.json
```

Use `--no-configure` to print the settings without editing a file. With
`--no-configure --1m`, the resolved top-level `model` is printed too and neither
the settings file nor the sidecar is written.

The proxy URL includes the current directory as the project attribution name.
Run the wrapper from the intended project directory. If you select another port,
for example `--port 8788`, Preflight writes that same port to the settings file.

## Stop and undo

Press `Ctrl+C` to stop the proxy. The endpoint remains configured so requests
fail closed rather than silently bypassing Preflight while it is stopped. Restart
it with `preflight wrap vscode-claude` before using Claude Code again.

Restore the values that existed before Preflight configured the extension:

```bash
preflight unwrap vscode-claude
```

Preflight records the two environment values it owns and, when `--1m` is active,
the model snapshot in a sidecar next to the Claude settings file. It refuses
malformed settings or conflicting edits rather than overwriting them. Unrelated
Claude settings are preserved.

If you used `--settings-file` during setup, pass the same option when undoing it:

```bash
preflight unwrap vscode-claude --settings-file /path/to/.claude/settings.json
```

## Remote development

For Dev Containers, SSH, or WSL, `127.0.0.1` must refer to the environment where
the Claude Code process runs. Run Preflight there or forward the selected port,
and pass that environment's Claude settings file with `--settings-file` when
automatic discovery does not match it.

## Troubleshooting

- Check `http://127.0.0.1:8787/health` while the wrapper is running.
- Run `preflight wrap vscode-claude --port 8788` if port 8787 is occupied.
- Reload the VS Code window after changing Claude Code settings.
- Keep the wrapper process running for the entire Claude Code session. A stopped
  proxy intentionally does not fall back to a direct Anthropic connection.
- If configuration reports a conflict, inspect `~/.claude/settings.json`; Preflight
  will not replace a managed value that changed after setup.
- If you use `CLAUDE_CONFIG_DIR`, launch Preflight from an environment where it is
  set to the same value used by Claude Code.
- This integration is for the Claude Code extension, not the Claude desktop app.

Claude Code and Anthropic decide whether the selected model and account can use
the 1M tier. Local settings tests prove persistence and restoration only; they do
not prove a live entitled VS Code session, extension behavior, or a 1M context
window.
