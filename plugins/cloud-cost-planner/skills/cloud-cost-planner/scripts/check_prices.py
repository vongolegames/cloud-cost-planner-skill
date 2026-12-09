#!/usr/bin/env python3
"""Check catalog prices against the public AWS and Azure price APIs (no account or key needed).

    python3 check_prices.py plan.json            # compare every entry that has price_api; change nothing
    python3 check_prices.py plan.json --write    # also refresh those entries: price, as_of, price_quote, source
    python3 check_prices.py --find aws AmazonLightsail ap-northeast-2 "2GB bundle"   # rows to build a price_api
    python3 check_prices.py --find azure "serviceName eq 'Virtual Machines' and armRegionName eq 'koreacentral' and armSkuName eq 'Standard_B1s'"

Only catalog entries with a `price_api` block are checked (format: references/plan-schema.md). Others still
need their official page re-read by hand. Sources:
- AWS Price List bulk API, per-region CSV offer files, streamed row by row:
  https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<offer code>/current/<region>/index.csv
  (EC2's file is about 200 MB; most others are under 25 MB.)
- Azure Retail Prices API: https://prices.azure.com/api/retail/prices

--write sets the price field only when it differs by more than the tolerance (default 0.5%), and always
refreshes as_of, price_quote (the API's own text) and source (the exact file or request the number came from).
Exit code: 0 every checked price matches (or was written), 1 a price changed or a price_api does not resolve to
one row, 2 an API could not be reached. Standard library only.
"""
from __future__ import annotations

import codecs
import csv
import json
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Iterable, Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costlib as cl  # noqa: E402

AWS_BASE = "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws"
AZURE_BASE = "https://prices.azure.com/api/retail/prices"
AZURE_API_VERSION = "2023-01-01-preview"
DEFAULT_TOLERANCE = 0.005
UA = {"User-Agent": "cloud-cost-planner"}


class SpecError(ValueError):
    """price_api does not resolve to the price it should (no row, several rows, bad field)."""


# ---------- AWS ----------

def aws_offer_url(service: str, region: str, version: str = "current") -> str:
    return f"{AWS_BASE}/{service}/{version}/{region}/index.csv"


def aws_rows(lines: Iterable[str]) -> tuple[dict, Iterator[dict]]:
    """(metadata, rows) from an AWS offer CSV: 5 metadata lines ("Publication Date", "Version", ...), then a header."""
    reader = csv.reader(lines)
    meta = {}
    for row in reader:
        if row and row[0] == "SKU":
            header = row
            break
        if len(row) >= 2:
            meta[row[0]] = row[1]
    else:
        raise ValueError("unexpected AWS offer file: no header row")
    return meta, (dict(zip(header, r)) for r in reader)


def aws_match(row: dict, spec: dict) -> bool:
    want = {"TermType": "OnDemand", **spec.get("match", {})}
    if any(row.get(k, "") != str(v) for k, v in want.items()):
        return False
    if "starting_range" in spec and float(row.get("StartingRange") or 0) != float(spec["starting_range"]):
        return False
    return True


def aws_open(service: str, region: str, timeout: int = 60):
    req = urllib.request.Request(aws_offer_url(service, region), headers=UA)
    resp = urllib.request.urlopen(req, timeout=timeout)
    return resp, codecs.iterdecode(resp, "utf-8")


def aws_prices(entries: list[dict], opener=aws_open) -> dict[str, list[dict]]:
    """{entry id: matching rows}. One pass over each (offer code, region) file, however many entries use it."""
    groups: dict[tuple[str, str], list[dict]] = {}
    for e in entries:
        api = e["price_api"]
        groups.setdefault((api["service"], api.get("region") or e.get("region", "")), []).append(e)
    found: dict[str, list[dict]] = {e["id"]: [] for e in entries}
    for (service, region), group in groups.items():
        resp, lines = opener(service, region)
        try:
            meta, rows = aws_rows(lines)
            url = aws_offer_url(service, region, meta.get("Version", "current"))
            for row in rows:
                for e in group:
                    if aws_match(row, e["price_api"]):
                        found[e["id"]].append({**row, "_url": url, "_published": meta.get("Publication Date", "")})
        finally:
            if hasattr(resp, "close"):
                resp.close()
    return found


