#!/usr/bin/env python3
"""plan.json → 구성도(Mermaid)와 비용 대시보드(HTML).

    python3 build_diagrams.py plan.json OUT_DIR

만드는 파일:
  OUT_DIR/architecture-<config>.mmd   구성안별 아키텍처 (Mermaid flowchart)
  OUT_DIR/dashboard.html              구성도 + 페이즈별 누적 막대 + MAU별 비용 곡선 (SVG 내장)

구성안에 "mermaid" 필드가 있으면 자동 생성 대신 그 내용을 쓴다.
대시보드의 구성도는 Mermaid CDN으로 그린다. 오프라인이면 원문이 그대로 보인다.
표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import html
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costlib as cl  # noqa: E402

EDGE = ["dns", "cdn", "waf", "edge", "lb"]
APP = ["compute", "container", "serverless", "api_gateway", "baas"]
DATA = ["db", "cache", "storage", "queue", "search", "auth", "ai", "email", "realtime", "backup"]
OPS = ["ci_cd", "monitoring", "registry", "network", "egress", "support", "ops", "migration"]

PALETTE = ["#2E6BD9", "#E07B39", "#2A9D8F", "#8E5BD0", "#D1495B", "#6C8EAD", "#B59A2D", "#3D405B",
           "#5FA052", "#C86FA0", "#4A9FC8", "#9C6644"]


def _nid(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", s)


def mermaid_for(plan: dict, cfg: dict, mau: float) -> str:
    if cfg.get("mermaid"):
        return cfg["mermaid"].strip()
    lines = cl.config_cost(plan, cfg["id"], mau)["lines"]
    by_provider: dict[str, list[dict]] = {}
    for l in lines:
        by_provider.setdefault(l["provider"], []).append(l)

    out = ["flowchart LR", '  U(["사용자"])']
    nodes: dict[str, list[str]] = {}
    for prov, ls in by_provider.items():
        out.append(f'  subgraph {_nid("P_" + prov)}["{prov}"]')
        for l in ls:
            nid = _nid(f"{l['capability']}_{l['catalog_id']}")
            label = f"{l['service']}<br/><small>{l['capability']} · ${l['monthly_usd']:,.0f}/월</small>"
            shape = f'[("{label}")]' if l["capability"] in ("db", "storage", "backup") else f'["{label}"]'
            out.append(f"    {nid}{shape}")
            nodes.setdefault(l["capability"], []).append(nid)
        out.append("  end")

    edge = [n for c in EDGE for n in nodes.get(c, [])]
    app = [n for c in APP for n in nodes.get(c, [])]
    known = set(EDGE + APP + DATA + OPS)
    data = [n for c in DATA for n in nodes.get(c, [])] + [n for c, ns in nodes.items() if c not in known for n in ns]
    ops = [n for c in OPS for n in nodes.get(c, [])]
    entry = edge[:1] or app[:1] or data[:1]
    if entry:
        out.append(f"  U --> {entry[0]}")
    for a, b in zip(edge, edge[1:]):
        out.append(f"  {a} --> {b}")
    if edge and app:
        out.append(f"  {edge[-1]} --> {app[0]}")
    for a in app[1:]:
        out.append(f"  {app[0]} --- {a}")
    src = app[0] if app else (edge[-1] if edge else None)
    for d in data:
        if src:
            out.append(f"  {src} --> {d}")
    for o in ops:
        if app:
            out.append(f"  {o} -.-> {app[0]}")
    return "\n".join(out)


# ---------- SVG charts ----------

def _nice_max(v: float) -> float:
    if v <= 0:
        return 1
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 2.5, 5, 10):
        if v <= m * e:
            return m * e
    return 10 * e


def svg_stacked(rows: list[dict], w: int = 720, h: int = 340) -> str:
    caps = sorted({c for r in rows for c in r["by_capability"]})
    pad_l, pad_b, pad_t, pad_r = 70, 56, 20, 160
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    vmax = _nice_max(max((sum(r["by_capability"].values()) for r in rows), default=1))
    bw = iw / max(len(rows), 1) * 0.55
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="페이즈별 월 비용">']
    for k in range(5):
        y = pad_t + ih - ih * k / 4
        s.append(f'<line x1="{pad_l}" x2="{pad_l + iw}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
        s.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" class="ax" text-anchor="end">${vmax * k / 4:,.0f}</text>')
    for i, r in enumerate(rows):
        x = pad_l + iw / len(rows) * (i + 0.5) - bw / 2
        y = pad_t + ih
        for j, c in enumerate(caps):
            v = r["by_capability"].get(c, 0)
            hh = ih * v / vmax
            if hh > 0:
                y -= hh
                s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{hh:.1f}" fill="{PALETTE[j % len(PALETTE)]}">'
                         f'<title>{html.escape(r["label"])} · {html.escape(c)}: ${v:,.2f}</title></rect>')
        tot = sum(r["by_capability"].values())
        s.append(f'<text x="{x + bw / 2:.1f}" y="{y - 6:.1f}" class="val" text-anchor="middle">${tot:,.0f}</text>')
        s.append(f'<text x="{x + bw / 2:.1f}" y="{pad_t + ih + 18}" class="ax" text-anchor="middle">{html.escape(r["label"])}</text>')
        s.append(f'<text x="{x + bw / 2:.1f}" y="{pad_t + ih + 34}" class="ax sub" text-anchor="middle">MAU {r["mau"]:,.0f}</text>')
    for j, c in enumerate(caps):
        ly = pad_t + 4 + j * 18
        s.append(f'<rect x="{w - pad_r + 16}" y="{ly}" width="11" height="11" rx="2" fill="{PALETTE[j % len(PALETTE)]}"/>')
        s.append(f'<text x="{w - pad_r + 33}" y="{ly + 10}" class="ax">{html.escape(c)}</text>')
    s.append("</svg>")
    return "".join(s)


def svg_scale(plan: dict, st: dict, budget: float | None, w: int = 720, h: int = 340) -> str:
    tiers = st["tiers"]
    cfgs = plan["configs"]
    pad_l, pad_b, pad_t, pad_r = 70, 46, 20, 160
    iw, ih = w - pad_l - pad_r, h - pad_t - pad_b
    vals = [r["total_usd"] for c in cfgs for r in st["configs"][c["id"]] if r["total_usd"] > 0]
    if budget:
        vals.append(budget)
    lo = 10 ** math.floor(math.log10(min(vals))) if vals else 1
    hi = 10 ** math.ceil(math.log10(max(vals))) if vals else 10
    if hi <= lo:
        hi = lo * 10
    xlo, xhi = math.log10(tiers[0]), math.log10(tiers[-1])
    X = lambda m: pad_l + iw * (math.log10(m) - xlo) / ((xhi - xlo) or 1)  # noqa: E731
    Y = lambda v: pad_t + ih - ih * (math.log10(max(v, lo)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))  # noqa: E731
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="MAU별 월 비용">']
    d = int(math.log10(lo))
    while 10 ** d <= hi:
        y = Y(10 ** d)
        s.append(f'<line x1="{pad_l}" x2="{pad_l + iw}" y1="{y:.1f}" y2="{y:.1f}" class="grid"/>')
        s.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" class="ax" text-anchor="end">${10 ** d:,.0f}</text>')
        d += 1
    for m in tiers:
        s.append(f'<text x="{X(m):.1f}" y="{pad_t + ih + 18}" class="ax" text-anchor="middle">{m:,.0f}</text>')
    s.append(f'<text x="{pad_l + iw / 2}" y="{h - 6}" class="ax sub" text-anchor="middle">MAU (로그)</text>')
    if budget:
        yb = Y(budget)
        s.append(f'<line x1="{pad_l}" x2="{pad_l + iw}" y1="{yb:.1f}" y2="{yb:.1f}" class="budget"/>')
        s.append(f'<text x="{pad_l + iw - 4}" y="{yb - 6:.1f}" class="ax budgettxt" text-anchor="end">예산 ${budget:,.0f}</text>')
    for j, c in enumerate(cfgs):
        col = PALETTE[j % len(PALETTE)]
        pts = [(X(r["mau"]), Y(r["total_usd"]), r) for r in st["configs"][c["id"]]]
        s.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.5" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _ in pts)}"/>')
        for x, y, r in pts:
            s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{col}"><title>{html.escape(c.get("label", c["id"]))} · MAU {r["mau"]:,.0f}: '
                     f'${r["total_usd"]:,.0f} (×{r["multiplier"]:.1f})</title></circle>')
        ly = pad_t + 4 + j * 18
        s.append(f'<rect x="{w - pad_r + 16}" y="{ly}" width="11" height="11" rx="2" fill="{col}"/>')
        s.append(f'<text x="{w - pad_r + 33}" y="{ly + 10}" class="ax">{html.escape(c.get("label", c["id"]))}</text>')
    s.append("</svg>")
    return "".join(s)


CSS = """
:root{--ink:#1c2430;--muted:#5b6675;--line:#dfe4ea;--bg:#f7f8fa;--card:#fff;--accent:#1F3A5F}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:1080px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:36px 0 12px}
.meta{color:var(--muted);font-size:13px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.card .k{font-size:13px;color:var(--muted)}.card .v{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums}
.card.rec{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent) inset}
.ok{color:#2b7a3d}.over{color:#b3261e}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;overflow-x:auto}
svg{width:100%;height:auto}svg .grid{stroke:#e8ecf1}svg .ax{font-size:12px;fill:#5b6675}svg .sub{font-size:11px}
svg .val{font-size:12px;font-weight:600;fill:#1c2430}svg .budget{stroke:#b3261e;stroke-dasharray:6 4;stroke-width:1.5}svg .budgettxt{fill:#b3261e}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:7px 10px;text-align:right}th:first-child,td:first-child{text-align:left}
th{color:var(--muted);font-weight:600;font-size:13px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px}
.tabs button{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 14px;font:inherit;font-size:14px;cursor:pointer}
.tabs button[aria-selected=true]{background:var(--accent);color:#fff;border-color:var(--accent)}
.diagram{display:none}.diagram.on{display:block}
.warn{background:#fff7e0;border:1px solid #f0d58c;border-radius:8px;padding:10px 14px;margin-top:16px;font-size:14px}
pre.mermaid{background:transparent;margin:0}
"""


def _payback(v: float | None) -> str:
    return "-" if v is None else f"{v:.1f}개월"


def dashboard(plan: dict) -> str:
    proj = plan.get("project", {})
    budget = proj.get("budget_monthly_usd")
    base_mau = proj.get("target_mau") or (plan.get("phases") or [{"mau": 10000}])[0]["mau"]
    rate = proj.get("currency", {}).get("usd_to_display", 1400)
    rec = plan.get("decision", {}).get("recommended_config")
    e = html.escape

    cards = []
    for cfg in plan["configs"]:
        t = cl.config_cost(plan, cfg["id"], base_mau)["total_usd"]
        state = ""
        if budget:
            state = f'<span class="{"ok" if t <= budget else "over"}">예산의 {t / budget * 100:.0f}%</span>'
        cap = cl.capacity_limit_mau(plan, cfg["id"])
        cap_txt = "" if cap is None else f'<div class="k over">용량 한계 MAU {cl.limit_label(cap) if not cap else f"{cap:,.0f}"}</div>'
        cards.append(f'<div class="card{" rec" if cfg["id"] == rec else ""}"><div class="k">{e(cfg.get("label", cfg["id"]))}'
                     f'{" · 추천" if cfg["id"] == rec else ""} · {e(cfg.get("topology", ""))}</div>'
                     f'<div class="v">${t:,.0f}<span class="k"> /월</span></div>'
                     f'<div class="k">약 {t * rate:,.0f}원 · {state}</div>{cap_txt}'
                     f'<div class="k" style="margin-top:6px">{e(cfg.get("summary", ""))}</div></div>')

    tabs, diagrams = [], []
    for i, cfg in enumerate(plan["configs"]):
        tabs.append(f'<button role="tab" aria-selected="{"true" if i == 0 else "false"}" data-i="{i}">{e(cfg.get("label", cfg["id"]))}</button>')
        diagrams.append(f'<div class="diagram{" on" if i == 0 else ""}" data-i="{i}"><pre class="mermaid">{e(mermaid_for(plan, cfg, base_mau))}</pre>'
                        f'<p class="meta">{e(cfg.get("rationale", ""))}</p></div>')

    st = cl.scale_table(plan)
    head = "".join(f"<th>{e(c.get('label', c['id']))}</th>" for c in plan["configs"])
    body = ""
    for i, m in enumerate(st["tiers"]):
        cells = "".join(f"<td>${st['configs'][c['id']][i]['total_usd']:,.0f} <span class='meta'>×{st['configs'][c['id']][i]['multiplier']:.1f}</span></td>"
                        for c in plan["configs"])
        body += f"<tr><td>{m:,.0f} <span class='meta'>(×{m / st['tiers'][0]:,.0f})</span></td>{cells}</tr>"

    phases = cl.phase_table(plan)
    ph_html = ""
    if phases:
        rows = "".join(
            f"<tr><td>{e(p['label'])}</td><td>{e(plan['_configs'][p['config']].get('label', p['config']))}</td><td>{p['mau']:,.0f}</td>"
            f"<td>${p['monthly_usd']:,.0f}</td><td>{p['months']}</td><td>${p['one_time_usd']:,.0f}</td><td>${p['phase_total_usd']:,.0f}</td>"
            f"<td>{_payback(p['payback_months'])}</td></tr>" for p in phases)
        ph_html = (f'<h2>페이즈별 비용 변화</h2><div class="panel">{svg_stacked(phases)}</div>'
                   f'<div class="panel" style="margin-top:12px"><table><tr><th>페이즈</th><th>구성안</th><th>MAU</th><th>월 비용</th><th>기간(월)</th>'
                   f'<th>일회성</th><th>페이즈 합계</th><th>회수 기간</th></tr>{rows}</table></div>')

    uv = cl.unverified(plan)
    warn = f'<div class="warn">공식 가격표로 확인하지 않은 단가가 {len(uv)}건 있습니다: {e(", ".join(uv))}</div>' if uv else ""
    dec = plan.get("decision", {})

    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(proj.get('name', '클라우드 비용'))} — 구성·비용</title><style>{CSS}</style></head>
<body><main>
<h1>{'[초안·단가 미확인] ' if plan.get('_draft') else ''}{e(proj.get('name', '프로젝트'))} — 클라우드 구성·비용 제안</h1>
<div class="meta">서비스 지역 {e(', '.join(proj.get('regions', [])))} · 스택 {e(proj.get('stack', ''))} · 기준 MAU {base_mau:,.0f} · 단가 기준일 {e(plan.get('price_as_of', '?'))}
{f' · 월 예산 ${budget:,.0f}' if budget else ''}</div>
<div class="cards">{''.join(cards)}</div>
{f'<p><b>{e(dec.get("topology", ""))}</b> — {e(dec.get("rationale", ""))}</p>' if dec else ''}
{warn}
<h2>구성도</h2><div class="panel"><div class="tabs" role="tablist">{''.join(tabs)}</div>{''.join(diagrams)}</div>
{ph_html}
<h2>사용자 규모에 따른 비용 증폭</h2><div class="panel">{svg_scale(plan, st, budget)}</div>
<div class="panel" style="margin-top:12px"><table><tr><th>MAU (사용자 배수)</th>{head}</tr>{body}</table>
<p class="meta">×는 첫 구간 대비 비용 배수. 사용자 배수보다 작으면 규모의 경제, 크면 규모가 커질수록 단위 비용이 오르는 구조.</p></div>
</main>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
mermaid.initialize({{startOnLoad:false, securityLevel:"strict", theme:"neutral"}});
const show = async i => {{
  document.querySelectorAll(".tabs button").forEach(b => b.setAttribute("aria-selected", b.dataset.i == i));
  document.querySelectorAll(".diagram").forEach(d => d.classList.toggle("on", d.dataset.i == i));
  await mermaid.run({{nodes: document.querySelectorAll(".diagram.on pre.mermaid:not([data-processed])")}});
}};
document.querySelectorAll(".tabs button").forEach(b => b.addEventListener("click", () => show(b.dataset.i)));
show(0);
</script>
</body></html>"""


def build(plan_path: str, out_dir: str, draft: bool = False) -> None:
    plan = cl.load_plan(plan_path)
    cl.require_verified(plan, draft)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    base_mau = plan.get("project", {}).get("target_mau") or (plan.get("phases") or [{"mau": 10000}])[0]["mau"]
    for cfg in plan["configs"]:
        p = out / f"architecture-{cfg['id']}.mmd"
        p.write_text(mermaid_for(plan, cfg, base_mau) + "\n", encoding="utf-8")
        print(f"저장: {p}")
    p = out / "dashboard.html"
    p.write_text(dashboard(plan), encoding="utf-8")
    print(f"저장: {p}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--draft"]
    if len(args) != 2:
        print(__doc__)
        sys.exit(1)
    build(args[0], args[1], draft="--draft" in sys.argv)
