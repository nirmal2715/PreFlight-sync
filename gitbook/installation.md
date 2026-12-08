---
description: "Install Preflight via pip, npm, or Docker. Includes all Python extras, TypeScript setup, Docker image tags, and environment variables."
---

# Installation

---

## Install options

**uv tool** - you want the `preflight` CLI (`deploy`, `proxy`, `wrap`, `doctor`, `mcp`, `learn`, and the other CLI commands) installed once on your machine in an isolated app environment.

**pip** - you're writing Python, or you need the CLI, regardless of what language your app is in.

**npm** - you're writing TypeScript/Node and want inline `compress()`, SDK wrapping (`withPreflight`), or Vercel AI SDK middleware.

## Python

Build Preflight from the checkout with **Python 3.11+** and the Rust
toolchain pinned in `rust-toolchain.toml`. Install commands in this section
assume you are in the project root. The distribution name is
`preflight-context`. The Python import and CLI command are `preflight`.

On Intel macOS, ONNX Runtime wheels are available through Python 3.13, using
the pre-1.24 runtime. Python 3.14 and newer omit optional ONNX backends from
`proxy`, `voice`, `relevance`, and `image` extras because compatible wheels are
unavailable. Core compression and the proxy remain available; ML content
detection, local ONNX Kompress, embedding relevance, and ONNX OCR are unavailable
on that combination. Use Python 3.13 if you need those Python ONNX features.
Rust ML detection requires ONNX Runtime 1.24 or newer and therefore remains
disabled on Intel macOS even with the older Python runtime.

### CLI install with uv

For a host-level `preflight` command on macOS Apple Silicon or Linux, prefer
`uv tool install`. It keeps Preflight in a dedicated app environment instead of
tying it to the current project or shell Python.

```bash
uv tool install --python 3.13 ".[all]"
preflight --version
```

On macOS with Homebrew, `python3` may point at a newer interpreter than the
current Preflight wheel set. Passing `--python 3.13` keeps installation on a
wheel-supported interpreter. If Python 3.13 is missing, install it with
Homebrew or let uv download a managed interpreter:

```bash
brew install python@3.13
uv tool install --python 3.13 ".[all]"
```

If `preflight` is installed but your shell cannot find it, add uv's tool
directory to `PATH`:

```bash
uv tool update-shell
```

For MCP clients such as Codex that do not inherit your interactive shell
`PATH`, configure the absolute executable path returned by `command -v
preflight`:

```toml
[mcp_servers.preflight]
command = "/Users/you/.local/bin/preflight"
args = ["mcp", "serve"]
```

### Core package

```bash
pip install .
```

The core package includes the `compress()` function, SmartCrusher, CacheAligner, and live-zone ContentRouter compression. No heavy dependencies.

> **Note:** IntelligentContext / RollingWindow (score-based history dropping) were retired in PR-B1. Preflight compresses fresh tool output and new turns only — it does not drop conversation history.

### Extras

Install only what you need, or use `[all]` for the default CLI/proxy feature set:

```bash
pip install ".[all]"
```

