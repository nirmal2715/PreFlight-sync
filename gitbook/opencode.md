---
description: "Route OpenCode traffic through Preflight for token compression, MCP tools, and cached model access. One command to wrap, one to unwrap."
---

# OpenCode Integration

Use `preflight wrap opencode` to route OpenCode LLM traffic through the Preflight proxy with a single command. The wrapper starts or reuses the proxy, writes OpenCode config, injects Preflight MCP tools, and launches OpenCode with the generated config.

The `preflight-opencode` npm package also exports a native OpenCode plugin. The plugin can be used directly from OpenCode config when you want in-process transport interception plus the Preflight retrieve tool.

## Quick Start

```bash
preflight wrap opencode
```

When you are done:

```bash
preflight unwrap opencode
```

## What `wrap opencode` Does

| Step | What happens |
|---|---|
| Proxy | Starts the Preflight proxy unless `--no-proxy` is set |
| Provider injection | Writes a `preflight` provider using `@ai-sdk/openai-compatible` into `opencode.json`, pointing at `http://127.0.0.1:<port>/v1` |
| Runtime env | Sets `OPENCODE_CONFIG_CONTENT` with provider, plugin, and optional local MCP config so OpenCode picks up Preflight at launch |
| Provider compatibility | Leaves `OPENAI_BASE_URL` and `ANTHROPIC_BASE_URL` untouched so OpenCode `/connect` providers keep their own routing |
| MCP setup | Registers the Preflight MCP server (`preflight_compress`, `preflight_retrieve`, `preflight_stats`) |
| Serena MCP | Off by default; `--code-memory serena` registers Serena code navigation tools |
| Backup | Snapshots `opencode.json` to `opencode.json.preflight-backup` before making any changes |
| Launch | Starts the `opencode` binary through the proxy |

## Options

```bash
preflight wrap opencode \
  --port 8787 \
  --no-mcp \
  --code-memory serena \
  --code-graph \
  --no-proxy \
  --openai-api-url https://api.deepseek.com/v1 \
  --extra-model "deepseek-chat=DeepSeek Chat=65536" \
  --learn \
  --memory \
  --backend anthropic \
  --anyllm-provider ... \
  --region ... \
  -- <opencode args>
```

Pass `--openai-api-url` when OpenCode should route through a third-party
OpenAI-compatible provider instead of OpenAI itself — DeepSeek, Together,
OpenRouter, or a self-hosted gateway. Without it, OpenAI-compatible traffic is
forwarded to the default upstream (`https://api.openai.com/v1`), so a
non-OpenAI key is rejected with `401 Incorrect API key provided`. Setting
`OPENAI_TARGET_API_URL` before wrapping has the same effect. See
[OpenCode + DeepSeek](opencode-deepseek.md) for a full walkthrough.

The flag means the same thing whether or not wrap starts the proxy:

```bash
# wrap starts the proxy and points it at DeepSeek
preflight wrap opencode --openai-api-url https://api.deepseek.com/v1

# reuse a proxy you started yourself — it must already target that upstream
preflight proxy --port 8787 --openai-api-url https://api.deepseek.com/v1
preflight wrap opencode --no-proxy --openai-api-url https://api.deepseek.com/v1
```

With `--no-proxy`, wrap never starts or re-points a proxy. It checks the one
listening on `--port` and exits with an error — before it rewrites
`opencode.json` — if nothing is listening, the listener is not a Preflight
proxy, or it forwards OpenAI-compatible traffic to a different upstream. Start
the proxy with the upstream you want, or drop `--no-proxy` and let wrap start
it.

## Provider Model Mapping

The generated `preflight` provider exposes these models through the proxy:

| Provider model | Upstream model |
|---|---|
| `preflight/claude-sonnet-4-6` | Claude Sonnet 4.6, 200K context, 16K output |
| `preflight/claude-opus-4-6` | Claude Opus 4.6, 200K context, 16K output |
| `preflight/claude-haiku-4-5-20251001` | Claude Haiku 4.5, 200K context, 8K output |
| `preflight/gpt-4o` | GPT-4o, 128K context, 16K output |
| `preflight/gpt-4.1` | GPT-4.1, 1M context, 32K output |

The default model is `preflight/claude-sonnet-4-6`. Change it in `opencode.json` or in the generated `OPENCODE_CONFIG_CONTENT` payload.

