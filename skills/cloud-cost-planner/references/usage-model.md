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
| agent_runs | DAU × agent_runs_per_dau × 30 + agent_runs_fixed_month |
| llm_in_mtok | agent_runs × agent_in_ktok_per_run × (1 − agent_cache_hit_ratio) ÷ 1000 |
| llm_cached_mtok | agent_runs × agent_in_ktok_per_run × agent_cache_hit_ratio ÷ 1000 |
| llm_out_mtok | agent_runs × agent_out_ktok_per_run ÷ 1000 |
| sandbox_hours | agent_runs × agent_sandbox_min_per_run ÷ 60 |
| sandbox_vcpu_h / sandbox_gb_h | sandbox_hours × agent_sandbox_vcpu / agent_sandbox_mem_gb |
| browser_hours | agent_runs × agent_browser_min_per_run ÷ 60 |
| tool_calls_k | agent_runs × agent_tool_calls_per_run ÷ 1000 |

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

## AI agents

Agent cost grows with runs, not requests: one run can make 5–50 model calls, start a sandbox and drive a browser. Leave the `agent_*` keys at 0 for services without agents; the workbook then hides them.

1. **Runs.** `agent_runs_per_dau` for user-triggered tasks, `agent_runs_fixed_month` for scheduled or background ones (nightly reports, monitors) that do not grow with users.
2. **Tokens per run.** Count every model call in the run: each turn re-sends the system prompt, tool definitions and the conversation so far, so input grows roughly with turns². Measure from a real trace when one exists (the API returns usage per call). Without one, turns × average context is the estimate; write the working in `traffic_profile_notes`.
3. **Cache.** `agent_cache_hit_ratio` is the share of input read from the prompt cache. Agents with a stable system prompt and tools commonly reach 0.5–0.9 when caching is turned on; 0 if it is not. Cache writes cost more than plain input on some providers: price the write share into the `llm_in_mtok` entry when it matters.
4. **One catalog entry per price.** A model is three entries — input, cached input, output — with drivers `llm_in_mtok`, `llm_cached_mtok`, `llm_out_mtok` and `unit_price_usd` per million tokens. Batch or flex pricing is a separate SKU.
5. **Sandboxes and browsers usually bill while alive, not while code runs.** Set `agent_sandbox_min_per_run` to the time the sandbox stays up, including waiting for the model, then check the provider's rule: some bill memory while idle but CPU only when active (AgentCore, Vercel Sandbox), some skip idle time between turns (Claude Managed Agents, Vertex AI Agent Engine), some have a minimum per session (5 minutes on Anthropic and OpenAI code execution). Per-second vCPU + memory pricing → two entries on `sandbox_vcpu_h` and `sandbox_gb_h`; per-session-hour pricing → one on `sandbox_hours`. Where only memory is billed during idle time, scale the vCPU entry with `qty_multiplier` (active share) and say so in `notes`.
6. **Managed runtimes** (AgentCore Runtime, Vertex AI Agent Engine, Azure AI Foundry Agent Service, Claude Managed Agents) bill the hosting on top of model tokens. Model the runtime on the sandbox drivers or `agent_runs`, and the tokens under `ai`.
7. **Concurrency.** Long-running agent sessions that hold a container use `concurrent` with `size_by`, like editors and game rooms.

Starting values when there are no traces (weak evidence — note "industry default"):

| Agent type | Runs/DAU/day | Input K tok/run | Output K tok/run | Cache hit | Sandbox min/run | Browser min/run | Tool calls/run |
|---|---|---|---|---|---|---|---|
| Chat assistant with tools | 5 | 15 | 1 | 0.6 | 0 | 0 | 0.5 |
| Research agent (web search) | 1 | 150 | 5 | 0.5 | 0 | 0 | 10 |
| Coding agent (sandbox) | 3 | 400 | 15 | 0.8 | 10 | 0 | 0 |
| Browser automation agent | 1 | 200 | 4 | 0.6 | 0 | 5 | 0 |
| Background/scheduled agent | 0 (use fixed) | 50 | 3 | 0.7 | 2 | 0 | 2 |
