---
name: cloud-cost-planner
description: Takes a project's service region, requirements, stack and budget, researches capability–price pairs across clouds (AWS, Azure, GCP, GitHub, Cloudflare, Supabase, Vercel, Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, Oracle, Hetzner and more) and agent clouds (model APIs from Anthropic, OpenAI, Google, Bedrock and Azure; managed agent runtimes; code sandboxes such as E2B, Modal, Daytona; cloud browsers) from official price lists, decides single vs multi-cloud, and proposes lowest-cost, best-performance and budget-fit setups with their cost structure. Computes how cost changes across phases (MVP, on-prem → cloud migration, scale-up) and how it grows with DAU/MAU, and outputs an Excel workbook and architecture diagrams. Use it for requests like "compare cloud costs", "infrastructure estimate", "AWS vs Cloudflare", "how much will hosting cost", "which cloud should we use", "multi-cloud setup", "migration cost", "what happens to cost as MAU grows", "plan our infra budget", "how much will our AI agent cost to run", "LLM token cost per user", or "클라우드 비용 비교", "서버비 얼마나 나와", "인프라 견적", "에이전트 운영비", "LLM 토큰 비용", "クラウド費用 比較" — even when no provider is named.
---

# Cloud Cost Planner

Turn a project's conditions into one cost model (`plan.json`): **capability → service → unit price → usage → monthly cost**. Workbook and diagrams are generated from that model, never typed in by hand, because changing one price or one assumption must update every option, phase and scale table at once.

Reply to the user in their language. Set `project.locale` in `plan.json` to match (`"en"` or `"ko"`; other languages fall back to `"en"` unless a block is added to `scripts/i18n.py`) so the workbook, dashboard and diagram labels come out in that language too. Write the free text in `plan.json` (labels, rationale, notes) in the same language.

## 0. Every run: refresh stale prices and the exchange rate first

Prices and exchange rates move. Whenever this skill runs on an existing `plan.json` (re-running, revising, or reusing prices from earlier work), check it before anything else:

```bash
python3 <skill>/scripts/costlib.py plan.json --check
```

It lists every price whose `as_of` is older than `freshness.price_max_age_days` (default 30) and an exchange rate older than `freshness.rate_max_age_days` (default 7) or missing its source/date. Fix each before continuing:

- **Entries with `price_api`** (AWS and Azure SKUs): `python3 <skill>/scripts/check_prices.py plan.json --write` re-reads them from the public AWS Price List and Azure Retail Prices APIs and refreshes the price, `price_quote`, `source` and `as_of` in one step. Run it first; it prints old → new for every price that moved. An entry it cannot resolve to one row (`✗`) needs its `price_api` fixed, not a guessed number.
- **Stale price**: reopen its `source` (the official page/API), and update the price, `price_quote` and `as_of`. If the page moved, find the current official page and update `source` too. Same rules as section 4 — never just bump the date without re-reading the page.
- **Exchange rate**: `python3 <skill>/scripts/update_rate.py plan.json --write` fetches the official ECB reference rate and writes `usd_to_display`, `as_of`, `source`. For a currency the ECB does not publish, take it from that country's central bank. Leave a rate the user set on purpose (`currency.fixed: true`).
- Then update `price_as_of` and tell the user what changed (old → new for every price that moved, and the rate). If a change flips the recommendation, say so.

The build scripts run the same check and refuse to build final outputs while anything is stale, so this step cannot be skipped by accident.

## 1. Gather inputs

| Input | Examples | If missing |
|---|---|---|
| Service region | Korea, Japan, mainland China, global | Always ask: regions, regulation and candidates depend on it |
| Requirements | real-time chat, image upload, payments, 99.9% availability, in-country data | Ask. Separate must-haves from nice-to-haves |
| Stack | Next.js + NestJS + PostgreSQL, game server, Python batch jobs | Ask. Check whether it containerizes and whether it is stateful |
| Budget | $500/month, $10k upfront + $1k/month | Ask. Confirm the currency |
| Phases | MVP / migration / scale-up | Default: MVP and scale-up. Add migration if there is on-prem today |
| Expected scale | 2k DAU, 10k MAU → 100k MAU in a year | Ask per phase; if unknown, propose an industry default and mark it as an assumption |
| On-prem today (migration) | servers, monthly running cost, data size | Ask when there is a migration phase |
| Presentation | a skill the user has, e.g. `xlsx`, `dataviz`, `pptx`, `docs` | Default scripts: workbook + dashboard |

Ask everything in one go. For anything left unanswered, use a sensible default and say so in the "Assumptions & sources" output.

## 2. Requirements → capabilities

Break requirements into capabilities that have a billing unit. Capability keys and common billing traps are in `references/capability-taxonomy.md`. Example: "image upload" → `storage` (GB-month) + `cdn` (GB transferred) + maybe `serverless` (resizing). Easy to miss: NAT and load balancers (`network`, `lb`), backups, logs and monitoring, CI minutes, support plans, domains and certificates.