def aws_lines(rows: list[dict]) -> list[dict]:
    """Price lines from matched AWS rows: one per range, sorted. All rows must be one SKU."""
    skus = {r["SKU"] for r in rows}
    if len(skus) > 1:
        sample = "; ".join(sorted({f"{r.get('usageType', '')} · {r['PriceDescription']}" for r in rows})[:6])
        raise SpecError(f"{len(rows)} rows from {len(skus)} SKUs match — narrow price_api.match ({sample})")
    out = []
    for r in sorted(rows, key=lambda r: float(r.get("StartingRange") or 0)):
        end = r.get("EndingRange", "Inf")
        out.append({"price": float(r["PricePerUnit"]), "start": float(r.get("StartingRange") or 0),
                    "end": None if end in ("", "Inf") else float(end), "unit": r.get("Unit", ""),
                    "quote": r["PriceDescription"].strip(), "url": r["_url"]})
    return out


# ---------- Azure ----------

def azure_url(odata_filter: str) -> str:
    q = urllib.parse.urlencode({"api-version": AZURE_API_VERSION, "$filter": odata_filter}, quote_via=urllib.parse.quote)
    return f"{AZURE_BASE}?{q}"


def azure_fetch(url: str, timeout: int = 30) -> list[dict]:
    items = []
    while url:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
            page = json.load(r)
        items += page.get("Items", [])
        url = page.get("NextPageLink")
    return items


def azure_lines(items: list[dict], spec: dict, url: str) -> list[dict]:
    rows = [i for i in items if all(str(i.get(k)) == str(v) for k, v in spec.get("match", {}).items())]
    if "tier_min" in spec:
        rows = [i for i in rows if float(i.get("tierMinimumUnits", 0)) == float(spec["tier_min"])]
    meters = {(i.get("meterId"), i.get("type")) for i in rows}
    if len(meters) > 1:
        sample = "; ".join(sorted({f"{i.get('productName')} · {i.get('meterName')} · {i.get('type')}" for i in rows})[:6])
        raise SpecError(f"{len(rows)} items from {len(meters)} meters match — narrow price_api.filter or match ({sample})")
    rows.sort(key=lambda i: float(i.get("tierMinimumUnits", 0)))
    out = []
    for n, i in enumerate(rows):
        nxt = float(rows[n + 1]["tierMinimumUnits"]) if n + 1 < len(rows) else None
        out.append({"price": float(i["retailPrice"]), "start": float(i.get("tierMinimumUnits", 0)), "end": nxt,
                    "unit": i.get("unitOfMeasure", ""), "url": url,
                    "quote": f"{i.get('productName')} {i.get('skuName')} {i.get('meterName')}: "
                             f"${i['retailPrice']} per {i.get('unitOfMeasure')} ({i.get('type')}, {i.get('armRegionName')})"})
    return out


# ---------- compare and write ----------

def expected(lines: list[dict], spec: dict):
    """The value the catalog field should hold: a number, or a tier list when field is "tiers"."""
    if not lines:
        raise SpecError("no row matches price_api")
    mult = float(spec.get("multiplier", 1))
    if spec.get("field", "unit_price_usd") == "tiers":
        rmult = float(spec.get("range_multiplier", 1))
        return [{"up_to": None if ln["end"] is None else ln["end"] * rmult, "price": round(ln["price"] * mult, 8)}
                for ln in lines]
    if len(lines) > 1:
        ranges = ", ".join(f"{ln['start']:g}–{'∞' if ln['end'] is None else format(ln['end'], 'g')}" for ln in lines)
        raise SpecError(f"tiered price ({ranges}): set price_api.starting_range / tier_min, or field \"tiers\"")
    return round(lines[0]["price"] * mult, 8)


def current(pricing: dict, field: str):
    return pricing.get("tiers") if field == "tiers" else pricing.get(field)


def same(old, new, tol: float) -> bool:
    if isinstance(new, list):
        if not isinstance(old, list) or len(old) != len(new):
            return False
        return all(same(o.get("price"), n["price"], tol) and same(o.get("up_to"), n["up_to"], tol)
                   for o, n in zip(old, new))
    if old is None or new is None:
        return old is None and new is None
    return abs(float(old) - float(new)) <= tol * max(abs(float(old)), abs(float(new)), 1e-12)


def check_entry(entry: dict, lines: list[dict]) -> dict:
    spec = entry["price_api"]
    field = spec.get("field", "unit_price_usd")
    old = current(entry.get("pricing", {}), field)
    new = expected(lines, spec)
    quote = " | ".join(dict.fromkeys(ln["quote"] for ln in lines))
    return {"id": entry["id"], "field": field, "old": old, "new": new, "quote": quote, "url": lines[0]["url"],
            "same": same(old, new, float(spec.get("tolerance", DEFAULT_TOLERANCE)))}


