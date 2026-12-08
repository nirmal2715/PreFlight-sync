---
description: "Solutions for common Preflight issues including proxy startup, connection errors, no token savings, high latency, and installation problems."
---

# Troubleshooting

Solutions for common Preflight issues.

## Proxy Server Issues

### Proxy will not start

**Symptom**: `preflight proxy` fails or hangs.

```bash
# Check if port is already in use
lsof -i :8787

# Try a different port
preflight proxy --port 8788

# Check for missing dependencies
pip install ".[proxy]"

# Run with debug logging
preflight proxy --log-file ~/.preflight/logs/proxy.jsonl --log-messages
```

### Connection refused when calling proxy

**Symptom**: `curl: (7) Failed to connect to localhost port 8787`

```bash
# Verify proxy is running
curl http://localhost:8787/health

# Check if proxy started on a different port
ps aux | grep preflight
```

### Dashboard / doctor point at the wrong port

**Symptom**: `preflight wrap ...` reports the proxy on `8788` (or another port), but
`preflight dashboard` opens `http://127.0.0.1:8787/dashboard`, which shows nothing.

`wrap` does not always use `8787`: a Copilot-subscription session takes a dedicated
port so it never claims the shared one, and any wrap falls forward to the next free
port when `8787` is already bound.

`preflight dashboard` and `preflight inspect` auto-detect the most recently started live
wrap session, so this normally resolves itself. `preflight doctor` keeps the requested port
and reports a live proxy found elsewhere, along with the command to rerun it against that
port. If a read command still lands on the wrong port, an explicit value is overriding
detection — check it:

```bash
# An exported PREFLIGHT_PORT always wins over auto-detection
echo $PREFLIGHT_PORT

# Which ports have live wrap sessions registered
ls ~/.preflight/clients/

# Confirm which one actually answers
curl -s http://127.0.0.1:8788/health

# Force a specific port
preflight dashboard --port 8788
```

### Proxy returns errors for some requests

**Symptom**: Some requests work, others fail with 502/503.

```bash
# Check proxy logs for the actual error
preflight proxy --log-file ~/.preflight/logs/proxy.jsonl --log-messages

# Verify API key is set
echo $OPENAI_API_KEY   # or ANTHROPIC_API_KEY

# Test the underlying API directly
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

### Windows: ML content detection hangs or silently falls back

**Symptom**: On Windows 11 24H2+, every proxied request stalls (historically
`Optimization failed: TimeoutError`), or the first detection in each process
burns ~5 seconds and compression quality drops because detection runs on the
non-ML fallback tiers. The proxy log may show
`magika ONNX session init timed out`.

**Cause**: The Rust core loads ONNX Runtime dynamically. Without
`ORT_DYLIB_PATH`, the bare Windows DLL search resolves `onnxruntime.dll` to
`C:\Windows\System32\onnxruntime.dll` — the Windows ML OS component (1.17.x),
which deadlocks ort session initialization instead of returning an error.

**Fix**: Preflight pins `ORT_DYLIB_PATH` automatically at import time to the
DLL inside the `onnxruntime` pip package (included in `preflight-context[proxy]`).
Confirm in the startup log:

```
Pinned ORT_DYLIB_PATH to bundled ONNX Runtime: ...\onnxruntime\capi\onnxruntime.dll
```

If the pin is skipped (library install without `onnxruntime`), either install
it or point the variable at any modern ONNX Runtime yourself:

```powershell
pip install onnxruntime
# or
$env:ORT_DYLIB_PATH = "C:\path\to\onnxruntime.dll"
```

`PREFLIGHT_MAGIKA_INIT_TIMEOUT_SECS` (default `5`) bounds the init as a safety
net; on timeout detection degrades to non-ML tiers for the process lifetime.

## No Token Savings

**Symptom**: `stats['session']['tokens_saved_total']` is 0.

**Diagnosis**:

```python
stats = client.get_stats()
print(f"Mode: {stats['config']['mode']}")          # Should be "optimize"
print(f"SmartCrusher: {stats['transforms']['smart_crusher_enabled']}")
```

**Common causes**:

- Mode is `audit` (observation only, no modifications)
- Messages do not contain tool outputs
- Tool outputs are below the 200-token threshold
- Data is not compressible (high uniqueness, code, grep results)

**Solutions**:

{% tabs %}
{% tab title="TypeScript" %}
```ts
import { compress } from 'preflight-context';

