---
description: "Install Preflight as a durable local runtime \u2014 background service, scheduled watchdog, or restartable Docker container \u2014 instead of starting it ad hoc."
---

# Persistent Installs

Preflight can be installed as a durable local runtime instead of only being started ad hoc with `preflight proxy` or `preflight wrap ...`.

Use `preflight deploy` when you want the one-line path: Preflight chooses the best local runtime it can run on the current host, configures detected tools, starts the proxy at `http://127.0.0.1:8787`, and stores the deployment profile for later lifecycle commands.

Use the lower-level Python-native `preflight install` CLI when you need to force a specific service, task, Docker, scope, or provider target. Both surfaces create profiles that `wrap` can reuse or recover instead of starting a second ephemeral proxy.

## Runtime matrix

| Mode | What stays running | Primary entrypoint |
|---|---|---|
| Turnkey Deploy | Docker, scheduled watchdog, or detached runtime selected for this host | `preflight deploy` |
| Persistent Service | Native background service | `preflight install apply --preset persistent-service` |
| Persistent Task | Scheduled watchdog + on-demand runner | `preflight install apply --preset persistent-task` |
| Persistent Docker | Restartable Docker container | `preflight install apply --preset persistent-docker` |
| On-Demand CLI (Python) | Nothing after command exits | `preflight proxy` |
| On-Demand CLI (Docker) | Nothing after container exits | Docker-native wrapper / compose CLI |
| Wrapped (Python) | Proxy lasts for wrapped session | `preflight wrap ...` |
| Wrapped (Docker) | Containerized proxy + host tool session | Docker-native wrapper |

## Quick examples

### Turnkey local deployment

```bash
preflight deploy
preflight install status
```

`deploy` prefers the most capable restartable path it can prove is available. On NVIDIA workstations with Docker GPU support, such as an RTX 4090 host with the NVIDIA container runtime installed, it uses Docker GPU passthrough. Otherwise it prefers plain Docker, then the native scheduled watchdog for the host when available (`launchd`, Task Scheduler, or cron). If no supported supervisor is present, it still starts a managed detached Python runtime instead of failing on missing platform services.

### Persistent service on the local machine

```bash
preflight install apply --preset persistent-service --providers auto
preflight install status
```

This installs a background service on the current machine, applies persistent tool wiring, and keeps the proxy healthy on port `8787`.

### Persistent watchdog task

```bash
preflight install apply --preset persistent-task --providers manual --target claude --target codex
```

This installs a scheduled recovery path instead of a traditional always-running service.

### Windows happy path: auto-start and warm-join

```powershell
preflight install apply --preset persistent-task --providers manual --target claude --target codex
preflight install status
```

1. **Auto-start.** Apply registers hidden Task Scheduler tasks `preflight-<profile>-startup` (at boot) and `preflight-<profile>-health` (every 5 minutes). Whichever fires first starts the proxy, so it is already up when your first agent launches. If Windows rejects the logged-off (S4U) registration for a non-elevated account, Preflight automatically falls back to a session-scoped health task that runs every 5 minutes while you are logged on and prints a warning. No admin prompt or manual step is required.
2. **Warm-join.** Every later agent joins the running proxy instead of starting another one. `preflight wrap claude|codex|copilot ...` checks for a matching persistent deployment on the requested port, reuses it when healthy, and serializes startup per port so concurrent launches never start duplicate proxies. For task-based deployments, `wrap` does not itself restart a stopped proxy (it warns that the deployment cannot be auto-recovered); the startup and health tasks attempt recovery on their next eligible trigger (the health task is scheduled every 5 minutes). Point agents at the persistent port and let your launcher run `preflight install agent ensure --profile <profile>` first if you need the proxy guaranteed up at launch.
3. **Verify.** `preflight install status` should report `Status: running` and `Healthy: yes`, and `curl http://127.0.0.1:<port>/health` should return JSON with `"status": "healthy"` and `"ready": true`. Launch each agent and confirm it appears in the proxy log (`client=claude`, `client=codex`, ...).

