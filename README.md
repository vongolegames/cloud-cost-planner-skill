# cloud-cost-planner

A Claude skill that takes a project's service region, requirements, stack and budget, researches **capability–price pairs from official price lists only** — including agent clouds (model APIs, managed agent runtimes, code sandboxes, cloud browsers) — decides single vs multi-cloud, and proposes three setups — lowest cost, best performance, budget fit — with their cost structure. It also shows how cost changes by project phase and by MAU, as an Excel workbook, Mermaid architecture diagrams and an HTML dashboard.

Outputs come in English or Korean (`project.locale`), following the language you ask in.

> 한국어: 서비스 지역·요구 사항·스택·예산을 받아 공식 가격표로 클라우드와 에이전트 클라우드(모델 API·에이전트 런타임·샌드박스·클라우드 브라우저) 비용을 비교하고 최저 비용·최고 성능·예산 적정 구성안을 제안합니다. 한국어로 요청하면 엑셀·대시보드도 한국어(원화 표시)로 나옵니다.

## What it does

1. Gathers inputs: service region, requirements, stack, budget, phases (MVP, migration, scale-up), expected DAU/MAU, current infrastructure
2. Breaks requirements into billable capabilities (including easy-to-miss items such as NAT, backups, logs)
3. Filters candidate providers by region and regulation (mainland China ICP, Korean public-sector CSAP, …)
4. **Checks every price on the provider's official pricing page or API** — each entry keeps its source URL, check date and a verbatim price quote
5. Builds a usage model that derives requests, transfer, storage, peak RPS and concurrent sessions from one MAU figure — and, for AI agents, runs, LLM input/cached/output tokens, sandbox and browser hours and billed tool calls
6. Lays out the current setup (if any) plus three options, and the single/multi-cloud decision with reasons
7. Computes cost by phase, cost multiple per MAU tier, the MAU at which each option breaks the budget, and its **capacity-limit MAU**
8. Writes an Excel workbook, architecture diagrams and a dashboard

Providers covered: AWS, Azure, GCP, Oracle, Cloudflare, Vercel, Netlify, Fly.io, Render, Railway, Supabase, Firebase, Neon, PlanetScale, MongoDB Atlas, Upstash, GitHub, Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, NHN Cloud, KT Cloud, Hetzner, DigitalOcean, Vultr, Linode.

Agent clouds covered: Anthropic (Claude API, Managed Agents, code execution, web search), OpenAI, Gemini API, Amazon Bedrock and Bedrock AgentCore, Vertex AI Agent Engine, Azure OpenAI and Foundry Agent Service, Cloudflare (Workers AI, Agents on Durable Objects, Containers/Sandbox, Browser Rendering, AI Gateway), Vercel (Sandbox, AI Gateway), E2B, Modal, Daytona, Browserbase, LangSmith Deployment. Extend the list in [providers.md](plugins/cloud-cost-planner/skills/cloud-cost-planner/references/providers.md).

## Official prices are mandatory

Outputs are built only when every `catalog` entry has `verified: true`, an official `source` URL, `as_of` and `price_quote` (the price text exactly as published). If any is missing, the scripts list the gaps and stop. An internal draft can be built with `--draft`; every output is then marked "DRAFT · unverified or stale prices".

### Kept current

Every run starts with `costlib.py plan.json --check`. Prices checked more than 30 days ago and an exchange rate older than 7 days (both configurable in `freshness`) are refreshed before anything else: AWS and Azure prices with a `price_api` block are re-read from the providers' public price APIs by `scripts/check_prices.py`, other stale prices are re-read from their official page, and `scripts/update_rate.py` fetches the official ECB reference rate. The build scripts refuse to produce final outputs while anything is stale.

## Install

### Claude Code — plugin marketplace

```text
/plugin marketplace add vongolegames/cloud-cost-planner-skill
/plugin install cloud-cost-planner@cloud-cost-planner
```

### skills.sh (Claude Code and other agents)

```bash
npx skills add vongolegames/cloud-cost-planner-skill
```

