# Providers

URLs are starting points. If a page has moved, search for "<provider> <service> pricing <region>". The traits listed here are tendencies that help choose, not prices — always check prices.

## Contents
- Hyperscalers: AWS, Azure, GCP, Oracle
- Edge and developer platforms: Cloudflare, Vercel, Netlify, Fly.io, Render, Railway
- BaaS and managed DBs: Supabase, Firebase, Neon, PlanetScale, MongoDB Atlas, Upstash
- Developer tools: GitHub
- Asia: Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, NHN Cloud, KT Cloud
- Budget VPS: Hetzner, DigitalOcean, Vultr, Linode (Akamai)
- Agent clouds: model APIs, managed agent runtimes, sandboxes, cloud browsers, AI gateways
- Region and regulation checklist

## Hyperscalers

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| AWS | https://aws.amazon.com/pricing/ · calculator https://calculator.aws/ · Price List API (bulk JSON/CSV, no auth) https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json — checked by `scripts/check_prices.py` via `price_api` | Breadth of services, Seoul/Tokyo/Osaka regions, mature managed services | Internet egress, NAT Gateway (hour + GB), hourly public IPv4, CloudWatch logs, inter-region transfer. Free Tier depends on the policy at account creation |
| Azure | https://azure.microsoft.com/pricing/ · Retail Prices API (no auth) `https://prices.azure.com/api/retail/prices?$filter=serviceName eq 'Virtual Machines' and armRegionName eq 'koreacentral'` — checked by `scripts/check_prices.py` via `price_api` | Microsoft 365/Entra integration, Korea Central/South, enterprise agreement discounts | Egress, managed disk tiers, per-GB Log Analytics |
| GCP | https://cloud.google.com/pricing · calculator https://cloud.google.com/products/calculator · Cloud Billing Catalog API (API key) | Cloud Run (per request), BigQuery, sustained-use discounts, Seoul region | Premium network tier egress, Cloud NAT, logging |
| Oracle (OCI) | https://www.oracle.com/cloud/price-list/ · https://www.oracle.com/cloud/costestimator.html | Generous Always Free, large free egress, Chuncheon/Seoul regions | Reclamation policy for free instances, smaller ecosystem |

## Edge and developer platforms

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| Cloudflare | plans https://www.cloudflare.com/plans/ · Workers https://developers.cloudflare.com/workers/platform/pricing/ · R2 https://developers.cloudflare.com/r2/pricing/ · D1 https://developers.cloudflare.com/d1/platform/pricing/ · KV/Queues/Durable Objects: the pricing page in each product's docs | CDN/DNS/WAF included, zero-egress R2, per-request Workers, global edge | Workers Paid base fee, CPU-time billing, policy on large video/non-HTML traffic, some features need Pro/Business. If the user digs into Cloudflare product choice, use the `cloudflare` skill alongside |
| Vercel | https://vercel.com/pricing | Next.js deployment, preview deploys | Seat billing, bandwidth and function overage, image optimization charges |
| Netlify | https://www.netlify.com/pricing/ | Static sites, forms/identity | Bandwidth and build-minute overage |
| Fly.io | https://docs.fly.io/about/pricing | Containers close to users in many regions, incl. Tokyo | Volumes, IPv4 and egress billed separately |
| Render / Railway | https://render.com/pricing · https://railway.com/pricing | Simple PaaS | Instances bill continuously, fewer regions |

## BaaS and managed DBs

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| Supabase | https://supabase.com/pricing | Postgres + Auth + Storage + Realtime + Edge Functions in one, Seoul region | Plan fee + compute add-on (instance size), MAU overage, egress/storage overage, billed per project |
| Firebase | https://firebase.google.com/pricing | Mobile SDKs, Auth, FCM | Firestore per-read/write charges climb fast with MAU |
| Neon | https://neon.com/pricing | Serverless Postgres, branching, scale to zero | Compute hours, storage |
| PlanetScale | https://planetscale.com/pricing | Managed MySQL (Vitess)/Postgres | Lowest plan price |
| MongoDB Atlas | https://www.mongodb.com/pricing | Managed document DB | Stepwise cluster tiers |
| Upstash | https://upstash.com/pricing | Per-request Redis/Kafka/QStash | At high request counts a fixed plan is cheaper |

