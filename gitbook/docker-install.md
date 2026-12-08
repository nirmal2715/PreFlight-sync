---
description: "Run Preflight without installing Python or Node.js on the host. A native `preflight` wrapper keeps the proxy and CLI in Docker while your other tools run on the host OS."
---

# Docker-Native Install

Run Preflight without installing Python or Node.js on the host. The install scripts add a native `preflight` wrapper that keeps **Preflight itself** in Docker while orchestrating the rest of your workflow on the host OS.

## Install from the checkout

Run the installer from the Preflight project root.

### Linux

```bash
bash scripts/install.sh
```

### macOS (bash 4.3+)

```bash
"$(brew --prefix bash)/bin/bash" scripts/install.sh
```

Stock `/bin/bash` on macOS is 3.2, so install a newer bash first (for example via Homebrew) and run the installer with that shell. The installed wrapper pins that same bash interpreter so later invocations stay on the supported runtime.

### Windows PowerShell

```powershell
.\scripts\install.ps1
```

## What the installer does

1. Verifies Docker is installed and available.
2. Builds or reuses `preflight:local` by default. With `PREFLIGHT_DOCKER_IMAGE`, it uses the explicitly configured image.
3. Installs a `preflight` wrapper into `~/.local/bin` or `~/bin`.
4. Updates shell startup files so the wrapper directory is on `PATH`.

The wrapper keeps Preflight inside Docker and mounts host state back into the container so native behavior stays consistent:

- project workspace → `/workspace`
- `~/.preflight`
- `~/.claude`
- `~/.codex`
- `~/.gemini`

Port `8787` stays the default, so `http://localhost:8787` works the same way as a native install.

Build the source image directly with `docker build -t preflight:local .`.

## How the wrapper behaves

### Native Preflight commands

These run directly inside the container:

```bash
preflight proxy
preflight learn
preflight mcp install
preflight memory list
```

For `proxy`, the maintained wrapper always publishes the selected host port on
loopback. It passes `--host 0.0.0.0` inside the container so that the loopback
publication can reach the container, and it has no public-publication override.
For local-only use no token is needed, but the proxy refuses to start on a
non-loopback bind without one unless you acknowledge that the runtime already
restricts who can reach the port (here: the `127.0.0.1` publication):

```bash
docker run --rm -it \
  -p 127.0.0.1:8787:8787 \
  -e PREFLIGHT_ALLOW_UNAUTHENTICATED_BIND=1 \
  -v "$PWD:/workspace" \
  -w /workspace \
  preflight:local \
  --host 0.0.0.0 --port 8787
```

The maintained wrappers (`preflight install`, the `install.sh` / `install.ps1`
native wrappers, and `docker/docker-compose.native.yml`) set that acknowledgement
themselves, and only together with the `127.0.0.1` publication it depends on.

For deliberate public access, publish on an explicit public address and set
`PREFLIGHT_PROXY_TOKEN`:

```bash
docker run --rm -p 0.0.0.0:8787:8787 \
  -e PREFLIGHT_PROXY_TOKEN='replace-with-a-secret' \
  preflight:local --host 0.0.0.0 --port 8787
```

### `wrap` commands

`wrap` is host-oriented in Docker-native mode:

- the wrapper starts the Preflight proxy in Docker
- container-side prep writes Preflight config and memory into mounted host files
- the target CLI itself is launched on the host by the wrapper

Supported host wrap flows:

- `preflight wrap claude`
- `preflight wrap codex`
- `preflight wrap aider`
- `preflight wrap cursor`
- `preflight wrap openclaw`
- `preflight unwrap openclaw`

OpenClaw remains host-native in Docker-native mode:

- the host must already have the `openclaw` CLI installed
- `preflight wrap openclaw` installs/configures the Preflight plugin through the host `openclaw` CLI
- plugin auto-start still launches the installed host `preflight` wrapper from `PATH`, which then runs Preflight in Docker
- local plugin source mode (`--plugin-path`) is also supported, but it may require host `npm` when build steps are needed

## Persistent Docker lifecycle from the native wrapper

The Docker-native `preflight` wrapper exposes the persistent Docker lifecycle directly:

```bash
preflight install apply --profile default --preset persistent-docker
preflight install status
preflight install restart
preflight install remove
```

