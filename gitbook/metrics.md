---
description: "Monitor compression performance, cost savings, and system health with Preflight's built-in metrics, Prometheus endpoint, and SDK APIs."
---

# Metrics & Monitoring

Preflight provides comprehensive metrics for monitoring compression performance, cost savings, and system health through both the proxy server and the SDK.

## Proxy Endpoints

### Stats Endpoint

```bash
curl http://localhost:8787/stats
```

```json
{
  "persistent_savings": {
    "lifetime": {
      "tokens_saved": 12500,
      "compression_savings_usd": 0.04
    }
  },
  "requests": {
    "total": 42,
    "cached": 5,
    "rate_limited": 0,
    "rate_limited_by_source": { "preflight": 0, "upstream": 0 },
    "failed": 0,
    "failed_by_provider": {}
  },
  "tokens": {
    "input": 50000,
    "output": 8000,
    "saved": 12500,
    "savings_percent": 25.0
  },
  "cost": {
    "total_cost_usd": 0.15,
    "total_savings_usd": 0.04
  },
  "cache": {
    "entries": 10,
    "total_hits": 5
  }
}
```

`requests.total` is the **completed**-request count, not total traffic: a request that
ended in a 4xx, 5xx or 429 is counted under `requests.failed` or `requests.rate_limited`
instead and never reaches `total`. `rate_limited_by_source` splits 429s into
`preflight` (Preflight's own rate limiter refused the request) and `upstream` (the provider
refused it) — different problems, different fixes. `failed_by_provider` attributes failures
to the upstream that produced them. The unlabelled `rate_limited` / `failed` totals are
unchanged.

Persistent savings are stored at `~/.preflight/proxy_savings.json` and survive proxy restarts. Override the path with `PREFLIGHT_SAVINGS_PATH`.

### Historical Savings

```bash
curl http://localhost:8787/stats-history
```

Returns durable compression history with hourly, daily, weekly, and monthly rollups. Supports CSV export:

```bash
curl "http://localhost:8787/stats-history?format=csv&series=daily"
curl "http://localhost:8787/stats-history?format=csv&series=monthly"
```

### Prometheus Metrics

```bash
curl http://localhost:8787/metrics
```

```
# HELP preflight_requests_total Total requests processed
preflight_requests_total 1234

# HELP preflight_tokens_saved_total Total tokens saved
preflight_tokens_saved_total 5678900

# HELP preflight_persistent_savings_tokens_saved_total Durable lifetime input tokens saved by proxy compression
preflight_persistent_savings_tokens_saved_total 5678900

# HELP preflight_latency_ms_sum Sum of request latency in milliseconds
preflight_latency_ms_sum 152300
# HELP preflight_latency_ms_count Count of latency samples
preflight_latency_ms_count 1234

# HELP preflight_provider_cache_hit_requests_total Requests that read from the provider's prompt cache
preflight_provider_cache_hit_requests_total{provider="anthropic"} 456

# HELP preflight_requests_failed_total Requests that failed upstream (4xx and 5xx, excluding 429), by provider
preflight_requests_failed_total{provider="anthropic"} 3

# HELP preflight_requests_rate_limited_total Requests rejected with 429, by who rejected them (preflight=our own limiter, upstream=the provider)
preflight_requests_rate_limited_total{source="preflight"} 0
preflight_requests_rate_limited_total{source="upstream"} 12
```

{% hint style="warning" %}
**requests_total is completed requests, not all traffic**

`preflight_requests_total` counts requests that **completed**. A request that ended in a 4xx,
5xx or 429 lands in `preflight_requests_failed_total` / `preflight_requests_rate_limited_total`
and is not in `requests_total` — so a failure rate must add `failed` back into its own
denominator. `preflight_inbound_requests_total` is the all-traffic counter.

`preflight_requests_failed_total` gained a `provider` label and
`preflight_requests_rate_limited_total` a `source` label, so unaggregated queries on them now
return several series. `sum without (provider) (...)` and `sum without (source) (...)`
reproduce the previous single-series behaviour.
{% endhint %}