After the one-time apply, no further user interaction is needed.

### Persistent Docker

```bash
preflight install apply --preset persistent-docker --scope user --providers auto
```

This uses Docker's restart policy instead of an OS supervisor.

If you are using the Docker-native host wrapper instead of a Python install, you can use `preflight install apply|status|start|stop|restart|remove` for the `persistent-docker` preset directly from the installed wrapper. Service/task installs and provider/user/system mutation flows still belong to the Python-native CLI.

### Rootless Podman file ownership

For the Python-native `persistent-docker` preset, if `docker` is a Podman wrapper
script rather than a symlink, set `PREFLIGHT_CONTAINER_RUNTIME=podman` in the
installer/runtime environment so it selects the Podman path.

On Linux the Podman command combines `--userns=keep-id` with an
explicit `--user` using the invoking user's UID and GID. Both are needed on
Podman versions that honor the image's `USER root` even with `keep-id`: the
namespace preserves the host mapping, and the process user keeps newly created
files owned by the host user. The configured image is not changed.

Restart the deployment with the updated installer to use these flags. This
prevents new ownership mismatches; it does not repair files created by an older
container. Inspect and restore ownership of affected files separately before
restarting if the host user can no longer read them.

## Command surface

```text
preflight install apply
preflight install status
preflight install start
preflight install stop
preflight install restart
preflight install remove
```

`apply` creates or updates a named deployment profile, stores its manifest under `~/.preflight/deploy/<profile>/manifest.json`, applies reversible configuration changes, and starts the selected runtime.

`status` distinguishes the default backend from the Anthropic and OpenAI protocol targets. When the health response includes a target's configuration, that target is shown as `configured` or `default`. If configuration is unavailable or omits a target, that target is shown as `unknown`; this does not mean it is unset. For example, a Docker bridge peer may not pass the loopback health-config gate. Target URLs and credentials are not printed. An OpenAI-compatible deployment can therefore have `Default backend: anthropic` and `OpenAI target: configured` at the same time.

## Presets and runtime kinds

### Presets

- `persistent-service` → native service supervisor
- `persistent-task` → scheduled watchdog / recovery supervisor
- `persistent-docker` → Docker restart policy with no extra OS supervisor

### Runtime kinds

- `--runtime python` runs `preflight proxy` directly
- `--runtime docker` runs Preflight inside Docker while keeping the deployment managed locally

For `persistent-docker`, the runtime is always Docker.

## Configuration scopes

| Scope | What changes |
|---|---|
| `provider` | Tool-specific config surfaces where Preflight can make a precise reversible edit |
| `user` | User-level shell or environment surfaces |
| `system` | Machine-wide shell or environment surfaces |

### Provider scope today

Provider scope is intentionally conservative. The current direct adapters are:

- Claude Code → `~/.claude/settings.json` `env`
- Codex → managed block in `~/.codex/config.toml`
- OpenClaw → existing `wrap openclaw` / `unwrap openclaw` flow
- OpenCode → managed block in `~/.config/opencode/opencode.json`

For OpenCode provider scope, reapplying the deployment, restarting it, or
recovering a stopped proxy removes and reinjects only the managed `preflight`
provider. Later edits to themes, other providers, and MCP configuration stay
intact. JSONC input may contain comments and trailing commas.
Active configuration is serialized as JSON; original formatting and comments
are preserved in the snapshot. The original `<config filename>.preflight-backup`
is kept across these transitions for both `.json` and `.jsonc` configurations.
Final `preflight install remove` restores that original snapshot and deletes the
backup, including after a stop and manifest reload.

Existing JSONC snapshots using the older `<name>.json.preflight-backup` filename
are migrated only when the canonical backup is absent. When a sibling `.json`
config or a canonical snapshot already exists, Preflight preserves the ambiguous
legacy backup in place and creates a `<name>.json.preflight-backup.jsonc-migration-blocked`
marker. This marker survives removal and prevents later installs from claiming
the legacy backup, even after the conflicting config or snapshot disappears.
The legacy bytes remain available for manual recovery; copy them to the intended
config only after inspecting them. Keep the marker to prevent automatic migration.
If the marker cannot be created, the operation fails before changing the config
or consuming its canonical snapshot.