| Extra | What it adds | Install command |
|---|---|---|
| `proxy` | Proxy server, HTTP API, MCP runtime, local ONNX Kompress path | `pip install ".[proxy]"` |
| `proxy-prod` | `proxy` plus gunicorn on Unix production hosts | `pip install ".[proxy,proxy-prod]"` |
| `ml` | PyTorch/Hugging Face Kompress backend and model tooling; opt-in, not in `[all]` | `pip install ".[ml]"` |
| `code` | CodeCompressor (tree-sitter AST parsing) | `pip install ".[code]"` |
| `memory` | Persistent memory (sqlite-vec, sentence-transformers); opt-in, not in `[all]` | `pip install ".[memory]"` |
| `vector` | Optional HNSW vector backend (hnswlib) — needs a C++ toolchain; **not in `[all]`** | `pip install ".[vector]"` |
| `memory-stack` | Optional Qdrant + Neo4j memory backend helpers; **not in `[all]`**. Preflight turns off Mem0's PostHog telemetry by default; set `MEM0_TELEMETRY=True` to allow it | `pip install ".[memory-stack]"` |
| `relevance` | fastembed-based relevance scoring (BAAI/bge-small-en-v1.5, ONNX) | `pip install ".[relevance]"` |
| `image` | Image compression (Pillow, ONNX runtime, OCR) | `pip install ".[image]"` |
| `reports` | HTML/Markdown report generation (Jinja2) | `pip install ".[reports]"` |
| `otel` | OpenTelemetry exporter (OTLP) | `pip install ".[otel]"` |
| `voice` | Voice/audio support; opt-in, not in `[all]` | `pip install ".[voice]"` |
| `voice-train` | Voice training dependencies; **not in `[all]`** | `pip install ".[voice-train]"` |
| `mcp` | MCP server tools (`preflight_compress`, `preflight_retrieve`, `preflight_stats`) | `pip install ".[mcp]"` |
| `langchain` | LangChain `PreflightChatModel` wrapper; **not in `[all]`** | `pip install ".[langchain]"` |
| `agno` | Agno `PreflightAgnoModel` wrapper; **not in `[all]`** | `pip install ".[agno]"` |
| `strands` | AWS Strands Agents integration; **not in `[all]`** | `pip install ".[strands]"` |
| *(none)* | CrewAI integration: no extra, install CrewAI alongside Preflight | `pip install . crewai` |
| `autogen` | AutoGen AgentChat integration; **not in `[all]`** | `pip install ".[autogen]"` |
| `anyllm` | any-llm multi-provider backend (Python 3.11+); **not in `[all]`** | `pip install ".[anyllm]"` |
| `bedrock` | Native AWS Bedrock credentials/backend support; **not in `[all]`** | `pip install ".[bedrock]"` |
| `redis` | Redis client for state shared across replicas (`PREFLIGHT_CCR_BACKEND=redis`, `PREFLIGHT_COMPRESS_SESSION_STORE`); **not in `[all]`**, included in every Docker image | `pip install ".[redis]"` |
| `evals` | Evaluation framework (GSM8K, SQuAD, BFCL benchmarks); opt-in, not in `[all]` | `pip install ".[evals]"` |
| `pytorch-mps` | Apple-GPU (MPS) memory-embedder offload — **macOS only**, not in `[all]` (torch + sentence-transformers); opt in with `PREFLIGHT_EMBEDDER_RUNTIME=pytorch_mps` | `pip install ".[pytorch-mps]"` |
| `html` | HTML main-content extraction with trafilatura | `pip install ".[html]"` |
| `spreadsheet` | `.xlsx` / `.xls` ingestion with openpyxl and xlrd | `pip install ".[spreadsheet]"` |
| `lean` | Torch-free proxy bundle for constrained environments (a dependency profile; it provides no isolation). `sandbox` is a deprecated alias | `pip install ".[lean]"` |
| `all` | CLI/proxy feature set without PyTorch-backed dependencies | `pip install ".[all]"` |

`[all]` is the built-in CLI/proxy feature set, not every integration or
PyTorch-backed feature. The rows marked “not in `[all]`” must be requested
explicitly. PyPI's Linux PyTorch wheels can include CUDA runtime packages.

You can combine extras:

```bash
pip install ".[proxy,langchain,ml]"
```

### Source builds and unsupported targets

Windows x86_64, Intel/Apple Silicon macOS, and Linux x86_64/aarch64 have
release wheels. If pip selects the source distribution on another target (or
because a matching wheel is unavailable), the build needs Rust plus the
platform C/C++ toolchain. On Windows without MSVC on `PATH`, for example,
you'll see:

```text
error: linker `link.exe` not found
note: please ensure that Visual Studio 2017 or later, or Build Tools for
Visual Studio were installed with the Visual C++ option
```

To install the prerequisites:

