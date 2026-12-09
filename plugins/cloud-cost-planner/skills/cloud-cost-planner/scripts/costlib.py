#!/usr/bin/env python3
"""Read plan.json and compute monthly cost by option, phase and scale.

The other scripts (build_workbook.py, build_diagrams.py) import this; run it on its own to print a
markdown summary for checking the numbers.

    python3 costlib.py plan.json            # summary
    python3 costlib.py plan.json --check    # are prices and the exchange rate verified and current? (exit 1 if not)

Standard library only. Schema: references/plan-schema.md. Output language: project.locale (en/ko).
"""
from __future__ import annotations

import json
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n import T  # noqa: E402

DEFAULT_PROFILE = {
    "dau_mau_ratio": 0.2,       # DAU/MAU
    "req_per_dau": 100,         # API/page requests per active user per day
    "avg_response_kb": 50,      # average response size (small if static assets are excluded)
    "static_kb_per_dau": 0,     # static assets (images, bundles) served via CDN, KB per DAU per day
    "peak_factor": 3,           # peak RPS / average RPS
    "storage_mb_per_mau": 5,    # object storage per user
    "db_mb_per_mau": 1,         # DB data per user
    "rps_per_instance": 200,    # RPS one app instance can sustain
    "fn_ms_per_req": 50,        # average serverless function duration
    "fn_mem_gb": 0.128,         # serverless function memory
    "team_seats": 3,            # people on seat-billed services (GitHub etc.)
    "concurrent_ratio": 0.0,    # peak concurrent memory-holding sessions (editors, game rooms) / DAU
    "days_per_month": 30,
    # AI agents: all zero = no agent workload. One "run" is one agent task from prompt to answer.
    "agent_runs_per_dau": 0,          # agent runs per active user per day
    "agent_runs_fixed_month": 0,      # scheduled/background runs per month, independent of users
    "agent_in_ktok_per_run": 0,       # input tokens per run, thousands, summed over every model call in the run
    "agent_out_ktok_per_run": 0,      # output tokens per run, thousands (incl. reasoning tokens if billed)
    "agent_cache_hit_ratio": 0.0,     # share of input tokens served from the prompt cache
    "agent_sandbox_min_per_run": 0,   # code-execution sandbox time per run, minutes (billed while alive)
    "agent_sandbox_vcpu": 1,          # sandbox size
    "agent_sandbox_mem_gb": 2,
    "agent_browser_min_per_run": 0,   # cloud browser session time per run, minutes
    "agent_tool_calls_per_run": 0,    # separately billed tool calls per run (web search etc.)
}

AGENT_KEYS = [k for k in DEFAULT_PROFILE if k.startswith("agent_")]

DRIVERS = [
    "fixed", "mau", "dau", "requests_m", "egress_gb", "cdn_gb", "storage_gb",
    "db_gb", "fn_gb_s", "seats", "instances", "concurrent",
    "agent_runs", "llm_in_mtok", "llm_cached_mtok", "llm_out_mtok",
    "sandbox_hours", "sandbox_vcpu_h", "sandbox_gb_h", "browser_hours", "tool_calls_k",
]
AGENT_DRIVERS = DRIVERS[DRIVERS.index("agent_runs"):]

# How old a check may be before it must be redone; plan["freshness"] overrides these.
DEFAULT_FRESHNESS = {"price_max_age_days": 30, "rate_max_age_days": 7}

# Default display currency per locale; project.currency overrides it.
DEFAULT_CURRENCY = {"en": ("USD", 1.0), "ko": ("KRW", 1400.0)}


class PlanFileError(SystemExit):
    """The plan file is missing or unreadable. A SystemExit, so a script that does not catch it prints this one
    line and exits with code 1 instead of a traceback."""


def read_plan_file(path: str | Path) -> dict:
    p = Path(path)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise PlanFileError(f"plan file not found: {p} (looked in {p.absolute().parent}); "
                            "run from the folder that holds it or give its full path") from None
    except json.JSONDecodeError as e:
        raise PlanFileError(f"plan file is not valid JSON: {p} line {e.lineno} column {e.colno}: {e.msg}") from None
    except (OSError, UnicodeDecodeError) as e:
        raise PlanFileError(f"cannot read plan file: {p}: {getattr(e, 'strerror', None) or e}") from None


