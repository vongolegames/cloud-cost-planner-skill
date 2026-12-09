#!/usr/bin/env python3
"""Fetch the official USD→<display currency> reference rate and put it in plan.json.

    python3 update_rate.py plan.json            # show the current rate and what is in the plan
    python3 update_rate.py plan.json --write    # also write project.currency (usd_to_display, as_of, source)

Source: ECB euro foreign exchange reference rates (published on working days around 16:00 CET), crossed
through EUR: USD→X = (EUR→X) ÷ (EUR→USD). It covers KRW, JPY, CNY, HKD, SGD, GBP, AUD, INR and more.
For a currency the ECB does not publish (e.g. TWD, VND), take the rate from that country's central bank by
hand and write usd_to_display, as_of and source yourself.

A rate the user chose on purpose (e.g. a company budget rate) has currency.fixed = true; it is left alone.
Standard library only.
"""
from __future__ import annotations

import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costlib as cl  # noqa: E402

ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"


def parse_ecb(xml_bytes: bytes) -> tuple[str, dict[str, float]]:
    """(date, {currency: units per 1 EUR}) from the ECB daily XML."""
    root = ET.fromstring(xml_bytes)
    day, rates = None, {"EUR": 1.0}
    for el in root.iter():
        if not el.tag.endswith("Cube"):
            continue
        if "time" in el.attrib:
            day = el.attrib["time"]
        if "currency" in el.attrib:
            rates[el.attrib["currency"]] = float(el.attrib["rate"])
    if not day or "USD" not in rates:
        raise ValueError("unexpected ECB XML: no date or no USD rate")
    return day, rates


def fetch_ecb(url: str = ECB_URL, timeout: int = 20) -> tuple[str, dict[str, float]]:
    req = urllib.request.Request(url, headers={"User-Agent": "cloud-cost-planner"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return parse_ecb(r.read())


def usd_to(code: str, rates: dict[str, float]) -> float:
    if code not in rates:
        raise KeyError(f"the ECB does not publish {code}; take the rate from that country's central bank by hand")
    return rates[code] / rates["USD"]


def set_rate(plan: dict, code: str, rate: float, day: str, source: str = ECB_URL) -> dict:
    cur = plan.setdefault("project", {}).setdefault("currency", {})
    cur.update({"display": code, "usd_to_display": round(rate, 4), "as_of": day, "source": source})
    return plan


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--write"]
    if len(args) != 1:
        print(__doc__)
        return 1
    path = Path(args[0])
    plan = json.loads(path.read_text(encoding="utf-8"))
    code, old = cl.display_currency(plan)
    cur = plan.get("project", {}).get("currency", {})
    if code == "USD":
        print("Display currency is USD: no exchange rate needed.")
        return 0
    if cur.get("fixed"):
        print(f"USD→{code} {old} is a fixed rate chosen by the user (currency.fixed); left unchanged.")
        return 0
    try:
        day, rates = fetch_ecb()
        rate = usd_to(code, rates)
    except Exception as e:  # network, parsing or unsupported currency: report and let the caller decide
        print(f"Could not get USD→{code} from the ECB: {e}", file=sys.stderr)
        return 2
    was = f"{cur['usd_to_display']} ({cur.get('as_of', 'no date')})" if "usd_to_display" in cur else "none"
    print(f"USD→{code} {rate:,.4f} as of {day} (ECB reference rate) · plan had {was}")
    if "--write" in argv:
        set_rate(plan, code, rate, day)
        path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"written: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