### Adding models

OpenCode only resolves `preflight/<id>` for ids listed under the `preflight`
provider. Add your own with the repeatable `--extra-model` flag, in the format
`id[=name[=context_window[=output_limit]]]`:

```bash
preflight wrap opencode \
  --openai-api-url https://openrouter.ai/api/v1 \
  --extra-model "deepseek/deepseek-chat:free=DeepSeek Free=65536" \
  --extra-model "qwen2.5-coder:7b"
```

Fields are separated by `=` because model ids often contain `:` (Ollama
`name:tag`, OpenRouter `:free`). `name` defaults to the id, `context_window` to
200000, and `output_limit` to 16384 or the context window, whichever is
smaller. An id that matches a built-in model replaces its entry.

To keep the same models on every wrap, set `PREFLIGHT_OPENCODE_EXTRA_MODELS` to
a comma-separated list of specs. Names in the variable can't contain a comma.
When both are set, `--extra-model` wins for the same id.

With `--openai-api-url`, wrap also keeps the model ids already listed under the
`preflight` provider in `opencode.json`. Wrap records the ids it added in
`opencode.json.preflight-managed.json`, so the next wrap drops an extra model you
no longer pass and keeps the ones you added yourself.

`preflight unwrap opencode` uses the same record: it removes the model ids and
the proxy base URL Preflight wrote, keeps everything else in the file, and
deletes the config file when Preflight created it and nothing else is left in
it.

## Environment Variables

| Variable | Description |
|---|---|
| `OPENCODE_CONFIG_CONTENT` | JSON payload with provider, plugin, and optional local MCP config injected by `wrap` |
| `PREFLIGHT_PROXY_URL` | Proxy URL passed to Preflight MCP when a non-default port is used, and to the native plugin when configured |
| `OPENAI_TARGET_API_URL` | Upstream for OpenAI-compatible traffic when `--openai-api-url` is not passed; defaults to `https://api.openai.com/v1` |
| `PREFLIGHT_OPENCODE_EXTRA_MODELS` | Comma-separated `--extra-model` specs added to the `preflight` provider on every wrap |
| `PREFLIGHT_OPENCODE_EXCLUDE_HOSTS` | Comma-separated hosts (and their subdomains) the native plugin sends straight upstream instead of through the proxy, for example `opencode.ai,.corp.internal` |

## Failure Learning

`preflight learn` supports OpenCode as a scan target. It reads past sessions from the newer of `~/.local/share/opencode/opencode-local.db` and `~/.local/share/opencode/opencode.db`, or from `PREFLIGHT_OPENCODE_DB` when you set an explicit override, and writes corrections to your project's `AGENTS.md`.

```bash
preflight learn --agent opencode --apply
```

See [Failure Learning](failure-learning.md) for details on the learn system.

## Persistent Installs

`preflight install` supports OpenCode as a target for persistent provider wiring. Use provider scope when you want Preflight to edit `opencode.json` directly:

```bash
preflight install apply --preset persistent-service --scope provider --providers manual --target opencode
```

This writes the Preflight provider into `~/.config/opencode/opencode.json` and keeps the proxy running on port 8787.

The default user scope only writes shell environment configuration. For OpenCode, direct provider config requires `--scope provider`.

## Native OpenCode Plugin

The `preflight-opencode` package's default export is a native OpenCode plugin that works with both OpenCode 1.x and 2.x. It installs Preflight transport interception inside OpenCode, exposes the `preflight_retrieve` tool, and adds Preflight metadata (`PREFLIGHT_ACTIVE`, `PREFLIGHT_PROXY_URL`, `PREFLIGHT_PROJECT`) to the environment of shell commands OpenCode runs.

Register it in `opencode.json`:

```json
{
  "plugin": [
    ["preflight-opencode", { "proxyUrl": "http://127.0.0.1:8787" }]
  ]
}
```

OpenCode 2.x migrates the 1.x `plugin` key automatically. To configure it the 2.x way, use `"plugins": [{ "package": "preflight-opencode", "options": { "proxyUrl": "http://127.0.0.1:8787" } }]`. Without `proxyUrl`, the plugin reads `PREFLIGHT_PROXY_URL` and falls back to `http://127.0.0.1:8787`.

