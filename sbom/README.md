# Software bill of materials

CycloneDX 1.5 SBOMs for the `preflight-context` Python package, generated from `uv.lock`.

| File | Covers |
| --- | --- |
| `preflight-sbom-prod.cdx.json` | Core runtime dependencies (no extras, no dev tools) |
| `preflight-sbom-all-extra.cdx.json` | Core plus every optional extra |

Release builds also attach `preflight-sbom.cdx.json` to each GitHub release
(`.github/workflows/publish.yml`), and every wheel carries the Rust crate SBOM
under `*.dist-info/sboms/`.

## Regenerate

```bash
uv export --frozen --format cyclonedx1.5 --no-dev -o sbom/preflight-sbom-prod.cdx.json
uv export --frozen --format cyclonedx1.5 --no-dev --all-extras -o sbom/preflight-sbom-all-extra.cdx.json
```

## Vulnerability scan

```bash
uv export --frozen --no-dev --all-extras --format requirements.txt --no-hashes --no-emit-project > /tmp/req.txt
uvx pip-audit --no-deps --disable-pip -r /tmp/req.txt
```

Last scan (2026-12-08, `uv.lock` at upstream sync f9a0d3a): no known vulnerabilities in
the core or all-extras dependency sets.