// Ensure the proxy is running in optimize mode
// (default, unless --no-optimize was passed)
const result = await compress(messages, { model: 'gpt-4o' });
console.log(`Saved: ${result.tokensSaved} tokens`);
console.log(`Compressed: ${result.compressed}`);
```
{% endtab %}
{% tab title="Python" %}
```python
# 1. Ensure mode is "optimize"
client = PreflightClient(
    original_client=OpenAI(),
    provider=OpenAIProvider(),
    default_mode="optimize",  # NOT "audit"
)

# 2. Or override per-request
response = client.chat.completions.create(
    model="gpt-4o",
    messages=messages,
    preflight_mode="optimize",
)

# 3. Lower the compression threshold
config = PreflightConfig()
config.smart_crusher.min_tokens_to_crush = 100  # Default is 200
```
{% endtab %}
{% endtabs %}

### Dashboard shows 0 compressed/saved tokens after upgrading to 0.31.0

**Symptom**: After upgrading from 0.27.0 to 0.31.0, the dashboard's compression / "Tokens Saved" figures read ~0, even though total token spend is the same or **lower** than before.

**Cause**: This is a default-mode change, not a regression. 0.31.0 ships the `coding` savings profile as the out-of-box default, and `coding` runs the proxy in **cache** mode (see [Savings profiles](proxy.md#savings-profiles)). Cache mode freezes the provider prefix and compresses only the newest turn *delta* — this deliberately avoids busting the provider's prompt cache. So the **compression** figure is small, and the savings shift to **cheaper prefix-cache reads** (cached input tokens are billed at a fraction of list price). On a short prompt there is little delta to compress, so the compression tile can read ~0 while your actual cost still drops.

**Where the savings show up**: Look at the **Prefix Cache Impact** panel and the **Compression vs Cache** tile on the dashboard — these reflect cache-read savings rather than per-request compression. The headline "Tokens Saved" tile only counts compression, so in cache mode it understates the real benefit.

**To get 0.27.0-style compression numbers back**: run the proxy in token mode, which prioritizes visible compression. Use this to compare or diagnose, not as a permanent setting — `cache` is the default because prefix-cache stability is usually worth more on a real agent workload than a larger headline compression number:

```bash
# Per run
preflight proxy --mode token

# Or pick a token-mode profile
PREFLIGHT_SAVINGS_PROFILE=balanced preflight proxy   # ~70% target
PREFLIGHT_SAVINGS_PROFILE=agent-90 preflight proxy   # ~90% target
```

Trade-off: token mode maximizes visible compression but rewrites prior turns, which can reduce provider prefix-cache hits — so raw compression goes up while cache-read savings go down. Cache mode is the default because, for long coding sessions, preserving the prefix cache usually wins overall.

## Claude Code context window is larger through the proxy

**Symptom**: After pointing Claude Code at Preflight (`ANTHROPIC_BASE_URL`), `/context all`
shows **more** tokens used than a direct session — the "System tools" and "MCP tools"
lines grow by tens of thousands of tokens, before you send any message.

**Cause**: Claude Code normally defers most tool schemas behind its server-side
**Tool Search Tool** (it sends only tool *names* and loads full schemas on demand).
It enables this only when it believes it is talking directly to `api.anthropic.com`.
The moment `ANTHROPIC_BASE_URL` is a custom host, Claude Code can't assume the endpoint
supports the feature, so it falls back to **eagerly** materializing every tool schema
into the local context window. This is a Claude Code client-side decision made before
the request reaches the proxy — no proxy header can reverse it.

**Solution**: set `ENABLE_TOOL_SEARCH` so Claude Code keeps deferring tools through the
proxy. The proxy forwards the `tool_reference` blocks correctly, so deferral works
end-to-end (both streaming and non-streaming, subscription and API-key auth).

```bash
# Easiest: `preflight wrap claude` sets ENABLE_TOOL_SEARCH=true automatically.
preflight wrap claude

# Choose the mode (true = always defer, the default; auto / auto:N = defer only
# when tool definitions exceed N% of the budget; false = off):
preflight wrap claude --tool-search auto

