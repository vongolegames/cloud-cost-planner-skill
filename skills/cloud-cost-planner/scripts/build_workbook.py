#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl>=3.1"]
# ///
"""plan.json → 비용 분석 엑셀(.xlsx).

    uv run --script build_workbook.py plan.json out.xlsx

시트: 요약 / 구성안 비교 / 구성안별 상세 / 페이즈별 비용 / 규모별 비용 / 기능-비용 페어 / 가정·출처
환율 셀(요약!C7)을 바꾸면 원화 열이 모두 다시 계산된다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costlib as cl  # noqa: E402

from openpyxl import Workbook  # noqa: E402
from openpyxl.chart import BarChart, LineChart, Reference  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

HEAD_FILL = PatternFill("solid", fgColor="1F3A5F")
HEAD_FONT = Font(bold=True, color="FFFFFF")
SUB_FILL = PatternFill("solid", fgColor="E8EEF5")
WARN_FILL = PatternFill("solid", fgColor="FFF2CC")
GOOD_FILL = PatternFill("solid", fgColor="E2F0D9")
BAD_FILL = PatternFill("solid", fgColor="F8D7DA")
THIN = Side(style="thin", color="C9D1DB")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
USD = '#,##0.00'
USD0 = '#,##0'
KRW = '#,##0"원"'
RATE_REF = "'요약'!$C$7"  # sheet_summary의 info 순서와 맞춘다


def header(ws, row: int, labels: list[str], col: int = 1) -> None:
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=lab)
        c.fill, c.font, c.border = HEAD_FILL, HEAD_FONT, BOX
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def widths(ws, spec: dict[str, int]) -> None:
    for col, w in spec.items():
        ws.column_dimensions[col].width = w


def boxed(ws, r1: int, r2: int, c1: int, c2: int) -> None:
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(row=r, column=c).border = BOX


def sheet_summary(wb, plan, base_mau):
    ws = wb.active
    ws.title = "요약"
    proj = plan.get("project", {})
    cur = proj.get("currency", {})
    budget = proj.get("budget_monthly_usd")
    ws["A1"] = ("[초안·단가 미확인] " if plan.get("_draft") else "") + f"{proj.get('name', '프로젝트')} — 클라우드 구성·비용 제안"
    ws["A1"].font = Font(bold=True, size=16)
    ws["A2"] = f"단가 기준일 {plan.get('price_as_of', '?')} · 기준 MAU {base_mau:,.0f} · 모든 금액은 월 기준(세금·지원 플랜 제외, 별도 표기 시 예외)"
    ws["A2"].font = Font(italic=True, color="666666")

    info = [
        ("서비스 지역", ", ".join(proj.get("regions", []))),
        ("스택", proj.get("stack", "")),
        ("요구 사항", " / ".join(proj.get("requirements", []))),
        ("월 예산 (USD)", budget),
        (f"USD→{cur.get('display', 'KRW')} 환율", cur.get("usd_to_display", 1400)),
        ("단일/멀티 결정", plan.get("decision", {}).get("topology", "")),
        ("결정 근거", plan.get("decision", {}).get("rationale", "")),
    ]
    for i, (k, v) in enumerate(info):
        r = 3 + i
        ws.cell(row=r, column=2, value=k).font = Font(bold=True)
        c = ws.cell(row=r, column=3, value=v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if k.startswith("월 예산"):
            c.number_format = USD0
        if "환율" in k:
            c.fill = WARN_FILL  # 바꿔도 되는 입력 셀
    # 예산이 C6, 환율이 C7에 오도록 위 순서를 유지한다 (RATE_REF)

    r0 = 12
    ws.cell(row=r0 - 1, column=2, value="구성안 비교 (기준 MAU)").font = Font(bold=True, size=12)
    header(ws, r0, ["구성안", "형태", "공급자", "월 비용 USD", "월 비용 원화", "예산 대비", "예산 초과 MAU", "용량 한계 MAU", "한 줄 요약"], col=2)
    for i, cfg in enumerate(plan["configs"]):
        r = r0 + 1 + i
        cc = cl.config_cost(plan, cfg["id"], base_mau)
        breach = cl.budget_breach_mau(plan, cfg["id"], budget) if budget else None
        vals = [cfg.get("label", cfg["id"]), cfg.get("topology", ""), ", ".join(sorted(cc["by_provider"])),
                round(cc["total_usd"], 2), None, None,
                cl.breach_label(breach), cl.limit_label(cl.capacity_limit_mau(plan, cfg["id"])), cfg.get("summary", "")]
        for j, v in enumerate(vals):
            ws.cell(row=r, column=2 + j, value=v)
        ws.cell(row=r, column=5).number_format = USD
        ws.cell(row=r, column=6, value=f"=E{r}*{RATE_REF}").number_format = KRW
        if budget:
            c = ws.cell(row=r, column=7, value=f"=E{r}/$C$6")  # C6 = 월 예산
            c.number_format = "0%"
            c.fill = GOOD_FILL if cc["total_usd"] <= budget else BAD_FILL
        for k in (6, 7):
            if isinstance(vals[k], (int, float)):
                ws.cell(row=r, column=2 + k).number_format = USD0
        if vals[7] != "한계 없음":
            ws.cell(row=r, column=9).fill = WARN_FILL
        ws.cell(row=r, column=10).alignment = Alignment(wrap_text=True, vertical="top")
    boxed(ws, r0, r0 + len(plan["configs"]), 2, 10)

    rec = plan.get("decision", {}).get("recommended_config")
    r = r0 + len(plan["configs"]) + 2
    if rec:
        ws.cell(row=r, column=2, value="추천").font = Font(bold=True)
        ws.cell(row=r, column=3, value=f"{plan['_configs'][rec].get('label', rec)} — {plan.get('decision', {}).get('recommendation', '')}")
        r += 1
    uv = cl.unverified(plan)
    if uv:
        c = ws.cell(row=r, column=2, value=f"⚠ 공식 가격표로 확인하지 않은 단가 {len(uv)}건 — '기능-비용 페어' 시트의 노란 행")
        c.font = Font(bold=True, color="9C5700")
        r += 1
    for k, note in enumerate(plan.get("caveats", [])):
        ws.cell(row=r + k, column=2, value=f"· {note}")
    widths(ws, {"A": 2, "B": 18, "C": 16, "D": 22, "E": 14, "F": 16, "G": 10, "H": 14, "I": 14, "J": 60})
    ws.column_dimensions["C"].width = 30


def sheet_compare(wb, plan, base_mau):
    ws = wb.create_sheet("구성안 비교")
    caps: list[str] = []
    data = {}
    for cfg in plan["configs"]:
        cc = cl.config_cost(plan, cfg["id"], base_mau)
        data[cfg["id"]] = cc
        for l in cc["lines"]:
            if l["capability"] not in caps:
                caps.append(l["capability"])
    ws["A1"] = f"기능별 구성안 비교 — MAU {base_mau:,.0f}, 월 USD"
    ws["A1"].font = Font(bold=True, size=13)
    labels = ["기능"]
    for cfg in plan["configs"]:
        labels += [f"{cfg.get('label', cfg['id'])}\n서비스", "월 USD"]
    header(ws, 3, labels)
    for i, cap in enumerate(caps):
        r = 4 + i
        ws.cell(row=r, column=1, value=cap).font = Font(bold=True)
        for j, cfg in enumerate(plan["configs"]):
            ls = [l for l in data[cfg["id"]]["lines"] if l["capability"] == cap]
            svc = "\n".join(f"{l['provider']} {l['service']}" for l in ls) or "—"
            ws.cell(row=r, column=2 + 2 * j, value=svc).alignment = Alignment(wrap_text=True, vertical="top")
            c = ws.cell(row=r, column=3 + 2 * j, value=round(sum(l["monthly_usd"] for l in ls), 2) if ls else None)
            c.number_format = USD
    rt = 4 + len(caps)
    ws.cell(row=rt, column=1, value="합계").font = Font(bold=True)
    for j in range(len(plan["configs"])):
        col = get_column_letter(3 + 2 * j)
        c = ws.cell(row=rt, column=3 + 2 * j, value=f"=SUM({col}4:{col}{rt - 1})")
        c.number_format, c.font, c.fill = USD, Font(bold=True), SUB_FILL
    boxed(ws, 3, rt, 1, 1 + 2 * len(plan["configs"]))
    ws.column_dimensions["A"].width = 16
    for j in range(len(plan["configs"])):
        ws.column_dimensions[get_column_letter(2 + 2 * j)].width = 34
        ws.column_dimensions[get_column_letter(3 + 2 * j)].width = 12


def sheet_config_detail(wb, plan, base_mau):
    for cfg in plan["configs"]:
        name = f"상세_{cfg.get('label', cfg['id'])}"[:31]
        ws = wb.create_sheet(name)
        cc = cl.config_cost(plan, cfg["id"], base_mau)
        ws["A1"] = f"{cfg.get('label', cfg['id'])} ({cfg.get('topology', '')}) — MAU {base_mau:,.0f}"
        ws["A1"].font = Font(bold=True, size=13)
        ws["A2"] = cfg.get("rationale", "")
        ws["A2"].alignment = Alignment(wrap_text=True)
        ws.merge_cells("A2:K2")
        ws.row_dimensions[2].height = 45
        header(ws, 4, ["역할", "기능", "공급자", "서비스/SKU", "과금 기준", "사용량", "단위", "과금 사용량", "월 USD", "월 원화", "단가 검증"])
        for i, l in enumerate(cc["lines"]):
            r = 5 + i
            vals = [l["role"] + (" ⚠ 용량 초과" if l.get("over_capacity") else ""), l["capability"], l["provider"], l["service"], l["driver"],
                    round(l["units"], 3), l["unit"], round(l["billable_units"], 3), round(l["monthly_usd"], 2), None,
                    "확인" if l["verified"] else "미확인"]
            for j, v in enumerate(vals):
                ws.cell(row=r, column=1 + j, value=v)
            ws.cell(row=r, column=9).number_format = USD
            ws.cell(row=r, column=10, value=f"=I{r}*{RATE_REF}").number_format = KRW
            if not l["verified"]:
                ws.cell(row=r, column=11).fill = WARN_FILL
        rt = 5 + len(cc["lines"])
        ws.cell(row=rt, column=8, value="합계").font = Font(bold=True)
        for col, fmt in (("I", USD), ("J", KRW)):
            c = ws[f"{col}{rt}"]
            c.value = f"=SUM({col}5:{col}{rt - 1})"
            c.number_format, c.font, c.fill = fmt, Font(bold=True), SUB_FILL
        boxed(ws, 4, rt, 1, 11)
        widths(ws, {"A": 16, "B": 14, "C": 12, "D": 30, "E": 12, "F": 12, "G": 14, "H": 12, "I": 12, "J": 14, "K": 9})


def sheet_phases(wb, plan):
    rows = cl.phase_table(plan)
    if not rows:
        return
    ws = wb.create_sheet("페이즈별 비용")
    ws["A1"] = "페이즈에 따른 비용 변화"
    ws["A1"].font = Font(bold=True, size=13)
    header(ws, 3, ["페이즈", "종류", "구성안", "MAU", "월 USD", "기간(월)", "일회성 USD", "페이즈 합계 USD", "페이즈 합계 원화",
                   "온프레미스 월 USD", "월 절감 USD", "회수 기간(월)", "메모"])
    for i, p in enumerate(rows):
        r = 4 + i
        cfg_label = plan["_configs"][p["config"]].get("label", p["config"])
        vals = [p["label"], p["kind"], cfg_label, p["mau"], round(p["monthly_usd"], 2), p["months"], round(p["one_time_usd"], 2)]
        for j, v in enumerate(vals):
            ws.cell(row=r, column=1 + j, value=v)
        ws.cell(row=r, column=4).number_format = USD0
        ws.cell(row=r, column=5).number_format = USD
        ws.cell(row=r, column=7).number_format = USD0
        ws.cell(row=r, column=8, value=f"=E{r}*F{r}+G{r}").number_format = USD0
        ws.cell(row=r, column=9, value=f"=H{r}*{RATE_REF}").number_format = KRW
        if p["onprem_monthly_usd"] is not None:
            ws.cell(row=r, column=10, value=p["onprem_monthly_usd"]).number_format = USD0
            ws.cell(row=r, column=11, value=f"=J{r}-E{r}").number_format = USD0
            ws.cell(row=r, column=12, value=f'=IF(AND(K{r}>0,G{r}>0),G{r}/K{r},"-")').number_format = "0.0"
        ws.cell(row=r, column=13, value=p["notes"]).alignment = Alignment(wrap_text=True, vertical="top")
    last = 3 + len(rows)
    boxed(ws, 3, last, 1, 13)
    widths(ws, {"A": 18, "B": 10, "C": 14, "D": 10, "E": 12, "F": 8, "G": 12, "H": 14, "I": 16, "J": 14, "K": 12, "L": 10, "M": 50})

    # 일회성 비용 내역
    r = last + 2
    ws.cell(row=r, column=1, value="일회성 비용 내역").font = Font(bold=True)
    header(ws, r + 1, ["페이즈", "항목", "USD"])
    k = r + 2
    for ph in plan.get("phases", []):
        for o in ph.get("one_time", []):
            ws.cell(row=k, column=1, value=ph.get("label", ph["id"]))
            ws.cell(row=k, column=2, value=o["label"])
            ws.cell(row=k, column=3, value=o["usd"]).number_format = USD0
            k += 1
    boxed(ws, r + 1, max(k - 1, r + 1), 1, 3)

    # 페이즈별 기능 구성 (누적 막대용)
    caps = sorted({c for p in rows for c in p["by_capability"]})
    r = k + 1
    ws.cell(row=r, column=1, value="페이즈별 월 비용 — 기능 분해(USD)").font = Font(bold=True)
    header(ws, r + 1, ["페이즈"] + caps)
    for i, p in enumerate(rows):
        ws.cell(row=r + 2 + i, column=1, value=p["label"])
        for j, cap in enumerate(caps):
            ws.cell(row=r + 2 + i, column=2 + j, value=round(p["by_capability"].get(cap, 0), 2)).number_format = USD
    boxed(ws, r + 1, r + 1 + len(rows), 1, 1 + len(caps))

    ch = BarChart()
    ch.type, ch.grouping, ch.overlap = "col", "stacked", 100
    ch.title, ch.y_axis.title = "페이즈별 월 비용 (기능별)", "USD/월"
    data = Reference(ws, min_col=2, max_col=1 + len(caps), min_row=r + 1, max_row=r + 1 + len(rows))
    cats = Reference(ws, min_col=1, min_row=r + 2, max_row=r + 1 + len(rows))
    ch.add_data(data, titles_from_data=True)
    ch.set_categories(cats)
    ch.height, ch.width = 9, 18
    ws.add_chart(ch, f"O3")


def sheet_scale(wb, plan):
    st = cl.scale_table(plan)
    ws = wb.create_sheet("규모별 비용")
    cfgs = plan["configs"]
    n = len(st["tiers"])
    ws["A1"] = "MAU에 따른 월 비용과 증폭비"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "증폭비 = 해당 구간 비용 ÷ 첫 구간 비용. 사용자 증가율보다 증폭비가 낮으면 규모의 경제가 작동하는 구조."
    ws["A2"].font = Font(italic=True, color="666666")

    # 표 1: 월 비용
    header(ws, 4, ["MAU", "DAU"] + [c.get("label", c["id"]) for c in cfgs])
    for i, m in enumerate(st["tiers"]):
        r = 5 + i
        ws.cell(row=r, column=1, value=m).number_format = USD0
        ws.cell(row=r, column=2, value=round(m * plan["traffic_profile"]["dau_mau_ratio"])).number_format = USD0
        for j, c in enumerate(cfgs):
            ws.cell(row=r, column=3 + j, value=round(st["configs"][c["id"]][i]["total_usd"], 2)).number_format = USD
    boxed(ws, 4, 4 + n, 1, 2 + len(cfgs))

    # 표 2: 증폭비 (수식)
    r2 = 6 + n
    ws.cell(row=r2 - 1, column=1, value="증폭비 (첫 구간 대비)").font = Font(bold=True)
    header(ws, r2, ["MAU", "사용자 배수"] + [c.get("label", c["id"]) for c in cfgs])
    for i in range(n):
        r = r2 + 1 + i
        ws.cell(row=r, column=1, value=f"=A{5 + i}").number_format = USD0
        ws.cell(row=r, column=2, value=f"=A{5 + i}/$A$5").number_format = '0.0"×"'
        for j in range(len(cfgs)):
            col = get_column_letter(3 + j)
            ws.cell(row=r, column=3 + j, value=f"=IF({col}$5=0,\"-\",{col}{5 + i}/{col}$5)").number_format = '0.0"×"'
    boxed(ws, r2, r2 + n, 1, 2 + len(cfgs))

    # 표 3: 사용자 1천 명당 비용 (수식)
    r3 = r2 + n + 2
    ws.cell(row=r3 - 1, column=1, value="MAU 1,000명당 월 비용 (USD)").font = Font(bold=True)
    header(ws, r3, ["MAU", ""] + [c.get("label", c["id"]) for c in cfgs])
    for i in range(n):
        r = r3 + 1 + i
        ws.cell(row=r, column=1, value=f"=A{5 + i}").number_format = USD0
        for j in range(len(cfgs)):
            col = get_column_letter(3 + j)
            ws.cell(row=r, column=3 + j, value=f"={col}{5 + i}/A{5 + i}*1000").number_format = USD
    boxed(ws, r3, r3 + n, 1, 2 + len(cfgs))

    # 예산 기준선
    budget = plan.get("project", {}).get("budget_monthly_usd")
    r4 = r3 + n + 2
    if budget:
        ws.cell(row=r4, column=1, value="월 예산 USD").font = Font(bold=True)
        ws.cell(row=r4, column=2, value=budget).number_format = USD0
        ws.cell(row=r4 + 1, column=1, value="예산 초과 MAU").font = Font(bold=True)
        ws.cell(row=r4 + 2, column=1, value="용량 한계 MAU").font = Font(bold=True)
        for j, c in enumerate(cfgs):
            b = cl.budget_breach_mau(plan, c["id"], budget)
            ws.cell(row=r4, column=3 + j, value=c.get("label", c["id"]))
            ws.cell(row=r4 + 1, column=3 + j, value=cl.breach_label(b)).number_format = USD0
            ws.cell(row=r4 + 2, column=3 + j, value=cl.limit_label(cl.capacity_limit_mau(plan, c["id"]))).number_format = USD0

    widths(ws, {"A": 14, "B": 12})
    for j in range(len(cfgs)):
        ws.column_dimensions[get_column_letter(3 + j)].width = 16

    ch = LineChart()
    ch.title, ch.y_axis.title, ch.x_axis.title = "MAU별 월 비용", "USD/월 (로그)", "MAU"
    ch.y_axis.scaling.logBase = 10
    data = Reference(ws, min_col=3, max_col=2 + len(cfgs), min_row=4, max_row=4 + n)
    ch.add_data(data, titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=4 + n))
    ch.height, ch.width = 9, 18
    ws.add_chart(ch, f"{get_column_letter(4 + len(cfgs))}4")

    # 추천(또는 첫) 구성안의 기능별 분해
    rec = plan.get("decision", {}).get("recommended_config") or cfgs[0]["id"]
    r5 = r4 + 5
    ws.cell(row=r5 - 1, column=1, value=f"{plan['_configs'][rec].get('label', rec)} — 기능별 분해(USD)").font = Font(bold=True)
    per_tier = [cl.config_cost(plan, rec, m)["by_capability"] for m in st["tiers"]]
    caps = sorted({k for d in per_tier for k in d})
    header(ws, r5, ["MAU"] + caps)
    for i, m in enumerate(st["tiers"]):
        ws.cell(row=r5 + 1 + i, column=1, value=m).number_format = USD0
        for j, cap in enumerate(caps):
            ws.cell(row=r5 + 1 + i, column=2 + j, value=round(per_tier[i].get(cap, 0), 2)).number_format = USD
    boxed(ws, r5, r5 + n, 1, 1 + len(caps))
    for j in range(len(caps)):
        col = get_column_letter(2 + j)
        if ws.column_dimensions[col].width is None or ws.column_dimensions[col].width < 13:
            ws.column_dimensions[col].width = 13


def sheet_catalog(wb, plan):
    ws = wb.create_sheet("기능-비용 페어")
    ws["A1"] = "공식 가격표로 확인한 기능·단가 (노란 행 = 미확인: 최종본에는 없어야 함)"
    ws["A1"].font = Font(bold=True, size=13)
    cols = ["id", "공급자", "기능", "서비스/SKU", "리전", "과금 기준", "기본료 USD/월", "단가 USD", "단위", "무료 제공량",
            "구간 단가", "확인", "기준일", "출처", "가격표 원문", "메모"]
    header(ws, 3, cols)
    for i, c in enumerate(plan.get("catalog", [])):
        r = 4 + i
        pr = c.get("pricing", {})
        tiers = "; ".join(f"≤{t['up_to'] if t.get('up_to') is not None else '∞'}: {t['price']}" for t in pr.get("tiers", []))
        vals = [c["id"], c["provider"], c["capability"], c["service"], c.get("region", ""), pr.get("driver", ""),
                pr.get("base_monthly_usd", 0), pr.get("unit_price_usd", ""), pr.get("unit", ""), pr.get("free_units", ""),
                tiers, "확인" if cl.is_verified(c) else "미확인", c.get("as_of", ""), c.get("source", ""), c.get("price_quote", ""), c.get("notes", "")]
        for j, v in enumerate(vals):
            cell = ws.cell(row=r, column=1 + j, value=v)
            if not cl.is_verified(c):
                cell.fill = WARN_FILL
        src = c.get("source", "")
        if src.startswith("http"):
            ws.cell(row=r, column=14).hyperlink = src
            ws.cell(row=r, column=14).font = Font(color="0563C1", underline="single")
    boxed(ws, 3, 3 + len(plan.get("catalog", [])), 1, len(cols))
    ws.auto_filter.ref = f"A3:{get_column_letter(len(cols))}{3 + len(plan.get('catalog', []))}"
    ws.freeze_panes = "B4"
    widths(ws, {"A": 22, "B": 12, "C": 12, "D": 30, "E": 14, "F": 11, "G": 11, "H": 10, "I": 14, "J": 10,
                "K": 22, "L": 7, "M": 11, "N": 40, "O": 40, "P": 40})


def sheet_assumptions(wb, plan):
    ws = wb.create_sheet("가정·출처")
    ws["A1"] = "사용량 가정과 MAU별 환산 사용량"
    ws["A1"].font = Font(bold=True, size=13)
    labels = {
        "dau_mau_ratio": "DAU/MAU 비율", "req_per_dau": "DAU 1명당 하루 요청 수", "avg_response_kb": "요청당 평균 응답 KB",
        "static_kb_per_dau": "DAU 1명당 하루 정적 자산 KB(CDN)", "peak_factor": "피크/평균 RPS 배수",
        "storage_mb_per_mau": "MAU 1명당 스토리지 MB", "db_mb_per_mau": "MAU 1명당 DB MB",
        "rps_per_instance": "인스턴스 1대 처리 RPS", "fn_ms_per_req": "함수 실행 ms/요청", "fn_mem_gb": "함수 메모리 GB",
        "team_seats": "좌석 과금 인원", "days_per_month": "월 일수", "concurrent_ratio": "피크 동시 세션 / DAU",
    }
    header(ws, 3, ["가정", "값", "근거"])
    notes = plan.get("traffic_profile_notes", {})
    for i, (k, v) in enumerate(plan["traffic_profile"].items()):
        ws.cell(row=4 + i, column=1, value=labels.get(k, k))
        ws.cell(row=4 + i, column=2, value=v)
        ws.cell(row=4 + i, column=3, value=notes.get(k, ""))
    end = 3 + len(plan["traffic_profile"])
    boxed(ws, 3, end, 1, 3)

    r = end + 2
    ws.cell(row=r, column=1, value="MAU별 환산 사용량 (월)").font = Font(bold=True)
    keys = [("dau", "DAU"), ("requests_m", "요청(백만)"), ("egress_gb", "API 전송 GB"), ("cdn_gb", "CDN 전송 GB"),
            ("storage_gb", "스토리지 GB"), ("db_gb", "DB GB"), ("peak_rps", "피크 RPS"), ("concurrent", "피크 동시 세션"), ("fn_gb_s", "함수 GB-초")]
    header(ws, r + 1, ["MAU"] + [k[1] for k in keys])
    for i, m in enumerate(plan.get("scale_tiers") or [1_000, 10_000, 100_000, 1_000_000]):
        u = cl.derive(m, plan["traffic_profile"])
        ws.cell(row=r + 2 + i, column=1, value=m).number_format = USD0
        for j, (k, _) in enumerate(keys):
            ws.cell(row=r + 2 + i, column=2 + j, value=round(u[k], 2)).number_format = '#,##0.0'
    n = len(plan.get("scale_tiers") or [0, 0, 0, 0])
    boxed(ws, r + 1, r + 1 + n, 1, 1 + len(keys))

    r = r + n + 3
    ws.cell(row=r, column=1, value="출처").font = Font(bold=True)
    srcs = sorted({(c["provider"], c.get("source", "")) for c in plan.get("catalog", []) if c.get("source")})
    for i, (p, s) in enumerate(srcs):
        ws.cell(row=r + 1 + i, column=1, value=p)
        c = ws.cell(row=r + 1 + i, column=2, value=s)
        if s.startswith("http"):
            c.hyperlink, c.font = s, Font(color="0563C1", underline="single")
    widths(ws, {"A": 30, "B": 14, "C": 60})
    for j in range(len(keys)):
        col = get_column_letter(2 + j)
        if col not in ("B", "C"):
            ws.column_dimensions[col].width = 13


def build(plan_path: str, out_path: str, draft: bool = False) -> None:
    plan = cl.load_plan(plan_path)
    cl.require_verified(plan, draft)
    proj = plan.get("project", {})
    base_mau = proj.get("target_mau") or (plan.get("phases") or [{"mau": 10000}])[0]["mau"]
    wb = Workbook()
    sheet_summary(wb, plan, base_mau)
    sheet_compare(wb, plan, base_mau)
    sheet_config_detail(wb, plan, base_mau)
    sheet_phases(wb, plan)
    sheet_scale(wb, plan)
    sheet_catalog(wb, plan)
    sheet_assumptions(wb, plan)
    wb.save(out_path)
    print(f"저장: {out_path}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--draft"]
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)
    build(args[0], args[1], draft="--draft" in sys.argv)
