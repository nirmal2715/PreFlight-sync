# Preflight change notice

This distribution contains modified source from [Headroom](https://github.com/headroomlabs-ai/headroom)
at commit `f9a0d3a551ae07e7f30832e39bef54924e73f0ea` (first imported at
`403e2d4fdc3721b86ee2f8cb01797078f8da8c70`, synced on 2026-12-08). The original copyright
and license terms are in [LICENSE](../../../LICENSE) and [NOTICE](../../../NOTICE). Those files
and the applicable third-party notices accompany this fork.

- The project name, CLI, Python and Rust packages, TypeScript SDK, dashboard,
  configuration keys, and tool names use Preflight branding.
- The project can build from the checkout. Publishing jobs require an explicit
  repository setting. Release checks and the outbound telemetry beacon are
  opt-in. The dashboard and local stats work without a telemetry collector.
- Personal contacts and other editable personal references were replaced with
  neutral identifiers. Original attribution, third-party license credits, and
  functional external model repository IDs are retained.
- Links, contacts, plugin metadata, the logomark and the screenshots belong to
  Preflight. Issue numbers that refer to the original project's tracker are
  marked "upstream".
- The remote compression and licence-reporting integrations have no built-in
  host. They run only when the operator configures one.