# Running `claude` manually instead of via wrap? Set it yourself:
ENABLE_TOOL_SEARCH=true ANTHROPIC_BASE_URL=http://localhost:8787 claude
```

**Verify (before / after)** with `/context all` in a fresh session, no messages sent:

| Section | Eager (no `ENABLE_TOOL_SEARCH`) | Deferred (`ENABLE_TOOL_SEARCH=true`) |
| --- | --- | --- |
| System tools | fully materialized | deferred subset |
| MCP tools | every tool shows a token cost | `(loaded on-demand)`, 0 tokens |

When deferral is off, the proxy log also prints a one-time hint naming the fix.

See upstream issue #746 for the full analysis.

{% hint style="warning" %}
**Claude Code VSCode extension caveat**

  Anthropic's VSCode extension webview does not currently render the deferred-tool
  content blocks that `ENABLE_TOOL_SEARCH=true` enables through Preflight. Tool
  results can show up as `unsupported content type` in the extension even though
  the standalone `claude` CLI works correctly. If you use Claude Code inside
  VSCode, set `ENABLE_TOOL_SEARCH=false` for that target and restart the Preflight
  deployment. See upstream issue #2028.
{% endhint %}

## Code Mode unavailable when routed through Preflight

**Symptom**: You turned on Claude Code's [Code Mode](https://code.claude.com/docs/en/code-mode) (`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` in your shell or user settings), and a session started with `preflight wrap claude`, or with `ANTHROPIC_BASE_URL` pointing at Preflight, prints `Code Mode (experimental) isn't available: it isn't offered yet through a gateway or proxy` and starts with the ordinary tools.

**Cause**: Claude Code does not offer Code Mode through a gateway or proxy (see its [requirements](https://code.claude.com/docs/en/code-mode#requirements)), and routing through Preflight counts as one. The check is in the client, so Preflight cannot turn Code Mode back on. `--no-proxy` does not change this: it reuses a proxy that is already running, and the session is still routed through it. `preflight wrap claude` prints a one-line notice when Code Mode is turned on.

**Fix**: Start Code Mode sessions with `claude` without wrap, for example `env -u ANTHROPIC_BASE_URL claude` when your shell exports the proxy URL, and use Preflight for your other sessions. If you ran `preflight init claude`, it also writes `ANTHROPIC_BASE_URL` into the `env` block of the Claude settings file it configured (`.claude/settings.local.json` for a local init, `~/.claude/settings.json` for a global one), and unsetting the shell variable does not override that. Remove that entry, or start the session from a directory that is not covered by it, for Code Mode to work there. In a Code Mode session you can still use Preflight's [MCP tools without the proxy](mcp.md#mcp-only-no-proxy): Code Mode's JavaScript can call `preflight_compress` and `preflight_retrieve` itself. That compresses on request; it is not the proxy's automatic compression of every request.

## Remote Control unavailable through custom ANTHROPIC_BASE_URL

**Symptom**: When Claude Code runs with `ANTHROPIC_BASE_URL` set to a custom host (for example, Preflight), the Remote Control menu is absent. Invoking `/remote-control` reports `Remote Control is only available when using Claude via api.anthropic.com`.

**Cause**: A client-side gate, evaluated before any traffic reaches Preflight. Claude Code v2.1.196+ parses `ANTHROPIC_BASE_URL` and compares the host against `api.anthropic.com` exactly, so a loopback address fails it. The check is satisfied by any one of:

- `ANTHROPIC_BASE_URL` unset, or naming `api.anthropic.com` as its host, or
- `ANTHROPIC_UNIX_SOCKET` pointing at a Unix domain socket — but see [below](#why-the-unix-socket-route-does-not-help): it passes this check and fails a different one.

Note that Remote Control does **not** honor `_CLAUDE_CODE_ASSUME_FIRST_PARTY_BASE_URL`, the flag that re-enables the 1M window and on-demand tool loading — it reads the base URL directly. Preflight cannot re-enable Remote Control from the server side the way `--1m` restores the `context-1m` beta header, because the eligibility decision and the bridge connection both happen in the client.

**Fix**: Either launch Claude directly, without `ANTHROPIC_BASE_URL`, for sessions that need Remote Control and use Preflight for the rest, or keep both with the [HTTPS proxy route](#keep-remote-control-with-the-https-proxy-route) below.

### Keep Remote Control with the HTTPS proxy route

Leave `ANTHROPIC_BASE_URL` unset, so the host check passes, and reach Preflight through `HTTPS_PROXY` instead — the [enterprise proxy path](https://code.claude.com/docs/en/network-config) Claude Code supports. A local [mitmproxy](https://mitmproxy.org/) decrypts `api.anthropic.com` only, with its CA trusted through `NODE_EXTRA_CA_CERTS`, and an addon hands the `/v1/messages*` calls to Preflight. Every other host, including `claude.ai` where the Remote Control bridge lives, stays a raw tunnel, and subscription auth is untouched.

```bash
mitmdump --listen-host 127.0.0.1 --listen-port 8790 \
  --allow-hosts '^api\.anthropic\.com(:443)?$' \
  -s examples/claude_code_remote_control/route_to_preflight.py
