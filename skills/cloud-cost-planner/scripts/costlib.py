#!/usr/bin/env python3
"""plan.json을 읽어 구성안·페이즈·규모별 월 비용을 계산한다.

다른 스크립트(build_workbook.py, build_diagrams.py)가 import해서 쓰고,
단독 실행하면 숫자 점검용 마크다운 요약을 출력한다.

    python3 costlib.py plan.json

표준 라이브러리만 쓴다. 스키마는 references/plan-schema.md 참고.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

DEFAULT_PROFILE = {
    "dau_mau_ratio": 0.2,       # DAU/MAU
    "req_per_dau": 100,         # 활성 사용자 1명이 하루에 보내는 API/페이지 요청 수
    "avg_response_kb": 50,      # 요청당 평균 응답 크기(정적 자산 제외면 작게)
    "static_kb_per_dau": 0,     # CDN으로 나가는 정적 자산(이미지·번들) 하루 1인당 KB
    "peak_factor": 3,           # 피크 RPS / 평균 RPS
    "storage_mb_per_mau": 5,    # 사용자 1명당 오브젝트 스토리지
    "db_mb_per_mau": 1,         # 사용자 1명당 DB 데이터
    "rps_per_instance": 200,    # 앱 인스턴스 1대가 버티는 RPS
    "fn_ms_per_req": 50,        # 서버리스 함수 평균 실행 시간
    "fn_mem_gb": 0.128,         # 서버리스 함수 메모리
    "team_seats": 3,            # 좌석 과금(GitHub 등) 인원
    "concurrent_ratio": 0.0,    # 피크 동시 세션(메모리를 오래 잡는 편집·게임 방 등) / DAU
    "days_per_month": 30,
}

DRIVERS = [
    "fixed", "mau", "dau", "requests_m", "egress_gb", "cdn_gb", "storage_gb",
    "db_gb", "fn_gb_s", "seats", "instances", "concurrent",
]


def load_plan(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        plan = json.load(f)
    plan.setdefault("traffic_profile", {})
    prof = dict(DEFAULT_PROFILE)
    prof.update(plan["traffic_profile"])
    plan["traffic_profile"] = prof
    plan["_catalog"] = {c["id"]: c for c in plan.get("catalog", [])}
    plan["_configs"] = {c["id"]: c for c in plan.get("configs", [])}
    validate(plan)
    return plan


def validate(plan: dict) -> None:
    errors = []
    for cfg in plan.get("configs", []):
        for it in cfg.get("items", []):
            ids = ([it.get("catalog_id")] + [u["catalog_id"] for u in it.get("upgrades", [])]
                   + [st["catalog_id"] for st in it.get("size_by", {}).get("steps", [])])
            for cid in ids:
                if cid not in plan["_catalog"]:
                    errors.append(f"config '{cfg['id']}': catalog_id '{cid}' 없음")
            drv = it.get("driver") or plan["_catalog"].get(it.get("catalog_id"), {}).get("pricing", {}).get("driver")
            if drv not in DRIVERS:
                errors.append(f"config '{cfg['id']}' item '{it.get('catalog_id')}': driver '{drv}'는 {DRIVERS} 중 하나여야 함")
    for ph in plan.get("phases", []):
        if ph.get("config") not in plan["_configs"]:
            errors.append(f"phase '{ph.get('id')}': config '{ph.get('config')}' 없음")
    if errors:
        raise ValueError("plan.json 오류:\n  " + "\n  ".join(errors))


def derive(mau: float, profile: dict) -> dict:
    """MAU 하나에서 과금 기준이 되는 사용량을 뽑는다."""
    p = profile
    dpm = p["days_per_month"]
    dau = mau * p["dau_mau_ratio"]
    req_month = dau * p["req_per_dau"] * dpm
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
    }


def _tiered(units: float, tiers: list[dict]) -> float:
    """tiers: [{"up_to": 10240, "price": 0.12}, {"up_to": null, "price": 0.09}] (누적 상한)"""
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
    """(catalog_id, 용량 초과 여부). size_by가 있으면 사용량 기준으로, 없으면 upgrades(MAU 기준)로 고른다."""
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
        # 고정 과금: 기본료+단가를 한 묶음으로 보고 수량만큼 곱한다 (예: NAT 2개, RDS 멀티 AZ ×2)
        units = item.get("qty", 1) * mult
        each = (pr.get("base_monthly_usd", 0) or 0) + (pr.get("unit_price_usd", 0) or 0)
        monthly = max(each, pr.get("min_monthly_usd", 0) or 0) * units
        return {
            "catalog_id": cid, "provider": cat["provider"], "service": cat["service"],
            "capability": cat["capability"], "driver": driver, "units": units,
            "unit": pr.get("unit", "개"), "billable_units": units, "monthly_usd": monthly,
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


def breach_label(v: float | None) -> str | float:
    """budget_breach_mau 결과를 표에 쓸 값으로."""
    if v is None:
        return "초과 안 함"
    if v == 0:
        return "최소 규모부터 초과"
    return round(v)


def budget_breach_mau(plan: dict, config_id: str, budget: float, hi: float = 1e8) -> float | None:
    """월 비용이 예산을 처음 넘는 MAU (이분 탐색). 끝까지 안 넘으면 None."""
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
    """size_by의 가장 큰 단계로도 모자라기 시작하는 MAU (이분 탐색). 끝까지 괜찮으면 None.

    예산 초과 MAU만 보면 '싸지만 감당 못 하는' 구성이 좋아 보이므로 둘을 같이 본다."""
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


def limit_label(v: float | None) -> str | float:
    if v is None:
        return "한계 없음"
    if v == 0:
        return "최소 규모부터 초과"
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


def price_problems(c: dict) -> list[str]:
    """공식 단가표 확인 요건을 못 채운 이유 목록. 빈 목록이면 확인된 단가."""
    miss = []
    if c.get("verified") is not True:
        miss.append("verified가 true가 아님")
    if not str(c.get("source", "")).startswith(("http://", "https://")):
        miss.append("공식 가격 페이지 URL(source) 없음")
    if not c.get("as_of"):
        miss.append("확인 날짜(as_of) 없음")
    if not str(c.get("price_quote", "")).strip():
        miss.append("가격표 원문 인용(price_quote) 없음")
    return miss


def is_verified(c: dict) -> bool:
    return not price_problems(c)


def unverified(plan: dict) -> list[str]:
    return [c["id"] for c in plan.get("catalog", []) if not is_verified(c)]


def require_verified(plan: dict, draft: bool = False) -> None:
    """최종 산출물 전에 부른다. 확인 안 된 단가가 있으면 멈춘다 (--draft면 초안 표시만 하고 진행)."""
    problems = [f"{c['id']}: {', '.join(price_problems(c))}" for c in plan.get("catalog", []) if price_problems(c)]
    plan["_draft"] = bool(problems)
    if problems and not draft:
        raise SystemExit(
            "공식 단가표로 확인하지 않은 항목이 있어 산출물을 만들지 않습니다.\n  "
            + "\n  ".join(problems)
            + "\n각 항목을 공급자 공식 가격 페이지/API에서 확인해 verified, source, as_of, price_quote를 채우세요."
            + "\n(내부 검토용 초안이 꼭 필요하면 --draft. 산출물 전체에 '초안·단가 미확인'이 표시됩니다.)")


# ---------- CLI ----------

def _fmt(x: float | None, d: int = 0) -> str:
    if x is None:
        return "-"
    return f"{x:,.{d}f}"


def summary_markdown(plan: dict) -> str:
    proj = plan.get("project", {})
    budget = proj.get("budget_monthly_usd")
    base_mau = proj.get("target_mau") or (plan.get("phases") or [{"mau": 10000}])[0]["mau"]
    out = [f"# {proj.get('name', 'plan')} — 월 비용 요약 (기준 MAU {_fmt(base_mau)})", ""]
    out.append("| 구성안 | 형태 | 월 비용(USD) | 예산 대비 | 예산 초과 MAU | 용량 한계 MAU |")
    out.append("|---|---|---:|---:|---:|---:|")
    for cfg in plan["configs"]:
        t = config_cost(plan, cfg["id"], base_mau)["total_usd"]
        ratio = f"{t / budget * 100:.0f}%" if budget else "-"
        breach = budget_breach_mau(plan, cfg["id"], budget) if budget else None
        cap = capacity_limit_mau(plan, cfg["id"])
        out.append(f"| {cfg.get('label', cfg['id'])} | {cfg.get('topology', '')} | {_fmt(t, 2)} | {ratio} | {_fmt(breach) if breach else breach_label(breach)} | {_fmt(cap) if cap else limit_label(cap)} |")
    st = scale_table(plan)
    out += ["", "## 규모별 월 비용 (USD, 괄호는 첫 구간 대비 배수)", ""]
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
        out += ["", "## 페이즈별", "", "| 페이즈 | 구성안 | MAU | 월 비용 | 기간(월) | 일회성 | 페이즈 합계 | 온프레미스 월 | 회수 기간(월) |",
                "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for r in ph:
            out.append(f"| {r['label']} | {r['config']} | {_fmt(r['mau'])} | {_fmt(r['monthly_usd'], 0)} | {r['months']} | "
                       f"{_fmt(r['one_time_usd'], 0)} | {_fmt(r['phase_total_usd'], 0)} | {_fmt(r['onprem_monthly_usd'], 0)} | {_fmt(r['payback_months'], 1)} |")
    over = []
    for c in plan["configs"]:
        cap = capacity_limit_mau(plan, c["id"])
        if cap is not None:
            svc = {l["service"] for l in config_cost(plan, c["id"], max(cap, 1) * 1.01)["lines"] if l.get("over_capacity")}
            over.append(f"- {c.get('label', c['id'])}: MAU {_fmt(cap)}부터 {', '.join(sorted(svc))} 용량 초과")
    if over:
        out += ["", "⚠️ 용량 한계 (그 이상은 더 큰 단계나 구조 변경 필요):"] + over
    uv = unverified(plan)
    if uv:
        out += ["", f"⚠️ 검증 안 된 단가 {len(uv)}건: {', '.join(uv)}"]
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    print(summary_markdown(load_plan(sys.argv[1])))