1. **MSVC toolchain** — install **[Build Tools for Visual Studio](https://visualstudio.microsoft.com/visual-cpp-build-tools/)**
   and select the *"Desktop development with C++"* workload (this gives
   you `link.exe`). VS Code on its own is not enough.
2. **Rust** — install via [rustup](https://rustup.rs/). Choose the
   `stable-x86_64-pc-windows-msvc` toolchain so Cargo uses the MSVC
   linker you just installed.
3. **Open a fresh PowerShell** so the installer's PATH updates take
   effect, then run the install:

   ```powershell
   uv tool install --python 3.13 ".[all]"
   # or
   pip install ".[all]"
   ```

If you'd rather avoid a source build, use a supported interpreter/platform or
run Preflight through Docker — see the [Docker](#docker) section below.

### pipx

`pipx` creates one virtual environment per app. If that environment uses an
unsupported Python version, `pipx` may resolve an older compatible Preflight
release instead of the newest one.

Use Python 3.13 explicitly. If you already use uv, prefer the
[`uv tool`](#cli-install-with-uv) path above.

```bash
pipx install --python python3.13 ".[all]"
```

For a pinned release, replace `<version>` with the version you require:

```bash
pipx install --python python3.13 ".[all]==<version>"
```

Check which Python an existing `pipx` environment uses:

```bash
pipx list
```

### Verify the install

```bash
python -c "import preflight; print(preflight.__version__)"
```

## TypeScript / Node.js

The TypeScript SDK uses the `preflight-context` package name. Build it from the checkout and install the resulting tarball. The Python package provides the CLI.

```bash
npm --prefix sdk/typescript ci
npm --prefix sdk/typescript run build
npm pack ./sdk/typescript
# In your TypeScript application
npm install /path/to/preflight-context-0.45.0.tgz
```

Or with other package managers:

```bash
pnpm add /path/to/preflight-context-0.45.0.tgz
yarn add /path/to/preflight-context-0.45.0.tgz
```

{% hint style="info" %}
**The TS SDK needs a running proxy**

The TypeScript SDK sends messages to the Preflight proxy over HTTP for compression. The proxy runs the full compression pipeline (Python). Start it before using the SDK:

```bash
pip install ".[proxy]"
preflight proxy --port 8787
```

Then point the SDK at it:

```ts
import { compress } from 'preflight-context';

const result = await compress(messages, {
  baseUrl: 'http://localhost:8787',
});
```
{% endhint %}

### Verify the install

```bash
node -e "const h = require('preflight-context'); console.log('preflight-context loaded')"
```

## Docker

Pre-built images are published to GitHub Container Registry on every release.

```bash
docker build -t preflight:local .
docker run --rm -p 127.0.0.1:8787:8787 \
  preflight:local --host 0.0.0.0
```

{% hint style="info" %}
**Running Preflight without installing Python or Node?**

If you want a host `preflight` CLI that keeps Preflight itself inside a container — with mounted state, a one-line installer, and a persistent Docker lifecycle — see [Docker-Native Install](docker-install.md).
{% endhint %}

### Image tags

| Tag | Extras | Base image | Description |
|---|---|---|---|
| `latest` | `proxy,bedrock,redis` | Debian slim | Default image, runs as non-root |
| `<version>` | `proxy,bedrock,redis` | Debian slim | Pinned release, same default variant |
| `nonroot` | `proxy,bedrock,redis` | Debian slim | Explicit non-root variant |
| `code` | `proxy,code,bedrock,redis` | Debian slim | Includes tree-sitter for code compression |
| `code-nonroot` | `proxy,code,bedrock,redis` | Debian slim | Code compression, non-root |
| `slim` | `proxy,bedrock,redis` | Distroless | Minimal image, no shell |
| `slim-nonroot` | `proxy,bedrock,redis` | Distroless | Minimal, non-root |
| `code-slim` | `proxy,code,bedrock,redis` | Distroless | Code compression, minimal |
| `code-slim-nonroot` | `proxy,code,bedrock,redis` | Distroless | Code compression, minimal, non-root |

### Build from source

Use Docker Bake for multi-variant builds:

```bash
# List all targets
docker buildx bake --list targets

# Build the default runtime image
docker buildx bake runtime-default

# Build a specific variant with custom registry
docker buildx bake runtime-code-slim-nonroot \
  --set '*.tags=my-registry/preflight:code-slim-nonroot'
```

## Environment variables

These variables configure Preflight at runtime. Set them in your shell, `.env` file, or container environment.

### LLM provider keys

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key (used when proxying to OpenAI) |
| `ANTHROPIC_API_KEY` | Anthropic API key (used when proxying to Anthropic) |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | AWS credentials for Bedrock backend |
| `GOOGLE_APPLICATION_CREDENTIALS` | Google Cloud credentials for Vertex AI backend |
| `VERTEXAI_PROJECT` | GCP project id for the Vertex AI backend (LiteLLM-specific — distinct from `GOOGLE_CLOUD_PROJECT`; set it explicitly to avoid silently billing your ADC default quota project) |
| `VERTEXAI_LOCATION` | GCP region for the Vertex AI backend (LiteLLM-specific — distinct from `GOOGLE_CLOUD_LOCATION`) |

The Vertex AI backend also requires `google-cloud-aiplatform>=1.38`, which ships
in the `[vertex]` extra (`pip install ".[proxy,vertex]"`) rather than
`[proxy]`, since it adds roughly 175 MB and only that backend needs it. The
proxy refuses to start if the backend is selected without it. Vertex's native
passthrough routes need neither the extra nor the backend flag — see
[Google Vertex AI](proxy.md#google-vertex-ai) for setup details.

### Proxy configuration

| Variable | Default | Description |
|---|---|---|
| `PREFLIGHT_PORT` | `8787` | Port the proxy listens on |
| `PREFLIGHT_HOST` | `127.0.0.1` | Host the proxy binds to |
| `PREFLIGHT_MODE` | `cache` | Default optimization mode: `token` or `cache` |
| `PREFLIGHT_TELEMETRY` | `off` | Set to `on` for local-only usage stats (nothing is sent externally) |
| `PREFLIGHT_REQUEST_TIMEOUT` | `300` | Request timeout in seconds |

### TypeScript SDK

| Variable | Default | Description |
|---|---|---|
| `PREFLIGHT_BASE_URL` | `http://localhost:8787` | Proxy URL for the TypeScript SDK |
| `PREFLIGHT_API_KEY` | _(none)_ | API key if the proxy requires auth |

## Troubleshooting

These are common issues faced during initial setup and how to resolve them.

### Python version error

This project requires **Python 3.10+**.

Check your version:

```bash
python3 --version
```

If needed (Mac with Homebrew):

```bash
brew install python@3.13
```

### Editable install fails (`pip install -e`)

Upgrade pip to the latest version:

```bash
python3 -m pip install --upgrade pip
```

### Missing `cargo` (Rust error)

Some tests require Rust tooling.

The recommended way to install rust is using `rustup`. You can find the official installation instructions [here](https://rust-lang.org/tools/install/).

## Dashboard

Preflight serves a live savings dashboard while the proxy is running. Open it with:

```bash
preflight dashboard            # opens the running proxy's dashboard in your browser
preflight dashboard --no-open  # just print the URL
```

With no `--port`, `preflight dashboard`, `preflight inspect` and the runtime probe used by
`preflight learn` auto-detect the port of the most recently started live wrap session before
falling back to `8787`. This matters because
`preflight wrap ...` does not always land on `8787` — a Copilot-subscription session
takes a dedicated port, and any wrap falls forward to the next free port when `8787`
is busy, so a session can be serving on `8788` while `8787` is stale or empty.

Pass `--port` (or set `PREFLIGHT_PORT`) to target a specific proxy explicitly; an
explicit value always wins over auto-detection. `preflight doctor` keeps the requested
port and reports a live proxy found elsewhere, including one associated with a wrap
session marker, so you can rerun it with the suggested `--port`.

If nothing is listening on the resolved port, the command prints a warning
instead of silently opening a dead page.

## Next steps

* [Quickstart](quickstart.md)
* [Proxy Server](proxy.md)
* [Configuration](configuration.md)
* [Vercel AI SDK](vercel-ai-sdk.md)
