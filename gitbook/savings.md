---
description: "Durable, over-time compression savings \u2014 cost avoided plus Today / Last 7 days / Last 30 days and per-model / per-client breakdowns via `preflight savings`."
---

# Savings Tracking

`preflight savings` shows how much Preflight has saved you over time — cost avoided, token counts, and breakdowns by model and client. Unlike `preflight_stats` (a single in-memory session snapshot), it reads a **durable ledger** that survives proxy and agent restarts.

## Usage

```bash
preflight savings            # human-readable summary
preflight savings --json     # machine-readable report
preflight savings --days 7   # restrict the lookback window (1-30, default 30)
preflight savings --reset    # delete the ledger and start fresh
```

### Example

```text
Today       ███████████░░░░░  67.9%  saved 19,000 / 28,000 tokens  $0.0850
Last 7 days ███████████░░░░░  67.1%  saved 47,000 / 70,000 tokens  $0.2250
Last 30 days ██████████░░░░░░  65.0%  saved 78,000 / 120,000 tokens  $0.2680

Cost avoided per model:
  claude-opus-4-8          $0.1750
  gpt-5.5                  $0.0350
  unknown                  $0.0330
  claude-haiku-4-5         $0.0250

Savings by client:
  claude-code              4 calls · 60,000 tokens saved
  codex                    2 calls · 18,000 tokens saved
```

## How it works

Every compression appends one line to an **append-only, file-locked event ledger** at `~/.preflight/savings_events.jsonl`, and `preflight savings` aggregates it on read. This design is:

- **Durable** — the ledger is on disk, so totals survive proxy and agent restarts.
- **Accurate under concurrency** — Preflight's MCP server runs as multiple processes (the main agent plus each subagent), and the proxy is a separate process. An append-only, locked log lets every writer contribute without the lost-update races a single shared mutable file would suffer.
- **Self-pruning** — events older than the retention window (30 days, which is also the hard maximum for `--days`) are dropped on read, and the file is compacted once it grows large.

Both compression paths feed the same ledger:

- **MCP tool** — each `preflight_compress` call records its client (the MCP client name) and tokens saved.
- **Proxy** — each request records its real upstream model, so cost is priced accurately.

### Cost basis

Cost avoided is the dollar value of the saved **input** tokens. Preflight uses [litellm](litellm.md) list pricing where the model is known (proxy traffic). MCP-tool compressions don't know the agent's upstream model, so they record `model="unknown"` and fall back to a blended per-token rate rather than reporting `$0`.

## Configuration

| Variable | Purpose |
| --- | --- |
| `PREFLIGHT_SAVINGS_EVENTS_PATH` | Override the ledger location (default `~/.preflight/savings_events.jsonl`). |
| `PREFLIGHT_MCP_CLIENT` | Override the client label recorded by the MCP tool path. |
| `PREFLIGHT_MCP_MODEL` | Optional model hint so MCP-tool compressions price against a known model instead of the blended fallback. |

{% hint style="info" %}
  `preflight savings` is distinct from `preflight_stats` (a per-session, in-memory snapshot) and from the proxy's live `/stats` endpoint (backed by `proxy_savings.json`). The savings ledger is the durable, cross-process source of truth.
{% endhint %}
