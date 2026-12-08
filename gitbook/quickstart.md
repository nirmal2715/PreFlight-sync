---
description: "Get Preflight running in 5 minutes. Install, compress, and send to your LLM with fewer tokens."
---

# Quickstart

Run the build commands from the Preflight checkout. The Python build requires Python 3.11+ and the Rust toolchain pinned in `rust-toolchain.toml`.

## 1. Install

{% tabs %}
{% tab title="TypeScript" %}
```bash
npm --prefix sdk/typescript ci
npm --prefix sdk/typescript run build
npm pack ./sdk/typescript
# In your TypeScript application
npm install /path/to/preflight-context-0.45.0.tgz
```
{% endtab %}
{% tab title="Python" %}
```bash
# Python project or virtualenv: enough for compress(), no API key, no model download
pip install .

# CLI, proxy and `preflight wrap` on your machine
uv tool install --python 3.13 ".[all]"
```

`[all]` adds the proxy, the MCP server, the Kompress model and more; `compress()`
needs only the base package.
{% endtab %}
{% endtabs %}

{% hint style="info" %}
**TypeScript SDK requires the proxy**

The TypeScript SDK sends messages to a local Preflight proxy for compression. Start the proxy before using the TS SDK:

```bash
uv tool install --python 3.13 ".[proxy]"
# or, inside a Python project: pip install ".[proxy]"
preflight proxy --port 8787
```

The proxy runs the compression pipeline (Python) and exposes an HTTP API that the TS SDK calls.
{% endhint %}

## 2. Compress messages

{% tabs %}
{% tab title="TypeScript" %}
```ts
import { compress } from 'preflight-context';

const messages = [
  { role: 'system' as const, content: 'You analyze search results.' },
  { role: 'user' as const, content: 'Search for Python tutorials.' },
  {
    role: 'assistant' as const,
    content: null,
    tool_calls: [{
      id: 'call_1',
      type: 'function' as const,
      function: { name: 'search', arguments: '{"q": "python"}' },
    }],
  },
  {
    role: 'tool' as const,
    tool_call_id: 'call_1',
    content: JSON.stringify({
      results: Array.from({ length: 500 }, (_, i) => ({
        title: `Result ${i}`,
        snippet: `Description ${i}`,
        score: 100 - i,
      })),
    }),
  },
  { role: 'user' as const, content: 'What are the top 3 results?' },
];

const result = await compress(messages, {
  model: 'gpt-4o',
  baseUrl: 'http://localhost:8787',
});
```
{% endtab %}
{% tab title="Python" %}
```python
from preflight import compress
import json

messages = [
    {"role": "system", "content": "You analyze search results."},
    {"role": "user", "content": "Search for Python tutorials."},
    {
        "role": "assistant",
        "content": None,
        "tool_calls": [{
            "id": "call_1",
            "type": "function",
            "function": {"name": "search", "arguments": '{"q": "python"}'},
        }],
    },
    {
        "role": "tool",
        "tool_call_id": "call_1",
        "content": json.dumps({
            "results": [
                {"title": f"Result {i}", "snippet": f"Description {i}", "score": 100 - i}
                for i in range(500)
            ]
        }),
    },
    {"role": "user", "content": "What are the top 3 results?"},
]

result = compress(messages, model="gpt-4o")
```
{% endtab %}
{% endtabs %}

{% hint style="info" %}
**No provider key needed to try it**

The Python call runs in-process. `PREFLIGHT_OFFLINE=1` makes it zero-network as
well (no update check, no model or pricing-table downloads):

```bash
PREFLIGHT_OFFLINE=1 python -c "from preflight import compress; log='\n'.join(f'INFO step {i} ok' for i in range(3000))+'\nFATAL disk full'; r=compress([{'role':'user','content':'What failed?'},{'role':'assistant','content':None,'tool_calls':[{'id':'c1','type':'function','function':{'name':'logs','arguments':'{}'}}]},{'role':'tool','tool_call_id':'c1','content':log}], model='gpt-4o'); print(r.tokens_before, '->', r.tokens_after, 'FATAL kept:', 'FATAL' in str(r.messages))"
```