The default export has `server` for OpenCode 1.x and `setup` for OpenCode 2.x. Each version ignores the other's field. `PreflightPlugin` (1.x) and `preflightSetup` (2.x) are also exported by name for custom wrappers.

Use this plugin when OpenCode should intercept provider traffic in-process. Use `preflight wrap opencode` when you want the CLI to manage the proxy, config injection, MCP registration, backups, and unwrap behavior.

The plugin routes every external HTTP(S) request through the proxy. To keep a provider or gateway off the proxy while leaving the plugin loaded, pass `excludeHosts` in the plugin options or set `PREFLIGHT_OPENCODE_EXCLUDE_HOSTS` before launching OpenCode. An entry matches the host and all of its subdomains; excluded requests are sent as-is, with no compression or telemetry.

```jsonc
// opencode.json
{
  "plugin": [["/path/to/preflight/providers/opencode/_dist/entry.opencode.js", { "excludeHosts": ["opencode.ai"] }]]
}
```

## Programmatic Config Helpers

The package also exports helpers for custom integrations:

```ts
import {
  buildOpencodeConfigContent,
  createPreflightProvider,
  createPreflightRetrieveTool,
} from "preflight-opencode";

const provider = createPreflightProvider({ proxyPort: 8787 });
const config = buildOpencodeConfigContent({
  proxyPort: 8787,
  defaultModel: "claude-sonnet-4-6",
});
const retrieve = createPreflightRetrieveTool({
  proxyBaseUrl: "http://127.0.0.1:8787",
});
```

## How It Works Under The Hood

1. **Config injection**. The wrapper writes a `provider.preflight` block into `opencode.json`. The provider uses `@ai-sdk/openai-compatible`, which OpenCode supports natively. Model mappings route requests through `http://127.0.0.1:<port>/v1`.
2. **Runtime config**. `OPENCODE_CONFIG_CONTENT` is set as an env var containing provider, plugin, and optional local MCP JSON. OpenCode reads it at startup and merges it with on-disk config.
3. **MCP tools**. Preflight registers `preflight_compress`, `preflight_retrieve`, and `preflight_stats` through `preflight mcp serve` unless `--no-mcp` is set.
4. **Native plugin path**. `wrap` loads the transport plugin from a local directory (`plugins/opencode/dist/` in a checkout, `preflight/providers/opencode/_dist/` in the wheel), because OpenCode 2.x only accepts local plugins as directories. The plugin uses `PREFLIGHT_PROXY_URL` or `http://127.0.0.1:8787` to reach the proxy.
5. **Unwrap**. `preflight unwrap opencode` restores `opencode.json` from the pre-wrap backup when present, removes the provider entries Preflight recorded in `opencode.json.preflight-managed.json` when no backup exists, strips Preflight marker blocks for older configs, and unregisters Preflight MCP servers.

## Troubleshooting

**OpenCode does not use the preflight provider.**

Check that `OPENCODE_CONFIG_CONTENT` is set and contains the `provider.preflight` block. The wrap command prints the env vars it sets.

**OpenCode 2.x traffic does not show up in Preflight.**

OpenCode 2.x connects to a shared background service by default. A service that was already running when you wrapped never sees Preflight's config. `preflight wrap opencode` adds `--standalone` on 2.x so OpenCode runs a private server with that config instead. If you pass `--server <url>`, that server must be started with Preflight's config too. Check what OpenCode actually loaded with `opencode api plugin.list --param directory="$PWD"`, which should list `preflight`.

**The native plugin cannot reach Preflight.**

Set `PREFLIGHT_PROXY_URL` to the running proxy URL, for example `http://127.0.0.1:8787`.

**One provider rejects requests only while the plugin is loaded.**

Some gateways validate the client on the wire and reject the proxy hop. Exclude that host with `PREFLIGHT_OPENCODE_EXCLUDE_HOSTS=<host>` (or the `excludeHosts` plugin option); Preflight keeps routing every other provider.

**Provider not found after unwrap.**

If unwrap left the provider configured, run `preflight unwrap opencode` again, or manually restore from `~/.config/opencode/opencode.json.preflight-backup`. When there was no config file before the wrap, there is no backup to restore: unwrap removes the provider entries Preflight recorded in `~/.config/opencode/opencode.json.preflight-managed.json` instead.

**Proxy port conflict.**

Use `--port` to select a specific port, or let the proxy auto-select an available one.
