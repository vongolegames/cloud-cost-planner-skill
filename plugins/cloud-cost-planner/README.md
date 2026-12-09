# cloud-cost-planner

A Claude skill that compares cloud and AI agent costs from **official price lists only** and proposes three setups — lowest cost, best performance, budget fit — with their cost structure, cost by project phase and cost growth by MAU. It writes an Excel workbook, Mermaid architecture diagrams and an HTML dashboard, in English or Korean.

It covers hyperscalers (AWS, Azure, GCP, Oracle), edge and developer platforms (Cloudflare, Vercel, Fly.io and others), BaaS and managed databases, Asian providers (Tencent, Alibaba, GMO/ConoHa, Sakura, Naver Cloud, NHN Cloud, KT Cloud), budget VPS hosts, and agent clouds: model APIs, managed agent runtimes, code sandboxes and cloud browsers.

Source, issues and releases: https://github.com/vongolegames/cloud-cost-planner-skill

## Install

```text
/plugin marketplace add vongolegames/cloud-cost-planner-skill
/plugin install cloud-cost-planner@cloud-cost-planner
```

On claude.ai, upload `cloud-cost-planner.skill` from the repository's Releases page in your skill settings.

## Official prices are mandatory

Outputs are built only when every `catalog` entry has `verified: true`, an official `source` URL, `as_of` and `price_quote` (the price text exactly as published). If any is missing, the scripts list the gaps and stop. An internal draft can be built with `--draft`; every output is then marked "DRAFT · unverified or stale prices".

### Kept current

Every run starts with `costlib.py plan.json --check`. Prices checked more than 30 days ago and an exchange rate older than 7 days (both configurable in `freshness`) are refreshed before anything else: AWS and Azure prices with a `price_api` block are re-read from the providers' public price APIs by `scripts/check_prices.py`, other stale prices are re-read from their official page, and `scripts/update_rate.py` fetches the official ECB reference rate. The build scripts refuse to produce final outputs while anything is stale.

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

## License

MIT — see the repository's LICENSE.
