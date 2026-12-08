---
description: "Complete API reference for the Preflight Python and TypeScript SDKs. Core client, configuration types, result types, errors, and utilities."
---

# API Reference

Complete API reference for the Preflight Python and TypeScript SDKs.

## Core

### PreflightClient

The main entry point for the Preflight SDK.

{% tabs %}
{% tab title="TypeScript" %}

| Name | Type | Description |
|---|---|---|
| `baseUrl` | `string` | Base URL for the Preflight proxy |
| `apiKey` | `string` | API key for authentication |
| `timeout` | `number` | Request timeout in milliseconds |
| `fallback` | `boolean` | Return original messages on failure instead of throwing |
| `retries` | `number` | Number of retry attempts on failure |

```ts
import { PreflightClient } from 'preflight-context';

const client = new PreflightClient({
  baseUrl: 'http://localhost:8787',
  apiKey: 'your-api-key',
  timeout: 30_000,
  fallback: true,
  retries: 2,
});
```

{% endtab %}
{% tab title="Python" %}

**Constructor Parameters**

| Name | Type | Default | Description |
|---|---|---|---|
| `original_client` | `OpenAI \| Anthropic` | `Required` | The underlying LLM client |
| `provider` | `Provider` | `Required` | Token counting provider |
| `default_mode` | `"audit" \| "optimize"` | `"audit"` | Default compression mode |
| `store_url` | `str \| None` | `None` | Storage URL for metrics database |
| `config` | `PreflightConfig \| None` | `Default config` | Compression and cache alignment settings (set config.smart_crusher / config.cache_aligner) |
| `enable_cache_optimizer` | `bool` | `True` | Enable provider-specific cache optimization |
| `enable_semantic_cache` | `bool` | `False` | Enable query-level semantic caching |
| `model_context_limits` | `dict[str, int]` | `{}` | Override context limits per model |

```python
from preflight import PreflightClient, OpenAIProvider, PreflightConfig, SmartCrusherConfig, CacheAlignerConfig
from openai import OpenAI

client = PreflightClient(
    original_client=OpenAI(),
    provider=OpenAIProvider(),
    default_mode="optimize",
    config=PreflightConfig(
        smart_crusher=SmartCrusherConfig(min_tokens_to_crush=100),
        cache_aligner=CacheAlignerConfig(enabled=True),
    ),
)
```

{% endtab %}
{% endtabs %}

### chat.completions.create()

Create a chat completion with optional optimization.

{% tabs %}
{% tab title="TypeScript" %}

The TypeScript SDK uses `compress()` to optimize messages before sending them to your LLM client:

```ts
import { compress } from 'preflight-context';

const result = await compress(messages, {
  model: 'gpt-4o',
  tokenBudget: 100_000,
});

// Then pass result.messages to your LLM client
```

{% endtab %}
{% tab title="Python" %}

Accepts all standard OpenAI/Anthropic parameters plus Preflight-specific overrides:

| Name | Type | Default | Description |
|---|---|---|---|
| `preflight_mode` | `"audit" \| "optimize" \| "simulate"` | `Client default` | Override mode for this request |
| `preflight_query` | `str` | `None` | Query for relevance scoring |
| `preflight_output_buffer_tokens` | `int` | `4000` | Reserve tokens for output |
| `preflight_keep_turns` | `int` | `2` | Keep last N turns uncompressed |

```python
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[...],
    preflight_mode="optimize",
    preflight_keep_turns=5,
)
```