def apply(entry: dict, result: dict, today: str) -> None:
    pricing = entry.setdefault("pricing", {})
    if not result["same"]:
        pricing[result["field"]] = result["new"]
        if result["field"] == "tiers":
            pricing.pop("unit_price_usd", None)
    entry.update({"verified": True, "as_of": today, "price_quote": result["quote"], "source": result["url"]})


def run(plan: dict, write: bool, today: str, aws_opener=aws_open, azure_get=azure_fetch) -> tuple[int, list[str]]:
    entries = [c for c in plan.get("catalog", []) if c.get("price_api")]
    if not entries:
        return 0, ["No catalog entry has price_api: nothing to check against an API."]
    out, code = [], 0
    lines_by_id: dict[str, list[dict] | Exception] = {}
    aws = [e for e in entries if e["price_api"].get("kind") == "aws"]
    try:
        for eid, rows in aws_prices(aws, aws_opener).items():
            try:
                lines_by_id[eid] = aws_lines(rows)
            except SpecError as err:
                lines_by_id[eid] = err
    except Exception as err:  # network or format: report, keep going with Azure
        out.append(f"Could not read the AWS Price List API: {err}")
        code = 2
    for e in entries:
        kind = e["price_api"].get("kind")
        if kind == "azure":
            url = azure_url(e["price_api"]["filter"])
            try:
                lines_by_id[e["id"]] = azure_lines(azure_get(url), e["price_api"], url)
            except SpecError as err:
                lines_by_id[e["id"]] = err
            except Exception as err:
                out.append(f"{e['id']}: could not read the Azure Retail Prices API: {err}")
                code = 2
        elif kind != "aws":
            lines_by_id[e["id"]] = SpecError(f"unknown price_api.kind {kind!r} (aws or azure)")
    for e in entries:
        got = lines_by_id.get(e["id"])
        if got is None:
            continue
        try:
            if isinstance(got, Exception):
                raise got
            res = check_entry(e, got)
        except SpecError as err:
            out.append(f"✗ {e['id']}: {err}")
            code = max(code, 1)
            continue
        if res["same"]:
            out.append(f"= {e['id']}: {res['field']} {fmt(res['old'])} matches the API")
        else:
            out.append(f"≠ {e['id']}: {res['field']} {fmt(res['old'])} → API {fmt(res['new'])}  [{res['quote']}]")
            if not write:
                code = max(code, 1)
        if write:
            apply(e, res, today)
    return code, out


def fmt(v) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(f"{'∞' if t.get('up_to') is None else format(t['up_to'], 'g')}:{t.get('price')}" for t in v) + "]"
    return "none" if v is None else format(v, "g")


# ---------- --find ----------

def find(args: list[str]) -> int:
    if args[:1] == ["aws"] and len(args) >= 3:
        service, region, needle = args[1], args[2], " ".join(args[3:]).lower()
        resp, lines = aws_open(service, region)
        try:
            meta, rows = aws_rows(lines)
            print(f"{aws_offer_url(service, region, meta.get('Version', 'current'))}  (published {meta.get('Publication Date')})")
            n = 0
            for r in rows:
                if r.get("TermType") == "OnDemand" and needle in r["PriceDescription"].lower():
                    print(f"usageType={r.get('usageType')!r} operation={r.get('operation')!r} "
                          f"range={r.get('StartingRange')}–{r.get('EndingRange')} {r['PricePerUnit']} USD/{r['Unit']} · "
                          f"{r['PriceDescription'].strip()}")
                    n += 1
                    if n >= 60:
                        print("… more rows: narrow the search text")
                        break
        finally:
            resp.close()
        return 0
    if args[:1] == ["azure"] and len(args) == 2:
        url = azure_url(args[1])
        print(url)
        for i in azure_fetch(url)[:60]:
            print(f"productName={i.get('productName')!r} meterName={i.get('meterName')!r} skuName={i.get('skuName')!r} "
                  f"type={i.get('type')} tierMin={i.get('tierMinimumUnits')} {i.get('retailPrice')} USD/{i.get('unitOfMeasure')}")
        return 0
    print(__doc__)
    return 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--find"]:
        return find(argv[1:])
    args = [a for a in argv if a != "--write"]
    if len(args) != 1:
        print(__doc__)
        return 1
    path = Path(args[0])
    plan = cl.read_plan_file(path)
    write = "--write" in argv
    code, out = run(plan, write, date.today().isoformat())
    print("\n".join(out))
    if write:
        path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"written: {path} (entries that resolved to one API price were refreshed)")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