def load_plan(path: str | Path) -> dict:
    plan = read_plan_file(path)
    plan.setdefault("traffic_profile", {})
    prof = dict(DEFAULT_PROFILE)
    prof.update(plan["traffic_profile"])
    plan["traffic_profile"] = prof
    plan["_catalog"] = {c["id"]: c for c in plan.get("catalog", [])}
    plan["_configs"] = {c["id"]: c for c in plan.get("configs", [])}
    validate(plan)
    return plan


def validate(plan: dict) -> None:
    t = T(plan)
    errors = []
    for cfg in plan.get("configs", []):
        for it in cfg.get("items", []):
            ids = ([it.get("catalog_id")] + [u["catalog_id"] for u in it.get("upgrades", [])]
                   + [st["catalog_id"] for st in it.get("size_by", {}).get("steps", [])])
            for cid in ids:
                if cid not in plan["_catalog"]:
                    errors.append(t("err_missing_catalog", cfg=cfg["id"], cid=cid))
            drv = it.get("driver") or plan["_catalog"].get(it.get("catalog_id"), {}).get("pricing", {}).get("driver")
            if drv not in DRIVERS:
                errors.append(t("err_bad_driver", cfg=cfg["id"], item=it.get("catalog_id"), drv=drv, drivers=DRIVERS))
    for ph in plan.get("phases", []):
        if ph.get("config") not in plan["_configs"]:
            errors.append(t("err_missing_config", ph=ph.get("id"), cfg=ph.get("config")))
    if errors:
        raise ValueError(t("err_plan") + "\n  " + "\n  ".join(errors))


def display_currency(plan: dict) -> tuple[str, float]:
    """(currency code, USD→that rate) for the local-currency columns."""
    code, rate = DEFAULT_CURRENCY.get(T(plan).locale, DEFAULT_CURRENCY["en"])
    cur = plan.get("project", {}).get("currency", {})
    code = cur.get("display", code)
    if "usd_to_display" in cur:
        rate = cur["usd_to_display"]
    elif code == "USD":
        rate = 1.0
    return code, rate


CURRENCY_SYMBOL = {"USD": "$", "KRW": "₩", "JPY": "¥", "EUR": "€", "GBP": "£", "CNY": "¥"}


def fmt_local(amount: float, code: str, locale: str = "en") -> str:
    """Amount in the display currency as text, e.g. "₩140,000", "14,000원", "1,234 TWD"."""
    if code == "KRW" and locale == "ko":
        return f"{amount:,.0f}원"
    sym = CURRENCY_SYMBOL.get(code)
    return f"{sym}{amount:,.0f}" if sym else f"{amount:,.0f} {code}"


def base_mau(plan: dict) -> float:
    return plan.get("project", {}).get("target_mau") or (plan.get("phases") or [{"mau": 10000}])[0]["mau"]