```

```json
{
  "env": {
    "HTTPS_PROXY": "http://127.0.0.1:8790",
    "NO_PROXY": "localhost,127.0.0.1,::1",
    "NODE_EXTRA_CA_CERTS": "/Users/you/.mitmproxy/mitmproxy-ca-cert.pem"
  },
  "remoteControlAtStartup": true
}
```

{% hint style="warning" %}
**Start Preflight without the proxy variables**

  Preflight's upstream client honours `HTTPS_PROXY`. When the Preflight proxy is started by a Claude Code hook (`preflight init hook ensure`), it inherits Claude Code's environment, so its own upstream calls would come back through mitmproxy. Prefix those hook commands with `env -u HTTPS_PROXY -u HTTP_PROXY -u NODE_EXTRA_CA_CERTS`. The addon also marks the requests it redirects, so a second pass goes straight to Anthropic instead of looping.
{% endhint %}

Remove `ANTHROPIC_BASE_URL` from your shell and every active Claude settings scope,
including `~/.claude/settings.json`, project `.claude/settings.json`, and project
`.claude/settings.local.json`. A project-scoped `preflight init claude` writes it to
the last file, so removing only the user setting can leave Remote Control disabled.
Keep the other environment entries and hooks intact.

Full setup, verification steps, caveats and rollback: [`examples/claude_code_remote_control`](https://github.com/harisssikram/PreFlight/tree/main/examples/claude_code_remote_control).

### Why the Unix socket route does not help

`ANTHROPIC_UNIX_SOCKET` satisfies the host check above, so it looks like a way to keep a first-party base URL while routing through Preflight. It does not work, and the reason is worth recording so nobody re-derives it.

That variable is reserved for `claude ssh`, where the process on the other end of the socket supplies credentials. Claude Code 2.1.198 carries the diagnostic verbatim:

```
ANTHROPIC_UNIX_SOCKET is set (claude ssh remote), and the local proxy is API-key-authed.
```

Setting it therefore makes Claude Code classify the session as API-key auth. Remote Control separately requires *claude.ai subscription* auth — the binary's eligibility messages include `Remote Control requires claude.ai subscription auth.` — so the one variable opens the host gate and closes the subscription gate at the same time.

Confirmed on Linux against Claude Code 2.1.198 with `preflight proxy --uds` and no API key set. The session starts with:

```
⚠ claude.ai connectors are disabled because ANTHROPIC_API_KEY or another auth source is set
  and takes precedence over your claude.ai login