**AI agents and LLM features** are capabilities like any other: `ai` (model tokens), `agent_runtime` (managed agent hosting), `sandbox` (code execution), `browser` (cloud browsers), `agent_tools` (web search and other per-call tools), `vector` (memory and retrieval), `ai_gateway`. Treat an agent product as part of the stack whenever the project runs agents or calls a model API, even if the user only asked about servers: tokens are often the largest line once usage grows.

## 3. Pick candidate providers

Filter by region and regulation first using `references/providers.md` (e.g. mainland China needs an ICP filing, so Tencent/Alibaba mainland regions are effectively required; Korean public sector needs CSAP-certified providers). Then keep 2–4 candidates per capability. Always include providers the user mentioned. For agent capabilities, the default candidates are in the "Agent clouds" section of `references/providers.md`: compare at least two model providers (including the same model through a hyperscaler, e.g. Claude on Bedrock or Vertex AI, when the rest of the stack lives there) and at least two sandbox or runtime options.

## 4. Capability–price pairs — official price lists only

These outputs drive budget decisions. Prices from memory, blogs, comparison sites or stale search snippets are often wrong, and one wrong price can flip the ranking of options. So **every price is checked directly on the provider's own pricing page or official pricing API.** No exceptions.

- Sources: the official pages and APIs in `references/providers.md`. Prefer public APIs where they exist (Azure Retail Prices API, AWS Price List bulk JSON). Third-party write-ups, blogs, community answers and non-provider calculators are not sources: use them only as leads, then re-check the number on the official page.
- Fill four fields for each catalog entry. If any is missing, the scripts refuse to build final outputs.
  - `verified: true`
  - `source`: the official page/API URL where that number actually appears
  - `as_of`: the date you checked
  - `price_quote`: the price text exactly as the page shows it (e.g. `"t4g.small $0.0208 per Hour"`, `"R2 Standard storage $0.015 / GB-month"`). Put monthly conversions and exchange-rate math in `notes`.
- **For AWS and Azure, add a `price_api` block** to each catalog entry (format in `references/plan-schema.md`) so the price can be checked by script instead of by reading pages. `python3 <skill>/scripts/check_prices.py --find aws <offer code> <region> "<text>"` (e.g. `--find aws AmazonEC2 ap-northeast-2 "t4g.small"`) or `--find azure "<OData filter>"` lists the rows to match; then `check_prices.py plan.json --write` fills the price and the four fields from the API. Check that the row is the one you meant (OS, tenancy, on-demand), and keep anything the API does not have (free allowances, plan quotas) from the official page.
- If a page cannot be opened (login, geo-block, client-side rendering) or the number cannot be found, do not fill in an estimate. Tell the user which item is blocked and why, then retry via an alternative SKU, the official API or another official document. If that still fails, get the value from the user and record that in `notes`.
- Build with `--draft` only when an internal draft is truly needed. The workbook and dashboard titles are then marked "DRAFT · unverified or stale prices", and the reply must say clearly that it is a draft.
- If subagents are available, research providers in parallel. Pass them the same four-field, official-pages-only rule, and spot-check a few returned `price_quote`s against their `source` yourself.

If the display currency is not USD, get the exchange rate the same way: `scripts/update_rate.py` (official ECB reference rate) or the country's central bank, with `as_of` and `source`. Do not use a remembered rate.

Use regional prices (Seoul `ap-northeast-2` costs more than N. Virginia). Check free allowances, tiered prices and minimum charges on the official page too — at small scale they decide most of the bill.

## 5. Usage model

Derive requests, transfer, storage and peak RPS from a single MAU figure. Formulas and industry defaults are in `references/usage-model.md`. Put values in `traffic_profile` and one line of justification per value in `traffic_profile_notes`. Measured numbers from the user (current traffic, average response size) override defaults.

For services that **hold large per-session state in memory** — collaborative editing, drawing engines, game rooms — peak concurrent sessions, not RPS, decide server size. Model them with `concurrent_ratio` and `size_by` (see "Services sized by memory per session" in `references/usage-model.md`). If there is a current server, read its real specs and memory use (read-only, e.g. over SSH) and use them as the baseline.

For **AI agents**, model runs, tokens per run, cache hit share, sandbox and browser minutes per run with the `agent_*` keys (see "AI agents" in `references/usage-model.md`). Ask for a real trace or the API's usage numbers if the agent exists; token counts are the most uncertain input, so show the cost at the low and high end of the estimate when they are guessed.

## 6. Three options and the single/multi decision

If there is existing infrastructure, add a `current` option as the baseline. Look up its hidden required costs in official docs too (e.g. a paid plan needed for sending email).

