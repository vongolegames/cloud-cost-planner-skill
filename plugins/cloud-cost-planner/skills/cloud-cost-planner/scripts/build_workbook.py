#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl>=3.1"]
# ///
"""plan.json → cost analysis workbook (.xlsx).

    uv run --script build_workbook.py plan.json out.xlsx [--draft]

Sheets: summary / options compared / one detail sheet per option / cost by phase / cost by scale /
capability-price pairs / assumptions & sources. Sheet names and labels follow project.locale (en/ko).
Change the exchange-rate cell (summary C7) and every local-currency column recalculates.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costlib as cl  # noqa: E402
from i18n import STRINGS, T  # noqa: E402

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


def local_format(code: str, locale: str) -> str:
    """Excel number format for the display currency."""
    if code == "KRW" and locale == "ko":
        return '#,##0"원"'
    sym = cl.CURRENCY_SYMBOL.get(code)
    return f'"{sym}"#,##0' if sym else f'#,##0" {code}"'


@dataclass
class Ctx:
    plan: dict
    t: T
    base_mau: float
    code: str
    rate: float
    local: str          # number format for local-currency cells
    rate_ref: str       # absolute reference to the exchange-rate cell

    @property
    def usd_only(self) -> bool:
        """Display currency is USD: local columns would repeat USD, so they are hidden (formulas stay)."""
        return self.code == "USD"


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


def sheet_summary(wb, x: Ctx):
    plan, t = x.plan, x.t
    ws = wb.active
    ws.title = t("sh_summary")
    proj = plan.get("project", {})
    budget = proj.get("budget_monthly_usd")
    ws["A1"] = (t("draft_prefix") if plan.get("_draft") else "") + t("title", name=proj.get("name", t("project_fallback")))
    ws["A1"].font = Font(bold=True, size=16)
    ws["A2"] = t("sum_sub", as_of=plan.get("price_as_of", "?"), mau=f"{x.base_mau:,.0f}")
    ws["A2"].font = Font(italic=True, color="666666")

    # Row order matters: budget must land on C6 and the rate on C7 (x.rate_ref, budget % formulas).
    info = [
        (t("k_regions"), ", ".join(proj.get("regions", []))),
        (t("k_stack"), proj.get("stack", "")),
        (t("k_requirements"), " / ".join(proj.get("requirements", []))),
        (t("k_budget"), budget),
        (t("k_rate", code=x.code), x.rate),
        (t("k_topology"), plan.get("decision", {}).get("topology", "")),
        (t("k_rationale"), plan.get("decision", {}).get("rationale", "")),
    ]
    for i, (k, v) in enumerate(info):
        r = 3 + i
        ws.cell(row=r, column=2, value=k).font = Font(bold=True)
        c = ws.cell(row=r, column=3, value=v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if r == 6:
            c.number_format = USD0
        if r == 7:
            c.fill = WARN_FILL  # input cell the reader may change
            cur = proj.get("currency", {})
            src = " · ".join(str(v) for v in (cur.get("as_of"), cur.get("source")) if v) or t("rate_unchecked")
            ws.cell(row=r, column=4, value=src).font = Font(italic=True, color="666666")

    r0 = 12
    ws.cell(row=r0 - 1, column=2, value=t("sum_compare")).font = Font(bold=True, size=12)
    header(ws, r0, [t("h_option"), t("h_topology"), t("h_providers"), t("h_usd"), t("h_local", code=x.code),
                    t("h_vs_budget"), t("h_breach"), t("h_cap"), t("h_summary")], col=2)
    for i, cfg in enumerate(plan["configs"]):
        r = r0 + 1 + i
        cc = cl.config_cost(plan, cfg["id"], x.base_mau)
        breach = cl.budget_breach_mau(plan, cfg["id"], budget) if budget else None
        cap = cl.capacity_limit_mau(plan, cfg["id"])
        vals = [cfg.get("label", cfg["id"]), cfg.get("topology", ""), ", ".join(sorted(cc["by_provider"])),
                round(cc["total_usd"], 2), None, None,
                cl.breach_label(breach, plan), cl.limit_label(cap, plan), cfg.get("summary", "")]
        for j, v in enumerate(vals):
            ws.cell(row=r, column=2 + j, value=v)
        ws.cell(row=r, column=5).number_format = USD
        ws.cell(row=r, column=6, value=f"=E{r}*{x.rate_ref}").number_format = x.local
        if budget:
            c = ws.cell(row=r, column=7, value=f"=E{r}/$C$6")
            c.number_format = "0%"
            c.fill = GOOD_FILL if cc["total_usd"] <= budget else BAD_FILL
        for k in (6, 7):
            if isinstance(vals[k], (int, float)):
                ws.cell(row=r, column=2 + k).number_format = USD0
        if cap is not None:
            ws.cell(row=r, column=9).fill = WARN_FILL
        ws.cell(row=r, column=10).alignment = Alignment(wrap_text=True, vertical="top")
    boxed(ws, r0, r0 + len(plan["configs"]), 2, 10)

    rec = plan.get("decision", {}).get("recommended_config")
    r = r0 + len(plan["configs"]) + 2
    if rec:
        ws.cell(row=r, column=2, value=t("recommended")).font = Font(bold=True)
        ws.cell(row=r, column=3, value=f"{plan['_configs'][rec].get('label', rec)} — {plan.get('decision', {}).get('recommendation', '')}")
        r += 1
    uv = cl.unverified(plan)
    if uv:
        c = ws.cell(row=r, column=2, value=t("sum_unverified", n=len(uv), sheet=t("sh_catalog")))
        c.font = Font(bold=True, color="9C5700")
        r += 1
    for k, note in enumerate(plan.get("caveats", [])):
        ws.cell(row=r + k, column=2, value=f"· {note}")
    widths(ws, {"A": 2, "B": 18, "C": 30, "D": 22, "E": 14, "F": 16, "G": 10, "H": 14, "I": 14, "J": 60})
    if x.usd_only:
        ws.row_dimensions[7].hidden = True
        ws.column_dimensions["F"].hidden = True


def sheet_compare(wb, x: Ctx):
    plan, t = x.plan, x.t
    ws = wb.create_sheet(t("sh_compare"))
    caps: list[str] = []
    data = {}
    for cfg in plan["configs"]:
        cc = cl.config_cost(plan, cfg["id"], x.base_mau)
        data[cfg["id"]] = cc
        for l in cc["lines"]:
            if l["capability"] not in caps:
                caps.append(l["capability"])
    ws["A1"] = t("cmp_title", mau=f"{x.base_mau:,.0f}")
    ws["A1"].font = Font(bold=True, size=13)
    labels = [t("h_capability")]
    for cfg in plan["configs"]:
        labels += [t("h_service", cfg=cfg.get("label", cfg["id"])), t("monthly_usd")]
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
    ws.cell(row=rt, column=1, value=t("total")).font = Font(bold=True)
    for j in range(len(plan["configs"])):
        col = get_column_letter(3 + 2 * j)
        c = ws.cell(row=rt, column=3 + 2 * j, value=f"=SUM({col}4:{col}{rt - 1})")
        c.number_format, c.font, c.fill = USD, Font(bold=True), SUB_FILL
    boxed(ws, 3, rt, 1, 1 + 2 * len(plan["configs"]))
    ws.column_dimensions["A"].width = 16
    for j in range(len(plan["configs"])):
        ws.column_dimensions[get_column_letter(2 + 2 * j)].width = 34
        ws.column_dimensions[get_column_letter(3 + 2 * j)].width = 12


def sheet_config_detail(wb, x: Ctx):
    plan, t = x.plan, x.t
    for cfg in plan["configs"]:
        ws = wb.create_sheet(t("sh_detail", cfg=cfg.get("label", cfg["id"]))[:31])
        cc = cl.config_cost(plan, cfg["id"], x.base_mau)
        ws["A1"] = f"{cfg.get('label', cfg['id'])} ({cfg.get('topology', '')}) — MAU {x.base_mau:,.0f}"
        ws["A1"].font = Font(bold=True, size=13)
        ws["A2"] = cfg.get("rationale", "")
        ws["A2"].alignment = Alignment(wrap_text=True)
        ws.merge_cells("A2:K2")
        ws.row_dimensions[2].height = 45
        header(ws, 4, [t("h_role"), t("h_capability"), t("h_provider"), t("h_sku"), t("h_driver"), t("h_units"),
                       t("h_unit"), t("h_billable"), t("monthly_usd"), t("h_local", code=x.code), t("h_check")])
        for i, l in enumerate(cc["lines"]):
            r = 5 + i
            vals = [l["role"] + (t("over_capacity") if l.get("over_capacity") else ""), l["capability"], l["provider"],
                    l["service"], l["driver"], round(l["units"], 3), l["unit"], round(l["billable_units"], 3),
                    round(l["monthly_usd"], 2), None, t("verified") if l["verified"] else t("unverified")]
            for j, v in enumerate(vals):
                ws.cell(row=r, column=1 + j, value=v)
            ws.cell(row=r, column=9).number_format = USD
            ws.cell(row=r, column=10, value=f"=I{r}*{x.rate_ref}").number_format = x.local
            if not l["verified"]:
                ws.cell(row=r, column=11).fill = WARN_FILL
        rt = 5 + len(cc["lines"])
        ws.cell(row=rt, column=8, value=t("total")).font = Font(bold=True)
        for col, fmt in (("I", USD), ("J", x.local)):
            c = ws[f"{col}{rt}"]
            c.value = f"=SUM({col}5:{col}{rt - 1})"
            c.number_format, c.font, c.fill = fmt, Font(bold=True), SUB_FILL
        boxed(ws, 4, rt, 1, 11)
        widths(ws, {"A": 16, "B": 14, "C": 12, "D": 30, "E": 12, "F": 12, "G": 14, "H": 12, "I": 12, "J": 14, "K": 10})
        if x.usd_only:
            ws.column_dimensions["J"].hidden = True


def sheet_phases(wb, x: Ctx):
    plan, t = x.plan, x.t
    rows = cl.phase_table(plan)
    if not rows:
        return
    ws = wb.create_sheet(t("sh_phases"))
    ws["A1"] = t("ph_title")
    ws["A1"].font = Font(bold=True, size=13)
    header(ws, 3, [t("h_phase"), t("h_kind"), t("h_option"), "MAU", t("monthly_usd"), t("h_months"), t("h_one_time"),
                   t("h_phase_total"), t("h_phase_total_local", code=x.code), t("h_onprem"), t("h_saving"),
                   t("h_payback"), t("h_notes")])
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
        ws.cell(row=r, column=9, value=f"=H{r}*{x.rate_ref}").number_format = x.local
        if p["onprem_monthly_usd"] is not None:
            ws.cell(row=r, column=10, value=p["onprem_monthly_usd"]).number_format = USD0
            ws.cell(row=r, column=11, value=f"=J{r}-E{r}").number_format = USD0
            ws.cell(row=r, column=12, value=f'=IF(AND(K{r}>0,G{r}>0),G{r}/K{r},"-")').number_format = "0.0"
        ws.cell(row=r, column=13, value=p["notes"]).alignment = Alignment(wrap_text=True, vertical="top")
    last = 3 + len(rows)
    boxed(ws, 3, last, 1, 13)
    widths(ws, {"A": 18, "B": 10, "C": 14, "D": 10, "E": 12, "F": 8, "G": 12, "H": 14, "I": 16, "J": 14, "K": 12, "L": 10, "M": 50})
    if x.usd_only:
        ws.column_dimensions["I"].hidden = True

    # one-time cost items
    r = last + 2
    ws.cell(row=r, column=1, value=t("ph_one_time")).font = Font(bold=True)
    header(ws, r + 1, [t("h_phase"), t("h_item"), "USD"])
    k = r + 2
    for ph in plan.get("phases", []):
        for o in ph.get("one_time", []):
            ws.cell(row=k, column=1, value=ph.get("label", ph["id"]))
            ws.cell(row=k, column=2, value=o["label"])
            ws.cell(row=k, column=3, value=o["usd"]).number_format = USD0
            k += 1
    boxed(ws, r + 1, max(k - 1, r + 1), 1, 3)

    # capability breakdown per phase (feeds the stacked bar)
    caps = sorted({c for p in rows for c in p["by_capability"]})
    r = k + 1
    ws.cell(row=r, column=1, value=t("ph_breakdown")).font = Font(bold=True)
    header(ws, r + 1, [t("h_phase")] + caps)
    for i, p in enumerate(rows):
        ws.cell(row=r + 2 + i, column=1, value=p["label"])
        for j, cap in enumerate(caps):
            ws.cell(row=r + 2 + i, column=2 + j, value=round(p["by_capability"].get(cap, 0), 2)).number_format = USD
    boxed(ws, r + 1, r + 1 + len(rows), 1, 1 + len(caps))

    ch = BarChart()
    ch.type, ch.grouping, ch.overlap = "col", "stacked", 100
    ch.title, ch.y_axis.title = t("ch_phase"), t("monthly_usd")
    data = Reference(ws, min_col=2, max_col=1 + len(caps), min_row=r + 1, max_row=r + 1 + len(rows))
    cats = Reference(ws, min_col=1, min_row=r + 2, max_row=r + 1 + len(rows))
    ch.add_data(data, titles_from_data=True)
    ch.set_categories(cats)
    ch.height, ch.width = 9, 18
    ws.add_chart(ch, "O3")


def sheet_scale(wb, x: Ctx):
    plan, t = x.plan, x.t
    st = cl.scale_table(plan)
    ws = wb.create_sheet(t("sh_scale"))
    cfgs = plan["configs"]
    n = len(st["tiers"])
    ws["A1"] = t("sc_title")
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = t("sc_note")
    ws["A2"].font = Font(italic=True, color="666666")

    # table 1: monthly cost
    header(ws, 4, ["MAU", "DAU"] + [c.get("label", c["id"]) for c in cfgs])
    for i, m in enumerate(st["tiers"]):
        r = 5 + i
        ws.cell(row=r, column=1, value=m).number_format = USD0
        ws.cell(row=r, column=2, value=round(m * plan["traffic_profile"]["dau_mau_ratio"])).number_format = USD0
        for j, c in enumerate(cfgs):
            ws.cell(row=r, column=3 + j, value=round(st["configs"][c["id"]][i]["total_usd"], 2)).number_format = USD
    boxed(ws, 4, 4 + n, 1, 2 + len(cfgs))

    # table 2: multiplier (formulas)
    r2 = 6 + n
    ws.cell(row=r2 - 1, column=1, value=t("sc_mult")).font = Font(bold=True)
    header(ws, r2, ["MAU", t("h_user_mult")] + [c.get("label", c["id"]) for c in cfgs])
    for i in range(n):
        r = r2 + 1 + i
        ws.cell(row=r, column=1, value=f"=A{5 + i}").number_format = USD0
        ws.cell(row=r, column=2, value=f"=A{5 + i}/$A$5").number_format = '0.0"×"'
        for j in range(len(cfgs)):
            col = get_column_letter(3 + j)
            ws.cell(row=r, column=3 + j, value=f"=IF({col}$5=0,\"-\",{col}{5 + i}/{col}$5)").number_format = '0.0"×"'
    boxed(ws, r2, r2 + n, 1, 2 + len(cfgs))

    # table 3: cost per 1,000 MAU (formulas)
    r3 = r2 + n + 2
    ws.cell(row=r3 - 1, column=1, value=t("sc_per_1k")).font = Font(bold=True)
    header(ws, r3, ["MAU", ""] + [c.get("label", c["id"]) for c in cfgs])
    for i in range(n):
        r = r3 + 1 + i
        ws.cell(row=r, column=1, value=f"=A{5 + i}").number_format = USD0
        for j in range(len(cfgs)):
            col = get_column_letter(3 + j)
            ws.cell(row=r, column=3 + j, value=f"={col}{5 + i}/A{5 + i}*1000").number_format = USD
    boxed(ws, r3, r3 + n, 1, 2 + len(cfgs))

    # budget line
    budget = plan.get("project", {}).get("budget_monthly_usd")
    r4 = r3 + n + 2
    if budget:
        ws.cell(row=r4, column=1, value=t("sc_budget")).font = Font(bold=True)
        ws.cell(row=r4, column=2, value=budget).number_format = USD0
        ws.cell(row=r4 + 1, column=1, value=t("h_breach")).font = Font(bold=True)
        ws.cell(row=r4 + 2, column=1, value=t("h_cap")).font = Font(bold=True)
        for j, c in enumerate(cfgs):
            b = cl.budget_breach_mau(plan, c["id"], budget)
            ws.cell(row=r4, column=3 + j, value=c.get("label", c["id"]))
            ws.cell(row=r4 + 1, column=3 + j, value=cl.breach_label(b, plan)).number_format = USD0
            ws.cell(row=r4 + 2, column=3 + j, value=cl.limit_label(cl.capacity_limit_mau(plan, c["id"]), plan)).number_format = USD0

    widths(ws, {"A": 14, "B": 12})
    for j in range(len(cfgs)):
        ws.column_dimensions[get_column_letter(3 + j)].width = 16

    ch = LineChart()
    ch.title, ch.y_axis.title, ch.x_axis.title = t("ch_scale"), t("ax_usd_log"), "MAU"
    ch.y_axis.scaling.logBase = 10
    data = Reference(ws, min_col=3, max_col=2 + len(cfgs), min_row=4, max_row=4 + n)
    ch.add_data(data, titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=5, max_row=4 + n))
    ch.height, ch.width = 9, 18
    ws.add_chart(ch, f"{get_column_letter(4 + len(cfgs))}4")

    # capability breakdown of the recommended (or first) option
    rec = plan.get("decision", {}).get("recommended_config") or cfgs[0]["id"]
    r5 = r4 + 5
    ws.cell(row=r5 - 1, column=1, value=t("sc_breakdown", cfg=plan["_configs"][rec].get("label", rec))).font = Font(bold=True)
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


def sheet_catalog(wb, x: Ctx):
    plan, t = x.plan, x.t
    ws = wb.create_sheet(t("sh_catalog"))
    stale = {i for i, _, _ in cl.stale_prices(plan)}
    ws["A1"] = t("cat_title")
    ws["A1"].font = Font(bold=True, size=13)
    cols = [t("h_id"), t("h_provider"), t("h_capability"), t("h_sku"), t("h_region"), t("h_driver"), t("h_base"),
            t("h_unit_price"), t("h_unit"), t("h_free"), t("h_tiers"), t("h_check"), t("h_as_of"), t("h_source"),
            t("h_quote"), t("h_notes")]
    header(ws, 3, cols)
    for i, c in enumerate(plan.get("catalog", [])):
        r = 4 + i
        pr = c.get("pricing", {})
        ok = cl.is_verified(c) and c["id"] not in stale
        tiers = "; ".join(f"≤{tr['up_to'] if tr.get('up_to') is not None else '∞'}: {tr['price']}" for tr in pr.get("tiers", []))
        vals = [c["id"], c["provider"], c["capability"], c["service"], c.get("region", ""), pr.get("driver", ""),
                pr.get("base_monthly_usd", 0), pr.get("unit_price_usd", ""), pr.get("unit", ""), pr.get("free_units", ""),
                tiers, t("verified") if ok else (t("stale") if cl.is_verified(c) else t("unverified")), c.get("as_of", ""), c.get("source", ""),
                c.get("price_quote", ""), c.get("notes", "")]
        for j, v in enumerate(vals):
            cell = ws.cell(row=r, column=1 + j, value=v)
            if not ok:
                cell.fill = WARN_FILL
        src = c.get("source", "")
        if src.startswith("http"):
            ws.cell(row=r, column=14).hyperlink = src
            ws.cell(row=r, column=14).font = Font(color="0563C1", underline="single")
    boxed(ws, 3, 3 + len(plan.get("catalog", [])), 1, len(cols))
    ws.auto_filter.ref = f"A3:{get_column_letter(len(cols))}{3 + len(plan.get('catalog', []))}"
    ws.freeze_panes = "B4"
    widths(ws, {"A": 22, "B": 12, "C": 12, "D": 30, "E": 14, "F": 11, "G": 11, "H": 10, "I": 14, "J": 10,
                "K": 22, "L": 9, "M": 11, "N": 40, "O": 40, "P": 40})


def sheet_assumptions(wb, x: Ctx):
    plan, t = x.plan, x.t
    ws = wb.create_sheet(t("sh_assumptions"))
    ws["A1"] = t("as_title")
    ws["A1"].font = Font(bold=True, size=13)
    header(ws, 3, [t("h_assumption"), t("h_value"), t("h_basis")])
    notes = plan.get("traffic_profile_notes", {})
    agents = cl.has_agents(plan["traffic_profile"])
    profile = {k: v for k, v in plan["traffic_profile"].items() if agents or k not in cl.AGENT_KEYS}
    for i, (k, v) in enumerate(profile.items()):
        label = t(f"p_{k}") if f"p_{k}" in STRINGS["en"] else k
        ws.cell(row=4 + i, column=1, value=label)
        ws.cell(row=4 + i, column=2, value=v)
        ws.cell(row=4 + i, column=3, value=notes.get(k, ""))
    end = 3 + len(profile)
    boxed(ws, 3, end, 1, 3)

    r = end + 2
    ws.cell(row=r, column=1, value=t("as_derived")).font = Font(bold=True)
    keys = ["dau", "requests_m", "egress_gb", "cdn_gb", "storage_gb", "db_gb", "peak_rps", "concurrent", "fn_gb_s"]
    if agents:
        keys += cl.AGENT_DRIVERS
    header(ws, r + 1, ["MAU"] + [t(f"u_{k}") for k in keys])
    tiers = plan.get("scale_tiers") or [1_000, 10_000, 100_000, 1_000_000]
    for i, m in enumerate(tiers):
        u = cl.derive(m, plan["traffic_profile"])
        ws.cell(row=r + 2 + i, column=1, value=m).number_format = USD0
        for j, k in enumerate(keys):
            ws.cell(row=r + 2 + i, column=2 + j, value=round(u[k], 2)).number_format = '#,##0.0'
    n = len(tiers)
    boxed(ws, r + 1, r + 1 + n, 1, 1 + len(keys))

    r = r + n + 3
    ws.cell(row=r, column=1, value=t("as_sources")).font = Font(bold=True)
    srcs = sorted({(c["provider"], c.get("source", "")) for c in plan.get("catalog", []) if c.get("source")})
    for i, (p, s) in enumerate(srcs):
        ws.cell(row=r + 1 + i, column=1, value=p)
        c = ws.cell(row=r + 1 + i, column=2, value=s)
        if s.startswith("http"):
            c.hyperlink, c.font = s, Font(color="0563C1", underline="single")
    widths(ws, {"A": 34, "B": 14, "C": 60})
    for j in range(len(keys)):
        col = get_column_letter(2 + j)
        if col not in ("B", "C"):
            ws.column_dimensions[col].width = 14


def build(plan_path: str, out_path: str, draft: bool = False) -> None:
    plan = cl.load_plan(plan_path)
    cl.require_verified(plan, draft)
    t = T(plan)
    code, rate = cl.display_currency(plan)
    x = Ctx(plan=plan, t=t, base_mau=cl.base_mau(plan), code=code, rate=rate,
            local=local_format(code, t.locale), rate_ref=f"'{t('sh_summary')}'!$C$7")
    wb = Workbook()
    sheet_summary(wb, x)
    sheet_compare(wb, x)
    sheet_config_detail(wb, x)
    sheet_phases(wb, x)
    sheet_scale(wb, x)
    sheet_catalog(wb, x)
    sheet_assumptions(wb, x)
    wb.save(out_path)
    print(f"saved: {out_path}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--draft"]
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)
    build(args[0], args[1], draft="--draft" in sys.argv)
