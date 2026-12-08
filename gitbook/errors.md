---
description: "How to catch and handle Preflight errors in Python and TypeScript. Error hierarchy, proxy error mapping, and safety guarantees."
---

# Error Handling

Preflight provides explicit exceptions for debugging, with a core safety guarantee: **compression failures never break your LLM calls**. If compression fails, the original content passes through unchanged.

## Error Hierarchy

{% tabs %}
{% tab title="TypeScript" %}

```
PreflightError (base class)
  +-- PreflightConnectionError   # Cannot reach proxy
  +-- PreflightAuthError         # 401 from proxy
  +-- PreflightCompressError     # Compression failed (with statusCode)
  +-- ConfigurationError        # Invalid configuration
  +-- ProviderError             # Provider issues
  +-- StorageError              # Storage failures
  +-- TokenizationError         # Token counting failed
  +-- CacheError                # Cache operations failed
  +-- ValidationError           # Validation failures
  +-- TransformError            # Transform execution failed
```

```ts
import {
  PreflightError,
  PreflightConnectionError,
  PreflightAuthError,
  PreflightCompressError,
  ConfigurationError,
  ProviderError,
  mapProxyError,
} from 'preflight-context';
```

{% endtab %}
{% tab title="Python" %}

```
PreflightError (base class)
  +-- ConfigurationError     # Invalid configuration
  +-- ProviderError          # Provider issues (unknown model, etc.)
  +-- StorageError           # Database/storage failures
  +-- CompressionError       # Compression failures (rare)
  +-- TokenizationError      # Token counting failed
  +-- CacheError             # Cache operations failed
  +-- ValidationError        # Setup validation failures
  +-- TransformError         # Transform execution failed
```

```python
from preflight import (
    PreflightError,
    ConfigurationError,
    ProviderError,
    StorageError,
    CompressionError,
    TokenizationError,
    CacheError,
    ValidationError,
    TransformError,
)
```

{% endtab %}
{% endtabs %}

## Catching Errors

{% tabs %}
{% tab title="TypeScript" %}

```ts
import { compress, PreflightConnectionError, PreflightAuthError, PreflightCompressError, PreflightError } from 'preflight-context';

try {
  const result = await compress(messages, { model: 'gpt-4o' });
} catch (e) {
  if (e instanceof PreflightConnectionError) {
    console.error('Cannot reach proxy:', e.message);
  } else if (e instanceof PreflightAuthError) {
    console.error('Auth failed:', e.message);
  } else if (e instanceof PreflightCompressError) {
    console.error(`Compress failed (${e.statusCode}):`, e.message);
  } else if (e instanceof PreflightError) {
    console.error('Preflight error:', e.message, e.details);
  }
}
```

{% endtab %}
{% tab title="Python" %}

```python
from preflight import (
    PreflightClient,
    PreflightError,
    ConfigurationError,
    StorageError,
)

try:
    client = PreflightClient(...)
    response = client.chat.completions.create(...)

except ConfigurationError as e:
    print(f"Config issue: {e}")
    print(f"Details: {e.details}")

except StorageError as e:
    print(f"Storage issue: {e}")
    # Preflight continues to work, just without metrics persistence

except PreflightError as e:
    print(f"Preflight error: {e}")
```

{% endtab %}
{% endtabs %}

## Error Types in Detail

### ConfigurationError

Raised when configuration is invalid. In the Python SDK (0.37.0),
`ConfigurationError` is importable and exported from `preflight`, but
`PreflightClient` itself does not currently raise it: an invalid
`default_mode` string is validated by the `PreflightMode` enum and raises a
plain **`ValueError`**, not `ConfigurationError`.

{% tabs %}
{% tab title="TypeScript" %}
```ts
import { ConfigurationError } from 'preflight-context';

// ConfigurationError is thrown when the proxy returns
// a configuration_error type in its error response
```
{% endtab %}
{% tab title="Python" %}
```python
try:
    client = PreflightClient(
        original_client=OpenAI(),
        provider=OpenAIProvider(),
        default_mode="invalid_mode",
    )
except ValueError as e:
    print(f"Invalid mode: {e}")
    # 'invalid_mode' is not a valid PreflightMode
```
{% endtab %}
{% endtabs %}

### ProviderError

Reserved for provider-specific issues, but not currently raised anywhere in
the SDK. In particular, an unknown model name does **not** raise
`ProviderError`: `Provider.get_context_limit()` is documented to "never
raise an exception -- uses sensible defaults for unknown models," and only
logs a one-time `WARNING` naming the fallback it used.

