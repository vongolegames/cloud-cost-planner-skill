"""User-facing strings for every output (workbook, dashboard, diagrams, CLI summary, errors).

Pick the language with plan["project"]["locale"] ("en" default, "ko"). To add a language, copy the
"en" block and translate the values; missing keys fall back to English.
"""
from __future__ import annotations

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # common
        "draft_prefix": "[DRAFT · unverified or stale prices] ",
        "title": "{name} — cloud setup & cost proposal",
        "project_fallback": "Project",
        "none_over": "Never",
        "over_from_start": "Over from the smallest scale",
        "no_limit": "No limit",
        "per_month": "/mo",
        "users": "Users",
        "monthly_usd": "USD/mo",
        "verified": "Verified",
        "unverified": "Unverified",
        "currency_suffix": " {code}",

        # errors
        "err_plan": "plan.json errors:",
        "err_missing_catalog": "config '{cfg}': catalog_id '{cid}' not found",
        "err_bad_driver": "config '{cfg}' item '{item}': driver '{drv}' must be one of {drivers}",
        "err_missing_config": "phase '{ph}': config '{cfg}' not found",
        "pp_verified": "verified is not true",
        "pp_source": "no official pricing URL (source)",
        "pp_as_of": "no check date (as_of)",
        "pp_quote": "no verbatim price quote (price_quote)",
        "gate_stop": "Some prices or the exchange rate are unverified or out of date, so no outputs were built.",
        "gate_fix": ("Unverified: check on the provider's official pricing page/API and fill verified, source, as_of, price_quote.\n"
                     "Out of date: reopen source, update the price, price_quote and as_of (note any price change).\n"
                     "Exchange rate: python3 scripts/update_rate.py plan.json --write"),
        "gate_draft": "(If an internal draft is really needed, pass --draft. Every output will be marked 'DRAFT · unverified or stale prices'.)",
        "stale_line": "{id}: price checked {as_of}, {age} days ago (limit {limit})",
        "rate_line": "exchange rate: {msg}",
        "rp_missing": "no USD→{code} rate (currency.usd_to_display)",
        "rp_source": "no source (currency.source)",
        "rp_as_of": "no date (currency.as_of)",
        "rp_stale": "checked {as_of}, {age} days ago (limit {limit})",
        "chk_ok": "Prices and exchange rate are verified and current.",
        "chk_head": "Update these before building outputs:",
        "stale": "Out of date",
        "rate_unchecked": "default rate, not checked",

        # CLI summary
        "md_title": "# {name} — monthly cost summary (base MAU {mau})",
        "md_cols": "| Option | Topology | Monthly (USD) | vs budget | Over-budget MAU | Capacity-limit MAU |",
        "md_scale": "## Monthly cost by scale (USD, × = multiple of the first tier)",
        "md_phase": "## By phase",
        "md_phase_cols": "| Phase | Option | MAU | Monthly | Months | One-time | Phase total | On-prem monthly | Payback (months) |",
        "md_cap_head": "⚠️ Capacity limits (beyond these, a bigger step or an architecture change is needed):",
        "md_cap_line": "- {cfg}: from MAU {mau}, {svc} is over capacity",
        "md_unverified": "⚠️ {n} unverified prices: {ids}",

        # workbook: summary
        "sh_summary": "Summary",
        "sum_sub": "Prices as of {as_of} · base MAU {mau} · all amounts monthly (tax and support plans excluded unless stated)",
        "k_regions": "Service regions",
        "k_stack": "Stack",
        "k_requirements": "Requirements",
        "k_budget": "Monthly budget (USD)",
        "k_rate": "USD→{code} rate",
        "k_topology": "Single/multi decision",
        "k_rationale": "Rationale",
        "sum_compare": "Options compared (base MAU)",
        "h_option": "Option", "h_topology": "Topology", "h_providers": "Providers", "h_usd": "Monthly USD",
        "h_local": "Monthly {code}", "h_vs_budget": "vs budget", "h_breach": "Over-budget MAU",
        "h_cap": "Capacity-limit MAU", "h_summary": "One-line summary",
        "recommended": "Recommended",
        "sum_unverified": "⚠ {n} prices not checked against an official price list — yellow rows in '{sheet}'",

        # workbook: compare
        "sh_compare": "Options compared",
        "cmp_title": "Options by capability — MAU {mau}, USD/mo",
        "h_capability": "Capability", "h_service": "{cfg}\nservice", "total": "Total",

        # workbook: detail
        "sh_detail": "Detail_{cfg}",
        "h_role": "Role", "h_provider": "Provider", "h_sku": "Service/SKU", "h_driver": "Billing basis",
        "h_units": "Usage", "h_unit": "Unit", "h_billable": "Billable", "h_check": "Price check",
        "over_capacity": " ⚠ over capacity",

        # workbook: phases
        "sh_phases": "Cost by phase",
        "ph_title": "How cost changes by phase",
        "h_phase": "Phase", "h_kind": "Kind", "h_months": "Months", "h_one_time": "One-time USD",
        "h_phase_total": "Phase total USD", "h_phase_total_local": "Phase total {code}",
        "h_onprem": "On-prem monthly USD", "h_saving": "Monthly saving USD", "h_payback": "Payback (months)",
        "h_notes": "Notes", "h_item": "Item",
        "ph_one_time": "One-time cost items",
        "ph_breakdown": "Monthly cost by phase — by capability (USD)",
        "ch_phase": "Monthly cost by phase (by capability)",

        # workbook: scale
        "sh_scale": "Cost by scale",
        "sc_title": "Monthly cost and multiplier by MAU",
        "sc_note": "Multiplier = tier cost ÷ first-tier cost. If it grows slower than users, the setup has economies of scale.",
        "sc_mult": "Multiplier (vs first tier)", "h_user_mult": "User multiple",
        "sc_per_1k": "Monthly cost per 1,000 MAU (USD)",
        "sc_budget": "Monthly budget USD",
        "sc_breakdown": "{cfg} — by capability (USD)",
        "ch_scale": "Monthly cost by MAU", "ax_usd_log": "USD/mo (log)",

        # workbook: catalog
        "sh_catalog": "Capability-price pairs",
        "cat_title": "Capabilities and prices checked against official price lists (yellow = unverified: must not appear in a final version)",
        "h_id": "id", "h_region": "Region", "h_base": "Base USD/mo", "h_unit_price": "Unit price USD",
        "h_free": "Free allowance", "h_tiers": "Tier prices", "h_as_of": "As of", "h_source": "Source",
        "h_quote": "Price quote",

        # workbook: assumptions
        "sh_assumptions": "Assumptions & sources",
        "as_title": "Usage assumptions and derived usage by MAU",
        "h_assumption": "Assumption", "h_value": "Value", "h_basis": "Basis",
        "as_derived": "Derived monthly usage by MAU",
        "as_sources": "Sources",
        "p_dau_mau_ratio": "DAU/MAU ratio", "p_req_per_dau": "Requests per DAU per day",
        "p_avg_response_kb": "Avg response KB", "p_static_kb_per_dau": "Static KB per DAU per day (CDN)",
        "p_peak_factor": "Peak/average RPS", "p_storage_mb_per_mau": "Storage MB per MAU",
        "p_db_mb_per_mau": "DB MB per MAU", "p_rps_per_instance": "RPS per instance",
        "p_fn_ms_per_req": "Function ms per request", "p_fn_mem_gb": "Function memory GB",
        "p_team_seats": "Billed seats", "p_days_per_month": "Days per month",
        "p_concurrent_ratio": "Peak concurrent sessions / DAU",
        "p_agent_runs_per_dau": "Agent runs per DAU per day", "p_agent_runs_fixed_month": "Scheduled agent runs per month",
        "p_agent_in_ktok_per_run": "Input tokens per run (K)", "p_agent_out_ktok_per_run": "Output tokens per run (K)",
        "p_agent_cache_hit_ratio": "Prompt-cache hit share of input", "p_agent_sandbox_min_per_run": "Sandbox minutes per run",
        "p_agent_sandbox_vcpu": "Sandbox vCPU", "p_agent_sandbox_mem_gb": "Sandbox memory GB",
        "p_agent_browser_min_per_run": "Cloud browser minutes per run", "p_agent_tool_calls_per_run": "Billed tool calls per run",
        "u_dau": "DAU", "u_requests_m": "Requests (M)", "u_egress_gb": "API transfer GB",
        "u_cdn_gb": "CDN transfer GB", "u_storage_gb": "Storage GB", "u_db_gb": "DB GB",
        "u_peak_rps": "Peak RPS", "u_concurrent": "Peak concurrent sessions", "u_fn_gb_s": "Function GB-s",
        "u_agent_runs": "Agent runs", "u_llm_in_mtok": "LLM input MTok", "u_llm_cached_mtok": "LLM cached input MTok",
        "u_llm_out_mtok": "LLM output MTok", "u_sandbox_hours": "Sandbox hours", "u_sandbox_vcpu_h": "Sandbox vCPU-h",
        "u_sandbox_gb_h": "Sandbox GB-h", "u_browser_hours": "Browser hours", "u_tool_calls_k": "Tool calls (K)",

        # dashboard
        "db_meta": "Regions {regions} · stack {stack} · base MAU {mau} · prices as of {as_of}",
        "db_budget": " · monthly budget ${budget}",
        "db_rate": " · USD→{code} {rate} ({as_of})",
        "db_of_budget": "{pct}% of budget",
        "db_cap": "Capacity-limit MAU {v}",
        "db_rec": " · recommended",
        "db_approx": "≈ {v}",
        "db_warn": "{n} prices were not checked against an official price list: {ids}",
        "db_diagram": "Architecture",
        "db_phases": "Cost by phase",
        "db_scale": "Cost growth by user scale",
        "db_scale_note": "× is the cost multiple of the first tier. Smaller than the user multiple means economies of scale; larger means unit cost rises with scale.",
        "db_mau_mult": "MAU (user multiple)",
        "db_payback_months": "{v:.1f} mo",
        "db_mau_log": "MAU (log)",
        "db_budget_line": "Budget ${v}",
        "db_th_phase": "Phase", "db_th_option": "Option", "db_th_monthly": "Monthly", "db_th_months": "Months",
        "db_th_one_time": "One-time", "db_th_total": "Phase total", "db_th_payback": "Payback",
    },
    "ko": {
        "draft_prefix": "[초안·단가 미확인 또는 오래됨] ",
        "title": "{name} — 클라우드 구성·비용 제안",
        "project_fallback": "프로젝트",
        "none_over": "초과 안 함",
        "over_from_start": "최소 규모부터 초과",
        "no_limit": "한계 없음",
        "per_month": "/월",
        "users": "사용자",
        "monthly_usd": "USD/월",
        "verified": "확인",
        "unverified": "미확인",
        "currency_suffix": " {code}",

        "err_plan": "plan.json 오류:",
        "err_missing_catalog": "config '{cfg}': catalog_id '{cid}' 없음",
        "err_bad_driver": "config '{cfg}' item '{item}': driver '{drv}'는 {drivers} 중 하나여야 함",
        "err_missing_config": "phase '{ph}': config '{cfg}' 없음",
        "pp_verified": "verified가 true가 아님",
        "pp_source": "공식 가격 페이지 URL(source) 없음",
        "pp_as_of": "확인 날짜(as_of) 없음",
        "pp_quote": "가격표 원문 인용(price_quote) 없음",
        "gate_stop": "확인하지 않았거나 오래된 단가·환율이 있어 산출물을 만들지 않습니다.",
        "gate_fix": ("미확인: 공급자 공식 가격 페이지/API에서 확인해 verified, source, as_of, price_quote를 채우세요.\n"
                     "오래됨: source를 다시 열어 단가, price_quote, as_of를 고치세요 (가격이 바뀌었으면 알리세요).\n"
                     "환율: python3 scripts/update_rate.py plan.json --write"),
        "gate_draft": "(내부 검토용 초안이 꼭 필요하면 --draft. 산출물 전체에 '초안·단가 미확인 또는 오래됨'이 표시됩니다.)",
        "stale_line": "{id}: 단가 확인일 {as_of}, {age}일 지남 (기준 {limit}일)",
        "rate_line": "환율: {msg}",
        "rp_missing": "USD→{code} 환율(currency.usd_to_display) 없음",
        "rp_source": "출처(currency.source) 없음",
        "rp_as_of": "날짜(currency.as_of) 없음",
        "rp_stale": "확인일 {as_of}, {age}일 지남 (기준 {limit}일)",
        "chk_ok": "단가와 환율이 모두 확인됐고 최신입니다.",
        "chk_head": "산출물을 만들기 전에 갱신할 것:",
        "stale": "오래됨",
        "rate_unchecked": "기본값, 확인 안 됨",

        "md_title": "# {name} — 월 비용 요약 (기준 MAU {mau})",
        "md_cols": "| 구성안 | 형태 | 월 비용(USD) | 예산 대비 | 예산 초과 MAU | 용량 한계 MAU |",
        "md_scale": "## 규모별 월 비용 (USD, ×는 첫 구간 대비 배수)",
        "md_phase": "## 페이즈별",
        "md_phase_cols": "| 페이즈 | 구성안 | MAU | 월 비용 | 기간(월) | 일회성 | 페이즈 합계 | 온프레미스 월 | 회수 기간(월) |",
        "md_cap_head": "⚠️ 용량 한계 (그 이상은 더 큰 단계나 구조 변경 필요):",
        "md_cap_line": "- {cfg}: MAU {mau}부터 {svc} 용량 초과",
        "md_unverified": "⚠️ 검증 안 된 단가 {n}건: {ids}",

        "sh_summary": "요약",
        "sum_sub": "단가 기준일 {as_of} · 기준 MAU {mau} · 모든 금액은 월 기준(세금·지원 플랜 제외, 별도 표기 시 예외)",
        "k_regions": "서비스 지역",
        "k_stack": "스택",
        "k_requirements": "요구 사항",
        "k_budget": "월 예산 (USD)",
        "k_rate": "USD→{code} 환율",
        "k_topology": "단일/멀티 결정",
        "k_rationale": "결정 근거",
        "sum_compare": "구성안 비교 (기준 MAU)",
        "h_option": "구성안", "h_topology": "형태", "h_providers": "공급자", "h_usd": "월 비용 USD",
        "h_local": "월 비용 {code}", "h_vs_budget": "예산 대비", "h_breach": "예산 초과 MAU",
        "h_cap": "용량 한계 MAU", "h_summary": "한 줄 요약",
        "recommended": "추천",
        "sum_unverified": "⚠ 공식 가격표로 확인하지 않은 단가 {n}건 — '{sheet}' 시트의 노란 행",

        "sh_compare": "구성안 비교",
        "cmp_title": "기능별 구성안 비교 — MAU {mau}, 월 USD",
        "h_capability": "기능", "h_service": "{cfg}\n서비스", "total": "합계",

        "sh_detail": "상세_{cfg}",
        "h_role": "역할", "h_provider": "공급자", "h_sku": "서비스/SKU", "h_driver": "과금 기준",
        "h_units": "사용량", "h_unit": "단위", "h_billable": "과금 사용량", "h_check": "단가 검증",
        "over_capacity": " ⚠ 용량 초과",

        "sh_phases": "페이즈별 비용",
        "ph_title": "페이즈에 따른 비용 변화",
        "h_phase": "페이즈", "h_kind": "종류", "h_months": "기간(월)", "h_one_time": "일회성 USD",
        "h_phase_total": "페이즈 합계 USD", "h_phase_total_local": "페이즈 합계 {code}",
        "h_onprem": "온프레미스 월 USD", "h_saving": "월 절감 USD", "h_payback": "회수 기간(월)",
        "h_notes": "메모", "h_item": "항목",
        "ph_one_time": "일회성 비용 내역",
        "ph_breakdown": "페이즈별 월 비용 — 기능 분해(USD)",
        "ch_phase": "페이즈별 월 비용 (기능별)",

        "sh_scale": "규모별 비용",
        "sc_title": "MAU에 따른 월 비용과 증폭비",
        "sc_note": "증폭비 = 해당 구간 비용 ÷ 첫 구간 비용. 사용자 증가율보다 증폭비가 낮으면 규모의 경제가 작동하는 구조.",
        "sc_mult": "증폭비 (첫 구간 대비)", "h_user_mult": "사용자 배수",
        "sc_per_1k": "MAU 1,000명당 월 비용 (USD)",
        "sc_budget": "월 예산 USD",
        "sc_breakdown": "{cfg} — 기능별 분해(USD)",
        "ch_scale": "MAU별 월 비용", "ax_usd_log": "USD/월 (로그)",

        "sh_catalog": "기능-비용 페어",
        "cat_title": "공식 가격표로 확인한 기능·단가 (노란 행 = 미확인: 최종본에는 없어야 함)",
        "h_id": "id", "h_region": "리전", "h_base": "기본료 USD/월", "h_unit_price": "단가 USD",
        "h_free": "무료 제공량", "h_tiers": "구간 단가", "h_as_of": "기준일", "h_source": "출처",
        "h_quote": "가격표 원문",

        "sh_assumptions": "가정·출처",
        "as_title": "사용량 가정과 MAU별 환산 사용량",
        "h_assumption": "가정", "h_value": "값", "h_basis": "근거",
        "as_derived": "MAU별 환산 사용량 (월)",
        "as_sources": "출처",
        "p_dau_mau_ratio": "DAU/MAU 비율", "p_req_per_dau": "DAU 1명당 하루 요청 수",
        "p_avg_response_kb": "요청당 평균 응답 KB", "p_static_kb_per_dau": "DAU 1명당 하루 정적 자산 KB(CDN)",
        "p_peak_factor": "피크/평균 RPS 배수", "p_storage_mb_per_mau": "MAU 1명당 스토리지 MB",
        "p_db_mb_per_mau": "MAU 1명당 DB MB", "p_rps_per_instance": "인스턴스 1대 처리 RPS",
        "p_fn_ms_per_req": "함수 실행 ms/요청", "p_fn_mem_gb": "함수 메모리 GB",
        "p_team_seats": "좌석 과금 인원", "p_days_per_month": "월 일수",
        "p_concurrent_ratio": "피크 동시 세션 / DAU",
        "p_agent_runs_per_dau": "DAU 1명당 하루 에이전트 실행", "p_agent_runs_fixed_month": "월 예약 에이전트 실행",
        "p_agent_in_ktok_per_run": "실행당 입력 토큰(천)", "p_agent_out_ktok_per_run": "실행당 출력 토큰(천)",
        "p_agent_cache_hit_ratio": "입력 중 프롬프트 캐시 적중 비율", "p_agent_sandbox_min_per_run": "실행당 샌드박스 분",
        "p_agent_sandbox_vcpu": "샌드박스 vCPU", "p_agent_sandbox_mem_gb": "샌드박스 메모리 GB",
        "p_agent_browser_min_per_run": "실행당 클라우드 브라우저 분", "p_agent_tool_calls_per_run": "실행당 과금 도구 호출",
        "u_dau": "DAU", "u_requests_m": "요청(백만)", "u_egress_gb": "API 전송 GB",
        "u_cdn_gb": "CDN 전송 GB", "u_storage_gb": "스토리지 GB", "u_db_gb": "DB GB",
        "u_peak_rps": "피크 RPS", "u_concurrent": "피크 동시 세션", "u_fn_gb_s": "함수 GB-초",
        "u_agent_runs": "에이전트 실행", "u_llm_in_mtok": "LLM 입력 백만 토큰", "u_llm_cached_mtok": "LLM 캐시 입력 백만 토큰",
        "u_llm_out_mtok": "LLM 출력 백만 토큰", "u_sandbox_hours": "샌드박스 시간", "u_sandbox_vcpu_h": "샌드박스 vCPU-시간",
        "u_sandbox_gb_h": "샌드박스 GB-시간", "u_browser_hours": "브라우저 시간", "u_tool_calls_k": "도구 호출(천)",

        "db_meta": "서비스 지역 {regions} · 스택 {stack} · 기준 MAU {mau} · 단가 기준일 {as_of}",
        "db_budget": " · 월 예산 ${budget}",
        "db_rate": " · 환율 USD→{code} {rate} ({as_of})",
        "db_of_budget": "예산의 {pct}%",
        "db_cap": "용량 한계 MAU {v}",
        "db_rec": " · 추천",
        "db_approx": "약 {v}",
        "db_warn": "공식 가격표로 확인하지 않은 단가가 {n}건 있습니다: {ids}",
        "db_diagram": "구성도",
        "db_phases": "페이즈별 비용 변화",
        "db_scale": "사용자 규모에 따른 비용 증폭",
        "db_scale_note": "×는 첫 구간 대비 비용 배수. 사용자 배수보다 작으면 규모의 경제, 크면 규모가 커질수록 단위 비용이 오르는 구조.",
        "db_mau_mult": "MAU (사용자 배수)",
        "db_payback_months": "{v:.1f}개월",
        "db_mau_log": "MAU (로그)",
        "db_budget_line": "예산 ${v}",
        "db_th_phase": "페이즈", "db_th_option": "구성안", "db_th_monthly": "월 비용", "db_th_months": "기간(월)",
        "db_th_one_time": "일회성", "db_th_total": "페이즈 합계", "db_th_payback": "회수 기간",
    },
}

LOCALES = tuple(STRINGS)


def locale_of(plan: dict | None) -> str:
    loc = ((plan or {}).get("project") or {}).get("locale", "en")
    return loc if loc in STRINGS else "en"


def tr(locale: str, key: str, **kw) -> str:
    s = STRINGS.get(locale, {}).get(key) or STRINGS["en"][key]
    return s.format(**kw) if kw else s


class T:
    """Bound translator: t = T(plan); t("title", name=...)."""

    def __init__(self, plan: dict | None = None, locale: str | None = None):
        self.locale = locale or locale_of(plan)

    def __call__(self, key: str, **kw) -> str:
        return tr(self.locale, key, **kw)