```

sends `Not logged in · Please run /login`, and after a successful subscription login still fails inside the SDK, because nothing ever attached a credential:

```
API invalid_api_key: Could not resolve authentication method. Expected one of apiKey,
authToken, credentials, config, or profile to be set.
```

No proxy-side change can repair this: the eligibility decision happens in the client before any request is made.

**What remains**: a transport that leaves `ANTHROPIC_BASE_URL` unset and does not set `ANTHROPIC_UNIX_SOCKET` — an `HTTPS_PROXY` CONNECT/MITM front end with a locally-generated CA trusted through `NODE_EXTRA_CA_CERTS`. That keeps the host genuinely `api.anthropic.com` and leaves subscription auth untouched: see [Keep Remote Control with the HTTPS proxy route](#keep-remote-control-with-the-https-proxy-route) (upstream issue #1779). `preflight proxy --uds` is still useful as a transport, just not for this.

The upstream request to allow loopback proxies is tracked at [anthropics/claude-code#76653](https://github.com/anthropics/claude-code/issues/76653).

`ENABLE_TOOL_SEARCH` is unaffected and can stay enabled for context-window savings while routing through Preflight.

## Server-managed settings unavailable through custom ANTHROPIC_BASE_URL

**Symptom**: Settings pushed from **Admin Settings > Claude Code > Managed settings** in the claude.ai console (server-managed settings) don't apply to sessions running through Preflight, even though they apply fine without the proxy.

**Cause**: This is a Claude-side gate, not a Preflight limitation. Per Anthropic's docs, server-managed settings require a direct connection to `api.anthropic.com`; if `ANTHROPIC_BASE_URL` is set to any non-default host — which is exactly what wrapping via Preflight does — Claude Code skips the settings fetch entirely for that session. The request never reaches Preflight, so there is no endpoint for Preflight to implement or proxy.

This is separate from the OS-level `managed-settings.json` file (macOS `/Library/Application Support/ClaudeCode/`, Linux `/etc/claude-code/`, Windows `C:\Program Files\ClaudeCode\`): that file is read straight from local disk at startup and is unaffected by `ANTHROPIC_BASE_URL` or Preflight. If that file isn't taking effect, the cause is unrelated to proxying (path, permissions, or JSON syntax) — check `claude --debug-file <path>` and search the log for `Remote settings`.

**Fix**: None available on the Preflight side — this is an intentional Anthropic security boundary (a proxy in the path could otherwise forge org policy). If your org relies on server-managed settings, deploy the same policy as [endpoint-managed settings](https://code.claude.com/docs/en/settings#settings-files) (MDM profile, Windows registry, or a local `managed-settings.json`) instead, since those are read locally and unaffected by proxying.

See [Server-managed settings platform availability](https://code.claude.com/docs/en/server-managed-settings#platform-availability) and upstream issue #3074.

## Compression Too Aggressive

**Symptom**: LLM responses are missing information that was in tool outputs.

```python
# 1. Keep more items
config = PreflightConfig()
config.smart_crusher.max_items_after_crush = 50  # Default: 15

# 2. Disable SmartCrusher entirely
config.smart_crusher.enabled = False
```

{% hint style="warning" %}
**preflight_tool_profiles has no effect in 0.37.0**

  `client.chat.completions.create(..., preflight_tool_profiles={...})` is
  accepted but not currently wired through `TransformPipeline.apply()` --
  the kwarg is documented in the pipeline's own docstring but never read
  in its body (`preflight/transforms/pipeline.py`), so passing it changes
  nothing. There is also no `skip_compression` key on the per-tool
  compression profile (`CompressionProfile` in `preflight/config.py` only
  has `bias`, `min_k`, `max_k`) -- passing a plain dict there would raise
  `AttributeError` if a code path did consume it. Use options 1 and 2
  above instead.
{% endhint %}

## High Latency

**Symptom**: Requests take longer than expected.

**Diagnosis**:

```python
import time
import logging

logging.basicConfig(level=logging.DEBUG)

start = time.time()
response = client.chat.completions.create(...)
print(f"Total time: {time.time() - start:.2f}s")
```

**Solutions**:

```python
# 1. Use BM25 instead of embeddings (faster)
config = PreflightConfig()
config.smart_crusher.relevance.tier = "bm25"

# 2. Increase threshold to skip small payloads
config.smart_crusher.min_tokens_to_crush = 500

