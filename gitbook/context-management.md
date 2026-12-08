---
description: "Automatic live-zone-only context management that compresses the newest content blocks while preserving the provider cache hot zone."
---

# Context Management

Context management is now handled automatically inside the pipeline (live-zone-only compression). Preflight **never drops messages** from the conversation history and does not do position-based or score-based context management.

## How It Works

Preflight compresses only the **newest content blocks** — the latest user message and the latest tool result / tool output. Compression is type-aware and reversible via [CCR](ccr.md), so the LLM can retrieve the original content on demand.

The **cache hot zone** — the system prompt, tool definitions, and older turns — is never mutated. Leaving the prefix untouched preserves provider prompt caching, so cache hit rates stay stable across turns.

```
Conversation with a large latest tool result
  -> Identify the live zone (newest user message + latest tool output)
  -> Compress the live zone type-aware, cache original in CCR (hash=def456)
  -> Insert marker: "compressed, retrieve: def456"
  -> Older turns, tools, and system prompt are forwarded byte-for-byte
```

## Protection rules

Preflight enforces several protections to ensure model output quality:

### Output buffer reservation

A configurable number of tokens is reserved for the model's response. The context budget is calculated as:

```
context_budget = model_context_limit - output_buffer_tokens
```

This prevents the input from consuming the entire context window and leaving no room for the model to respond.

### System message protection

System messages are never dropped. They contain critical instructions, persona definitions, and tool descriptions that the model needs throughout the conversation.

### Turn protection

The last N messages are always preserved, ensuring the model has immediate conversational context. The one-function `compress()` API exposes this as `CompressConfig.protect_recent`, which defaults to `4` messages -- see `preflight/compress.py`. It guards recent **code** only: tool payloads detected as JSON, logs or text are not shielded by it. File reads are held back by read protection instead, which protects by default and releases only confidently non-code data (JSON, CSV/tabular, build/test logs, git diffs, HTML, search output) -- see `_read_output_should_be_protected`.

## Configuration

Context management is now automatic. Use per-request overrides to control behavior:

{% tabs %}
{% tab title="TypeScript" %}
```ts
import { compress } from "preflight-context";

const result = await compress(messages, {
  model: "gpt-4o",
  tokenBudget: 32000,
});

console.log(`Compressed: ${result.tokensBefore} -> ${result.tokensAfter}`);
```
{% endtab %}
{% tab title="Python" %}
```python
from preflight import PreflightClient, OpenAIProvider
from openai import OpenAI

client = PreflightClient(
    original_client=OpenAI(),
    provider=OpenAIProvider(),
    default_mode="optimize",
)

# Per-request overrides
response = client.chat.completions.create(
    model="gpt-4o",
    messages=messages,
    preflight_output_buffer_tokens=8000,  # More room for long responses
)
```

`PreflightClient.chat.completions.create()` also accepts a `preflight_keep_turns`
parameter, but as of this package version it is accepted and threaded through
the wrapper methods without being forwarded into the transform pipeline (see
`preflight/client.py` -- `TransformPipeline.apply()`'s accepted kwargs, listed
in its docstring, don't include a turns/keep-turns option). Passing it does
not raise an error, but it currently has no effect; use `compress()`'s
`protect_recent` (see [Turn protection](#turn-protection) above) if you need
this control today.
{% endtab %}
{% endtabs %}

> **Note:** The `IntelligentContextConfig`, `ScoringWeights`, and `RollingWindowConfig` classes are no longer part of Preflight. Context management is now handled automatically inside the pipeline (live-zone-only compression).
