# Capabilities and billing bases

Use these keys in `catalog[].capability`. Diagrams place nodes by key (edge → app → data, ops as dotted links).

| Key | Tier | What | Common billing basis (`driver`) | Easy to miss |
|---|---|---|---|---|
| dns | edge | Domains, DNS | fixed (hosted zone), requests_m (queries) | Yearly domain registration |
| cdn | edge | Static assets, cached transfer | cdn_gb | Price differs by region, per-request charges |
| waf | edge | Firewall, bots, DDoS | fixed + requests_m | Per-rule charges |
| edge | edge | Edge functions (Workers etc.) | requests_m, fn_gb_s | CPU time |
| lb | edge | Load balancer | fixed (hourly) + egress_gb/LCU | Always-on hourly charge weighs heavily at MVP scale |
| compute | app | VM/VPS | instances | Public IP, disks (separate item), reserved discounts |
| container | app | ECS/Cloud Run/Container Apps/Fly | instances, or requests_m + fn_gb_s | Cost of keeping minimum instances warm |
| serverless | app | Lambda/Functions | requests_m + fn_gb_s | Provisioned concurrency to avoid cold starts |
| api_gateway | app | API Gateway | requests_m | Per-request price is often higher than the function's |
| baas | app | Supabase/Firebase plans | fixed (+ mau overage) | The plan's base fee is effectively the floor |
| db | data | Managed RDB/NoSQL | instances (fixed) + db_gb | Replicas and multi-AZ ×2, backup storage, IOPS |
| cache | data | Redis/Memcached | fixed or requests_m | Nodes bill around the clock |
| storage | data | Object storage | storage_gb (+ requests_m) | Request charges, storage class |
| queue | data | Queues, streams | requests_m | |
| search | data | Search engine | instances/fixed | Minimum node size |
| auth | data | Authentication | mau | Per-MAU price can drive cost growth |
| ai | data | LLM/embeddings/inference | requests_m or a token conversion | Fold token price × tokens per request into `unit_price_usd` |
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