{% hint style="warning" %}
**No percentile buckets on /metrics**

There are no Prometheus histogram buckets for compression ratio or latency — build percentiles or averages from `_sum` / `_count` pairs (`preflight_latency_ms_sum`, `preflight_latency_ms_count`, and so on), or use the `preflight perf` CLI for real p95/p99.
{% endhint %}

### OpenTelemetry (OTLP) Export

The proxy can also push its counters to any OTLP/HTTP endpoint. Install the extra and set four variables:

```bash
pip install ".[proxy,otel]"
```

```bash
PREFLIGHT_OTEL_METRICS_ENABLED=1
PREFLIGHT_OTEL_METRICS_ENDPOINT=http://127.0.0.1:4318/v1/metrics
PREFLIGHT_OTEL_SERVICE_NAME=preflight-proxy
PREFLIGHT_OTEL_RESOURCE_ATTRIBUTES=deployment.environment=prod
```

| Variable | Default | Purpose |
| --- | --- | --- |
| `PREFLIGHT_OTEL_METRICS_ENABLED` | `0` | Enable Preflight-managed OTLP metric export |
| `PREFLIGHT_OTEL_METRICS_EXPORTER` | `otlp_http` | `otlp_http` or `console` (local debugging) |
| `PREFLIGHT_OTEL_METRICS_ENDPOINT` | unset | Full OTLP metrics URL — Preflight does **not** append `/v1/metrics` for you |
| `PREFLIGHT_OTEL_METRICS_HEADERS` | unset | Comma-separated `key=value` auth headers |
| `PREFLIGHT_OTEL_METRICS_EXPORT_INTERVAL_MS` | `10000` | Export interval |
| `PREFLIGHT_OTEL_SERVICE_NAME` | `preflight-proxy` | OTEL `service.name` |
| `PREFLIGHT_OTEL_RESOURCE_ATTRIBUTES` | unset | Comma-separated resource attributes |

Exported counters include `preflight.proxy.requests`, `preflight.proxy.tokens.input`, and
`preflight.proxy.tokens.output`. `preflight.proxy.tokens.saved` is the all-layer total:
message/compression savings plus tool-schema deferral savings. The component counter
`preflight.proxy.tokens.tool_schema_saved` exposes the deferral portion separately;
`preflight.compression.tokens.saved` remains the compression-pipeline component.

Confirm the exporter is live with `curl -s http://localhost:8787/stats | jq .otel`.

If your application already configures a global OTEL meter provider, leave `PREFLIGHT_OTEL_*` unset — Preflight records into the ambient provider automatically.

### Dynatrace

Point the exporter at your environment's OTLP API and add the API token as a header. The token needs the `metrics.ingest` scope.

```bash
PREFLIGHT_OTEL_METRICS_ENABLED=1
PREFLIGHT_OTEL_METRICS_ENDPOINT="https://<env-id>.live.dynatrace.com/api/v2/otlp/v1/metrics"
PREFLIGHT_OTEL_METRICS_HEADERS="Authorization=Api-Token dt0c01.XXXX"
OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=DELTA
PREFLIGHT_OTEL_SERVICE_NAME=preflight-proxy
```

{% hint style="warning" %}
**Delta temporality is not optional**

`OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE=DELTA` is required. Dynatrace [only ingests delta counters](https://docs.dynatrace.com/docs/ingest-from/opentelemetry/getting-started/metrics/limitations) and rejects cumulative ones with `UNSUPPORTED_METRIC_TYPE_MONOTONIC_CUMULATIVE_SUM`, while the OTEL SDK default is cumulative. Without this line, every Preflight metric is dropped at ingest and the proxy logs no error.
{% endhint %}

Restart the proxy, then search the Dynatrace metric explorer for `preflight.proxy.tokens.saved` — data appears within ~30s.

For an ActiveGate deployment, swap the base URL for `https://<activegate>:9999/e/<env-id>/api/v2/otlp/v1/metrics`. If you already run an OpenTelemetry Collector, send Preflight to it instead and add the `cumulativetodelta` processor — then the temporality variable is unnecessary and the collector holds the token.

Trace export is separate: Preflight's self-configured tracing targets Langfuse only. To land its spans in Dynatrace, leave `PREFLIGHT_LANGFUSE_*` unset and run the proxy under `opentelemetry-instrument` with the standard `OTEL_EXPORTER_OTLP_ENDPOINT` / `OTEL_EXPORTER_OTLP_HEADERS` / `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` variables; Preflight records into the ambient tracer provider.

### Health Check

```bash
curl http://localhost:8787/health
```

```json
{
  "status": "healthy",
  "version": "0.37.0",
  "uptime_seconds": 3600
}
```

## SDK Metrics

{% tabs %}
{% tab title="TypeScript" %}

### Proxy Stats

The TypeScript SDK queries the proxy for stats:

```ts
import { PreflightClient } from 'preflight-context';

const client = new PreflightClient();

// Get proxy stats
const stats = await client.proxyStats();
console.log(`Tokens saved: ${stats.tokens.saved}`);
console.log(`Savings: ${stats.tokens.savingsPercent}%`);
```

### Compression Result Metrics

Every `compress()` call returns metrics:

```ts
import { compress } from 'preflight-context';

const result = await compress(messages, { model: 'gpt-4o' });
console.log(`Tokens: ${result.tokensBefore} -> ${result.tokensAfter}`);
console.log(`Saved: ${result.tokensSaved} (${(result.compressionRatio * 100).toFixed(1)}%)`);
console.log(`Transforms: ${result.transformsApplied.join(', ')}`);
```

{% endtab %}
{% tab title="Python" %}

### Session Stats

Quick stats for the current session (no database query):

```python
stats = client.get_stats()
print(f"Mode: {stats['config']['mode']}")
print(f"Tokens saved: {stats['session']['tokens_saved_total']}")
print(f"Requests optimized: {stats['session']['requests_optimized']}")
```

Returns:

```python
{
    "session": {
        "requests_total": 10,
        "requests_optimized": 8,
        "requests_audit": 2,
        "tokens_saved_total": 15000,
        "cache_hits": 3,
    },
    "config": {
        "mode": "optimize",
        "provider": "openai",
        "cache_optimizer": "openai-prefix-stabilizer",
        "semantic_cache": False,
    },
    "transforms": {
        "smart_crusher_enabled": True,
        "cache_aligner_enabled": True,
    },
}
```

### Historical Metrics

Query stored metrics from the database:

```python
from datetime import datetime, timedelta

metrics = client.get_metrics(
    start_time=datetime.utcnow() - timedelta(hours=1),
    limit=100,
)

for m in metrics:
    print(f"{m.timestamp}: {m.tokens_input_before} -> {m.tokens_input_after}")
```

### Summary Statistics

Aggregate statistics across all stored metrics:

```python
summary = client.get_summary()
print(f"Total requests: {summary['total_requests']}")
print(f"Total tokens saved: {summary['total_tokens_saved']}")
print(f"Avg tokens saved per request: {summary['avg_tokens_saved']:.0f}")
```

{% endtab %}
{% endtabs %}

## Logging

{% tabs %}
{% tab title="Python" %}
```python
import logging

# INFO level shows compression summaries
logging.basicConfig(level=logging.INFO)

# DEBUG level shows detailed transform decisions
logging.basicConfig(level=logging.DEBUG)
```

Example output:

```
INFO:preflight.transforms.pipeline:Pipeline complete: 45000 -> 4500 tokens (saved 40500, 90.0% reduction)
INFO:preflight.transforms.smart_crusher:SmartCrusher applied top_n strategy: kept 15 of 1000 items
DEBUG:preflight.transforms.smart_crusher:Kept items: [0,1,2,42,77,97,98,99] (errors at 42, warnings at 77)
```
{% endtab %}
{% tab title="Proxy" %}
```bash
# Log to file
preflight proxy --log-file preflight.jsonl

# Increase verbosity (no --log-level flag; use the env var)
PREFLIGHT_LOG_LEVEL=debug preflight proxy
```
{% endtab %}
{% endtabs %}

## Cost Tracking

### Budget Alerts

Set a budget limit in the proxy:

```bash
preflight proxy --budget 10.00
```

When the budget is exceeded, requests return a budget exceeded error, the `/stats` endpoint shows budget status, and logs indicate the budget state.

### Measured vs Estimated Spend

Every cost record carries a *basis* — where its input-token count came from. When a provider response includes a usage breakdown, the basis is `measured`. When it doesn't, Preflight substitutes its own `tokens_sent` count so input cost isn't dropped from the budget, and the record's basis is `estimated`. Preflight logs one warning per model the first time this happens.

`/stats` keeps the two separable under `cost.budget_basis`:

```json
{
  "cost": {
    "budget_limit_usd": 10.0,
    "budget_period": "daily",
    "budget_estimated_basis": "count",
    "budget_basis": {
      "total_usd": 3.1400,
      "measured_usd": 2.9000,
      "estimated_usd": 0.2400,
      "estimated_pct": 7.6,
      "records": 412,
      "estimated_records": 31
    }
  }
}
```

An estimate can drift in either direction, so you choose what it does to the hard limit:

```bash
preflight proxy --budget 10.00 --budget-estimated-basis count   # default
```

| Value | Effect |
|-------|--------|
| `count` | Estimated spend consumes the budget like measured spend. The default; matches historical behavior. |
| `ignore` | Estimated spend is still booked and reported, but only provider-reported spend consumes the budget. |
| `block` | Refuse requests once the period holds any estimated spend, rather than enforcing a hard limit against a guess. |

Env: `PREFLIGHT_BUDGET_ESTIMATED_BASIS`. `preflight doctor` reports the estimated share alongside the budget check.

## Key Metrics to Monitor

| Metric | What It Tells You | Target |
|--------|-------------------|--------|
| `preflight_tokens_saved_total` | Runtime tokens saved since this proxy process started | Higher is better |
| `preflight_persistent_savings_tokens_saved_total` | Durable lifetime tokens saved from `/stats.persistent_savings` | Higher is better |
| `preflight_overhead_ms_sum` / `preflight_overhead_ms_count` | Mean latency Preflight itself adds (there are no percentile buckets — see the callout above) | Low is better |
| `preflight_provider_cache_hit_requests_total` / `preflight_provider_cache_requests_total` | Cache effectiveness, by provider | >20% is good |
| `preflight_requests_failed_total{provider}` | Reliability — upstream **4xx and 5xx** (429s are counted separately), attributed to the provider that failed | 0 |
| `preflight_requests_rate_limited_total{source}` | Throttling — `source="preflight"` is Preflight's own rate limiter, `source="upstream"` is the provider's | 0 |

## Grafana Dashboard

A dashboard template ships in
[`examples/grafana/preflight-dashboard.json`](https://github.com/harisssikram/PreFlight/blob/main/examples/grafana/preflight-dashboard.json).
Its metric names match `/metrics`, but every panel query filters on a `pool` label
(e.g. `preflight_tokens_saved_total{pool=~"..."}`) that no metric in
`preflight/proxy/prometheus_metrics.py` actually emits, so the panel dropdowns come up
empty on import. Edit the queries to drop the `pool=~"..."` filter, or use the ad-hoc
queries below instead.

Example ad-hoc queries against the same metric family:

| Panel | PromQL |
|-------|--------|
| Runtime Tokens Saved | `preflight_tokens_saved_total` |
| Lifetime Tokens Saved | `preflight_persistent_savings_tokens_saved_total` |
| Mean Preflight Overhead | `rate(preflight_overhead_ms_sum[5m]) / rate(preflight_overhead_ms_count[5m])` |
| Cache Hit Rate (by provider) | `sum by (provider) (rate(preflight_provider_cache_hit_requests_total[5m])) / sum by (provider) (rate(preflight_provider_cache_requests_total[5m]))` |