| Option | Rule |
|---|---|
| Lowest cost | Meets must-haves only. Free allowances, single AZ, serverless/BaaS; accepts more ops burden |
| Best performance | Region close to users, multi-AZ, edge caching, read replicas, managed services. No cost ceiling, but no waste |
| Budget fit | Maximizes performance and reliability while staying within budget at the target phase MAU. Also report the MAU at which it breaks the budget |

Decide single vs multi-cloud with the points below, and write the decision and reasons in `decision`:
- **Multi wins when**: one provider cannot cover the regions (mainland China + global); one capability has a large price gap (heavy transfer → put zero-egress Cloudflare R2/CDN in front); a BaaS (Supabase etc.) cuts development time a lot.
- **Multi costs**: inter-cloud transfer, more bills, accounts and IAM to run, more failure points. When going multi, add inter-provider transfer as its own `network` item, and ops time as an `ops` item if it matters.
- If the difference is small, recommend single. Simplicity is a cost too.

If the budget-fit option cannot fit the budget, do not force it. State what would have to go for it to fit (e.g. drop multi-AZ → saves X per month).

## 7. Phases and scale

- **MVP**: low MAU, lowest-cost or budget-fit option. Free allowances can make cost look unrealistically low, so say where they run out.
- **Migration (on-prem → cloud)**: set `onprem_monthly_usd` (current running cost: hardware depreciation, space/power, lines, share of staff) and one-time costs (data transfer, double running during cut-over, refactoring/consulting, dedicated lines). The scripts compute monthly savings and payback period. If cloud costs more, say so — the reason to migrate may not be cost.
- **Scale-up**: high MAU, best-performance or budget-fit option plus new capabilities (search, AI, replicas). Use `upgrades` to switch SKUs by MAU range.
- **Cost growth by scale**: for each `scale_tiers` value (default 1k/10k/100k/1M MAU) compute monthly cost, multiple of the first tier, and cost per 1,000 MAU. A cost multiple below the user multiple means economies of scale (fixed-cost heavy); similar means linear (transfer- and request-billed). Point out which capability drives the growth.
- **Capacity-limit MAU**: looking only at the over-budget MAU makes a "cheap but cannot cope" setup look good. Also compute the MAU at which even the largest `size_by` step is not enough. With a current setup, this is often the most important result.

## 8. Write plan.json → compute → outputs

Format: `references/plan-schema.md`; full example: `assets/example-plan.json`. Create `plan.json` in the working folder, then:

```bash
python3 <skill>/scripts/check_prices.py plan.json --write          # AWS/Azure entries with price_api, from the price APIs
python3 <skill>/scripts/costlib.py plan.json --check               # prices and rate verified and current?
python3 <skill>/scripts/update_rate.py plan.json --write           # only if the display currency is not USD
python3 <skill>/scripts/costlib.py plan.json                       # markdown summary to check the numbers
uv run --script <skill>/scripts/build_workbook.py plan.json cloud-cost.xlsx
python3 <skill>/scripts/build_diagrams.py plan.json diagrams/       # .mmd diagrams + dashboard.html
```

Without `uv`, `pip install openpyxl` and run with `python3`. Both build scripts list unverified or stale prices and a missing or stale exchange rate, and stop (sections 0 and 4). Read the `costlib.py` summary first and look for odd numbers (one item dominating the total, a required capability at $0, unrealistic instance counts) before building outputs.

**If the user names a presentation skill**, load it and follow it. Keep the data from `plan.json` and the `costlib.py` results (`config_cost`, `phase_table`, `scale_table`); only the presentation goes to that skill. E.g. `xlsx` → build the workbook under that skill's rules, `dataviz` → chart design, `pptx` → a deck, `docs`/artifacts → a shareable document. Without one, use the two scripts above.

Workbook sheets: summary / options compared / one detail sheet per option / cost by phase (stacked bars) / cost by scale (multipliers, cost per 1k MAU, log curve, over-budget MAU) / capability-price pairs / assumptions & sources. Changing the exchange-rate cell on the summary sheet recalculates every local-currency column. The display currency defaults to KRW for `ko` and USD for `en`; set `project.currency` to change it. A non-USD rate must carry `as_of` and `source` (section 0).

## 9. Reply format

Keep the chat reply short and decision-focused:

1. One-line conclusion: recommended option, single/multi, monthly cost at the base MAU (USD, plus local currency if it is not USD)
2. Options table (monthly cost, vs budget, over-budget MAU, capacity-limit MAU, one-line difference). Put the current setup first if there is one
3. Cost by phase; payback period for a migration
4. Scale: where cost climbs steeply and which capability drives it
5. Price sources (official page per provider, date checked) and the exchange rate with its date. If prices or the rate were refreshed in this run, list what changed. If it is a draft, say so first
6. Links to the output files

Add one line noting that prices are as of the check date and vary with tax, exchange rates, commitments (RI/Savings Plans/CUD) and support plans. If commitment discounts were applied, say where.