A [FastAPI endpoint](fastapi.md) built on the same call is one page away.
{% endhint %}

## 3. Send to your LLM

Use the compressed messages exactly like the originals:

{% tabs %}
{% tab title="TypeScript" %}
```ts
import OpenAI from 'openai';

const client = new OpenAI();

// result.messages from the previous step
const messages: any[] = [];

const response = await client.chat.completions.create({
  model: 'gpt-4o',
  messages,
});

console.log(response.choices[0].message.content);
```
{% endtab %}
{% tab title="Python" %}
```python
from openai import OpenAI

client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=result.messages,
)

print(response.choices[0].message.content)
```
{% endtab %}
{% endtabs %}

## 4. Check your savings

{% tabs %}
{% tab title="TypeScript" %}
```ts
const result = {
  tokensBefore: 45000,
  tokensAfter: 4500,
  tokensSaved: 40500,
  // compressionRatio is tokensAfter / tokensBefore, so savings is 1 - ratio.
  compressionRatio: 0.1,
  transformsApplied: ['smart_crusher', 'cache_aligner'],
  messages: [],
  ccrHashes: [],
  compressed: true,
};
// ---cut---
console.log(`Tokens before: ${result.tokensBefore}`);
console.log(`Tokens after:  ${result.tokensAfter}`);
console.log(`Tokens saved:  ${result.tokensSaved}`);
console.log(`Compression:   ${((1 - result.compressionRatio) * 100).toFixed(0)}%`);
console.log(`Transforms:    ${result.transformsApplied.join(', ')}`);
```

Example output:

```
Tokens before: 45000
Tokens after:  4500
Tokens saved:  40500
Compression:   90%
Transforms:    smart_crusher, cache_aligner
```
{% endtab %}
{% tab title="Python" %}
```python
print(f"Tokens before: {result.tokens_before}")
print(f"Tokens after:  {result.tokens_after}")
print(f"Tokens saved:  {result.tokens_saved}")
print(f"Compression:   {result.compression_ratio:.0%}")
print(f"Transforms:    {result.transforms_applied}")
```

Example output:

```
Tokens before: 45000
Tokens after:  4500
Tokens saved:  40500
Compression:   90%
Transforms:    ['smart_crusher', 'cache_aligner']
```
{% endtab %}
{% endtabs %}

## Alternative: proxy mode (zero code changes)

{% hint style="info" %}
**Using Claude Code inside VS Code?**

Run `preflight wrap vscode-claude`, reload the VS Code window once, and keep the
wrapper running while you use the official Claude Code extension. See the
[complete VS Code Claude Code guide](vscode-claude-code.md) for verification,
undo steps, custom profiles, and remote development.
{% endhint %}

If you do not want to change any code, run Preflight as a proxy and point your existing client at it:

```bash
# Start the proxy
preflight proxy --port 8787

# Point Claude Code at it
ANTHROPIC_BASE_URL=http://localhost:8787 claude

# Or any OpenAI-compatible client
OPENAI_BASE_URL=http://localhost:8787/v1 your-app
```

All requests flow through Preflight automatically. Check savings at any time:

```bash
curl http://localhost:8787/stats
# {"requests_total": 42, "tokens_saved_total": 125000, ...}
```

## What gets compressed

The biggest savings come from tool outputs -- search results, database rows, log files, API responses. Preflight auto-detects the content type and routes it to the best compressor. No configuration needed.

| Content type | Compressor | Typical savings |
|---|---|---|
| JSON arrays | SmartCrusher | varies with array size and redundancy |
| Source code | CodeCompressor | opt-in; disabled by default |
| Build/test logs | LogCompressor | varies with log verbosity |
| Search results | SearchCompressor | varies with result set size |
| Plain text | Kompress | varies with redundancy |

Savings depend heavily on how repetitive the content is -- see
[Benchmarks](benchmarks.md) for measured numbers on real workloads.

## Next steps

* [Installation](installation.md)
* [Proxy Server](proxy.md)
* [How Compression Works](how-compression-works.md)
* [Configuration](configuration.md)