## Developer tools

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| GitHub | https://github.com/pricing · Actions/Packages/Codespaces billing in the GitHub Docs "billing" pages (search: "GitHub Actions billing minutes") | Seats + Actions minutes + storage, Pages (static) | Per-OS minute multipliers (macOS is far more), larger runners, artifact storage, Codespaces core hours |

## Asia

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| Tencent Cloud | international https://www.tencentcloud.com/pricing · China https://cloud.tencent.com/ (each product's "购买指南/计费") | Mainland China, Hong Kong, Seoul, Tokyo regions; game services (GME, game servers) | Mainland hosting needs an ICP filing, mainland↔overseas line quality, international and China sites price differently |
| Alibaba Cloud | https://www.alibabacloud.com/pricing | Largest in mainland China, international regions | ICP, separate international and China accounts |
| GMO (ConoHa etc.) | ConoHa VPS https://www.conoha.jp/vps/pricing/ · other GMO cloud products: search "GMO クラウド 料金", "ConoHa WING 料金", "GMO GPUクラウド 料金" | Low-cost VPS in Japan, flat yen pricing, Japanese billing and support | Yen prices → apply the exchange rate, fewer managed services |
| Sakura Internet | https://cloud.sakura.ad.jp/ (料金) | Data in Japan, accepted for Japanese government cloud | Yen, fewer managed services |
| Naver Cloud (NCP) | https://www.ncloud.com/charge/price | Korean public sector (CSAP), Korean support, data in Korea | KRW prices (exchange rate runs the other way), few global regions |
| NHN Cloud | https://www.nhncloud.com/kr/pricing | Korean public sector, games | KRW |
| KT Cloud | https://cloud.kt.com/ (pricing) | Korean public sector, network lines | KRW |

## Budget VPS

| Provider | Price sources | Notes |
|---|---|---|
| Hetzner | https://www.hetzner.com/cloud | Europe, US, Singapore. Check latency for Asian users. Large included traffic |
| DigitalOcean | https://www.digitalocean.com/pricing | Singapore, Bangalore and more; simple flat pricing |
| Vultr | https://www.vultr.com/pricing/ | Seoul and Tokyo regions |
| Linode (Akamai) | https://www.linode.com/pricing/ | Tokyo, Singapore, Osaka and more |

## Agent clouds

Default candidates whenever the project runs AI agents or calls a model API. Billing units below were read on each official page on 2026-12-09; prices themselves must still be checked per run. Drivers are from `references/usage-model.md`.

### Model APIs (`ai`)

| Provider | Price source | Billing units → drivers | Cost traps |
|---|---|---|---|
| Anthropic (Claude API) | https://platform.claude.com/docs/en/about-claude/pricing | Per 1M input / output tokens → `llm_in_mtok`, `llm_out_mtok`; cache reads → `llm_cached_mtok`; cache writes at a multiple of input (5-minute and 1-hour TTLs); Batch discount; separate rates for fast mode and US-only inference | No free tier. Tool definitions and tool results count as input. Newer tokenizers produce more tokens for the same text — measure with the model you price. Some models charge a higher rate above a prompt-length threshold |
| OpenAI | https://developers.openai.com/api/docs/pricing | Per 1M input / cached input / output tokens; long-context rate above a threshold; service tiers (Standard, Batch, Flex, Priority and others) as separate SKUs | Data residency and other deployment options add a percentage. Built-in tool output is billed at the model's token rates |
| Google (Gemini API) | https://aistudio.google.com/docs/pricing | Per 1M input / output tokens (thinking tokens bill as output); higher rate above a context threshold on some models; cache reads + cache storage per 1M tokens per hour; Batch/Flex/Priority | Free tier only on some models. Cache storage accrues by the hour. Search grounding billed per 1K requests, and one request can bill several queries |
| AWS (Amazon Bedrock) | https://aws.amazon.com/bedrock/pricing/ | Per 1M input / output tokens per model, cache read/write, Standard/Flex/Priority; Provisioned Throughput per model-unit-hour | Provisioned Throughput bills whether used or not. Prices differ by region and cross-region inference scope. Guardrails round up per 1,000 characters |
| Azure (Azure OpenAI in Foundry) | https://azure.microsoft.com/en-us/pricing/details/cognitive-services/openai-service/ | Per 1M tokens (incl. cached input) by deployment type (Global / Data Zone / Regional); Batch; PTU per hour | The page can render prices as "$-": use the Retail Prices API (see Hyperscalers) instead. PTU has a minimum and bills unused |
| Cloudflare (Workers AI) | https://developers.cloudflare.com/workers-ai/platform/pricing/ | Neurons, with per-model 1M-token equivalents | Daily free Neurons; on the Free plan going over fails instead of billing. Some models are Paid-only |