{% hint style="warning" %}
**preflight_tool_profiles has no effect in 0.37.0**

  `preflight_tool_profiles` is accepted but not currently wired through
  `TransformPipeline.apply()`, so passing it changes nothing. To keep
  specific tool outputs from being compressed as aggressively, use
  `config.smart_crusher.max_items_after_crush` or
  `config.smart_crusher.enabled = False` instead — see
  [Compression Too Aggressive](troubleshooting.md#compression-too-aggressive).
{% endhint %}

{% endtab %}
{% endtabs %}

### chat.completions.simulate()

Preview optimization without making an API call.

```python
plan = client.chat.completions.simulate(
    model="gpt-4o",
    messages=[...],
)

print(f"Tokens: {plan.tokens_before} -> {plan.tokens_after}")
print(f"Savings: {plan.tokens_saved/plan.tokens_before*100:.1f}%")
print(f"Transforms: {plan.transforms}")
```

**Returns:** `SimulationResult`

### compress() (TypeScript)

Top-level function to compress messages via the Preflight proxy.

| Name | Type | Description |
|---|---|---|
| `model` | `string` | Model name for token counting and context limits |
| `baseUrl` | `string` | Base URL for the Preflight proxy |
| `apiKey` | `string` | API key for authentication |
| `timeout` | `number` | Request timeout in milliseconds |
| `fallback` | `boolean` | Return original messages on failure instead of throwing |
| `retries` | `number` | Number of retry attempts on failure |
| `client` | `PreflightClientInterface` | Pre-configured client instance to use |
| `tokenBudget` | `number` | Token budget — compress to fit within this limit |
| `hooks` | `CompressionHooks` | Compression hooks for pre/post processing |
| `format` | `'openai' \| 'anthropic' \| 'vercel' \| 'gemini'` | Format of `messages`, when known. Skips autodetection, which cannot tell a text-only Vercel AI SDK prompt from OpenAI messages |

```ts
import { compress } from 'preflight-context';

const result = await compress(messages, {
  model: 'gpt-4o',
  baseUrl: 'http://localhost:8787',
  timeout: 15_000,
  fallback: true,
  retries: 2,
  tokenBudget: 100_000,
});
```

### get_stats()

Quick stats for the current session (no database query).

```python
stats = client.get_stats()
# Returns dict with "session", "config", and "transforms" keys
```

### get_metrics()

Query stored metrics from the database.

```python
from datetime import datetime, timedelta

metrics = client.get_metrics(
    start_time=datetime.utcnow() - timedelta(hours=1),
    limit=100,
)
```

### get_summary()

Aggregate statistics across all stored metrics.

```python
summary = client.get_summary()
# Returns dict with total_requests, total_tokens_before, total_tokens_after,
# total_tokens_saved, avg_tokens_saved, avg_cache_alignment,
# audit_count, optimize_count
```

### validate_setup()

Validate that the client is configured correctly.

```python
result = client.validate_setup()
# Returns {"valid": bool, "provider": {...}, "storage": {...},
#          "config": {...}, "cache_optimizer": {...}}, each with "ok"/"error"
if not result["valid"]:
    for key in ("provider", "storage", "config", "cache_optimizer"):
        if not result[key]["ok"]:
            print(f"  - {key}: {result[key]['error']}")
```

---

## Configuration

### SmartCrusherConfig

{% tabs %}
{% tab title="TypeScript" %}

| Name | Type | Description |
|---|---|---|
| `enabled` | `boolean` | Enable/disable the smart crusher |
| `minItemsToAnalyze` | `number` | Minimum items before analyzing for compression |
| `minTokensToCrush` | `number` | Minimum tokens before applying compression |
| `varianceThreshold` | `number` | Variance threshold for analysis |
| `uniquenessThreshold` | `number` | Uniqueness threshold for deduplication |
| `similarityThreshold` | `number` | Similarity threshold for grouping |
| `maxItemsAfterCrush` | `number` | Maximum items to keep after compression |
| `preserveChangePoints` | `boolean` | Preserve change points in data |
| `useFeedbackHints` | `boolean` | Use feedback hints for scoring |
| `toinConfidenceThreshold` | `number` | TOIN confidence threshold |
| `relevance` | `RelevanceScorerConfig` | Relevance scoring configuration |
| `anchor` | `AnchorConfig` | Anchor selection configuration |
| `dedupIdenticalItems` | `boolean` | Deduplicate identical items |
| `firstFraction` | `number` | Fraction of items to keep from the start |
| `lastFraction` | `number` | Fraction of items to keep from the end |

{% endtab %}
{% tab title="Python" %}

| Name | Type | Default | Description |
|---|---|---|---|
| `min_tokens_to_crush` | `int` | `200` | Minimum tokens before applying compression |
| `min_items_to_analyze` | `int` | `5` | Minimum items before analyzing for compression |
| `max_items_after_crush` | `int` | `15` | Maximum items to keep after compression |
| `variance_threshold` | `float` | `2.0` | Variance threshold for analysis |
| `uniqueness_threshold` | `float` | `0.1` | Uniqueness threshold for deduplication |
| `similarity_threshold` | `float` | `0.8` | Similarity threshold for grouping |
| `preserve_change_points` | `bool` | `True` | Preserve significant change points in data |
| `use_feedback_hints` | `bool` | `True` | Use TOIN feedback hints for scoring |
| `dedup_identical_items` | `bool` | `True` | Deduplicate identical items |
| `first_fraction` | `float` | `0.3` | Fraction of items to keep from the start |
| `last_fraction` | `float` | `0.15` | Fraction of items to keep from the end |

```python
from preflight import SmartCrusherConfig

config = SmartCrusherConfig(
    min_tokens_to_crush=200,
    max_items_after_crush=15,
    variance_threshold=2.0,
    preserve_change_points=True,
)
```

{% endtab %}
{% endtabs %}

### CacheAlignerConfig

{% tabs %}
{% tab title="TypeScript" %}

| Name | Type | Description |
|---|---|---|
| `enabled` | `boolean` | Enable/disable cache alignment |
| `useDynamicDetector` | `boolean` | Use dynamic content detector |
| `detectionTiers` | `("regex" \| "ner" \| "semantic")[]` | Detection tiers to apply |
| `extraDynamicLabels` | `string[]` | Additional labels for dynamic content detection |
| `entropyThreshold` | `number` | Entropy threshold for dynamic detection |
| `datePatterns` | `string[]` | Regex patterns for date extraction |
| `normalizeWhitespace` | `boolean` | Normalize whitespace for stable prefix |
| `collapseBlankLines` | `boolean` | Collapse consecutive blank lines |
| `dynamicTailSeparator` | `string` | Separator between static and dynamic content |

{% endtab %}
{% tab title="Python" %}

| Name | Type | Default | Description |
|---|---|---|---|
| `enabled` | `bool` | `False` | Enable/disable cache alignment (off by default) |
| `use_dynamic_detector` | `bool` | `True` | Use the dynamic content detector |
| `detection_tiers` | `list[Literal['regex', 'ner', 'semantic']]` | `['regex']` | Detection tiers to apply |
| `extra_dynamic_labels` | `list[str]` | `[]` | Additional labels for dynamic content detection |
| `entropy_threshold` | `float` | `0.7` | Entropy threshold for dynamic detection |
| `date_patterns` | `list[str]` | `[...]` | Regex patterns for date extraction |
| `normalize_whitespace` | `bool` | `True` | Normalize whitespace for stable prefix |
| `collapse_blank_lines` | `bool` | `True` | Collapse consecutive blank lines |
| `dynamic_tail_separator` | `str` | `'\\n\\n---\\n[Dynamic Context]\\n'` | Separator between static and dynamic content |

```python
from preflight import CacheAlignerConfig

config = CacheAlignerConfig(
    enabled=True,
    use_dynamic_detector=True,
    normalize_whitespace=True,
    entropy_threshold=0.7,
)
```

{% endtab %}
{% endtabs %}

### Context management

Context management is now handled automatically inside the pipeline (live-zone-only compression). Preflight never drops messages from the conversation history; it compresses only the newest content blocks (latest user message, latest tool result) and keeps the cache hot zone — system prompt, tools, and older turns — untouched. Use the `preflight_keep_turns` / `preflight_output_buffer_tokens` per-request overrides to tune behavior. The `RollingWindowConfig`, `IntelligentContextConfig`, and `ScoringWeights` classes have been retired from the Python package (`from preflight import RollingWindowConfig` fails) and from the compression pipeline itself; the TypeScript SDK's `PreflightConfig` type still exports the equivalent field names as unused legacy type surface, wired to nothing.

### PreflightConfig

{% tabs %}
{% tab title="TypeScript" %}

| Name | Type | Description |
|---|---|---|
| `storeUrl` | `string` | Storage URL for metrics database |
| `defaultMode` | `PreflightMode` | Default compression mode |
| `modelContextLimits` | `Record<string, number>` | Override context limits per model |
| `smartCrusher` | `SmartCrusherConfig` | Smart crusher configuration |
| `cacheAligner` | `CacheAlignerConfig` | Cache aligner configuration |
| `cacheOptimizer` | `CacheOptimizerConfig` | Cache optimizer configuration |
| `ccr` | `CCRConfig` | CCR (Compress-Cache-Retrieve) configuration |
| `prefixFreeze` | `PrefixFreezeConfig` | Prefix freeze configuration |
| `contentRouterEnabled` | `boolean` | Enable content-type routing |
| `generateDiffArtifact` | `boolean` | Generate diff artifacts for debugging |

{% endtab %}
{% tab title="Python" %}

The top-level config object that contains all sub-configurations:

```python
from preflight import PreflightConfig

config = PreflightConfig()
config.smart_crusher.min_tokens_to_crush = 100
config.cache_aligner.enabled = True
# Note: rolling_window has been removed — use preflight_keep_turns per-request instead
```

{% endtab %}
{% endtabs %}

### RelevanceScorerConfig

{% tabs %}
{% tab title="TypeScript" %}

| Name | Type | Description |
|---|---|---|
| `tier` | `RelevanceTier` | Scoring method: "bm25" \| "embedding" \| "hybrid" |
| `bm25K1` | `number` | BM25 k1 parameter |
| `bm25B` | `number` | BM25 b parameter |
| `embeddingModel` | `string` | Model name for embedding scorer |
| `hybridAlpha` | `number` | Weight for hybrid scoring (0=embedding, 1=bm25) |
| `adaptiveAlpha` | `boolean` | Automatically adapt alpha based on query |
| `relevanceThreshold` | `number` | Minimum relevance score to keep |

{% endtab %}
{% tab title="Python" %}

| Name | Type | Default | Description |
|---|---|---|---|
| `tier` | `"bm25" \| "embedding" \| "hybrid"` | `"hybrid"` | Scoring method |
| `bm25_k1` | `float` | `1.5` | BM25 k1 parameter (term frequency saturation) |
| `bm25_b` | `float` | `0.75` | BM25 b parameter (length normalization) |
| `embedding_model` | `str` | `'all-MiniLM-L6-v2'` | Model name for embedding scorer |
| `hybrid_alpha` | `float` | `0.5` | Weight for hybrid scoring (0=embedding, 1=bm25) |
| `adaptive_alpha` | `bool` | `True` | Automatically adapt alpha based on query type |
| `relevance_threshold` | `float` | `0.25` | Minimum relevance score to keep |

{% endtab %}
{% endtabs %}

---

## Results

### CompressResult (TypeScript)

| Name | Type | Description |
|---|---|---|
| `messages` | `any[]` | Compressed messages in the same format as input |
| `tokensBefore` | `number` | Token count before compression |
| `tokensAfter` | `number` | Token count after compression |
| `tokensSaved` | `number` | Tokens removed by compression |
| `compressionRatio` | `number` | Ratio of tokens after to tokens before |
| `transformsApplied` | `string[]` | Names of transforms that were applied |
| `ccrHashes` | `string[]` | CCR hashes for Compress-Cache-Retrieve |
| `compressed` | `boolean` | Whether compression was actually applied |

### SimulationResult (Python)

| Name | Type | Description |
|---|---|---|
| `tokens_before` | `int` | Token count before compression |
| `tokens_after` | `int` | Token count after compression |
| `tokens_saved` | `int` | Tokens removed by compression |
| `transforms` | `list[str]` | Names of transforms that were applied |
| `waste_signals` | `dict[str, int]` | Detected waste in the request (see WasteSignals below) |

### WasteSignals (Python)

`plan.waste_signals` is a plain `dict[str, int]`, not a class instance:

| Name | Type | Description |
|---|---|---|
| `json_bloat` | `int` | Tokens from JSON blocks over 500 tokens |
| `html_noise` | `int` | Tokens from HTML tags and comments |
| `base64` | `int` | Tokens from base64-encoded blobs |
| `whitespace` | `int` | Tokens from repeated whitespace |
| `dynamic_date` | `int` | Tokens from dynamic dates in the system prompt |
| `repetition` | `int` | Tokens from repeated content |
| `reread` | `int` | Tokens from tool results re-served after already appearing earlier |
| `reread_compressed` | `int` | Subset of reread whose first serve was already compressed away |

### RequestMetrics (Python)

| Name | Type | Description |
|---|---|---|
| `request_id` | `str` | Unique request identifier |
| `timestamp` | `datetime` | When the request was processed |
| `model` | `str` | Model name used |
| `tokens_input_before` | `int` | Input tokens before compression |
| `tokens_input_after` | `int` | Input tokens after compression |
| `tokens_output` | `int` | Output tokens from the model |
| `transforms_applied` | `list[str]` | Transforms that were applied |

Cost estimates are computed on demand inside `PreflightClient` (`estimate_cost()` on the provider) rather than stored on `RequestMetrics`.

---

## Providers

### OpenAIProvider

```python
from preflight import OpenAIProvider

provider = OpenAIProvider()

counter = provider.get_token_counter("gpt-4o")
tokens = counter.count_text("Hello, world!")
limit = provider.get_context_limit("gpt-4o")  # 128000
cost = provider.estimate_cost(input_tokens=1000, output_tokens=500, model="gpt-4o")
```

### AnthropicProvider

```python
from preflight import AnthropicProvider
from anthropic import Anthropic

provider = AnthropicProvider(
    client=Anthropic(),
)

counter = provider.get_token_counter("claude-3-5-sonnet-latest")
tokens = counter.count_messages(messages)  # Accurate count via API
```

### GoogleProvider

```python
from preflight.providers import GoogleProvider

provider = GoogleProvider()
```

---

## Relevance Scoring

### create_scorer()

Factory function to create scorers:

```python
from preflight import create_scorer

# Auto-select best available scorer
scorer = create_scorer()

# Explicitly choose type
scorer = create_scorer(tier="hybrid", alpha=0.7)
```

### BM25Scorer

Fast keyword-based scoring (zero dependencies):

```python
from preflight import BM25Scorer

scorer = BM25Scorer()
scores = scorer.score_batch(["item 1", "item 2"], "search query")
```

### EmbeddingScorer

Semantic similarity scoring (requires `preflight-context[relevance]`):

```python
from preflight import EmbeddingScorer, embedding_available

if embedding_available():
    scorer = EmbeddingScorer(model_name="BAAI/bge-small-en-v1.5")
    scores = scorer.score_batch(items, query)
```

### HybridScorer

Combines BM25 and embeddings:

```python
from preflight import HybridScorer

scorer = HybridScorer(alpha=0.5)  # 50% BM25, 50% embedding
scores = scorer.score_batch(items, query)
```

---

## Transforms (Direct Use)

### SmartCrusher

```python
from preflight import SmartCrusher
import json

crusher = SmartCrusher()
result = crusher.crush(content=json.dumps({"results": [...]}), query="user query")
```

### CacheAligner

```python
from preflight import CacheAligner, Tokenizer, OpenAIProvider

provider = OpenAIProvider()
tokenizer = Tokenizer(provider.get_token_counter("gpt-4o"), "gpt-4o")

aligner = CacheAligner()
result = aligner.apply(messages, tokenizer)
```

### TransformPipeline

```python
from preflight import TransformPipeline, SmartCrusher, CacheAligner

pipeline = TransformPipeline(transforms=[
    SmartCrusher(),
    CacheAligner(),
])

# model_limit is required for direct pipeline use — PreflightClient
# supplies it automatically from the provider's context limits
result = pipeline.apply(messages, "gpt-4o", model_limit=128_000)
```

---

## Errors

{% tabs %}
{% tab title="TypeScript" %}

| Exception | Meaning |
|-----------|---------|
| `PreflightError` | Base class for all errors |
| `PreflightConnectionError` | Cannot reach proxy |
| `PreflightAuthError` | 401 from proxy |
| `PreflightCompressError` | Compression failed (includes `statusCode`, `errorType`) |
| `ConfigurationError` | Invalid configuration |
| `ProviderError` | Provider issues |
| `StorageError` | Storage failures |
| `TokenizationError` | Token counting failed |
| `CacheError` | Cache operations failed |
| `ValidationError` | Validation failures |
| `TransformError` | Transform execution failed |

Use `mapProxyError(status, type, message)` to convert proxy error responses to the correct class.

{% endtab %}
{% tab title="Python" %}

| Exception | Meaning |
|-----------|---------|
| `PreflightError` | Base class for all Preflight errors |
| `ConfigurationError` | Invalid config values |
| `ProviderError` | Provider issue (unknown model, etc.) |
| `StorageError` | Database issue |
| `CompressionError` | Compression failed (rare) |
| `ValidationError` | Setup validation failed |

All exceptions include a `details` dict with additional context.

{% endtab %}
{% endtabs %}

---

## Utilities

### Tokenizer

```python
from preflight import Tokenizer, count_tokens_text, count_tokens_messages, OpenAIProvider

provider = OpenAIProvider()
token_counter = provider.get_token_counter("gpt-4o")

# Quick counting
tokens = count_tokens_text("Hello, world!", token_counter)

# With tokenizer instance
tokenizer = Tokenizer(token_counter, "gpt-4o")
tokens = tokenizer.count_text("Hello")
tokens = tokenizer.count_messages(messages)
```

### generate_report()

Generate an HTML report from stored metrics:

```python
from datetime import datetime, timedelta, timezone
from preflight import generate_report

path = generate_report(
    store_url="sqlite:////absolute/path/to/preflight.db",
    output_path="report.html",
    start_time=datetime.now(timezone.utc) - timedelta(days=1),
)  # returns the path to the generated HTML file
```

---

## TypeScript Message Types

| Name | Type | Description |
|---|---|---|
| `role` | `"system" \| "user" \| "assistant" \| "tool"` | The role of the message sender |
| `content` | `string \| ContentPart[] \| null` | Message content (string, content parts array, or null for tool-calling assistant messages) |
| `tool_calls` | `ToolCall[]` | Tool calls made by the assistant (assistant messages only) |
| `tool_call_id` | `string` | ID of the tool call this message responds to (tool messages only) |

The TypeScript SDK uses the standard OpenAI message format with `SystemMessage`, `UserMessage`, `AssistantMessage`, and `ToolMessage` variants.
