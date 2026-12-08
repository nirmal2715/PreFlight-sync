---
description: "Auto-compress messages in the OpenAI Node.js SDK with a single withPreflight() wrapper."
---

# OpenAI SDK

Preflight wraps the OpenAI Node.js SDK to automatically compress messages before every `chat.completions.create()` call. All other methods (embeddings, images, audio) pass through unchanged.

## Installation

```bash
npm install /path/to/preflight-context-0.45.0.tgz openai
```

{% hint style="info" %}
**Proxy required**

The TypeScript SDK sends messages to a local Preflight proxy for compression. Start the proxy before using the SDK:

```bash
pip install ".[proxy]"
preflight proxy
```
{% endhint %}

## Quick start

```ts
import { withPreflight } from 'preflight-context/openai';
import OpenAI from 'openai';

const client = withPreflight(new OpenAI());

// Messages are compressed automatically before sending
const response = await client.chat.completions.create({
  model: 'gpt-4o',
  messages: longConversation,
});
```

That's it. Every call to `client.chat.completions.create()` compresses the messages first. The response format is identical to the unwrapped client.

## How it works

`withPreflight()` returns a proxy around your OpenAI client that intercepts `chat.completions.create()`:

1. Extracts `messages` from the request params
2. Sends them to the Preflight proxy's [`POST /v1/compress`](proxy.md#post-v1compress) endpoint
3. Replaces the original messages with the compressed result
4. Forwards the request to OpenAI as normal

The SDK talks to a **local** proxy, which is why no extra configuration is needed: `/v1/compress` is loopback-only by default (in a container, host traffic arriving from the bridge gateway is admitted when `PREFLIGHT_PROXY_TOKEN` or `PREFLIGHT_ALLOW_UNAUTHENTICATED_BIND=1` is set, as the shipped launchers do). If you move the proxy to another host, set `PREFLIGHT_COMPRESS_ALLOW_REMOTE=1` on it or requests come back `404`.

All other client methods are untouched:

```ts
import { withPreflight } from 'preflight-context/openai';
import OpenAI from 'openai';

const client = withPreflight(new OpenAI());

// These pass through unchanged
const embedding = await client.embeddings.create({
  model: 'text-embedding-3-small',
  input: 'Hello world',
});
```

## Options

Pass compression options as the second argument:

```ts
import { withPreflight } from 'preflight-context/openai';
import OpenAI from 'openai';

const client = withPreflight(new OpenAI(), {
  model: 'gpt-4o',
  baseUrl: 'http://localhost:8787',
});
```

## Streaming

Streaming works normally. Compression happens before the request is sent:

```ts
import { withPreflight } from 'preflight-context/openai';
import OpenAI from 'openai';

const client = withPreflight(new OpenAI());

const stream = await client.chat.completions.create({
  model: 'gpt-4o',
  messages: longConversation,
  stream: true,
});

for await (const chunk of stream) {
  process.stdout.write(chunk.choices[0]?.delta?.content ?? '');
}
```

## Tool calling

Tool call messages and tool results are compressed like any other message content. Large tool outputs (JSON arrays, logs) see the biggest savings:

```ts
import { withPreflight } from 'preflight-context/openai';
import OpenAI from 'openai';

const client = withPreflight(new OpenAI());

const response = await client.chat.completions.create({
  model: 'gpt-4o',
  messages: [
    { role: 'user', content: 'Search for recent errors' },
    {
      role: 'assistant',
      content: null,
      tool_calls: [{ id: 'call_1', type: 'function', function: { name: 'search', arguments: '{"q":"errors"}' } }],
    },
    {
      role: 'tool',
      tool_call_id: 'call_1',
      content: hugeJsonResult, // Compressed automatically
    },
  ],
  tools: [{ type: 'function', function: { name: 'search', parameters: {} } }],
});
```
