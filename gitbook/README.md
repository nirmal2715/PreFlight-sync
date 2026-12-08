---
description: "Preflight (preflight-context) compresses tool outputs, logs, JSON, RAG results and chat history before each LLM call, to reduce input tokens and token cost and fit a context window. Python library (no API key), proxy and MCP server. Same answers, fewer tokens."
---

# Introduction

Preflight compresses everything your AI agent reads -- tool outputs, database results, file reads, RAG retrievals, API responses -- before it reaches the LLM. The model sees less noise, responds faster, and costs less.

## Quick preview

{% tabs %}
{% tab title="TypeScript" %}
```ts
import { compress } from 'preflight-context';

const messages = [
  { role: 'user' as const, content: 'Analyze these results' },
];

const result = await compress(messages, { model: 'gpt-4o' });
// compressionRatio is tokensAfter / tokensBefore, so savings is 1 - ratio.
console.log(`Saved ${result.tokensSaved} tokens (${((1 - result.compressionRatio) * 100).toFixed(0)}%)`);
```
{% endtab %}
{% tab title="Python" %}
```python
from preflight import compress
from openai import OpenAI

messages = [{"role": "user", "content": "Analyze these results"}]

result = compress(messages, model="gpt-4o")

client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=result.messages,
)
print(f"Saved {result.tokens_saved} tokens ({result.compression_ratio:.0%})")
```
{% endtab %}
{% endtabs %}

## What gets compressed

| Content type | What happens | Typical savings |
|---|---|---|
| JSON arrays (tool outputs) | Statistical analysis keeps errors, anomalies, boundaries | varies with array size and redundancy |
| Source code | AST-aware compression preserves signatures, collapses bodies | opt-in; disabled by default |
| Build/test logs | Keeps failures and errors, drops passing noise | varies with log verbosity |
| Search results | Ranks by relevance, keeps top matches | varies with result set size |
| Plain text | ModernBERT token classification removes redundancy | varies with redundancy |
| Git diffs | Preserves change hunks, drops unchanged context | varies with diff size |
| Images | ML router selects optimal resize/quality tradeoff | varies with image content |

Savings depend heavily on how repetitive the content is -- see
[Benchmarks](benchmarks.md) and the reproducible scenario table below for
measured numbers on real workloads.

## Where Preflight fits

```
Your Agent / App
    |
    |  tool outputs, logs, DB reads, RAG results, file reads, API responses
    v
 Preflight  <-- proxy, Python library, TS SDK, or framework integration
    |
    v
 LLM Provider  (OpenAI, Anthropic, Google, Bedrock, 100+ via LiteLLM)
```

Preflight works as a **transparent proxy** (zero code changes), a **Python function** (`compress()`), a **TypeScript function** (`compress()`), or a **framework integration** (LangChain, Agno, Strands, LiteLLM, Vercel AI SDK, MCP).

## Real-world results

Preflight is built for the scenario that matters most in agent workflows: a
single critical error or fact buried inside a large, mostly-routine tool
output. SmartCrusher preserves error items, anomalies (values outside normal
statistical range), and first/last boundaries by construction -- not by
keyword matching, but by statistical analysis of field variance -- so the
signal survives even when the surrounding noise is compressed away
aggressively.

Measured on local, seeded test data built from real MCP server output
formats, run through the default `compress()` configuration
(`protect_recent=4`). These are not production telemetry, and they are
reproducible:

| Scenario | Before | After | Savings |
|---|---|---|---|
| Code search (100 results) | 17,199 | 13,597 | **21%** |
| SRE incident debugging | 55,957 | 24,340 | **57%** |
| Codebase exploration | 58,801 | 33,895 | **42%** |
| GitHub issue triage | 46,067 | 32,429 | **30%** |

```bash
uv run python benchmarks/index_proof_table.py --seed 20260902
```

Token counts are from the `gpt-5.6` tokenizer. The corpus is generated, so the
exact before/after counts move slightly with the seed; the savings hold across
seeds (Code search 21%, SRE 56--57%, triage 29--30%, exploration 41--50% over
five seeds). Savings depend on how repetitive your tool output is, so treat
these as a shape, not a promise.

See [Benchmarks](benchmarks.md) for the wider suite.

## Key Features

* [**Lossless Compression (CCR)**](ccr.md) — Compresses aggressively, stores originals, gives the LLM a tool to retrieve full details. Nothing is thrown away.
* [**Smart Content Detection**](how-compression-works.md) — Auto-detects JSON, code, logs, text, diffs, HTML. Routes each to the best compressor. Zero configuration needed.
* [**Cache Optimization**](cache-optimization.md)
* [**Image Compression**](image-compression.md) — 40-90% token reduction via trained ML router. Automatically selects resize/quality tradeoff per image.
* [**Persistent Memory**](memory.md) — Hierarchical memory (user/session/agent/turn) with SQLite + HNSW backends. Survives across conversations.
* [**Failure Learning**](failure-learning.md) — Reads past sessions, finds failed tool calls, correlates with what succeeded, writes learnings to CLAUDE.md.
* [**Multi-Agent Context**](shared-context.md) — Compress what moves between agents. Any framework.
* [**Metrics & Observability**](metrics.md) — Prometheus endpoint, per-request logging, cost tracking, budget limits, pipeline timing breakdowns.

## Framework Integrations

* [**LangChain**](langchain.md) — Wrap any chat model. Supports memory, retrievers, tools, streaming, async.
* [**Agno**](agno.md) — Full agent framework integration with observability hooks.
* [**Strands**](strands.md) — Model wrapping + tool output hook provider for Strands Agents.
* [**MCP Tools**](mcp.md) — Three tools for Claude Code, Cursor, or any MCP client: preflight_compress, preflight_retrieve, preflight_stats.
* [**TypeScript SDK**](vercel-ai-sdk.md) — compress(), Vercel AI SDK middleware, OpenAI and Anthropic client wrappers.
* [**Vercel AI SDK**](vercel-ai-sdk.md) — One-liner withPreflight() or preflightMiddleware() for any Vercel AI SDK model.

## Nothing is lost

Compressed content goes into the CCR store (Compress-Cache-Retrieve). The LLM gets a `preflight_retrieve` tool and can fetch full originals when it needs more detail. Compression is aggressive but reversible.

## Next steps

* [Quickstart](quickstart.md)
* [Installation](installation.md)
* [Proxy Server](proxy.md)
* [Vercel AI SDK](vercel-ai-sdk.md)
* [LangChain](langchain.md)
* [How Compression Works](how-compression-works.md)