def derive(mau: float, profile: dict) -> dict:
    """Turn one MAU figure into every billable usage quantity."""
    p = profile
    dpm = p["days_per_month"]
    dau = mau * p["dau_mau_ratio"]
    req_month = dau * p["req_per_dau"] * dpm
    runs = dau * p["agent_runs_per_dau"] * dpm + p["agent_runs_fixed_month"]
    in_mtok = runs * p["agent_in_ktok_per_run"] / 1000
    hit = min(max(p["agent_cache_hit_ratio"], 0.0), 1.0)
    sandbox_h = runs * p["agent_sandbox_min_per_run"] / 60
    return {
        "mau": mau,
        "dau": dau,
        "requests_m": req_month / 1e6,
        "egress_gb": req_month * p["avg_response_kb"] / 1048576,
        "cdn_gb": dau * p["static_kb_per_dau"] * dpm / 1048576,
        "storage_gb": mau * p["storage_mb_per_mau"] / 1024,
        "db_gb": mau * p["db_mb_per_mau"] / 1024,
        "peak_rps": dau * p["req_per_dau"] / 86400 * p["peak_factor"],
        "fn_gb_s": req_month * p["fn_ms_per_req"] / 1000 * p["fn_mem_gb"],
        "seats": p["team_seats"],
        "concurrent": dau * p["concurrent_ratio"],
        "agent_runs": runs,
        "llm_in_mtok": in_mtok * (1 - hit),
        "llm_cached_mtok": in_mtok * hit,
        "llm_out_mtok": runs * p["agent_out_ktok_per_run"] / 1000,
        "sandbox_hours": sandbox_h,
        "sandbox_vcpu_h": sandbox_h * p["agent_sandbox_vcpu"],
        "sandbox_gb_h": sandbox_h * p["agent_sandbox_mem_gb"],
        "browser_hours": runs * p["agent_browser_min_per_run"] / 60,
        "tool_calls_k": runs * p["agent_tool_calls_per_run"] / 1000,
    }


def has_agents(profile: dict) -> bool:
    return bool(profile.get("agent_runs_per_dau") or profile.get("agent_runs_fixed_month"))


def _tiered(units: float, tiers: list[dict]) -> float:
    """tiers: [{"up_to": 10240, "price": 0.12}, {"up_to": null, "price": 0.09}] (cumulative caps)"""
    cost, prev = 0.0, 0.0
    for t in tiers:
        cap = t.get("up_to")
        top = units if cap is None else min(units, cap)
        if top > prev:
            cost += (top - prev) * t["price"]
        if cap is None or units <= cap:
            break
        prev = cap
    return cost


def _pick_sku(item: dict, mau: float, usage: dict) -> tuple[str, bool]:
    """(catalog_id, over capacity?). size_by picks by a usage basis; otherwise upgrades pick by MAU."""
    sb = item.get("size_by")
    if sb:
        need = usage[sb.get("basis", "concurrent")]
        steps = sorted(sb["steps"], key=lambda st: st["up_to"])
        for st in steps:
            if need <= st["up_to"]:
                return st["catalog_id"], False
        return steps[-1]["catalog_id"], True
    cid = item["catalog_id"]
    for up in sorted(item.get("upgrades", []), key=lambda u: u["from_mau"]):
        if mau >= up["from_mau"]:
            cid = up["catalog_id"]
    return cid, False


def item_cost(plan: dict, item: dict, mau: float, usage: dict | None = None) -> dict:
    usage = usage or derive(mau, plan["traffic_profile"])
    cid, over = _pick_sku(item, mau, usage)
    cat = plan["_catalog"][cid]
    pr = cat.get("pricing", {})
    driver = item.get("driver") or pr.get("driver", "fixed")
    mult = item.get("qty_multiplier", 1)

    if driver == "fixed":
        # Fixed: base + unit price is one bundle, multiplied by quantity (e.g. 2 NAT gateways, multi-AZ ×2)
        units = item.get("qty", 1) * mult
        each = (pr.get("base_monthly_usd", 0) or 0) + (pr.get("unit_price_usd", 0) or 0)
        monthly = max(each, pr.get("min_monthly_usd", 0) or 0) * units
        return {
            "catalog_id": cid, "provider": cat["provider"], "service": cat["service"],
            "capability": cat["capability"], "driver": driver, "units": units,
            "unit": pr.get("unit", "ea"), "billable_units": units, "monthly_usd": monthly,
            "verified": is_verified(cat), "role": item.get("role", ""), "over_capacity": over,
        }
    elif driver == "instances":
        rps_cap = item.get("rps_per_instance") or pr.get("rps_per_instance") or plan["traffic_profile"]["rps_per_instance"]
        units = math.ceil(usage["peak_rps"] / rps_cap) if usage["peak_rps"] > 0 else 0
        units = max(units, item.get("min_units", 1)) * mult
        if item.get("max_units"):
            units = min(units, item["max_units"])
    else:
        units = usage[driver] * mult

    free = pr.get("free_units", 0) or 0
    billable = max(0.0, units - free)
    if pr.get("tiers"):
        var = _tiered(billable, pr["tiers"])
    else:
        var = billable * (pr.get("unit_price_usd", 0) or 0)
    base = pr.get("base_monthly_usd", 0) or 0
    monthly = base + var
    if pr.get("min_monthly_usd"):
        monthly = max(monthly, pr["min_monthly_usd"])
    return {
        "catalog_id": cid,
        "provider": cat["provider"],
        "service": cat["service"],
        "capability": cat["capability"],
        "driver": driver,
        "units": units,
        "unit": pr.get("unit", driver),
        "billable_units": billable,
        "monthly_usd": monthly,
        "verified": is_verified(cat),
        "role": item.get("role", ""),
        "over_capacity": over,
    }


