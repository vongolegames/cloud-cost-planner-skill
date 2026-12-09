# Changelog

## 0.4.1 — 2026-12-10

- A missing or unreadable plan file (wrong folder, broken JSON) now prints one line naming the file and the folder looked in, and exits with code 1, instead of a Python traceback. Shared by all five scripts through `costlib.read_plan_file`.

## 0.4.0 — 2026-12-10

- The plugin moved to `plugins/cloud-cost-planner/` (manifest, icon, skill, its own README) so `tests/` and `tools/` stay out of what plugin directories receive. The repo-root `marketplace.json` points there; install commands are unchanged.
- skills.sh install (`npx skills add vongolegames/cloud-cost-planner-skill`) in the README, with `skills.sh.json` pointing the CLI at the skill.
- `scripts/check_prices.py`: checks catalog entries that carry a `price_api` block against the public AWS Price List (per-region CSV offer files, streamed) and Azure Retail Prices APIs, with no account or key. `--write` refreshes the price, `price_quote`, `source` and `as_of`; `--find` lists rows for writing a block. Tiered prices map to `tiers`. SKILL.md runs it before the freshness check, and the example plan has two `price_api` entries.

## 0.3.0 — 2026-12-09

- Agent clouds are default candidates: model APIs (Anthropic, OpenAI, Gemini, Bedrock, Azure OpenAI, Workers AI), managed agent runtimes (Claude Managed Agents, Bedrock AgentCore, Vertex AI Agent Engine, Foundry Agent Service, Cloudflare Agents, LangSmith Deployment), sandboxes (Anthropic/OpenAI code execution, E2B, Modal, Daytona, Vercel Sandbox, Cloudflare Containers/Sandbox), cloud browsers (Browserbase, Cloudflare Browser Rendering, AgentCore Browser), and agent tools, memory and gateways. `references/providers.md` lists each official pricing page with its billing units and traps.
- Agent usage model: `agent_*` profile keys (runs per DAU, scheduled runs, tokens per run, prompt-cache hit share, sandbox and browser minutes, billed tool calls) and drivers `agent_runs`, `llm_in_mtok`, `llm_cached_mtok`, `llm_out_mtok`, `sandbox_hours`, `sandbox_vcpu_h`, `sandbox_gb_h`, `browser_hours`, `tool_calls_k`. All zero by default, so existing plans are unchanged.
- New capabilities `agent_runtime`, `sandbox`, `browser`, `agent_tools`, `vector`, `ai_gateway`, placed in the diagram tiers.
- Workbook shows agent assumptions and usage columns only when the plan has agents.
- README: "Network access and data" section listing the two outside requests the scripts make.
- Plugin author and marketplace owner: vongolegames.

## 0.2.0 — 2026-12-09

- Skill instructions (`SKILL.md`, `references/`) rewritten in English. The description keeps Korean and Japanese trigger phrases.
- Outputs in English or Korean: `project.locale` (`en` default, `ko`) drives sheet names, headers, dashboard, diagram labels, CLI summary and error messages. Strings live in `scripts/i18n.py`.
- Display currency defaults by locale (USD for `en`, KRW at 1,400 for `ko`); `project.currency` overrides it, with symbols for USD/KRW/JPY/EUR/GBP/CNY.
- Example plan translated to English.
- Freshness check on every run: `costlib.py plan.json --check` lists prices whose `as_of` is older than 30 days and a non-USD exchange rate older than 7 days or missing its source/date (`freshness` overrides the limits). The build scripts refuse final outputs until they are refreshed (`--draft` still allowed, marked as such).
- `scripts/update_rate.py`: fetches the official ECB reference rate (USD→X crossed through EUR) and writes `usd_to_display`, `as_of`, `source`. `currency.fixed: true` keeps a rate the user chose.
- Workbook shows the rate's date and source next to it and marks stale prices "Out of date"; the dashboard shows the rate and its date.
- Plugin icon (`.claude-plugin/icon.png`, drawn in code by `tools/make_icon.py`) and marketplace description. `claude plugin validate --strict` passes with no warnings.

## 0.1.0 — 2026-12-09

- First release.
- Inputs → capabilities → official price research → usage model → current setup and three options → cost by phase and scale → workbook, diagrams and dashboard.
- Official prices are mandatory: builds stop without `verified`, `source`, `as_of` and `price_quote` (only `--draft` bypasses this).
- SKU selection by concurrent sessions (`size_by`, `concurrent_ratio`) and capacity-limit MAU.