Add `-a claude-code` to install for Claude Code only. The CLI finds the skill through `skills.sh.json`. See [skills.sh](https://skills.sh) for the other options.

### Claude Code — skills folder

```bash
cp -R plugins/cloud-cost-planner/skills/cloud-cost-planner ~/.claude/skills/
```

### claude.ai

Download `cloud-cost-planner.skill` from the [Releases](https://github.com/vongolegames/cloud-cost-planner-skill/releases) page and upload it in your skill settings. `tools/package.sh` builds the file.

## Usage

```text
We're building an MVP for a webtoon app in Korea. Next.js + NestJS + PostgreSQL,
$250/month budget, expecting 50k MAU in a year. Lay out the cloud setup and costs, in Excel.
```

It also triggers on requests like "how much will hosting cost", "AWS vs Cloudflare", "what happens to cost as MAU grows", "migration cost", or the Korean "서버비 얼마나 나와". If you name a presentation skill (`xlsx`, `dataviz`, `pptx`, …), the numbers stay the same and only the presentation goes to that skill.

## Outputs

| File | Contents |
|---|---|
| `*.xlsx` | Summary · options compared · detail per option · cost by phase (stacked bars) · cost by scale (multiples, cost per 1k MAU, log curve, over-budget and capacity-limit MAU) · capability–price pairs · assumptions & sources. Changing the exchange-rate cell on the summary sheet recalculates the local-currency columns |
| `architecture-<option>.mmd` | Architecture grouped by provider (Mermaid) |
| `dashboard.html` | Summary cards · diagram tabs · phase stacked bars · MAU cost curve (diagrams rendered with Mermaid from a CDN) |

## Language and currency

- `project.locale`: `"en"` (default) or `"ko"`. Sheet names, headers, dashboard and warnings follow it. To add a language, add a block to [`scripts/i18n.py`](plugins/cloud-cost-planner/skills/cloud-cost-planner/scripts/i18n.py).
- `project.currency`: display currency (default USD for `en`, KRW for `ko`). A non-USD rate carries `as_of` and `source`; `update_rate.py plan.json --write` fills them from the ECB. Set `"fixed": true` for a rate you chose on purpose, such as a company budget rate.

## Requirements

- Python 3.10+
- Workbook: `uv` (dependencies declared in the script) or `pip install openpyxl`
- The calculator (`costlib.py`), diagrams (`build_diagrams.py`) and rate update (`update_rate.py`) and price check (`check_prices.py`) use the standard library only
- Price research needs an agent environment with web search/fetch tools

## Network access and data

The scripts make only these outside requests of their own. None sends any of your project data.

| When | Request | What is sent |
|---|---|---|
| You run `scripts/update_rate.py` (only needed when the display currency is not USD) | `GET https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml` — the ECB's public reference rates | Nothing but the request itself (User-Agent `cloud-cost-planner`) |
| You run `scripts/check_prices.py` (only for catalog entries with `price_api`) | `GET https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<offer code>/current/<region>/index.csv` — AWS's public price files (EC2's is about 200 MB, streamed and not saved) · `GET https://prices.azure.com/api/retail/prices?$filter=…` — Azure's public prices | The offer code, region and filter from your `price_api` blocks (SKU names, not project data) |
| You open `dashboard.html` in a browser | Loads Mermaid from `https://cdn.jsdelivr.net/npm/mermaid@11/…` to draw the diagrams | The browser's normal request for a script file. Offline, the diagram source text is shown instead |

Installing dependencies is the only other traffic: `uv run --script build_workbook.py` downloads `openpyxl` from PyPI the first time (or you install it yourself with `pip install openpyxl`).

Everything else runs locally: `costlib.py`, `build_workbook.py` and `build_diagrams.py` make no network calls, and `plan.json` and the outputs stay on your machine. No telemetry is collected.

Price research is done by Claude itself, with whatever web search/fetch tools your environment provides, against providers' official pricing pages. Those requests go to the providers' sites, not to this plugin.

## Layout

```text
.claude-plugin/marketplace.json     marketplace listing this repo's plugin
skills.sh.json                      where the skills.sh CLI finds the skill
plugins/cloud-cost-planner/         the plugin (the folder submitted to plugin directories)
  .claude-plugin/        plugin.json, icon.png
  README.md              plugin overview
  skills/cloud-cost-planner/
    SKILL.md             workflow
    references/          providers, capability taxonomy, usage model, plan.json format
    scripts/             costlib.py (calculation, checks), i18n.py (output strings), update_rate.py (ECB rate),
                         check_prices.py (AWS/Azure price APIs),
                         build_workbook.py (Excel), build_diagrams.py (diagrams, dashboard)
    assets/example-plan.json   format example (made-up prices, so it builds only with --draft)
tests/                   python3 -m unittest
tools/package.sh         validate + test + build dist/cloud-cost-planner.skill
tools/make_icon.py       redraw the plugin icon in code (uv run --script)
```

## Development

```bash
python3 -m unittest discover -s tests -v
tools/package.sh
claude plugin validate .
```

## Limits

| Does | Does not guarantee |
|---|---|
| Records every price with its official source, date and verbatim quote | Price changes after the check, tax, individual contracts or commitment discounts |
| Shows assumptions (traffic profile) in the outputs with their grounds | That the assumptions are right — replace them with measurements |
| Exposes "cheap but cannot cope" setups through the capacity-limit MAU | Performance figures (throughput, memory per session) — confirm with load tests |
| Provides a region and regulation checklist | Legal advice |

## License

MIT — [LICENSE](LICENSE)