def config_cost(plan: dict, config_id: str, mau: float) -> dict:
    cfg = plan["_configs"][config_id]
    usage = derive(mau, plan["traffic_profile"])
    lines = [item_cost(plan, it, mau, usage) for it in cfg["items"]]
    total = sum(l["monthly_usd"] for l in lines)
    by_cap: dict[str, float] = {}
    by_provider: dict[str, float] = {}
    for l in lines:
        by_cap[l["capability"]] = by_cap.get(l["capability"], 0) + l["monthly_usd"]
        by_provider[l["provider"]] = by_provider.get(l["provider"], 0) + l["monthly_usd"]
    return {"config": config_id, "mau": mau, "usage": usage, "lines": lines,
            "total_usd": total, "by_capability": by_cap, "by_provider": by_provider}


def scale_table(plan: dict) -> dict:
    tiers = plan.get("scale_tiers") or [1_000, 10_000, 100_000, 1_000_000]
    out = {}
    for cfg in plan["configs"]:
        rows = []
        base = None
        for m in tiers:
            t = config_cost(plan, cfg["id"], m)["total_usd"]
            base = t if base is None else base
            rows.append({"mau": m, "total_usd": t,
                         "multiplier": (t / base) if base else None,
                         "usd_per_1k_mau": t / m * 1000 if m else None})
        out[cfg["id"]] = rows
    return {"tiers": tiers, "configs": out}


def breach_label(v: float | None, plan: dict | None = None) -> str | float:
    """budget_breach_mau result as a table value."""
    t = T(plan)
    if v is None:
        return t("none_over")
    if v == 0:
        return t("over_from_start")
    return round(v)


def budget_breach_mau(plan: dict, config_id: str, budget: float, hi: float = 1e8) -> float | None:
    """First MAU where monthly cost exceeds the budget (bisection). None if it never does."""
    if config_cost(plan, config_id, 1)["total_usd"] > budget:
        return 0
    if config_cost(plan, config_id, hi)["total_usd"] <= budget:
        return None
    lo = 1.0
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        if config_cost(plan, config_id, mid)["total_usd"] > budget:
            hi = mid
        else:
            lo = mid
        if hi / lo < 1.01:
            break
    return hi


def capacity_limit_mau(plan: dict, config_id: str, hi: float = 1e8) -> float | None:
    """First MAU where even the largest size_by step is not enough (bisection). None if never.

    Looking only at the over-budget MAU makes a cheap setup that cannot cope look good, so read both."""
    over = lambda m: any(l.get("over_capacity") for l in config_cost(plan, config_id, m)["lines"])  # noqa: E731
    if over(1):
        return 0
    if not over(hi):
        return None
    lo = 1.0
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        if over(mid):
            hi = mid
        else:
            lo = mid
        if hi / lo < 1.01:
            break
    return hi


def limit_label(v: float | None, plan: dict | None = None) -> str | float:
    t = T(plan)
    if v is None:
        return t("no_limit")
    if v == 0:
        return t("over_from_start")
    return round(v)


