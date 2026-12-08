# Preflight (`preflight-context`)

Preflight compresses eligible tool outputs, logs, JSON and chat history before an
LLM call. The Python library runs in-process. The proxy can cache originals for
later retrieval. Preflight is a modified Apache 2.0 fork of Headroom.

The upstream benchmark measures 21–57% fewer tool-output tokens on four seeded
scenarios. Savings depend on the input, especially how repetitive it is.

## Use it from a Python app that calls an LLM

```bash
python -m pip install .
```

```python
from preflight import compress

result = compress(messages, model="gpt-4o")  # OpenAI or Anthropic message dicts
result.messages  # same shape as the input, fewer tokens
result.tokens_before, result.tokens_after, result.tokens_saved
```

Pass `result.messages` to your existing client call instead of `messages`.
The compressor prioritizes error lines, stack traces, first and last items and
statistical outliers, and can omit repeated or low-scoring items.

Local check with no provider key:

```bash
PREFLIGHT_OFFLINE=1 python -c "from preflight import compress; log='\n'.join(f'INFO step {i} ok' for i in range(3000))+'\nFATAL disk full'; r=compress([{'role':'user','content':'What failed?'},{'role':'assistant','content':None,'tool_calls':[{'id':'c1','type':'function','function':{'name':'logs','arguments':'{}'}}]},{'role':'tool','tool_call_id':'c1','content':log}], model='gpt-4o'); print(r.tokens_before, '->', r.tokens_after, 'FATAL kept:', 'FATAL' in str(r.messages))"
```

The result reports token counts and whether the error line survived. The outbound
metadata beacon is disabled by default.

FastAPI example with a `POST /chat` endpoint:
https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/fastapi.mdx

## Use it around a coding agent (no code changes)

```bash
uv tool install --python 3.13 ".[all]"   # from the Preflight project root
preflight wrap claude        # also: codex, grok, copilot, cursor, aider, opencode, cline, continue, goose, openhands, openclaw, vibe, omp, zcode
preflight proxy --port 8787  # or run the proxy and point any client at it
```

## Other entry points

- OpenAI, Anthropic, LiteLLM, LangChain, Agno, Strands, CrewAI, AutoGen adapters:
  https://github.com/harisssikram/PreFlight/tree/main/docs/content/docs (Integrations)
- MCP server (`preflight_compress`, `preflight_retrieve`, `preflight_stats`):
  https://github.com/harisssikram/PreFlight/blob/main/docs/content/docs/mcp.mdx
- TypeScript SDK source: `sdk/typescript/`. Use it with the running proxy.
- Documentation source: `docs/`.

Extras: `[proxy]` adds the HTTP proxy and `preflight wrap`, `[mcp]` the MCP
server, `[ml]` the Kompress text model (torch), `[all]` everything. The base
install is enough for `compress()`. Requires Python 3.11+.

Apache 2.0. The distribution name is `preflight-context`. The Python import and
the CLI are both `preflight`.
