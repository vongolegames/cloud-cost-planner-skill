# Capabilities and billing bases

Use these keys in `catalog[].capability`. Diagrams place nodes by key (edge → app → data, ops as dotted links).

| Key | Tier | What | Common billing basis (`driver`) | Easy to miss |
|---|---|---|---|---|
| dns | edge | Domains, DNS | fixed (hosted zone), requests_m (queries) | Yearly domain registration |
| cdn | edge | Static assets, cached transfer | cdn_gb | Price differs by region, per-request charges |
| waf | edge | Firewall, bots, DDoS | fixed + requests_m | Per-rule charges |
| edge | edge | Edge functions (Workers etc.) | requests_m, fn_gb_s | CPU time |
| lb | edge | Load balancer | fixed (hourly) + egress_gb/LCU | Always-on hourly charge weighs heavily at MVP scale |
| ai_gateway | edge | AI gateway in front of model APIs (Cloudflare AI Gateway, Vercel AI Gateway) | requests_m, or a % markup on tokens | Markup on top of model prices; log retention |
| compute | app | VM/VPS | instances | Public IP, disks (separate item), reserved discounts |
| container | app | ECS/Cloud Run/Container Apps/Fly | instances, or requests_m + fn_gb_s | Cost of keeping minimum instances warm |
| serverless | app | Lambda/Functions | requests_m + fn_gb_s | Provisioned concurrency to avoid cold starts |
| api_gateway | app | API Gateway | requests_m | Per-request price is often higher than the function's |
| baas | app | Supabase/Firebase plans | fixed (+ mau overage) | The plan's base fee is effectively the floor |
| agent_runtime | app | Managed agent hosting (Bedrock AgentCore Runtime, Vertex AI Agent Engine, Azure AI Foundry Agent Service, Claude Managed Agents, LangGraph Platform, Cloudflare Agents on Durable Objects) | sandbox_vcpu_h + sandbox_gb_h, agent_runs, concurrent, or fixed | Session time billed while waiting on the model; idle timeouts; per-deployment base fees |
| sandbox | app | Code-execution sandboxes (E2B, Modal, Daytona, Vercel Sandbox, Cloudflare Sandbox, AgentCore Code Interpreter, OpenAI/Anthropic code execution) | sandbox_hours, or sandbox_vcpu_h + sandbox_gb_h | Billed until killed, not until the code finishes; minimum session length; storage of paused sandboxes |
| browser | app | Cloud browsers for agents (Browserbase, Cloudflare Browser Rendering, AgentCore Browser) | browser_hours | Concurrency caps per plan; proxies and CAPTCHA solving billed apart |
| db | data | Managed RDB/NoSQL | instances (fixed) + db_gb | Replicas and multi-AZ ×2, backup storage, IOPS |
| cache | data | Redis/Memcached | fixed or requests_m | Nodes bill around the clock |
| storage | data | Object storage | storage_gb (+ requests_m) | Request charges, storage class |
| queue | data | Queues, streams | requests_m | |
| search | data | Search engine | instances/fixed | Minimum node size |
| auth | data | Authentication | mau | Per-MAU price can drive cost growth |
| ai | data | LLM/embeddings/inference | llm_in_mtok, llm_cached_mtok, llm_out_mtok (agents); requests_m with a token conversion (simple features) | One model needs three catalog entries for agents (input, cached input, output). Long context tiers, cache writes, batch discounts |
| agent_tools | data | Separately billed agent tools (web search, file search, grounding) | tool_calls_k | Results also add input tokens to the next model call |
| vector | data | Vector stores and agent memory (AgentCore Memory, OpenAI file search storage, Vectorize, pgvector) | storage_gb, requests_m, or agent_runs | Per-day storage charges; embedding tokens counted under `ai` |
| email | data | Sending email | requests_m (messages) | |
| realtime | data | WebSocket/Realtime | mau or concurrent connections | Concurrent connection caps |
| backup | data | Backups, snapshots | storage_gb | Retention period |
| egress | data | Internet transfer (provider-wide) | egress_gb | The main driver of cost growth on hyperscalers |
| network | ops | NAT, inter-provider transfer, dedicated lines | fixed + egress_gb | Always include it for multi-cloud |
| ci_cd | ops | CI minutes, artifacts | fixed or seats | OS multipliers |
| registry | ops | Container registry | storage_gb | |
| monitoring | ops | Logs, metrics, APM | fixed, or log GB proportional to egress_gb | Per-GB log ingestion |
| support | ops | Support plan | fixed or % of spend | Approximate a % charge as fixed |
| ops | ops | Ops staff time (optional) | fixed | When comparing multi-cloud or self-hosting |
| migration | ops | Migration tools, dedicated lines (monthly part) | fixed | One-time costs go in `phases[].one_time` |

You may add keys if needed. A key outside the four tiers above is drawn on the data side, so prefer an existing key.