def phase_table(plan: dict) -> list[dict]:
    rows = []
    for ph in plan.get("phases", []):
        cc = config_cost(plan, ph["config"], ph["mau"])
        months = ph.get("months", 12)
        one_time = sum(o["usd"] for o in ph.get("one_time", []))
        onprem = ph.get("onprem_monthly_usd")
        payback = None
        if onprem is not None and onprem > cc["total_usd"] and one_time > 0:
            payback = one_time / (onprem - cc["total_usd"])
        rows.append({
            "id": ph["id"], "label": ph.get("label", ph["id"]), "kind": ph.get("kind", ""),
            "config": ph["config"], "mau": ph["mau"], "months": months,
            "monthly_usd": cc["total_usd"], "one_time_usd": one_time,
            "phase_total_usd": cc["total_usd"] * months + one_time,
            "onprem_monthly_usd": onprem, "payback_months": payback,
            "by_capability": cc["by_capability"], "notes": ph.get("notes", ""),
        })
    return rows


def price_problems(c: dict, plan: dict | None = None) -> list[str]:
    """Why a catalog entry fails the official-price check. Empty list = verified."""
    t = T(plan)
    miss = []
    if c.get("verified") is not True:
        miss.append(t("pp_verified"))
    if not str(c.get("source", "")).startswith(("http://", "https://")):
        miss.append(t("pp_source"))
    if not c.get("as_of"):
        miss.append(t("pp_as_of"))
    if not str(c.get("price_quote", "")).strip():
        miss.append(t("pp_quote"))
    return miss


def is_verified(c: dict) -> bool:
    return not price_problems(c)


def unverified(plan: dict) -> list[str]:
    return [c["id"] for c in plan.get("catalog", []) if not is_verified(c)]


def freshness(plan: dict) -> dict:
    f = dict(DEFAULT_FRESHNESS)
    f.update(plan.get("freshness", {}))
    return f


def _age_days(as_of, today: date) -> int | None:
    """Days since an ISO date (YYYY-MM-DD...). None if it is not a date."""
    try:
        return (today - date.fromisoformat(str(as_of)[:10])).days
    except ValueError:
        return None


def stale_prices(plan: dict, today: date | None = None) -> list[tuple[str, str, int | None]]:
    """(id, as_of, age in days) for catalog entries checked longer ago than price_max_age_days."""
    today = today or date.today()
    limit = freshness(plan)["price_max_age_days"]
    out = []
    for c in plan.get("catalog", []):
        if not c.get("as_of"):
            continue  # price_problems reports it
        age = _age_days(c["as_of"], today)
        if age is None or age > limit:
            out.append((c["id"], c["as_of"], age))
    return out


def rate_problems(plan: dict, today: date | None = None) -> list[str]:
    """Why the USD→display rate cannot be used as is. Empty when the display currency is USD or the rate is current.

    A rate the user chose on purpose (e.g. a company budget rate) sets currency.fixed and never goes stale."""
    t = T(plan)
    code, _ = display_currency(plan)
    if code == "USD":
        return []
    cur = plan.get("project", {}).get("currency", {})
    if "usd_to_display" not in cur:
        return [t("rp_missing", code=code)]
    miss = []
    if not str(cur.get("source", "")).strip():
        miss.append(t("rp_source"))
    if not cur.get("as_of"):
        miss.append(t("rp_as_of"))
    elif not cur.get("fixed"):
        limit = freshness(plan)["rate_max_age_days"]
        age = _age_days(cur["as_of"], today or date.today())
        if age is None or age > limit:
            miss.append(t("rp_stale", as_of=cur["as_of"], age="?" if age is None else age, limit=limit))
    return miss


def gate_problems(plan: dict, today: date | None = None) -> list[str]:
    """Everything that must be fixed before final outputs: unverified prices, stale prices, the exchange rate."""
    t = T(plan)
    limit = freshness(plan)["price_max_age_days"]
    problems = [f"{c['id']}: {', '.join(price_problems(c, plan))}" for c in plan.get("catalog", []) if price_problems(c)]
    problems += [t("stale_line", id=i, as_of=a, age="?" if g is None else g, limit=limit) for i, a, g in stale_prices(plan, today)]
    problems += [t("rate_line", msg=m) for m in rate_problems(plan, today)]
    return problems