In Docker-native mode this surface is intentionally scoped to **persistent-docker**:

- supported: `apply`, `status`, `start`, `stop`, `restart`, `remove`
- supported flags: `--profile`, `--port`, `--backend`, `--anyllm-provider`, `--region`, `--mode`, `--memory`, `--no-telemetry`, `--image`
- not supported: `persistent-service`, `persistent-task`, or provider/user/system mutation flags such as `--scope`, `--providers`, and `--target`

Those broader lifecycle and config-mutation flows still belong to the Python-native `preflight install ...` command.

Persistent Docker deployments launched by the wrapper also tag the proxy process with deployment metadata, so `/health` reports the active `profile`, `preset`, `runtime`, `supervisor`, and `scope` the same way the Python install subsystem does.

## Docker Compose support

Use `docker/docker-compose.native.yml` when you want an explicit compose-managed proxy or CLI shell, or when you prefer compose over the native wrapper's `preflight install ...` surface.

### Persistent Docker runtime

The `proxy` service uses `restart: unless-stopped`, so compose can act as the always-on Docker runtime for Preflight:

```bash
export PREFLIGHT_HOST_HOME="$HOME"
export PREFLIGHT_WORKSPACE="$PWD"
docker compose -f docker/docker-compose.native.yml up -d proxy
```

```powershell
$env:PREFLIGHT_HOST_HOME = $HOME
$env:PREFLIGHT_WORKSPACE = (Get-Location).Path
docker compose -f docker/docker-compose.native.yml up -d proxy
```

This is a supported persistent-Docker path when you want the proxy managed explicitly through Compose instead of the installed wrapper.

{% hint style="info" %}
**PREFLIGHT_WORKSPACE vs PREFLIGHT_WORKSPACE_DIR**

These are two different variables — both are set by the compose file, and both are retained for backward compatibility:

- **`PREFLIGHT_WORKSPACE`** (host-side) is the directory the compose file bind-mounts into the container as `/workspace`. It behaves like CWD in a native (non-Docker) run.
- **`PREFLIGHT_WORKSPACE_DIR`** (inside the container) is the canonical Preflight state root from the [filesystem contract](filesystem-contract.md). The compose file sets it to `/tmp/preflight-home/.preflight` so the proxy resolves savings, logs, TOIN, and memory under the bind-mounted `${HOME}/.preflight`.

You do not need to set `PREFLIGHT_WORKSPACE_DIR` manually when using the shipped compose file — it is already in the `environment:` block.
{% endhint %}

### macOS / Linux

```bash
export PREFLIGHT_HOST_HOME="$HOME"
export PREFLIGHT_WORKSPACE="$PWD"
docker compose -f docker/docker-compose.native.yml up proxy
```

### Windows PowerShell

```powershell
$env:PREFLIGHT_HOST_HOME = $HOME
$env:PREFLIGHT_WORKSPACE = (Get-Location).Path
docker compose -f docker/docker-compose.native.yml up proxy
```

You can also run one-off CLI commands through compose:

```bash
docker compose -f docker/docker-compose.native.yml run --rm cli learn
docker compose -f docker/docker-compose.native.yml run --rm cli mcp install
```

## Environment passthrough

The wrapper forwards Preflight and provider environment variables into the container, including common prefixes such as:

- `PREFLIGHT_`
- `ANTHROPIC_`
- `OPENAI_`
- `GEMINI_`
- `AWS_`
- `GOOGLE_` / `GOOGLE_CLOUD_`
- `AZURE_`
- `OTEL_`

That keeps provider auth and runtime config working without maintaining a separate env file for the container.

## Notes

- Docker is the only required Preflight runtime dependency on the host.
- Wrapped tools like Claude Code, Codex CLI, Aider, and Cursor still run on the host when you use `preflight wrap ...`.
- The install scripts are idempotent: rerunning them refreshes the wrapper and image without duplicating shell profile blocks.
- For persistent service and task installs, use the Python-native `preflight install ...` workflow — see [Persistent Installs](persistent-installs.md).
- For Docker-native `preflight install ...`, the wrapper persists its profile manifest under `~/.preflight/deploy/<profile>/`.

## Next steps

* [Quickstart](quickstart.md)
* [Proxy Server](proxy.md)
* [Installation (pip / npm / plain Docker)](installation.md)