Backup ownership follows the config path recorded in the deployment, not a
later `OPENCODE_CONFIG` value. A successful replacement restores snapshots for
retired config paths and transfers any pending restoration to the new manifest.
If restoration fails, the replacement remains active; resolve the filesystem
error and retry `preflight install apply` to complete it.

Failed replacement cleanup consumes snapshots newly created by that attempt,
but preserves snapshots owned by the previous deployment for recovery.

For Copilot, Aider, Cursor, and broader env-driven setups, prefer `--scope user` or `--scope system`.

## Provider selection

| Option | Meaning |
|---|---|
| `--providers auto` | Detect supported tools on the host and configure the best available defaults |
| `--providers all` | Configure all known targets |
| `--providers manual --target ...` | Configure only the named tools |

Examples:

```bash
preflight install apply --providers auto
preflight install apply --providers all --scope user
preflight install apply --providers manual --target claude --target copilot
```

## Health and wrap behavior

Persistent deployments publish the same `readyz` and `health` endpoints as ad hoc proxy runs.

`/health` also exposes deployment metadata when the proxy was launched through the install subsystem:

```json
{
  "deployment": {
    "profile": "default",
    "preset": "persistent-service",
    "runtime": "python",
    "supervisor": "service",
    "scope": "user"
  }
}
```

The Python-native `preflight wrap ...` flow checks for a matching persistent deployment on the requested port before it starts a new ephemeral proxy. If an installed deployment exists but is stopped or unhealthy, it attempts to recover it first.

The Docker-native host wrapper does **not** yet reuse or recover persistent profiles automatically; it still starts a fresh proxy container unless you opt into `--no-proxy`.

## Claude Code VSCode extension caveat

Persistent Claude deployments default to `ENABLE_TOOL_SEARCH=true` because the
standalone Claude CLI benefits from deferred tool schemas.

Anthropic's VSCode extension currently does not render those deferred-tool content
blocks correctly through Preflight and can show `unsupported content type` in the
webview. If your persistent install targets Claude Code inside VSCode, edit
`~/.preflight/deploy/<profile>/manifest.json`, set
`tool_envs.claude.ENABLE_TOOL_SEARCH` to `"false"`, then restart the deployment.

Keep `ENABLE_TOOL_SEARCH=true` for the standalone `claude` CLI unless you hit the
same renderer limitation there.

## Docker-native relationship

The Docker-native host wrapper and the Python install CLI solve different layers of the runtime story:

- [Docker-Native Install](docker-install.md) → containerized on-demand CLI, wrapped host-tool flows, and Docker-native `persistent-docker` lifecycle commands
- `preflight install ...` → full persistent service, task, and Docker lifecycle management, including provider/user/system mutation

For a no-Python persistent Docker workflow, use the compose-managed proxy path from `docker/docker-compose.native.yml`:

```bash
export PREFLIGHT_HOST_HOME="$HOME"
export PREFLIGHT_WORKSPACE="$PWD"
docker compose -f docker/docker-compose.native.yml up -d proxy
```

That keeps `localhost:8787` stable and restarts the proxy automatically.

{% hint style="info" %}
**PREFLIGHT_WORKSPACE vs PREFLIGHT_WORKSPACE_DIR**

`PREFLIGHT_WORKSPACE` (the host-side bind-mount source used by the compose file) is **not** the same variable as `PREFLIGHT_WORKSPACE_DIR` (the canonical Preflight state root inside the container). Both are retained; the compose file sets the latter automatically. See [Filesystem Contract](filesystem-contract.md) for the full bucket model.
{% endhint %}

## Related guides

* [Docker-Native Install](docker-install.md)
* [Proxy Server](proxy.md)
* [Filesystem Contract](filesystem-contract.md)
* [Configuration](configuration.md)
