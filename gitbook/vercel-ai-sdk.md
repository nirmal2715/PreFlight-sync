---
description: "Compress LLM context with the Vercel AI SDK using middleware, withPreflight(), or standalone compression."
---

# Vercel AI SDK

Preflight integrates with the [Vercel AI SDK](https://sdk.vercel.ai) through three patterns: a one-liner wrapper, composable middleware, and standalone message compression.

## Installation

```bash
npm install /path/to/preflight-context-0.45.0.tgz ai @ai-sdk/openai
```

{% hint style="info" %}
**Proxy required**

The TypeScript SDK sends messages to a local Preflight proxy for compression. Start the proxy before using the SDK:

```bash
pip install ".[proxy]"
preflight proxy
```
{% endhint %}

## withPreflight() one-liner

The simplest integration. Wraps any Vercel AI SDK language model with automatic compression:

```ts
import { withPreflight } from 'preflight-context/vercel-ai';
import { openai } from '@ai-sdk/openai';
import { generateText } from 'ai';

const model = withPreflight(openai('gpt-4o'));

const { text } = await generateText({
  model,
  messages: [
    { role: 'user', content: 'Summarize these results...' },
  ],
});
```

`withPreflight()` calls `wrapLanguageModel` + `preflightMiddleware()` under the hood. It works with any provider (`@ai-sdk/openai`, `@ai-sdk/anthropic`, `@ai-sdk/google`, etc.).

## preflightMiddleware() for composition

Use the middleware directly when you need to compose it with other middleware:

```ts
// @noErrors
import { preflightMiddleware } from 'preflight-context/vercel-ai';
import { wrapLanguageModel } from 'ai';
import { openai } from '@ai-sdk/openai';

const model = wrapLanguageModel({
  model: openai('gpt-4o'),
  middleware: preflightMiddleware(),
});
```

Pass options to control compression behavior:

```ts
import { preflightMiddleware } from 'preflight-context/vercel-ai';

const middleware = preflightMiddleware({
  model: 'gpt-4o',
  baseUrl: 'http://localhost:8787',
});
```

## compressVercelMessages() standalone

Compress Vercel-format messages directly without wrapping a model. Useful for custom pipelines:

```ts
import { compressVercelMessages } from 'preflight-context/vercel-ai';

const result = await compressVercelMessages(messages, {
  model: 'gpt-4o',
});

console.log(`Saved ${result.tokensSaved} tokens`);
// result.messages is in Vercel format, ready for the AI SDK
```

## Streaming with streamText

Compression happens before the request. Streaming responses are unaffected:

```ts
import { withPreflight } from 'preflight-context/vercel-ai';
import { openai } from '@ai-sdk/openai';
import { streamText } from 'ai';

const model = withPreflight(openai('gpt-4o'));

const result = streamText({
  model,
  messages: longConversation,
});

for await (const chunk of result.textStream) {
  process.stdout.write(chunk);
}
```

## generateObject with compressed context

Works with structured output:

```ts
// @noErrors
import { withPreflight } from 'preflight-context/vercel-ai';
import { openai } from '@ai-sdk/openai';
import { generateText, Output } from 'ai';
import { z } from 'zod';

const model = withPreflight(openai('gpt-4o'));

const { output } = await generateText({
  model,
  output: Output.object({
    schema: z.object({
      summary: z.string(),
      severity: z.enum(['low', 'medium', 'high']),
    }),
  }),
  messages: largeConversationHistory,
});
```

## How it works

1. Messages are converted from Vercel format to OpenAI format
2. Preflight compresses them via the proxy's `/v1/compress` endpoint
3. Compressed messages are converted back to Vercel format
4. The original model receives the smaller prompt

All other model behavior (tool calling, structured output, streaming) is unchanged. Provider state the AI SDK attaches to the prompt travels through untouched: `reasoning` parts (with the Anthropic `signature` or `redactedData`, OpenAI `itemId`, Google `thoughtSignature` they carry) stay in place, tool calls return to their place among them, and `providerOptions` on messages, text and file parts, tool calls and tool results come back exactly as sent. Tool results keep their output kind: an `error-text` or `error-json` result is still an error, an `execution-denied` result keeps its reason, and a multi-part `content` result (a screenshot, a PDF, an MCP result) keeps its file and custom members byte for byte while its text members compress like any other tool output. Only large tool results change.
