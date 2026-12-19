# Byte gate — AEGIS (2026-12-17)

Ship surface = 1 file: `prototype/public/index.html`

| file | bytes | sha256 | vs reference |
| --- | --- | --- | --- |
| index.html | 19,777,016 | `332f0eb94ecb267ba9066dd682b23541d209fa1e6b5edbde05c367cdb455902c` | **IDENTICAL** |

- Pristine capture: double-fetch determinism verified (`cmp` clean), wire
  `content-length` == downloaded bytes, Cloudflare `etag` recorded at capture.
- Cloudflare-injected scripts: none found (`/cdn-cgi/`, `cloudflareinsights`,
  `rocket-loader`, `cf-jsd`, `beacon.cloudflare` — zero matches), therefore
  **0 patches**. `prototype/public/index.html` is the pristine capture.
- Unexpected deviations: **0**
