<div align="center">

<img src=".github/assets/hero.svg" alt="Preflight, the context compression layer for AI agents" width="880">

<p>
  <b><a href="#start-here">Quickstart</a></b> ·
  <a href="#get-started-60-seconds">Install</a> ·
  <a href="#proof-measured-token-savings">Proof</a> ·
  <a href="#agent-compatibility">Agents</a> ·
  <a href="docs/README.md">Docs</a> ·
  <a href="LICENSE">Apache 2.0</a>
</p>

</div>

<!-- mcp-name: local.preflight/context -->

**Preflight** compresses eligible tool outputs, logs, documents and conversation
history before they reach an LLM. It includes a Python library, a proxy, a
TypeScript SDK, coding-agent wrappers, an MCP server and a dashboard.

Preflight is a modified Apache 2.0 fork of [Headroom](https://github.com/headroomlabs-ai/headroom)
at `403e2d4fdc3721b86ee2f8cb01797078f8da8c70`. See [the change notice](docs/project/history/PREFLIGHT-CHANGES.md)
and [upstream attribution](NOTICE). Install `preflight-context` from this checkout.

## Start here

From the project root on Linux or macOS, with Python 3.11+ and Rust installed:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ".[proxy,mcp]"
preflight --version
preflight proxy --host 127.0.0.1 --port 8787
```

Open `http://127.0.0.1:8787/dashboard` to see the running proxy. For library-only
use, install the base package with `python -m pip install .`.

The supplied development wheel was built on this Linux x86-64 machine for
Python 3.11+. After activating the virtual environment, use it in place of
`python -m pip install ".[proxy,mcp]"` to skip compiling Rust:

```bash
python -m pip install "./dist/preflight_context-0.45.0-cp310-abi3-linux_x86_64.whl[proxy,mcp]"
```

```python
from preflight import compress

result = compress(messages, model="gpt-4o")  # OpenAI or Anthropic message dicts
client.chat.completions.create(model="gpt-4o", messages=result.messages)
```

The base compressor runs in-process without a provider key. Tool and assistant
messages are eligible by default. Pass `compress_user_messages=True` to include
user messages.
[FastAPI example](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/fastapi.mdx) ·
[API reference](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/api-reference.mdx).
TypeScript apps can build and install the [local SDK](sdk/typescript/README.md).
The SDK sends messages to the proxy for compression.

**I run coding agents** (Claude Code, Codex, Cursor, Copilot, OpenCode, Aider):

```bash
uv tool install --python 3.13 ".[all]"
preflight wrap claude
```

Zero code changes. [Agent compatibility](#agent-compatibility) ·
[Proxy](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/proxy.mdx)

For the local OpenCode and OpenClaw plugins, build the TypeScript SDK first.
From the checkout, run `npm --prefix sdk/typescript ci` and
`npm --prefix sdk/typescript run build`. OpenCode can use the plugin built
with `npm --prefix plugins/opencode ci` and `npm --prefix plugins/opencode run build`.
For OpenClaw, run `preflight wrap openclaw --plugin-path ./plugins/openclaw`.

## What it does

- **Library** — `compress(messages)` in Python or TypeScript, inline in any app.
- **Proxy** — `preflight proxy --port 8787`, zero code changes, any language.
- **Agent wrap** — `preflight wrap claude|codex|grok|copilot|cursor|aider|opencode|cline|continue|goose|openhands|openclaw|vibe|omp|droid|zcode` in one command; undo with `preflight unwrap <tool>`.
- **MCP server** — `preflight_compress`, `preflight_retrieve`, `preflight_stats` for any MCP client.
- **Cross-agent memory** — one shared store across Claude, Codex, Gemini and Grok, with automatic dedup.
- **`preflight learn`** — mines failed sessions and writes corrections to `CLAUDE.local.md` (default, gitignored), `CLAUDE.md`, `AGENTS.md`, `GEMINI.md` or `GROK.md`.
- **Output token reduction** — trims what the model *writes back*, not only what you send. See [below](#output-token-reduction).
- **Reversible (CCR)** — originals are cached locally and retrieved on demand.

## How it works

```
 Your agent / app
   (Claude Code, Cursor, Codex, LangChain, Agno, Strands, your own code…)
        │   prompts · tool outputs · logs · RAG results · files
        ▼
    ┌────────────────────────────────────────────────────┐
    │  Preflight   (local context compression)           │
    │  ────────────────────────────────────────────────  │
    │  CacheAligner  →  ContentRouter  →  CCR            │
    │                    ├─ SmartCrusher   (JSON)        │
    │                    ├─ CodeCompressor (AST)         │
    │                    └─ Kompress-v2-base (text, HF)  │
    │                                                    │
    │  Cross-agent memory  ·  preflight learn  ·  MCP     │
    └────────────────────────────────────────────────────┘
        │   compressed prompt  +  retrieval tool
        ▼
 LLM provider  (Anthropic · OpenAI · Bedrock · …)
```

- **ContentRouter** detects the content type and selects a compressor for it.
- **SmartCrusher / CodeCompressor / Kompress-v2-base** handle JSON, source code and prose respectively.
- **CacheAligner** flags volatile content that would bust a provider KV-cache prefix. It never rewrites prompts.
- **CCR** stores originals locally so the model can call `preflight_retrieve` when it needs the full text.

→ [Architecture](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/architecture.mdx) ·
[CCR](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/ccr.mdx) ·
[Kompress-v2-base model card](https://huggingface.co/chopratejas/kompress-v2-base)

## Get started (60 seconds)

```bash
# 1 — Install
uv tool install --python 3.13 ".[all]"  # CLI in a self-contained env
python -m pip install ".[all]"          # Python package and CLI

# 2 — Pick a mode
preflight deploy                         # turnkey local deployment + agent config
preflight wrap claude                    # wrap a coding agent
preflight proxy --port 8787              # drop-in proxy, zero code changes
# or: from preflight import compress     # inline library

# 3 — Check it and watch the savings
preflight doctor                         # health check — confirms routing works
preflight perf
preflight dashboard                      # live savings (proxy must be running)
```

### Reduce input tokens in your own app

```python
from preflight import compress
from openai import OpenAI

messages = [{"role": "user", "content": "Analyze these results"}]
result = compress(messages, model="gpt-4o")

client = OpenAI()
response = client.chat.completions.create(model="gpt-4o", messages=result.messages)
print(f"Saved {result.tokens_saved} tokens ({result.compression_ratio:.0%})")
```

Launch a wrapped agent session each time, so the setup runs. `preflight wrap`
starts a local proxy and launches the agent configured to route through
Preflight. Add `--code-memory serena` to also install
**[Serena](https://github.com/oraios/serena)** for semantic code navigation (off
by default). For Claude Code, Serena is registered for the wrapped project only
(as a `local`-scope MCP server in `~/.claude.json`); use `--code-memory-scope user`
to make it available in every project. `preflight unwrap` removes either registration.

`preflight wrap ...` is session-scoped: a proxy that wrap started stops itself
once no wrapped agent is still running and it has seen no HTTP or WebSocket
traffic (from any client) for a grace period, 15 minutes by default
(`PREFLIGHT_WRAP_ORPHAN_GRACE_SECONDS`, minimum 60), so expect it to keep
listening for a while after the agent quits.
For a proxy that survives reboots, use the turnkey `preflight deploy` command.
Use `preflight install apply` when you need to choose a specific persistent
service, scheduled task, Docker runtime, scope, or provider target; see the
[persistent installs guide](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/persistent-installs.mdx).

The Python distribution provides the `preflight` CLI. The TypeScript SDK provides
the `preflight-context` import for JavaScript and TypeScript applications.

## Proof: measured token savings

The upstream benchmark measures tool-output text in four seeded scenarios based
on MCP response formats. It uses the provider tokenizer and the default
compressor settings. Run it from this checkout:

```bash
uv run python benchmarks/index_proof_table.py --seed 20260902
```

| Scenario | Before | After | Saved |
|---|---:|---:|---:|
| Code search (100 results) | 17,199 | 13,597 | **21%** |
| SRE incident debugging | 55,957 | 24,340 | **57%** |
| Codebase exploration | 58,801 | 33,895 | **42%** |
| GitHub issue triage | 46,067 | 32,429 | **30%** |

Savings scale with how repetitive the payload is. Repeated JSON arrays and log
lines clear 90% in `benchmarks/bench_latency.py`; prose and already-dense output
compress very little. Run `preflight savings` against your own traffic for the
number that applies to you.

Compression costs **well under a millisecond** — 0.21 ms p50 on a 10K-token JSON
search result, 1.4 ms at 100K tokens — so it does not show up in agent latency.

**Accuracy.** `python -m preflight.evals suite --tier 1`:

| Benchmark | Category | N | Baseline | Preflight | Delta |
|---|---|---:|---:|---:|---|
| GSM8K | Math | 100 | 0.870 | 0.870 | ±0.000 |
| TruthfulQA | Factual | 100 | 0.530 | 0.560 | +0.030 |
| SQuAD v2 | QA | 100 | — | 97% | at 19% compression |
| BFCL | Tools | 100 | — | 97% | at 32% compression |

At N=100 a delta of ±0.03 falls inside the confidence interval, so TruthfulQA
shows no detectable difference rather than an improvement.
[Methodology →](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/benchmarks.mdx)

## Output token reduction

Everything above shrinks the prompt you **send**. You also pay for every token
the model **writes back**, and on Opus-class models output costs 5× input. Much
of that output is ceremony: "Great, let me…" preambles, code re-printed straight
back at you, and deep reasoning spent on routine steps like reading a file.

Preflight trims it from the proxy, with no change to your code:

- **Verbosity steering** appends a short "be terse, don't restate context" note to the *end* of the system prompt, so your prompt cache still hits.

It applies to Anthropic `/v1/messages` and to OpenAI-compatible
`/v1/chat/completions` and `/v1/responses`, with the same `output_shaper:*`
labels on all paths.

```bash
export PREFLIGHT_OUTPUT_SHAPER=1     # off by default
preflight proxy --port 8787
```

> **Already running a proxy?** These switches are read live on every request, so
> a proxy that `preflight wrap` *reused* rather than started would not see a value
> you export afterwards — its environment was snapshotted at launch. `preflight
> wrap` hot-syncs your current settings to the running proxy over a loopback
> `POST /admin/runtime-env`, so they take effect with no restart and no dropped
> requests. On a shared proxy these overrides are global; the last explicit
> setting wins.

**Terseness you didn't have to configure.** People rarely state how terse they
want answers — they show it, by interrupting long replies or moving on before
they could have read them. `preflight learn --verbosity` reads past sessions and
picks the level:

```bash
preflight learn --verbosity            # dry run — preview what it found
preflight learn --verbosity --apply    # save it and apply it to the running proxy
```

A proxy in cache mode (the default) never re-reads the learned level, because a
level that changes mid-conversation would bust the prompt cache. There `--apply`
pins it with `PREFLIGHT_VERBOSITY_LEVEL`; set that variable yourself to keep it
after a restart.

**Measuring it.** Output savings are counterfactual — we never see what the model
*would* have written — so Preflight reports an estimate with a confidence range
and labels it as one:

```bash
preflight output-savings
# Reduction: 31.7%  (95% CI 27.7% … 35.7%)   [estimated]
```

For a measured number instead, hold out 10% of conversations as an unshaped
control: `export PREFLIGHT_OUTPUT_HOLDOUT=0.1`. The dashboard's **Output Tokens
Saved** card then reads `measured` rather than `estimated`, with the band.

→ [Output token reduction](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/savings.mdx)

## Agent compatibility

| Agent | `preflight wrap` | Notes |
|---|:---:|---|
| Claude Code | ✅ | `--memory` · `--code-graph` · `--1m` · `--tool-search` |
| Codex | ✅ | shares memory with Claude |
| Grok CLI | ✅ | routes via `GROK_MODELS_BASE_URL` |
| Cursor | Manual setup | starts the proxy and prints base URLs for Cursor settings |
| Aider | ✅ | starts proxy + launches |
| Copilot CLI | ✅ | starts proxy + launches |
| VS Code Copilot | ✅ | transparent proxy; keeps the selected model |
| OpenClaw | ✅ | installs as a ContextEngine plugin |
| OpenCode | ✅ | injects config · starts proxy + launches [^third-party-upstream] |
| Cline | ✅ | starts proxy + injects config |
| Continue | ✅ | starts proxy + injects config |
| Goose | ✅ | starts proxy + launches |
| OpenHands | ✅ | starts proxy + launches |
| Mistral Vibe | ✅ | starts proxy + launches |
| Oh My Pi | ✅ | Anthropic + OpenAI/Codex · injects config · starts proxy + launches |
| Factory Droid | ✅ | routes via `FACTORY_API_BASE_URL`; Anthropic-model turns compressed, other Factory traffic passed through |
| Cortex Code | Library only | 60–65% savings in library mode; no `wrap` |
| Kimi CLI | ✅ | OAuth bearer forwarded — log in once |
| ZCode | ✅ | starts the proxy and prints base URLs for ZCode settings |

[^third-party-upstream]: `preflight wrap` routes OpenAI-compatible traffic to the default upstream (`https://api.openai.com/v1`). For a third-party OpenAI-compatible provider (DeepSeek, Together, OpenRouter, a self-hosted gateway), pass `--openai-api-url https://api.deepseek.com/v1` — or set `OPENAI_TARGET_API_URL` before wrapping — otherwise your provider key is sent to OpenAI and rejected with `401 Incorrect API key provided`. See [OpenCode + DeepSeek](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/opencode-deepseek.mdx).

Any OpenAI-compatible client works through `preflight proxy`. MCP-native clients:
`preflight mcp install`. Undo durable wrapping with `preflight unwrap <tool>`
(`claude`, `copilot`, `codex`, `grok`, `kimi`, `omp`, `opencode`, `openclaw`,
`zcode`). Registry authors should use the canonical [`server.json`](https://github.com/harisssikram/PreFlight/blob/main/server.json)
rather than reconstructing the `preflight mcp serve` contract from prose.

For Anthropic `/v1/messages`, `--mode cache` skips automatic `--memory` context injection so the provider prefix remains stable. OpenAI chat/responses and Gemini append memory to the live-zone tail. Use `--mode token` when you need automatic memory context on the Anthropic path.

<details>
<summary><b>GitHub Copilot CLI subscription mode</b></summary>

Preflight can route Copilot CLI subscription traffic through the local proxy:

```bash
preflight copilot-auth login
preflight wrap copilot --subscription -- --model gpt-4o
```

The wrapper exchanges Preflight's reusable GitHub OAuth token for Copilot's
short-lived API token and prints the upstream endpoint as
`COPILOT_PROVIDER_API_URL=...` at launch. `preflight copilot-auth login` stores a
Preflight-specific Copilot OAuth token, rather than relying on generic GitHub or
Copilot CLI tokens that can read account metadata but are still rejected by
Copilot's token-exchange endpoint.

For GitHub Enterprise Server or a custom-domain Copilot deployment, set one of
these before launching. If both are set, the URL wins:

```bash
export GITHUB_COPILOT_ENTERPRISE_DOMAIN=ghe.example.com
export GITHUB_COPILOT_ENTERPRISE_URL=https://ghe.example.com
```

For GitHub.com Enterprise Cloud URLs such as
`github.com/enterprises/your-enterprise`, set neither — Preflight uses GitHub's
normal token-exchange endpoint and the Copilot API endpoint advertised for the
signed-in account.

**Platform support.** macOS auth reuse through Copilot CLI Keychain storage and
Windows device authentication are live-tested. Copilot CLI 1.0.81 does not expose
its Windows login through the legacy Credential Manager schema Preflight reads, so
run `preflight copilot-auth login` on Windows. Linux Secret Service /
`secret-tool` reuse is implemented but not yet validated on a real desktop. In
Docker and CI, pass an explicit `GITHUB_COPILOT_TOKEN` or
`GITHUB_COPILOT_GITHUB_TOKEN` instead of relying on host keychain access.

</details>

<details>
<summary><b>GitHub Copilot in VS Code</b></summary>

Preflight overrides Copilot's API proxy endpoint, so the VS Code model picker
stays authoritative. GPT-5.5, GPT-5.6 Luna/Sol/Terra, Claude Sonnet/Opus and
other Copilot models keep their original model IDs while traffic passes through
the local compression proxy. Preflight does not patch VS Code or change Codex
settings.

```bash
preflight copilot-auth login
preflight wrap vscode
```

Keep the command running and use Copilot normally. The short-lived upstream
Copilot token is held only in the proxy process.
[Full guide →](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/vscode-copilot.mdx)

</details>

<details>
<summary><b>Claude Code in VS Code</b></summary>

The official Claude Code extension embeds Claude Code and reads the same user
settings as the CLI. Install the proxy extra, then run the wrapper from the
project you will open in VS Code:

```bash
python -m pip install ".[proxy]"
preflight wrap vscode-claude
# Optional: persist Claude Code's client-owned 1M model selector
preflight wrap vscode-claude --1m
```

Reload the VS Code window on first run. Keep the wrapper terminal running while
you use the Claude Code panel; the dashboard or proxy log printed at startup
shows requests and savings. Your Anthropic authentication and selected model are
preserved. `Ctrl+C` stops the proxy; `preflight unwrap vscode-claude` restores the
settings that existed before setup.

With `--1m`, Preflight writes the resolved `[1m]` model selector to Claude Code's
top-level user setting and restores the exact prior model on
`preflight unwrap vscode-claude` or when setup runs again without `--1m`. Use
`preflight wrap vscode-claude --no-configure --1m` to print the setting without
writing files.

Claude Code and Anthropic own 1M model support and account eligibility. Local
tests prove persisted settings and restoration, not a live entitled VS Code
session or the resulting context window.
[Full guide →](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/vscode-claude-code.mdx)

</details>

## When to use · when to skip

**Use the library** (`compress()`) when your own code builds the prompt: an API
that forwards tool results, logs, search hits, database rows or long chat
history to a model. It is a function over the message list, runs in-process with
no key and no network, and works anywhere Python runs, including sandboxes and
serverless functions.

**Use the proxy or `preflight wrap`** when you want savings on a coding agent or
any client you do not control, with no code changes, or when you want one shared
memory across several agents. Either way, compression is reversible: originals
stay retrievable through CCR for the configured TTL.

**Skip it** for short conversational prompts and prose: there is little to
compress, and blocks under the Kompress `min_input_words` floor come back
byte-identical. If your provider's native compaction already covers your traffic
and you do not need reversibility or cross-agent memory, you may not need
Preflight either. [Limitations](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/limitations.mdx)
has the full list.

<details>
<summary><b>Integrations — drop Preflight into any stack</b></summary>

| Your setup | Hook in with |
|---|---|
| Any Python app | `compress(messages, model=…)` |
| Any TypeScript app | `await compress(messages, { model })` |
| Anthropic / OpenAI SDK | `withPreflight(new Anthropic())` · `withPreflight(new OpenAI())` |
| Vercel AI SDK | `wrapLanguageModel({ model, middleware: preflightMiddleware() })` |
| LiteLLM | `litellm.callbacks = [PreflightCallback()]` |
| LangChain | `PreflightChatModel(your_llm)` |
| Agno | `PreflightAgnoModel(your_model)` |
| Strands | [Strands guide](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/strands.mdx) |
| ASGI apps | `app.add_middleware(CompressionMiddleware)` |
| Multi-agent | `SharedContext().put / .get` |
| MCP clients | `preflight mcp install` |

</details>

<details>
<summary><b>What's inside</b></summary>

- **SmartCrusher** — universal JSON: arrays of dicts, nested objects, mixed types. It keeps error items, values outside the normal statistical range, and first/last boundaries, selected from field-variance statistics rather than a keyword list.
- **CodeCompressor** — AST-aware for Python, JS/TS, Go, Rust, Java, C/C++, C#, PHP.
- **Kompress-v2-base** — our HuggingFace model, trained on agentic traces.
- **Image compression** — 40–90% reduction through a trained ML router.
- **CacheAligner** — flags volatile content that would bust a provider KV-cache prefix; never rewrites prompts.
- **Live-zone compression** — only new bytes are compressed (fresh tool output, the latest turn). The frozen prefix stays byte-identical, so the provider cache survives, and history is never dropped.
- **CCR** — reversible compression; the model retrieves originals on demand.
- **Cross-agent memory** — shared store with agent provenance and auto-dedup.
- **SharedContext** — compressed context passing across multi-agent workflows.
- **`preflight learn`** — plugin-based failure mining for Claude, Codex and Gemini.

</details>

<details>
<summary><b>Pipeline internals</b></summary>

One request lifecycle is shared by `compress()`, the SDKs and the proxy:

`Setup` → `Pre-Start` → `Post-Start` → `Input Received` → `Input Cached` →
`Input Routed` → `Input Compressed` → `Input Remembered` → `Pre-Send` →
`Post-Send` → `Response Received`

- **Transforms** do the work: CacheAligner → ContentRouter → SmartCrusher / CodeCompressor / Kompress-base, live-zone only. IntelligentContext and RollingWindow were retired in PR-B1.
- **Pipeline extensions** observe or customise lifecycle stages through `on_pipeline_event(...)`.
- **Compression hooks** sit alongside the lifecycle as an additional extension seam.
- **Proxy extensions** are the integration seam for ASGI middleware, routes and startup policy.

Provider- and tool-specific behaviour lives under `preflight/providers/`, so core
orchestration stays focused on lifecycle, sequencing and policy:

- CLI/tool slices — `preflight/providers/claude`, `copilot`, `codex`, `grok`, `openclaw`
- Provider runtime slices — `preflight/providers/claude`, `gemini`, with shared backend dispatch in `preflight/providers/registry.py`
- `wrap.py`, `client.py`, `cli/proxy.py` and `proxy/server.py` delegate env shaping, API target normalisation, backend selection and transport dispatch

</details>

## Install

```bash
uv tool install --python 3.13 ".[all]"  # CLI, isolated app env
python -m pip install ".[all]"          # CLI/proxy feature set
docker build -t preflight:local .
```

`[all]` includes the CLI/proxy feature set, including image support, without PyTorch-backed dependencies.
Add `[ml]`, `[memory]`, `[evals]`, or `[voice]` separately for those features;
their PyTorch dependency can install CUDA runtime packages on Linux.

Granular extras: `[proxy]`, `[mcp]`, `[ml]` (Kompress-v2-base), `[code]`,
`[memory]`, `[vector]` (optional HNSW backend — needs a C++ toolchain),
`[relevance]`, `[image]`, `[lean]` (torch-free proxy dependency profile; `[sandbox]` is a deprecated alias), `[agno]`, `[langchain]`, `[evals]`, `[voice]`, and
`[pytorch-mps]` (Apple-GPU memory-embedder offload — set
`PREFLIGHT_EMBEDDER_RUNTIME=pytorch_mps`). Requires **Python 3.11+**.

> `[all]` covers the core stack but not the framework adapters. Install those
> separately: `pip install ".[langchain]"`, and likewise `[agno]`,
> `[strands]`, `[anyllm]`, `[bedrock]`.

→ [Installation guide](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/installation.mdx) — Docker
tags, persistent service, PowerShell, devcontainers.

<details>
<summary><b>uv, pipx, and MCP clients that don't inherit your PATH</b></summary>

Prefer `uv tool install` for the CLI so the command lives in an isolated app
environment. On macOS, pass `--python 3.13` if your default `python3` is newer
than the current wheel set:

```bash
brew install python@3.13  # if 3.13 is not already available
uv tool install --python 3.13 ".[all]"
uv tool update-shell      # if ~/.local/bin is not on PATH
preflight --version
```

Codex and other MCP clients often cannot inherit an interactive shell `PATH`.
Configure the absolute path returned by `command -v preflight`:

```toml
[mcp_servers.preflight]
command = "/Users/you/.local/bin/preflight"
args = ["mcp", "serve"]
```

`command = "preflight"` only works when the client starts with a `PATH` that
already includes the uv tool directory.

With pipx, choose the interpreter explicitly:

```bash
pipx install --python python3.13 ".[all]"
```

The local source build uses the Rust toolchain pinned in `rust-toolchain.toml`.

**CPU requirement (x86/x86_64).** The ONNX-backed features — Magika content
detection and embedding relevance — use a precompiled ONNX Runtime that needs
**AVX2**. On x86 hosts without AVX2 (some Docker/QEMU setups, older cloud VMs)
Preflight falls back to its non-ONNX paths — BM25 relevance, heuristic detection —
rather than crashing. `arm64` and Apple Silicon need no AVX2.

</details>

<details>
<summary><b>Updating</b></summary>

```bash
preflight update          # detects pip / pipx / uv tool and upgrades in place
preflight update --check  # report the latest release without upgrading
preflight update --pre    # include pre-releases
```

`preflight update` works out how Preflight was installed (pip/venv, `pip --user`,
pipx, uv tool) and runs the matching upgrade on macOS, Linux and Windows. For git
checkouts, editable installs, Docker images and externally-managed system Pythons
(PEP 668) it prints the correct manual step instead of guessing.

For this source checkout, rebuild or reinstall from the updated project directory.
Automatic release lookups are disabled by default.

</details>

<details>
<summary><b>Corporate networks and SSL inspection</b></summary>

If `pip install ".[all]"` fails with `CERTIFICATE_VERIFY_FAILED`
(`unable to get local issuer certificate`), your network runs SSL inspection — a
MITM proxy presenting a company CA. The build backend (`maturin`) downloads
`rustup` over a connection your TLS stack does not trust. Install Rust first so
the build never fetches it:

```bash
# macOS / Linux
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh && rustup default stable
# Windows
winget install Rustlang.Rustup && rustup default stable
```

Restart your shell, then install from the project root.

**At runtime** Preflight verifies upstream TLS against the operating system's
certificate store — where IT installs the Zscaler / Netskope / Palo Alto root —
plus certifi's public roots, so a managed machine normally needs no setup.
`preflight doctor --network` shows who signed each upstream certificate, whether
Preflight trusts it, and whether a gateway block page is in the way. If the root
is not in the OS store, export it as PEM and set
`PREFLIGHT_CA_BUNDLE=/path/to/root.pem` (`NODE_EXTRA_CA_CERTS` also works). Full
guide and the domain list for IT: [Corporate networks](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/corporate-networks.mdx).

Two download hosts can still need attention:

- **`cdn.pyke.io`** — the ONNX Runtime for the Rust core, fetched with Mozilla's roots only. Pre-provide it with `ORT_STRATEGY=system` and `ORT_LIB_LOCATION=/path/to/onnxruntime`.
- **`huggingface.co`** — the `kompress-base` model (Python, OS store) and the Rust core's embedding model (Mozilla's roots only). If the domain is blocked, pre-download and run with `HF_HUB_OFFLINE=1`, or point `HF_ENDPOINT` at a trusted mirror.

Running with compression disabled (pure gateway) needs neither asset.

**Intel macOS: no prebuilt ONNX Runtime (upstream #941).**
`ort-sys` ships no prebuilt binary for `x86_64-apple-darwin`, so a source build
fails by default even outside a corporate proxy. Point it at a system runtime:

```bash
brew install onnxruntime
ORT_STRATEGY=system \
ORT_LIB_LOCATION="$(brew --prefix onnxruntime)/lib" \
ORT_PREFER_DYNAMIC_LINK=1 \
  pip install ".[all]"

# ORT is dlopen'd at runtime too:
export ORT_DYLIB_PATH="$(brew --prefix onnxruntime)/lib/libonnxruntime.dylib"
```

`ORT_LIB_LOCATION` must point at `lib/`, not the bare prefix, and
`ORT_PREFER_DYNAMIC_LINK=1` is required — without it `ORT_STRATEGY=system` still
attempts static linking, which the Homebrew keg does not provide.

**"Basic Constraints of CA cert not marked critical"** only occurs with
`PREFLIGHT_CERT_STORE=bundled` (the OS store verifies these roots fine). If TLS
fails with:

```
[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed:
Basic Constraints of CA cert not marked critical
```

then the corporate CA *is* found and trusted, and adding it to a CA bundle
changes nothing. Python 3.13 with OpenSSL 3.x enables `VERIFY_X509_STRICT` by
default, which enforces RFC 5280 §4.2.1.9: a CA cert's `basicConstraints` must be
marked critical. Inspection roots such as Zscaler set `CA:TRUE` without the
critical bit, so the chain is rejected.

`PREFLIGHT_TLS_STRICT=0` clears only the strict flag, from every TLS context
Preflight controls — the proxy's httpx upstream client and the
urllib3/`huggingface_hub` path used for model downloads. Chain validation,
signature, expiry and hostname checks all stay on.

```bash
PREFLIGHT_TLS_STRICT=0 preflight proxy --port 8787
```

The Rust core's downloads use rustls with Mozilla's roots and are unaffected by
`PREFLIGHT_TLS_STRICT` and the CA variables; pre-provision ONNX Runtime with
`ORT_STRATEGY=system` and models via `HF_ENDPOINT` as above.

</details>

## preflight learn

`preflight learn` mines failed sessions and writes corrections to
`CLAUDE.local.md` (default, gitignored; use `--target CLAUDE.md` for the shared
team file), `AGENTS.md` or `GEMINI.md`.
→ [Failure learning](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/failure-learning.mdx)

## Telemetry

The outbound metadata beacon is **off by default**. Local proxy stats and the
dashboard remain available. The retrieval cache stores original tool output on
the machine running the proxy.
To send beacon data to a collector you operate, set `PREFLIGHT_BEACON=on` and
`PREFLIGHT_TELEMETRY_ENDPOINT` to the collector URL.

## Documentation

| Start here | Go deeper |
|---|---|
| [Quickstart](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/quickstart.mdx) | [Architecture](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/architecture.mdx) |
| [Proxy](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/proxy.mdx) | [How compression works](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/how-compression-works.mdx) |
| [MCP tools](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/mcp.mdx) | [CCR — reversible compression](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/ccr.mdx) |
| [Memory](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/memory.mdx) | [Cache optimization](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/cache-optimization.mdx) |
| [Failure learning](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/failure-learning.mdx) | [Benchmarks](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/benchmarks.mdx) |
| [Configuration](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/configuration.mdx) | [Limitations](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/limitations.mdx) |
| [Persistent installs](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/persistent-installs.mdx) | [Savings analytics](https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/savings.mdx) |

## Compared to

Preflight runs locally, covers every content type, works with every major
framework, and is reversible.

| | Scope | Deploy | Local | Reversible |
|---|---|---|:---:|:---:|
| **Preflight** | All context — tools, RAG, logs, files, history | Proxy · library · middleware · MCP | Yes | Yes |
| [Compresr](https://compresr.ai), [Token Co.](https://thetokencompany.ai) | Text sent to their API | Hosted API call | No | No |
| OpenAI Compaction | Conversation history | Provider-native | No | No |

Preflight is the proxy, and it compresses everything flowing through it whatever
sits upstream. Our recommended companion is
**[Serena](https://github.com/oraios/serena)** for semantic code navigation,
installed with `preflight wrap --code-memory serena`, plus **Ponytail** if you want leaner
model output. Everything else is your call — attach a code-memory MCP, Graphify,
Caveman, or any other MCP server, and Preflight compresses downstream of all of it.

## Contributing

```bash
# From this Preflight checkout
uv sync --extra dev && uv run pytest
```

Devcontainers in `.devcontainer/` (default, plus `memory-stack` with Qdrant and
Neo4j). See [CONTRIBUTING.md](https://github.com/harisssikram/PreFlight/blob/main/docs/CONTRIBUTING.md).

## Community

- **[Discord](https://discord.gg/yRmaUNpsPJ)** — questions, feedback, war stories.
- **[Kompress-v2-base on HuggingFace](https://huggingface.co/chopratejas/kompress-v2-base)** — the model behind text compression.
- **[Claude Code status-line plugin](https://github.com/Ship-Wright/preflight-plugin)** — live token savings in your status line, by [@Ship-Wright](https://github.com/Ship-Wright).

## License

Apache 2.0 — see [LICENSE](https://github.com/harisssikram/PreFlight/blob/main/LICENSE).
