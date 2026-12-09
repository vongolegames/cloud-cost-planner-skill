# Usage model

`costlib.derive()` computes the values below from one MAU figure. Each `catalog` entry is billed on one of them as its `driver`.

| driver | Formula |
|---|---|
| mau | MAU |
| dau | MAU × dau_mau_ratio |
| requests_m | DAU × req_per_dau × 30 ÷ 1,000,000 |
| egress_gb | DAU × req_per_dau × 30 × avg_response_kb ÷ 1,048,576 |
| cdn_gb | DAU × static_kb_per_dau × 30 ÷ 1,048,576 |
| storage_gb | MAU × storage_mb_per_mau ÷ 1024 |
| db_gb | MAU × db_mb_per_mau ÷ 1024 |
| peak_rps | DAU × req_per_dau ÷ 86,400 × peak_factor |
| instances | ceil(peak_rps ÷ rps_per_instance), at least min_units, × qty_multiplier |
| fn_gb_s | monthly requests × fn_ms_per_req ÷ 1000 × fn_mem_gb |
| seats | team_seats |
| concurrent | DAU × concurrent_ratio (heavy sessions open at the same time at peak: open documents, drawing canvases, game rooms) |
| fixed | qty (default 1) |

`egress_gb` is API responses; `cdn_gb` is static assets such as images and bundles. They are split because whether a CDN sits in front decides the provider, and the price gap is large.

Storage and DB are treated as **a snapshot proportional to current MAU**. In reality they accumulate, so for services that build up history (chat logs, uploads) raise `storage_mb_per_mau` to cover the phase length and say so in `traffic_profile_notes`.

## Starting values by service type

Use only when there are no measurements. They are weak evidence, so note "industry default" in `traffic_profile_notes`.

| Type | DAU/MAU | Requests/DAU/day | Response KB | Static KB/DAU/day | Peak factor | Storage MB/MAU | DB MB/MAU |
|---|---|---|---|---|---|---|---|
| B2B SaaS dashboard | 0.4 | 300 | 20 | 1,500 | 3 | 20 | 5 |
| Community / social | 0.25 | 400 | 15 | 8,000 (images) | 4 | 50 | 3 |
| E-commerce | 0.15 | 150 | 25 | 6,000 | 6 (sales events) | 2 | 1 |
| Casual mobile game (API) | 0.3 | 200 | 5 | 500 | 4 | 0.5 | 0.5 |
| Real-time game / chat | 0.3 | 2,000 (messages) | 1 | 500 | 5 | 5 | 2 |
| Content / media (no video) | 0.2 | 80 | 30 | 15,000 | 3 | 1 | 0.5 |
| Internal tools | 0.7 | 200 | 20 | 1,000 | 2 | 10 | 5 |

Video streaming is dominated by transfer, so compute `static_kb_per_dau` directly as watch time × bitrate (e.g. 20 min/day × 2 Mbps ≈ 300,000 KB).

## Instance throughput

`rps_per_instance` varies widely by stack. Do not use it without grounds; ask the user for load-test results. Without them, be conservative:

- 2 vCPU, ordinary CRUD API (Node/Go/JVM): 200–500 RPS
- Synchronous Python/Ruby servers: 50–150 RPS
- Heavy rendering/SSR: 20–80 RPS
- DB instances usually hit connection or memory limits before RPS, so switching SKUs by MAU range with `upgrades` works better.

## Services sized by memory per session

When a server holds large per-session state in memory — collaborative editing, drawing engines, real-time games — **peak concurrent sessions**, not RPS, decide its size. Then:

1. Set `concurrent_ratio`, e.g. share of creators × share of the day they work × peak concentration × idle-release delay factor. Write the working in `traffic_profile_notes`.
2. Measure (or take from docs) the memory per session and the base memory (OS, DB, processes).
3. Sessions per SKU = (RAM × 0.75 − base memory) ÷ memory per session. The 0.75 leaves room for caches and headroom.
4. Enter that table as `size_by` steps. If even the largest step is not enough, outputs show "over capacity" — that is the limit of the single-server design, the MAU at which a structural change such as sharding sessions is needed.

A single stateful process does not scale out, so model only vertical scaling with `size_by` instead of `instances`.

## Reading the growth multiple

- Cost multiple ≪ user multiple: fixed-cost heavy (plan base fees, always-on instances). Looks expensive early, gets better with size.
- Cost multiple ≈ user multiple: request- and transfer-priced (serverless, egress). Levers are price negotiation, caching and CDN.
- Cost multiple > user multiple: tiered prices rise or SKUs grow in steps. Point out where the steps are.