### Managed agent runtimes (`agent_runtime`)

| Provider | Price source | Billing units → drivers | Cost traps |
|---|---|---|---|
| Anthropic (Claude Managed Agents) | https://platform.claude.com/docs/en/about-claude/pricing | Model tokens + session-hours counted only while running → `sandbox_hours` | No Batch discount on agent tokens. Replaces separate code-execution container charges |
| AWS (Bedrock AgentCore) | https://aws.amazon.com/bedrock/agentcore/pricing/ | Runtime, Browser and Code Interpreter: vCPU-hours + GB-hours per second → `sandbox_vcpu_h`, `sandbox_gb_h` (Browser: `browser_hours` converted to vCPU/GB-h); Memory per GB ingested/stored/retrieved and per 1K records; Gateway per 1K calls; Identity per 1K token requests | CPU is free while waiting on I/O but memory is not. Instance-based runtimes bill all the time plus EBS. CloudWatch logs add up separately |
| Google (Vertex AI Agent Engine / Agent Runtime) | https://cloud.google.com/vertex-ai/pricing (now titled "Gemini platform pricing") | Agent compute vCPU-hours + memory GiB-hours → `sandbox_vcpu_h`, `sandbox_gb_h` (code execution and computer use bill on the same SKUs); Sessions and Memory Bank: storage GiB-month + operations converted to vCPU-hours | Idle time between turns is not billed. Memory Bank's generation and embedding tokens bill separately. Free allowance not confirmed — check the page |
| Azure (Foundry Agent Service) | https://azure.microsoft.com/en-us/pricing/details/azure-ai-agent-service/ | Prompt agents: no runtime charge (tokens only). Hosted agents: vCPU-hours + GiB-hours. File search per GB-day, code interpreter per session, web search per 1K transactions | Model tokens, Bing grounding and connectors all bill separately. Code-interpreter sessions stay open (default 1 hour) and each thread gets its own |
| Cloudflare (Agents SDK on Durable Objects) | https://developers.cloudflare.com/durable-objects/platform/pricing/ | Requests → `requests_m`; wall-clock duration in GB-s at a fixed 128 MB per object; SQLite rows read/written + GB-month | An accepted WebSocket bills duration the whole time it is open unless the Hibernation API is used. Every RPC call counts as a request |
| LangChain (LangSmith Deployment / Agent Server) | https://www.langchain.com/pricing | Seats; traces by retention; runtime and DB vCPU-hours + GiB-hours | Dedicated servers are always on; serverless scales to zero. Invited users count as seats |

### Sandboxes and code execution (`sandbox`)