# 3. Disable transforms you don't need
config.cache_aligner.enabled = False
# Note: the old rolling-window "drop messages from history" stage was
# retired (Phase B PR-B1); `PreflightConfig` has no `rolling_window` field
# any more (`preflight/config.py`), so there is nothing left to disable there.
```

## Installation Issues

### pipx installs an older Preflight version

**Symptom**: PyPI shows a newer `preflight-context` release, but `pipx install` or
`pipx upgrade` keeps an older version. A pinned install can also fail with
`No matching distribution found`.

**Cause**: `pipx` resolves packages inside its app virtual environment. If that
environment uses a Python version that Preflight does not publish wheels for yet,
pip may skip newer releases and choose the newest compatible build it can use.

Check the interpreter:

```bash
pipx list
```

Install with a supported Python explicitly:

```bash
pipx install --python python3.13 ".[all]"
```

For a pinned release:

```bash
pipx install --python python3.13 ".[all]==0.21.4"
```

If you already have Preflight installed under `pipx`, uninstall it first or
reinstall it with the supported interpreter.

### Docker image frozen at an old version

**Symptom**: `preflight --version` inside the running container reports an old
release (e.g. `0.27.0`) no matter how recently you pulled the image.

**Cause**: A saved image override or install script can keep the deployment
pointed at an older image. Preflight's local image comes from this checkout.

Build the current image:

```bash
docker build -t preflight:local .
```

If you set `PREFLIGHT_DOCKER_IMAGE`, check that it points to your current
Preflight image. See [Docker install](docker-install.md) for the local build
and deployment steps.

### pip install fails with C++ compilation error

**Symptom**: `RuntimeError: Unsupported compiler -- at least C++11 support is needed!`

```bash
# Linux / Debian-based (including Docker)
apt-get install -y build-essential && pip install .

# macOS (Xcode command line tools)
xcode-select --install && pip install .
```

For Docker, install and remove build tools in one layer:

```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && pip install ".[proxy]" \
    && apt-get purge -y build-essential && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*
```

### ModuleNotFoundError: No module named 'preflight'

```bash
# Check it is installed in the right environment
pip show preflight-context

# If using virtual environment, ensure it is activated
source venv/bin/activate

# Reinstall
pip install --upgrade preflight-context
```

### Missing optional dependency

```bash
# For proxy server
pip install ".[proxy]"

# For embedding-based relevance scoring
pip install ".[relevance]"

# For code compression (tree-sitter)
pip install ".[code]"

# For everything
pip install ".[all]"
```

### Windows: Defender blocks ast-grep-cli (sg.exe) during install

**Symptom**: On Windows, `uv tool install ".[all]"` (or `pip install`) fails while installing the `ast-grep-cli` wheel, and Windows Defender flags `sg.exe`:

```text
error: Failed to install: ast_grep_cli-0.44.1-py3-none-win_amd64.whl (ast-grep-cli==0.44.1)
Caused by: failed to open file ...\ast_grep_cli-0.44.1.data\scripts\sg.exe:
The operation did not complete successfully because the file contains a virus
or potentially unwanted software. (os error 225)

Threat: Trojan:Win64/Lazy!MTB
```

**Cause**: A known **false positive** in the upstream `ast-grep-cli` wheel's bundled `sg.exe` ([ast-grep/ast-grep#2799](https://github.com/ast-grep/ast-grep/issues/2799)), not a Preflight issue. `ast-grep` is a base dependency, so the block also affects the `[proxy]` extra. Preflight uses `ast-grep` only for optional AST-based Read-output outlining and **runs normally without it** — the only impact is the install-time quarantine.

**Workarounds** (safest first):

1. **Run the proxy in Docker** — no local wheel is installed, so Defender is never triggered. See [Docker install](docker-install.md); the image is `ghcr.io/harisssikram/preflight`.

2. **Restore the file from quarantine and retry** — open **Windows Security → Virus & threat protection → Protection history**, select the `sg.exe` detection, choose **Restore**, then re-run the install command. This changes no persistent settings.

3. **Add a temporary, scoped Defender exclusion during install** (last resort; requires an elevated PowerShell). Only do this if you accept excluding a *known false positive*, and remove the exclusion afterward:

   ```powershell
   # Scope the exclusion to uv's tools directory, install, then remove it
   $uvTools = (uv tool dir)
   Add-MpPreference -ExclusionPath $uvTools
   uv tool install ".[all]"
   Remove-MpPreference -ExclusionPath $uvTools
   ```

   Do **not** disable Defender wholesale — keep the exclusion narrow and temporary.

4. **Report the false positive to Microsoft** so a corrected signature ships for everyone: submit `sg.exe` at the [Microsoft Security Intelligence sample submission](https://www.microsoft.com/en-us/wdsi/filesubmission) page.

### uv build errors: "src does not appear to be a Python project"

**Symptom**: `uv tool install ".[all]"` fails to build a dependency (commonly `litellm` or `cryptography`) with:

```text
error: Failed to build: <package>==<version>
Caused by: `src does not appear to be a Python project, as neither `pyproject.toml`
nor `setup.py` are present`
```

or a wheel install fails with `Unknown wheel data type: .DS_Store`.

**Cause**: Corrupted or stale entries in uv's local build/wheel cache, not a Preflight dependency-pin problem. Preflight does not pin exact versions of `litellm` or `cryptography` that would trigger this.

**Fix**: clear uv's cache and reinstall:

```bash
uv cache clean
uv tool install ".[all]"
```

To clear the cache for just one package instead:

```bash
uv cache clean litellm
```

If the failure is specifically for `ast-grep-cli==0.44.1`, that release is already excluded by Preflight's dependency pin (`ast-grep-cli>=0.30.0,!=0.44.1`) due to a compromised supply-chain build ([ast-grep/ast-grep#2799](https://github.com/ast-grep/ast-grep/issues/2799)) — `uv cache clean` and a plain reinstall should pick up a safe version automatically.

## Provider-Specific Issues

### OpenAI: Invalid API key

```python
import os
from openai import OpenAI