```python
import logging
logging.basicConfig(level=logging.WARNING)

# Does NOT raise ProviderError -- falls back to a default context limit
# and logs: WARNING:preflight.providers.openai:Unknown OpenAI model
# 'unknown-model-xyz': using default limit (...). To configure explicitly,
# set PREFLIGHT_MODEL_LIMITS env var or add to ~/.preflight/models.json
response = client.chat.completions.create(
    model="unknown-model-xyz",
    messages=[...],
)
```

### StorageError

Reserved for database/storage failures. `PreflightClient.get_metrics()` and
`get_summary()` currently delegate straight to the storage backend
(`preflight/client.py`) without wrapping failures in `StorageError`, so a
broken database today surfaces as the underlying driver's own exception
(for example `sqlite3.OperationalError`) rather than `StorageError`. Catch
the base `PreflightError` -- or `Exception` around storage calls specifically
-- until that wrapping lands.

```python
try:
    metrics = client.get_metrics()
except Exception as e:
    metrics = []  # Continue without historical metrics
```

### CompressionError

Reserved for compression failures. As of 0.37.0 this class is exported but
not raised anywhere in the codebase -- there is no "strict mode" that
triggers it. Compression failures are instead caught internally by broad
`except Exception` handlers throughout `preflight/transforms/`, which fail
open and return the original, uncompressed content. This is what backs the
safety guarantee below.

### PreflightConnectionError (TypeScript)

Raised when the TypeScript SDK cannot connect to the Preflight proxy.

```ts
import { compress, PreflightConnectionError } from 'preflight-context';

try {
  await compress(messages, { model: 'gpt-4o' });
} catch (e) {
  if (e instanceof PreflightConnectionError) {
    console.error('Is the proxy running? Start with: preflight proxy');
  }
}
```

## Proxy Error Mapping

The TypeScript SDK automatically maps proxy error responses to the correct error class:

| HTTP Status | Proxy Error Type | TypeScript Class |
|-------------|-----------------|-----------------|
| 401 | -- | `PreflightAuthError` |
| 4xx/5xx | `configuration_error` | `ConfigurationError` |
| 4xx/5xx | `provider_error` | `ProviderError` |
| 4xx/5xx | `storage_error` | `StorageError` |
| 4xx/5xx | `tokenization_error` | `TokenizationError` |
| 4xx/5xx | `cache_error` | `CacheError` |
| 4xx/5xx | `validation_error` | `ValidationError` |
| 4xx/5xx | `transform_error` | `TransformError` |
| 4xx/5xx | (other) | `PreflightCompressError` |

The `mapProxyError()` function handles this mapping:

```ts
import { mapProxyError } from 'preflight-context';

const error = mapProxyError(400, 'configuration_error', 'Invalid mode');
// Returns a ConfigurationError instance
```

## Error Details

All Preflight exceptions include a `details` dict/object with additional context:

{% tabs %}
{% tab title="TypeScript" %}
```ts
import { PreflightError } from 'preflight-context';

// PreflightError.details is Record<string, any> | undefined
// PreflightCompressError also has .statusCode and .errorType
```
{% endtab %}
{% tab title="Python" %}
```python
try:
    client = PreflightClient(...)
except PreflightError as e:
    print(f"Error: {e}")
    print(f"Type: {type(e).__name__}")
    print(f"Details: {e.details}")
    # Details might include:
    # - field: which config field caused the error
    # - provider: which provider was involved
    # - model: which model was requested
    # - original_error: underlying exception
```
{% endtab %}
{% endtabs %}

## Safety Guarantee

If compression fails, the original content passes through unchanged. Your LLM calls never fail due to Preflight:

```python
messages = [
    {"role": "tool", "content": "malformed json {{{"}
]

# This will NOT raise an exception
# The malformed content passes through unchanged
response = client.chat.completions.create(
    model="gpt-4o",
    messages=messages,
)
```

## Best Practices

1. **Catch specific exceptions** rather than broad `Exception` to avoid hiding real bugs
2. **Don't rely on storage failures raising** -- as of 0.37.0 they surface as the
   underlying driver's own exception, not `StorageError` (see above)
3. **Validate on startup** with `client.validate_setup()` to catch configuration issues early
4. **Enable logging** at WARNING level to see when compression falls back safely

```python
import logging
logging.basicConfig(level=logging.WARNING)
# WARNING:preflight.transforms.smart_crusher:SmartCrusher audit_safe: 1 protected
# row(s) could not be preserved through compression (...). Failing closed:
# returning original uncompressed.
```