| Provider | Price source | Billing units → drivers | Cost traps |
|---|---|---|---|
| Anthropic (code execution tool) | https://platform.claude.com/docs/en/about-claude/pricing | Container-hours → `sandbox_hours` | Monthly free hours per organization; free when used with web search/fetch. Minimum 5 minutes per execution. Attaching files can start billing without a tool call |
| OpenAI (Code Interpreter / hosted shell) | https://developers.openai.com/api/docs/pricing | Per container session by memory size, per minute → `sandbox_hours` | Minimum 5 minutes |
| E2B | https://e2b.dev/pricing | vCPU-seconds + GiB-seconds → `sandbox_vcpu_h`, `sandbox_gb_h`; paid plans add a monthly fee | Session length capped by plan. Billing of paused sandboxes not stated on the page |
| Modal | https://modal.com/pricing | Physical-core-seconds (1 core = 2 vCPU), GiB-seconds, GPU-seconds, volumes, egress | Sandboxes use the non-preemptible rate (a multiple of base). Region pinning multiplies price. Scaledown idle time after the last input is billed. Billed on the larger of requested and used |
| Daytona | https://www.daytona.io/pricing · https://www.daytona.io/docs/en/billing | vCPU, RAM and disk per second | Disk keeps billing while stopped; archived sandboxes do not |
| Vercel Sandbox | https://vercel.com/docs/sandbox/pricing | Active CPU-hours (I/O wait excluded) → `sandbox_vcpu_h`; provisioned memory GB-hours → `sandbox_gb_h`; per 1M creations; transfer GB; snapshot/drive storage | Memory bills while idle. Snapshots kept 30 days by default. Rates vary by region |
| Cloudflare (Containers / Sandbox SDK) | https://developers.cloudflare.com/containers/pricing/ · https://developers.cloudflare.com/sandbox/platform/pricing/ | Memory GiB-s (provisioned), vCPU-s (used), disk GB-s, egress GB; the Sandbox SDK is billed as Containers + Durable Objects + Workers | Bills until the container sleeps. Durable Object and Workers charges come on top |
| LangChain Sandboxes | https://www.langchain.com/pricing | vCPU-hours, GiB-hours, GiB storage | |

### Cloud browsers (`browser`)

| Provider | Price source | Billing units → drivers | Cost traps |
|---|---|---|---|
| Browserbase | https://www.browserbase.com/pricing | Browser-hours (per ms, rate by size) → `browser_hours`; proxy GB; search/fetch per 1K calls | Overage bills automatically with no cap |
| Cloudflare Browser Rendering | https://developers.cloudflare.com/browser-rendering/pricing/ | Browser-hours → `browser_hours` + concurrent browsers (monthly average of daily peaks) as a second, `fixed` or `concurrent` entry | Session-based use bills both time and concurrency. Script sessions can stay open after the script ends |
| AWS AgentCore Browser | https://aws.amazon.com/bedrock/agentcore/pricing/ | vCPU-hours + GB-hours | See AgentCore above |

### Agent tools, memory and gateways (`agent_tools`, `vector`, `ai_gateway`)

| Product | Price source | Billing units → drivers | Cost traps |
|---|---|---|---|
| Anthropic web search / web fetch | https://platform.claude.com/docs/en/about-claude/pricing | Search per 1K → `tool_calls_k`, plus result tokens; fetch is tokens only | Results stay in context and are re-billed as input on later turns |
| OpenAI web search / file search | https://developers.openai.com/api/docs/pricing | Web search per 1K calls + content tokens → `tool_calls_k`; file search storage per GB-day → `vector`, plus per 1K calls | Some models bill each search as a fixed block of input tokens |
| Gemini grounding with Search | https://aistudio.google.com/docs/pricing | Per 1K grounded requests → `tool_calls_k` | Monthly free allowance; several queries per request may bill |
| AWS AgentCore Memory / Gateway | https://aws.amazon.com/bedrock/agentcore/pricing/ | Memory per GB and per 1K records; Gateway per 1K calls | Minimum billed size per memory event |
| Cloudflare AI Gateway | https://developers.cloudflare.com/ai-gateway/reference/pricing/ | Core features free; fee on Unified Billing credit purchases | Logs for newer gateways bill as Workers Logs |
| Vercel AI Gateway | https://vercel.com/docs/ai-gateway/pricing | Provider list prices without markup | Free monthly credit ends once credits are purchased. Add-ons (regional endpoints, BYOK without fallback) charge extra |

## Region and regulation checklist

- **Users in mainland China**: hosting in a mainland region needs an ICP filing (takes weeks). Serving from Hong Kong/Seoul/Tokyo without one risks latency and blocking. Mainland + global makes multi-cloud natural.
- **Korean public sector and finance**: CSAP (public) and financial cloud guidelines → NCP/NHN/KT or certified regions of foreign providers only.
- **Japan**: notice for cross-border transfer under the APPI; public sector uses ISMAP-registered services.
- **EU user data**: GDPR data location and transfer conditions.
- **In-country data requirements**: check the country has a region, and that backups and logs also stay in-country.
- **Currency**: convert KRW/JPY/CNY prices to USD for `catalog`, and record the original price and rate in `notes`.
