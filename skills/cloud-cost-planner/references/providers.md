# Providers

URLs are starting points. If a page has moved, search for "<provider> <service> pricing <region>". The traits listed here are tendencies that help choose, not prices — always check prices.

## Contents
- Hyperscalers: AWS, Azure, GCP, Oracle
- Edge and developer platforms: Cloudflare, Vercel, Netlify, Fly.io, Render, Railway
- BaaS and managed DBs: Supabase, Firebase, Neon, PlanetScale, MongoDB Atlas, Upstash
- Developer tools: GitHub
- Asia: Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, NHN Cloud, KT Cloud
- Budget VPS: Hetzner, DigitalOcean, Vultr, Linode (Akamai)
- Region and regulation checklist

## Hyperscalers

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| AWS | https://aws.amazon.com/pricing/ · calculator https://calculator.aws/ · Price List API (bulk JSON, no auth) https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json | Breadth of services, Seoul/Tokyo/Osaka regions, mature managed services | Internet egress, NAT Gateway (hour + GB), hourly public IPv4, CloudWatch logs, inter-region transfer. Free Tier depends on the policy at account creation |
| Azure | https://azure.microsoft.com/pricing/ · Retail Prices API (no auth) `https://prices.azure.com/api/retail/prices?$filter=serviceName eq 'Virtual Machines' and armRegionName eq 'koreacentral'` | Microsoft 365/Entra integration, Korea Central/South, enterprise agreement discounts | Egress, managed disk tiers, per-GB Log Analytics |
| GCP | https://cloud.google.com/pricing · calculator https://cloud.google.com/products/calculator · Cloud Billing Catalog API (API key) | Cloud Run (per request), BigQuery, sustained-use discounts, Seoul region | Premium network tier egress, Cloud NAT, logging |
| Oracle (OCI) | https://www.oracle.com/cloud/price-list/ · https://www.oracle.com/cloud/costestimator.html | Generous Always Free, large free egress, Chuncheon/Seoul regions | Reclamation policy for free instances, smaller ecosystem |

## Edge and developer platforms

| Provider | Price sources | Strengths | Cost traps |
|---|---|---|---|
| Cloudflare | plans https://www.cloudflare.com/plans/ · Workers https://developers.cloudflare.com/workers/platform/pricing/ · R2 https://developers.cloudflare.com/r2/pricing/ · D1 https://developers.cloudflare.com/d1/platform/pricing/ · KV/Queues/Durable Objects: the pricing page in each product's docs | CDN/DNS/WAF included, zero-egress R2, per-request Workers, global edge | Workers Paid base fee, CPU-time billing, policy on large video/non-HTML traffic, some features need Pro/Business. If the user digs into Cloudflare product choice, use the `cloudflare` skill alongside |
| Vercel | https://vercel.com/pricing | Next.js deployment, preview deploys | Seat billing, bandwidth and function overage, image optimization charges |
| Netlify | https://www.netlify.com/pricing/ | Static sites, forms/identity | Bandwidth and build-minute overage |
| Fly.io | https://fly.io/docs/about/pricing/ | Containers close to users in many regions, incl. Tokyo | Volumes, IPv4 and egress billed separately |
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

## Region and regulation checklist

- **Users in mainland China**: hosting in a mainland region needs an ICP filing (takes weeks). Serving from Hong Kong/Seoul/Tokyo without one risks latency and blocking. Mainland + global makes multi-cloud natural.
- **Korean public sector and finance**: CSAP (public) and financial cloud guidelines → NCP/NHN/KT or certified regions of foreign providers only.
- **Japan**: notice for cross-border transfer under the APPI; public sector uses ISMAP-registered services.
- **EU user data**: GDPR data location and transfer conditions.
- **In-country data requirements**: check the country has a region, and that backups and logs also stay in-country.
- **Currency**: convert KRW/JPY/CNY prices to USD for `catalog`, and record the original price and rate in `notes`.