api_key = os.environ.get("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY not set")

client = PreflightClient(
    original_client=OpenAI(api_key=api_key),
    provider=OpenAIProvider(),
)
```

### Anthropic: Authentication error

```python
import os
from anthropic import Anthropic

api_key = os.environ.get("ANTHROPIC_API_KEY")
client = PreflightClient(
    original_client=Anthropic(api_key=api_key),
    provider=AnthropicProvider(),
)
```

### Unknown model warnings

```python
# For custom/fine-tuned models, specify context limit
client = PreflightClient(
    original_client=OpenAI(),
    provider=OpenAIProvider(),
    model_context_limits={
        "ft:gpt-4o-2024-08-06:my-org::abc123": 128000,
        "my-custom-model": 32000,
    },
)
```

## ValidationError on Setup

```python
result = client.validate_setup()
print(result)

# Common issues:
# {"provider": {"ok": False, "error": "No API key"}}
#   -> Set OPENAI_API_KEY or pass api_key to OpenAI()
#
# {"storage": {"ok": False, "error": "unable to open database"}}
#   -> Check path permissions, use :memory: for testing
#
# {"config": {"ok": False, "error": "Invalid mode"}}
#   -> Use "audit" or "optimize" only
```

For testing, use in-memory storage:

```python
client = PreflightClient(
    original_client=OpenAI(),
    provider=OpenAIProvider(),
    store_url="sqlite:///:memory:",
)
```

## Debugging Techniques

### Enable Full Logging

```python
import logging

# See everything
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
)

# Or just Preflight logs
logging.getLogger("preflight").setLevel(logging.DEBUG)
```

### Use Simulation to Inspect Transforms

```python
plan = client.chat.completions.simulate(
    model="gpt-4o",
    messages=messages,
)

print(f"Tokens: {plan.tokens_before} -> {plan.tokens_after}")
print(f"Transforms: {plan.transforms}")
print(f"Waste signals: {plan.waste_signals}")

import json
print(json.dumps(plan.messages_optimized, indent=2))
```

### Test Transforms Directly

```python
from preflight import SmartCrusher, Tokenizer, OpenAIProvider
from preflight.config import SmartCrusherConfig
import json

config = SmartCrusherConfig()
crusher = SmartCrusher(config)
# Tokenizer wraps a provider-specific TokenCounter -- it takes no
# zero-argument form (preflight/tokenizer.py).
provider = OpenAIProvider()
tokenizer = Tokenizer(provider.get_token_counter("gpt-4o"), "gpt-4o")

messages = [
    {
        "role": "tool",
        "content": json.dumps({"items": list(range(100))}),
        "tool_call_id": "1",
    }
]

result = crusher.apply(messages, tokenizer)
print(f"Tokens: {result.tokens_before} -> {result.tokens_after}")
```

## Getting Help

1. Enable debug logging and check the output
2. Use `simulate()` to see what transforms would apply
3. Run `validate_setup()` for configuration issues
4. File an issue at [github.com/harisssikram/PreFlight](https://github.com/harisssikram/PreFlight/issues) with your Preflight version, Python version, provider, debug log output, and minimal reproduction code