def require_verified(plan: dict, draft: bool = False, today: date | None = None) -> None:
    """Call before building outputs. Stops on unverified or stale prices and on a missing or stale exchange rate
    (with --draft: marks outputs and goes on)."""
    t = T(plan)
    problems = gate_problems(plan, today)
    plan["_draft"] = bool(problems)
    if problems and not draft:
        raise SystemExit(t("gate_stop") + "\n  " + "\n  ".join(problems) + "\n" + t("gate_fix") + "\n" + t("gate_draft"))


# ---------- CLI ----------

def _fmt(x: float | None, d: int = 0) -> str:
    if x is None:
        return "-"
    return f"{x:,.{d}f}"


def summary_markdown(plan: dict) -> str:
    t = T(plan)
    proj = plan.get("project", {})
    budget = proj.get("budget_monthly_usd")
    bm = base_mau(plan)
    out = [t("md_title", name=proj.get("name", "plan"), mau=_fmt(bm)), "", t("md_cols"), "|---|---|---:|---:|---:|---:|"]
    for cfg in plan["configs"]:
        tot = config_cost(plan, cfg["id"], bm)["total_usd"]
        ratio = f"{tot / budget * 100:.0f}%" if budget else "-"
        breach = budget_breach_mau(plan, cfg["id"], budget) if budget else None
        cap = capacity_limit_mau(plan, cfg["id"])
        out.append(f"| {cfg.get('label', cfg['id'])} | {cfg.get('topology', '')} | {_fmt(tot, 2)} | {ratio} | "
                   f"{_fmt(breach) if breach else breach_label(breach, plan)} | {_fmt(cap) if cap else limit_label(cap, plan)} |")
    st = scale_table(plan)
    out += ["", t("md_scale"), ""]
    out.append("| MAU | " + " | ".join(c.get("label", c["id"]) for c in plan["configs"]) + " |")
    out.append("|---:|" + "---:|" * len(plan["configs"]))
    for i, m in enumerate(st["tiers"]):
        cells = []
        for c in plan["configs"]:
            r = st["configs"][c["id"]][i]
            cells.append(f"{_fmt(r['total_usd'], 0)} (×{r['multiplier']:.1f})" if r["multiplier"] else _fmt(r["total_usd"], 0))
        out.append(f"| {_fmt(m)} | " + " | ".join(cells) + " |")
    ph = phase_table(plan)
    if ph:
        out += ["", t("md_phase"), "", t("md_phase_cols"), "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in ph:
            out.append(f"| {r['label']} | {r['config']} | {_fmt(r['mau'])} | {_fmt(r['monthly_usd'], 0)} | {r['months']} | "
                       f"{_fmt(r['one_time_usd'], 0)} | {_fmt(r['phase_total_usd'], 0)} | {_fmt(r['onprem_monthly_usd'], 0)} | {_fmt(r['payback_months'], 1)} |")
    over = []
    for c in plan["configs"]:
        cap = capacity_limit_mau(plan, c["id"])
        if cap is not None:
            svc = {l["service"] for l in config_cost(plan, c["id"], max(cap, 1) * 1.01)["lines"] if l.get("over_capacity")}
            over.append(t("md_cap_line", cfg=c.get("label", c["id"]), mau=_fmt(cap), svc=", ".join(sorted(svc))))
    if over:
        out += ["", t("md_cap_head")] + over
    uv = unverified(plan)
    if uv:
        out += ["", t("md_unverified", n=len(uv), ids=", ".join(uv))]
    return "\n".join(out)


def check_report(plan: dict, today: date | None = None) -> tuple[bool, str]:
    t = T(plan)
    problems = gate_problems(plan, today)
    if not problems:
        return True, t("chk_ok")
    return False, t("chk_head") + "\n  " + "\n  ".join(problems) + "\n" + t("gate_fix")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--check"]
    if len(args) != 1:
        print(__doc__)
        sys.exit(1)
    plan = load_plan(args[0])
    if "--check" in sys.argv:
        ok, text = check_report(plan)
        print(text)
        sys.exit(0 if ok else 1)
    print(summary_markdown(plan))
