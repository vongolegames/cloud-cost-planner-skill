# plan.json format

Full example: `assets/example-plan.json`. All amounts are USD per month (only `one_time` is one-off).

```jsonc
{
  "project": {
    "name": "Project name",
    "locale": "en",                    // output language: "en" (default) or "ko"; match the user's language
    "regions": ["KR", "JP"],
    "stack": "Next.js + NestJS + PostgreSQL",
    "requirements": ["must: image upload", "nice: real-time notifications"],
    "budget_monthly_usd": 500,
    "target_mau": 10000,               // base MAU for the summary and comparison (default: first phase MAU)
    "currency": {                      // optional. Default: KRW for ko, USD for en
      "display": "KRW",
      "usd_to_display": 1318.9563,     // scripts/update_rate.py --write fills these three
      "as_of": "2026-12-08",
      "source": "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml",
      "fixed": false                   // true: a rate the user chose on purpose (budget rate); never goes stale
    }
  },
  "price_as_of": "2026-12-09",
  "freshness": {"price_max_age_days": 30, "rate_max_age_days": 7},  // optional; these are the defaults

  "traffic_profile": { ... },          // keys from references/usage-model.md; missing keys use defaults
  "traffic_profile_notes": {"req_per_dau": "average from current logs"},

  "catalog": [                          // capability-price pairs, exactly as researched
    {
      "id": "aws-ec2-t4g-small-seoul",  // unique id
      "provider": "AWS",
      "capability": "compute",          // key from references/capability-taxonomy.md
      "service": "EC2 t4g.small",
      "region": "ap-northeast-2",
      "pricing": {
        "driver": "instances",          // default billing basis (a config item can override it)
        "base_monthly_usd": 0,          // base fee independent of usage
        "unit_price_usd": 15.3,         // price per driver unit (for instances: per instance per month)
        "unit": "instance-month",
        "free_units": 0,                // free allowance, in driver units
        "tiers": [                      // optional. Replaces unit_price_usd (up_to is a cumulative cap, null = no cap)
          {"up_to": 10240, "price": 0.126},
          {"up_to": null, "price": 0.122}
        ],
        "min_monthly_usd": 0,           // optional minimum charge
        "rps_per_instance": 300         // optional. Throughput of this SKU when driver is instances
      },
      "verified": true,                 // true only when checked directly on the official pricing page/API
      "source": "https://...",          // official page/API URL where the number appears (no blogs or comparison sites)
      "as_of": "2026-12-09",            // date checked
      "price_quote": "t4g.small $0.0208 per Hour",  // page text verbatim. If any of these four is missing, builds stop
      "notes": "On-demand, Linux. Original ¥xxx at 150 JPY/USD",
      "price_api": {                    // optional, AWS and Azure only: scripts/check_prices.py checks and refreshes the price
        "kind": "aws",                  // "aws": Price List bulk API, per-region CSV offer file
        "service": "AmazonEC2",         // offer code (AmazonEC2, AmazonS3, AmazonRDS, AmazonLightsail, AWSLambda, AmazonCloudFront, AWSDataTransfer, AmazonBedrock …)
        "region": "ap-northeast-2",     // offer file region; default: the entry's region
        "match": {                      // CSV columns that must equal these values; TermType defaults to "OnDemand"
          "usageType": "APN2-BoxUsage:t4g.small", "operation": "RunInstances",
          "Tenancy": "Shared", "CapacityStatus": "Used", "Pre Installed S/W": "NA"
        },
        "starting_range": 0,            // optional: pick one tier of a tiered price
        "field": "base_monthly_usd",    // pricing field it checks: unit_price_usd (default), base_monthly_usd, or "tiers"
        "multiplier": 730,              // API unit → catalog unit (730 h/month; Lightsail bundles use 744)
        "range_multiplier": 1,          // for "tiers": API range unit → driver unit
        "tolerance": 0.005              // relative difference still counted as the same price (default 0.5%)
      }
      // Azure: {"kind": "azure", "filter": "<OData $filter for the Retail Prices API>",
      //         "match": {"productName": "Virtual Machines BS Series"}, "tier_min": 0, "field": …, "multiplier": 730}
    }
  ],

  "configs": [                          // usually 3: lowest / performance / budget (+ current if there is one)
    {
      "id": "lowest",
      "label": "Lowest cost",
      "topology": "Single cloud",        // or "Multi-cloud"
      "summary": "One-line summary (shown on the card)",
      "rationale": "Why these choices (shown on the detail sheet and under the diagram)",
      "items": [
        {
          "catalog_id": "aws-ec2-t4g-small-seoul",
          "role": "API server",          // shown on the diagram and detail sheet
          "driver": "instances",         // optional. Overrides the catalog driver
          "qty": 1,                      // quantity when driver is fixed
          "qty_multiplier": 2,           // optional multiplier, e.g. multi-AZ
          "min_units": 1, "max_units": 20,  // bounds for instances
          "rps_per_instance": 300,       // optional override
          "upgrades": [                  // optional. Switch SKU as MAU grows
            {"from_mau": 100000, "catalog_id": "aws-ec2-t4g-large-seoul"}
          ],
          "size_by": {                   // optional. Pick SKU by usage (wins over upgrades). Past the last step → "over capacity"
            "basis": "concurrent",       // any derive() value: concurrent, peak_rps, db_gb ...
            "steps": [{"up_to": 2, "catalog_id": "ls-2gb"}, {"up_to": 7, "catalog_id": "ls-4gb"}]
          }
        }
      ],
      "mermaid": "flowchart LR ..."      // optional. Hand-drawn diagram instead of the generated one
    }
  ],

  "decision": {
    "topology": "Single cloud recommended",
    "rationale": "Reasons",
    "recommended_config": "budget",
    "recommendation": "One or two sentences on why"
  },

  "phases": [
    {"id": "mvp", "label": "MVP", "kind": "mvp", "config": "lowest", "mau": 3000, "months": 6,
     "one_time": [{"label": "Initial setup work", "usd": 2000}], "notes": ""},
    {"id": "migrate", "label": "On-prem migration", "kind": "migration", "config": "budget", "mau": 20000, "months": 12,
     "onprem_monthly_usd": 1800,       // current on-prem monthly cost → savings and payback period
     "one_time": [{"label": "Data transfer", "usd": 300}, {"label": "2 months running both", "usd": 3600}]},
    {"id": "scale", "label": "Scale-up", "kind": "scale", "config": "performance", "mau": 200000, "months": 12}
  ],

  "scale_tiers": [1000, 10000, 100000, 1000000],
  "caveats": ["Notes shown at the bottom of the summary sheet"]
}
```

## Checks

`costlib.load_plan()` catches unknown `catalog_id`s, invalid `driver`s and unknown `config`s. The `build_*` scripts stop if any entry lacks the four official-price fields (verified, source, as_of, price_quote), if any `as_of` is older than `freshness.price_max_age_days`, or if a non-USD exchange rate is missing, unsourced or older than `freshness.rate_max_age_days`. Only `--draft` bypasses this, and outputs are then marked as a draft. Run `python3 scripts/costlib.py plan.json --check` first; it lists exactly what to refresh.

`scripts/check_prices.py plan.json` compares every entry that has `price_api` with the API (`=` same, `≠` changed, `✗` the block matches no row or several SKUs/meters). `--write` sets the changed price and refreshes `verified`, `as_of`, `price_quote` (the API's own text) and `source` (the exact versioned offer file or API request). Exit code 0 all match or written, 1 a change or an unresolved block, 2 an API could not be reached. The block must pick exactly one SKU: add columns to `match` until it does (`--find` shows the candidates).
