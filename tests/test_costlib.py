"""Tests for the cloud-cost-planner calculator and output scripts. Standard-library unittest only.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "cloud-cost-planner" / "skills" / "cloud-cost-planner" / "scripts"
EXAMPLE = ROOT / "plugins" / "cloud-cost-planner" / "skills" / "cloud-cost-planner" / "assets" / "example-plan.json"
sys.path.insert(0, str(SCRIPTS))

import costlib as cl  # noqa: E402
import build_diagrams  # noqa: E402
import i18n  # noqa: E402
import update_rate  # noqa: E402
import check_prices  # noqa: E402

TODAY = date(2026, 12, 10)  # BASE_PLAN prices were checked 2026-12-09

HAS_OPENPYXL = importlib.util.find_spec("openpyxl") is not None


def _item(cid, capability, pricing, verified=True):
    entry = {"id": cid, "provider": "P", "capability": capability, "service": cid, "pricing": pricing}
    if verified:
        entry.update({"verified": True, "source": "https://example.com/pricing", "as_of": "2026-12-09",
                      "price_quote": "$1 per thing"})
    return entry


BASE_PLAN = {
    "project": {"name": "t", "budget_monthly_usd": 100, "target_mau": 10000},
    "traffic_profile": {"dau_mau_ratio": 0.5, "req_per_dau": 100, "avg_response_kb": 1024, "peak_factor": 2,
                        "storage_mb_per_mau": 1024, "db_mb_per_mau": 512, "concurrent_ratio": 0.01},
    "catalog": [
        _item("vm-s", "compute", {"driver": "fixed", "base_monthly_usd": 10}),
        _item("vm-l", "compute", {"driver": "fixed", "base_monthly_usd": 40}),
        _item("egress", "egress", {"driver": "egress_gb", "free_units": 100,
                                   "tiers": [{"up_to": 1000, "price": 0.1}, {"up_to": None, "price": 0.05}]}),
        _item("store", "storage", {"driver": "storage_gb", "unit_price_usd": 0.02, "free_units": 10}),
        _item("nat", "network", {"driver": "fixed", "base_monthly_usd": 30}),
    ],
    "configs": [
        {"id": "a", "label": "A", "items": [
            {"catalog_id": "vm-s", "size_by": {"basis": "concurrent", "steps": [
                {"up_to": 5, "catalog_id": "vm-s"}, {"up_to": 20, "catalog_id": "vm-l"}]}},
            {"catalog_id": "egress"},
            {"catalog_id": "store"},
            {"catalog_id": "nat", "qty": 2},
        ]},
        {"id": "b", "label": "B", "items": [
            {"catalog_id": "vm-s", "upgrades": [{"from_mau": 5000, "catalog_id": "vm-l"}]},
        ]},
    ],
    "phases": [{"id": "p", "label": "P", "config": "a", "mau": 1000, "months": 3,
                "one_time": [{"label": "x", "usd": 100}], "onprem_monthly_usd": 500}],
    "scale_tiers": [1000, 10000],
}


def load(plan: dict) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(plan, f)
    return cl.load_plan(f.name)


class DeriveTest(unittest.TestCase):
    def test_usage_from_mau(self):
        u = cl.derive(1000, load(BASE_PLAN)["traffic_profile"])
        self.assertEqual(u["dau"], 500)
        self.assertAlmostEqual(u["requests_m"], 500 * 100 * 30 / 1e6)
        self.assertAlmostEqual(u["egress_gb"], 500 * 100 * 30 * 1024 / 1048576)
        self.assertAlmostEqual(u["storage_gb"], 1000.0)
        self.assertAlmostEqual(u["db_gb"], 500.0)
        self.assertAlmostEqual(u["peak_rps"], 500 * 100 / 86400 * 2)
        self.assertAlmostEqual(u["concurrent"], 5.0)


AGENT_PROFILE = {"agent_runs_per_dau": 2, "agent_runs_fixed_month": 1000, "agent_in_ktok_per_run": 50,
                 "agent_out_ktok_per_run": 2, "agent_cache_hit_ratio": 0.6, "agent_sandbox_min_per_run": 3,
                 "agent_sandbox_vcpu": 2, "agent_sandbox_mem_gb": 4, "agent_browser_min_per_run": 6,
                 "agent_tool_calls_per_run": 4}


def agent_plan() -> dict:
    plan = copy.deepcopy(BASE_PLAN)
    plan["traffic_profile"].update(AGENT_PROFILE)
    plan["catalog"] += [
        _item("m-in", "ai", {"driver": "llm_in_mtok", "unit_price_usd": 3}),
        _item("m-cache", "ai", {"driver": "llm_cached_mtok", "unit_price_usd": 0.3}),
        _item("m-out", "ai", {"driver": "llm_out_mtok", "unit_price_usd": 15}),
        _item("sb-cpu", "sandbox", {"driver": "sandbox_vcpu_h", "unit_price_usd": 0.05}),
        _item("sb-mem", "sandbox", {"driver": "sandbox_gb_h", "unit_price_usd": 0.01}),
        _item("br", "browser", {"driver": "browser_hours", "unit_price_usd": 0.1, "free_units": 100}),
        _item("search", "agent_tools", {"driver": "tool_calls_k", "unit_price_usd": 10}),
    ]
    plan["configs"].append({"id": "ag", "label": "Agents", "items": [
        {"catalog_id": c} for c in ("m-in", "m-cache", "m-out", "sb-cpu", "sb-mem", "br", "search")]})
    return plan


class AgentTest(unittest.TestCase):
    def test_no_agents_by_default(self):
        u = cl.derive(1000, load(BASE_PLAN)["traffic_profile"])
        self.assertFalse(cl.has_agents(load(BASE_PLAN)["traffic_profile"]))
        self.assertTrue(all(u[k] == 0 for k in cl.AGENT_DRIVERS))

    def test_agent_usage_from_mau(self):
        u = cl.derive(1000, load(agent_plan())["traffic_profile"])
        runs = 500 * 2 * 30 + 1000                                   # 31,000
        self.assertAlmostEqual(u["agent_runs"], runs)
        self.assertAlmostEqual(u["llm_in_mtok"], runs * 50 * 0.4 / 1000)
        self.assertAlmostEqual(u["llm_cached_mtok"], runs * 50 * 0.6 / 1000)
        self.assertAlmostEqual(u["llm_out_mtok"], runs * 2 / 1000)
        self.assertAlmostEqual(u["sandbox_hours"], runs * 3 / 60)
        self.assertAlmostEqual(u["sandbox_vcpu_h"], runs * 3 / 60 * 2)
        self.assertAlmostEqual(u["sandbox_gb_h"], runs * 3 / 60 * 4)
        self.assertAlmostEqual(u["browser_hours"], runs * 6 / 60)
        self.assertAlmostEqual(u["tool_calls_k"], runs * 4 / 1000)

    def test_agent_costs(self):
        plan = load(agent_plan())
        lines = {l["catalog_id"]: l["monthly_usd"] for l in cl.config_cost(plan, "ag", 1000)["lines"]}
        runs = 31000
        self.assertAlmostEqual(lines["m-in"], runs * 50 * 0.4 / 1000 * 3)
        self.assertAlmostEqual(lines["m-cache"], runs * 50 * 0.6 / 1000 * 0.3)
        self.assertAlmostEqual(lines["m-out"], runs * 2 / 1000 * 15)
        self.assertAlmostEqual(lines["br"], (runs * 6 / 60 - 100) * 0.1)
        self.assertAlmostEqual(lines["search"], runs * 4 / 1000 * 10)

    def test_agent_capabilities_are_drawn_in_tiers(self):
        self.assertIn("sandbox", build_diagrams.APP)
        self.assertIn("agent_runtime", build_diagrams.APP)
        self.assertIn("agent_tools", build_diagrams.DATA)

    @unittest.skipUnless(HAS_OPENPYXL, "no openpyxl")
    def test_workbook_shows_agent_rows_only_when_used(self):
        import build_workbook
        from openpyxl import load_workbook

        def texts(plan):
            with tempfile.TemporaryDirectory() as d:
                src, out = Path(d) / "p.json", Path(d) / "x.xlsx"
                src.write_text(json.dumps(plan), encoding="utf-8")
                build_workbook.build(str(src), str(out), draft=True)
                wb = load_workbook(out)
                return {str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value is not None}

        self.assertNotIn("Agent runs", texts(BASE_PLAN))
        self.assertNotIn("Agent runs per DAU per day", texts(BASE_PLAN))
        with_agents = texts(agent_plan())
        self.assertIn("Agent runs", with_agents)
        self.assertIn("Agent runs per DAU per day", with_agents)


class PricingTest(unittest.TestCase):
    def setUp(self):
        self.plan = load(BASE_PLAN)

    def lines(self, cfg, mau):
        return {l["catalog_id"] if l["capability"] != "compute" else "compute": l
                for l in cl.config_cost(self.plan, cfg, mau)["lines"]}

    def test_fixed_qty_multiplies(self):
        self.assertAlmostEqual(self.lines("a", 1000)["nat"]["monthly_usd"], 60)

    def test_tiered_with_free_units(self):
        # egress at MAU 1000 = 1464.84 GB → billable 1364.84 → 1000×0.1 + 364.84×0.05
        l = self.lines("a", 1000)["egress"]
        billable = 500 * 100 * 30 * 1024 / 1048576 - 100
        self.assertAlmostEqual(l["monthly_usd"], 1000 * 0.1 + (billable - 1000) * 0.05)

    def test_flat_unit_with_free_units(self):
        self.assertAlmostEqual(self.lines("a", 1000)["store"]["monthly_usd"], (1000 - 10) * 0.02)

    def test_size_by_picks_step_and_flags_over_capacity(self):
        self.assertEqual(self.lines("a", 1000)["compute"]["catalog_id"], "vm-s")      # concurrent 5
        self.assertEqual(self.lines("a", 2000)["compute"]["catalog_id"], "vm-l")      # 10
        over = self.lines("a", 10000)["compute"]                                      # 50 > 20
        self.assertEqual(over["catalog_id"], "vm-l")
        self.assertTrue(over["over_capacity"])

    def test_upgrades_by_mau(self):
        self.assertEqual(self.lines("b", 4999)["compute"]["catalog_id"], "vm-s")
        self.assertEqual(self.lines("b", 5000)["compute"]["catalog_id"], "vm-l")

    def test_capacity_limit_and_budget_breach(self):
        cap = cl.capacity_limit_mau(self.plan, "a")
        self.assertTrue(4000 <= cap <= 4100)  # concurrent 20 ↔ MAU 4000
        self.assertIsNone(cl.capacity_limit_mau(self.plan, "b"))
        self.assertIsNone(cl.budget_breach_mau(self.plan, "b", 100))
        self.assertEqual(cl.budget_breach_mau(self.plan, "b", 5), 0)

    def test_phase_payback(self):
        p = cl.phase_table(self.plan)[0]
        expected = 100 / (500 - p["monthly_usd"])
        self.assertAlmostEqual(p["payback_months"], expected)
        self.assertAlmostEqual(p["phase_total_usd"], p["monthly_usd"] * 3 + 100)


class VerificationGateTest(unittest.TestCase):
    def test_all_verified_passes(self):
        plan = load(BASE_PLAN)
        cl.require_verified(plan, today=TODAY)
        self.assertFalse(plan["_draft"])

    def test_missing_quote_blocks(self):
        bad = copy.deepcopy(BASE_PLAN)
        del bad["catalog"][0]["price_quote"]
        plan = load(bad)
        with self.assertRaises(SystemExit) as ctx:
            cl.require_verified(plan)
        self.assertIn("vm-s", str(ctx.exception))
        self.assertIn("price_quote", str(ctx.exception))

    def test_non_url_source_blocks(self):
        bad = copy.deepcopy(BASE_PLAN)
        bad["catalog"][1]["source"] = "from memory"
        with self.assertRaises(SystemExit):
            cl.require_verified(load(bad))

    def test_draft_allows_and_marks(self):
        bad = copy.deepcopy(BASE_PLAN)
        bad["catalog"][0]["verified"] = False
        plan = load(bad)
        cl.require_verified(plan, draft=True)
        self.assertTrue(plan["_draft"])
        self.assertEqual(cl.unverified(plan), ["vm-s"])


ECB_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01" xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref">
<Cube><Cube time="2026-12-08"><Cube currency="USD" rate="1.1000"/><Cube currency="JPY" rate="165.00"/>
<Cube currency="KRW" rate="1540.00"/></Cube></Cube></gesmes:Envelope>"""


def ko_plan(currency=None, **extra) -> dict:
    plan = copy.deepcopy(BASE_PLAN)
    plan["project"]["locale"] = "ko"
    if currency is not None:
        plan["project"]["currency"] = currency
    plan.update(extra)
    return load(plan)


class FreshnessTest(unittest.TestCase):
    RATE = {"display": "KRW", "usd_to_display": 1400, "as_of": "2026-12-08", "source": "https://www.ecb.europa.eu/x"}

    def test_prices_go_stale_after_limit(self):
        plan = load(BASE_PLAN)
        self.assertEqual(cl.stale_prices(plan, date(2027, 1, 8)), [])              # 30 days: still fine
        stale = cl.stale_prices(plan, date(2027, 1, 9))                            # 31 days
        self.assertEqual([i for i, _, _ in stale], ["vm-s", "vm-l", "egress", "store", "nat"])
        self.assertEqual(stale[0][2], 31)

    def test_limit_from_plan(self):
        plan = copy.deepcopy(BASE_PLAN)
        plan["freshness"] = {"price_max_age_days": 0}
        self.assertEqual(len(cl.stale_prices(load(plan), TODAY)), 5)

    def test_bad_date_is_stale(self):
        plan = copy.deepcopy(BASE_PLAN)
        plan["catalog"][0]["as_of"] = "last month"
        self.assertEqual(cl.stale_prices(load(plan), TODAY), [("vm-s", "last month", None)])

    def test_gate_blocks_stale_prices(self):
        plan = load(BASE_PLAN)
        with self.assertRaises(SystemExit) as ctx:
            cl.require_verified(plan, today=date(2027, 3, 1))
        self.assertIn("days ago", str(ctx.exception))
        self.assertIn("update_rate.py", str(ctx.exception))

    def test_usd_needs_no_rate(self):
        self.assertEqual(cl.rate_problems(load(BASE_PLAN), TODAY), [])

    def test_rate_missing_unsourced_stale_fixed(self):
        self.assertEqual(len(cl.rate_problems(ko_plan(), TODAY)), 1)                               # no rate at all
        self.assertEqual(cl.rate_problems(ko_plan(dict(self.RATE)), TODAY), [])                    # 2 days old
        self.assertEqual(len(cl.rate_problems(ko_plan({**self.RATE, "source": ""}), TODAY)), 1)
        old = ko_plan({**self.RATE, "as_of": "2026-11-01"})
        self.assertIn("2026-11-01", cl.rate_problems(old, TODAY)[0])
        self.assertEqual(cl.rate_problems(ko_plan({**self.RATE, "as_of": "2026-01-01", "fixed": True}), TODAY), [])
        self.assertEqual(len(cl.rate_problems(ko_plan(dict(self.RATE), freshness={"rate_max_age_days": 1}), TODAY)), 1)

    def test_check_report(self):
        ok, text = cl.check_report(load(BASE_PLAN), TODAY)
        self.assertTrue(ok)
        ok, text = cl.check_report(ko_plan(), TODAY)
        self.assertFalse(ok)
        self.assertIn("환율", text)

    def test_parse_ecb_and_cross_rate(self):
        day, rates = update_rate.parse_ecb(ECB_SAMPLE)
        self.assertEqual(day, "2026-12-08")
        self.assertAlmostEqual(update_rate.usd_to("KRW", rates), 1400.0)
        self.assertAlmostEqual(update_rate.usd_to("JPY", rates), 150.0)
        self.assertAlmostEqual(update_rate.usd_to("EUR", rates), 1 / 1.1)
        with self.assertRaises(KeyError):
            update_rate.usd_to("TWD", rates)

    def test_set_rate_makes_plan_current(self):
        raw = copy.deepcopy(BASE_PLAN)
        raw["project"]["locale"] = "ko"
        update_rate.set_rate(raw, "KRW", 1400.123456, "2026-12-08")
        self.assertEqual(raw["project"]["currency"]["usd_to_display"], 1400.1235)
        self.assertEqual(cl.rate_problems(load(raw), TODAY), [])


class ValidateTest(unittest.TestCase):
    def test_unknown_catalog_id(self):
        bad = copy.deepcopy(BASE_PLAN)
        bad["configs"][0]["items"].append({"catalog_id": "nope"})
        with self.assertRaises(ValueError):
            load(bad)

    def test_unknown_driver(self):
        bad = copy.deepcopy(BASE_PLAN)
        bad["configs"][1]["items"][0]["driver"] = "bananas"
        with self.assertRaises(ValueError):
            load(bad)


class OutputsTest(unittest.TestCase):
    def test_example_plan_is_draft_only(self):
        plan = cl.load_plan(EXAMPLE)
        with self.assertRaises(SystemExit):
            cl.require_verified(plan)

    def test_diagrams_from_example(self):
        with tempfile.TemporaryDirectory() as d:
            build_diagrams.build(str(EXAMPLE), d, draft=True)
            html = (Path(d) / "dashboard.html").read_text(encoding="utf-8")
            self.assertIn("DRAFT · unverified or stale prices", html)
            self.assertIn('<html lang="en">', html)
            mmd = sorted(p.name for p in Path(d).glob("architecture-*.mmd"))
            self.assertEqual(mmd, ["architecture-budget.mmd", "architecture-lowest.mmd", "architecture-performance.mmd"])
            self.assertTrue((Path(d) / "architecture-budget.mmd").read_text(encoding="utf-8").startswith("flowchart LR"))

    def test_summary_markdown_runs(self):
        md = cl.summary_markdown(cl.load_plan(EXAMPLE))
        self.assertIn("Capacity-limit MAU", md)

    @unittest.skipUnless(HAS_OPENPYXL, "no openpyxl (uv run --with openpyxl python3 -m unittest ...)")
    def test_workbook_from_example(self):
        import build_workbook
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.xlsx"
            build_workbook.build(str(EXAMPLE), str(out), draft=True)
            wb = load_workbook(out)
            self.assertEqual(wb.sheetnames[:2], ["Summary", "Options compared"])
            self.assertIn("Cost by scale", wb.sheetnames)
            self.assertTrue(str(wb["Summary"]["A1"].value).startswith("[DRAFT · unverified or stale prices]"))
            self.assertEqual(wb["Summary"]["C7"].value, 1.0)               # USD display by default
            self.assertIn("'Summary'!$C$7", wb["Summary"]["F13"].value)  # local column follows the rate cell
            self.assertTrue(wb["Summary"].column_dimensions["F"].hidden)  # ...and is hidden while it repeats USD

    @unittest.skipUnless(HAS_OPENPYXL, "no openpyxl")
    def test_workbook_korean(self):
        import build_workbook
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.xlsx"
            build_workbook.build(str(korean_example(d)), str(out), draft=True)
            wb = load_workbook(out)
            self.assertEqual(wb.sheetnames[:2], ["요약", "구성안 비교"])
            self.assertTrue(str(wb["요약"]["A1"].value).startswith("[초안·단가 미확인 또는 오래됨]"))
            self.assertEqual(wb["요약"]["C7"].value, 1400.0)               # KRW display by default
            self.assertIn("'요약'!$C$7", wb["요약"]["F13"].value)
            self.assertEqual(wb["요약"]["F13"].number_format, '#,##0"원"')
            self.assertFalse(wb["요약"].column_dimensions["F"].hidden)


def korean_example(d: str) -> Path:
    plan = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    plan["project"]["locale"] = "ko"
    p = Path(d) / "plan-ko.json"
    p.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    return p


AWS_CSV = """"FormatVersion","v1.0"
"Disclaimer","informational"
"Publication Date","2026-12-07T22:03:56Z"
"Version","20261207220356"
"OfferCode","AmazonS3"
"SKU","OfferTermCode","RateCode","TermType","PriceDescription","EffectiveDate","StartingRange","EndingRange","Unit","PricePerUnit","Currency","usageType","operation"
"S1","T","S1.T.1","OnDemand","$0.025 per GB - first 50 TB","2026-11-01","0","51200","GB-Mo","0.0250000000","USD","APN2-TimedStorage-ByteHrs",""
"S1","T","S1.T.2","OnDemand","$0.024 per GB - next 450 TB","2026-11-01","51200","512000","GB-Mo","0.0240000000","USD","APN2-TimedStorage-ByteHrs",""
"S1","T","S1.T.3","OnDemand","$0.023 per GB - over 500 TB","2026-11-01","512000","Inf","GB-Mo","0.0230000000","USD","APN2-TimedStorage-ByteHrs",""
"B2","T","B2.T.1","OnDemand","$0.01612 / Hour of 2GB bundle","2026-12-01","0","Inf","Hrs","0.0161200000","USD","APN2-BundleUsage:2GB","Bundle:2GB"
"B2","R","B2.R.1","Reserved","reserved row is ignored","2026-12-01","0","Inf","Hrs","0.0100000000","USD","APN2-BundleUsage:2GB","Bundle:2GB"
"B3","T","B3.T.1","OnDemand","$0.0161 / Hour of 2GB bundle (other OS)","2026-12-01","0","Inf","Hrs","0.0161000000","USD","APN2-BundleUsage:2GB","Bundle:2GB_win"
"""

AZURE_ITEMS = [
    {"retailPrice": 0.017, "tierMinimumUnits": 0, "productName": "Virtual Machines BS Series Windows", "skuName": "B1s",
     "meterName": "B1s", "meterId": "w", "type": "Consumption", "unitOfMeasure": "1 Hour", "armRegionName": "koreacentral"},
    {"retailPrice": 0.013, "tierMinimumUnits": 0, "productName": "Virtual Machines BS Series", "skuName": "B1s",
     "meterName": "B1s", "meterId": "l", "type": "Consumption", "unitOfMeasure": "1 Hour", "armRegionName": "koreacentral"},
]


def fake_aws(service, region):
    return None, iter(AWS_CSV.splitlines(keepends=True))


def api_entry(cid, pricing, price_api):
    e = _item(cid, "compute", pricing)
    e["price_api"] = price_api
    return e


class CheckPricesTest(unittest.TestCase):
    def run_check(self, catalog, write=False):
        plan = {"catalog": copy.deepcopy(catalog)}
        code, out = check_prices.run(plan, write, "2026-12-10", aws_opener=fake_aws,
                                     azure_get=lambda url: copy.deepcopy(AZURE_ITEMS))
        return code, "\n".join(out), {c["id"]: c for c in plan["catalog"]}

    def test_parse_offer_csv(self):
        meta, rows = check_prices.aws_rows(AWS_CSV.splitlines(keepends=True))
        self.assertEqual(meta["Version"], "20261207220356")
        self.assertEqual(len(list(rows)), 6)

    def test_matching_prices_pass(self):
        code, out, _ = self.run_check([
            api_entry("ls", {"driver": "fixed", "base_monthly_usd": 11.99},
                      {"kind": "aws", "service": "AmazonLightsail", "region": "ap-northeast-2",
                       "match": {"usageType": "APN2-BundleUsage:2GB", "operation": "Bundle:2GB"},
                       "field": "base_monthly_usd", "multiplier": 744}),
            api_entry("s3", {"driver": "storage_gb", "unit_price_usd": 0.025},
                      {"kind": "aws", "service": "AmazonS3", "region": "ap-northeast-2",
                       "match": {"usageType": "APN2-TimedStorage-ByteHrs"}, "starting_range": 0}),
            api_entry("b1s", {"driver": "fixed", "base_monthly_usd": 9.49},
                      {"kind": "azure", "filter": "armSkuName eq 'Standard_B1s'",
                       "match": {"productName": "Virtual Machines BS Series"}, "field": "base_monthly_usd",
                       "multiplier": 730}),
        ])
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("matches the API"), 3)

    def test_changed_price_reported_then_written(self):
        cat = [api_entry("ls", {"driver": "fixed", "base_monthly_usd": 13},
                         {"kind": "aws", "service": "AmazonLightsail", "region": "ap-northeast-2",
                          "match": {"usageType": "APN2-BundleUsage:2GB", "operation": "Bundle:2GB"},
                          "field": "base_monthly_usd", "multiplier": 744})]
        code, out, got = self.run_check(cat)
        self.assertEqual(code, 1)
        self.assertIn("13 → API 11.9933", out)
        self.assertEqual(got["ls"]["pricing"]["base_monthly_usd"], 13)  # check alone changes nothing
        code, out, got = self.run_check(cat, write=True)
        self.assertEqual(code, 0)
        e = got["ls"]
        self.assertAlmostEqual(e["pricing"]["base_monthly_usd"], 11.99328)
        self.assertEqual(e["as_of"], "2026-12-10")
        self.assertEqual(e["price_quote"], "$0.01612 / Hour of 2GB bundle")
        self.assertEqual(e["source"], "https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonLightsail/"
                                      "20261207220356/ap-northeast-2/index.csv")

    def test_tiers_compared_and_written(self):
        cat = [api_entry("s3", {"driver": "storage_gb", "unit_price_usd": 0.025},
                         {"kind": "aws", "service": "AmazonS3", "region": "ap-northeast-2",
                          "match": {"usageType": "APN2-TimedStorage-ByteHrs"}, "field": "tiers"})]
        code, out, got = self.run_check(cat, write=True)
        self.assertEqual(code, 0)
        self.assertEqual(got["s3"]["pricing"]["tiers"], [{"up_to": 51200.0, "price": 0.025},
                                                          {"up_to": 512000.0, "price": 0.024},
                                                          {"up_to": None, "price": 0.023}])
        self.assertNotIn("unit_price_usd", got["s3"]["pricing"])
        self.assertIn("first 50 TB | ", got["s3"]["price_quote"])

    def test_unresolved_specs_fail_without_writing(self):
        cat = [
            api_entry("many", {"driver": "fixed", "base_monthly_usd": 12},
                      {"kind": "aws", "service": "AmazonLightsail", "region": "ap-northeast-2",
                       "match": {"usageType": "APN2-BundleUsage:2GB"}, "field": "base_monthly_usd"}),
            api_entry("tiered", {"driver": "storage_gb", "unit_price_usd": 0.025},
                      {"kind": "aws", "service": "AmazonS3", "region": "ap-northeast-2",
                       "match": {"usageType": "APN2-TimedStorage-ByteHrs"}}),
            api_entry("none", {"driver": "fixed", "base_monthly_usd": 1},
                      {"kind": "aws", "service": "AmazonS3", "region": "ap-northeast-2", "match": {"usageType": "nope"}}),
            api_entry("az", {"driver": "fixed", "base_monthly_usd": 9.49},
                      {"kind": "azure", "filter": "armSkuName eq 'Standard_B1s'", "field": "base_monthly_usd"}),
            api_entry("gcp", {"driver": "fixed", "base_monthly_usd": 1}, {"kind": "gcp"}),
        ]
        code, out, got = self.run_check(cat, write=True)
        self.assertEqual(code, 1)
        self.assertIn("✗ many: 2 rows from 2 SKUs", out)
        self.assertIn("✗ tiered: tiered price", out)
        self.assertIn("✗ none: no row matches", out)
        self.assertIn("✗ az: 2 items from 2 meters", out)
        self.assertIn("✗ gcp: unknown price_api.kind", out)
        for cid in got:
            self.assertEqual(got[cid]["as_of"], "2026-12-09")  # nothing refreshed

    def test_network_failure_is_exit_2(self):
        def broken(service, region):
            raise OSError("offline")
        plan = {"catalog": [api_entry("s3", {"driver": "storage_gb", "unit_price_usd": 0.025},
                                      {"kind": "aws", "service": "AmazonS3", "region": "ap-northeast-2",
                                       "match": {"usageType": "x"}})]}
        code, out = check_prices.run(plan, False, "2026-12-10", aws_opener=broken)
        self.assertEqual(code, 2)
        self.assertIn("offline", out[0])

    def test_example_plan_api_entries_resolve_fields(self):
        plan = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        specs = [c for c in plan["catalog"] if c.get("price_api")]
        self.assertTrue(specs)
        for c in specs:
            field = c["price_api"].get("field", "unit_price_usd")
            self.assertIn("tiers" if field == "tiers" else field, c["pricing"], c["id"])


class PlanFileTest(unittest.TestCase):
    def test_missing_file_is_one_line_exit_1(self):
        with tempfile.TemporaryDirectory() as d:
            missing = Path(d) / "plan.json"
            for read in (cl.load_plan, cl.read_plan_file):
                with self.assertRaises(SystemExit) as cm:
                    read(missing)
                msg = str(cm.exception.code)
                self.assertIn("plan file not found", msg)
                self.assertIn(d, msg)
                self.assertNotIn("\n", msg)
            with self.assertRaises(cl.PlanFileError):
                check_prices.main([str(missing)])
            with self.assertRaises(cl.PlanFileError):
                update_rate.main([str(missing)])

    def test_bad_json_names_line_and_column(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "plan.json"
            bad.write_text('{"a": 1,\n', encoding="utf-8")
            with self.assertRaises(cl.PlanFileError) as cm:
                cl.load_plan(bad)
            self.assertIn("not valid JSON", str(cm.exception.code))
            self.assertIn("line 2 column 1", str(cm.exception.code))


class RepoTest(unittest.TestCase):
    def test_plugin_license_matches_root(self):
        root = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual((ROOT / "plugins" / "cloud-cost-planner" / "LICENSE").read_text(encoding="utf-8"), root)


class LocaleTest(unittest.TestCase):
    def test_every_locale_has_every_key(self):
        en = set(i18n.STRINGS["en"])
        for loc, table in i18n.STRINGS.items():
            self.assertEqual(set(table), en, f"{loc} keys differ from en")

    def test_unknown_locale_falls_back_to_english(self):
        self.assertEqual(i18n.locale_of({"project": {"locale": "fr"}}), "en")
        self.assertEqual(cl.breach_label(None, {"project": {"locale": "fr"}}), "Never")

    def test_labels_follow_locale(self):
        ko = {"project": {"locale": "ko"}}
        self.assertEqual(cl.breach_label(None, ko), "초과 안 함")
        self.assertEqual(cl.limit_label(None, ko), "한계 없음")
        self.assertEqual(cl.limit_label(0), "Over from the smallest scale")

    def test_errors_follow_locale(self):
        bad = copy.deepcopy(BASE_PLAN)
        bad["project"]["locale"] = "ko"
        del bad["catalog"][0]["price_quote"]
        with self.assertRaises(SystemExit) as ctx:
            cl.require_verified(load(bad))
        self.assertIn("가격표 원문 인용", str(ctx.exception))

    def test_display_currency_defaults_and_override(self):
        self.assertEqual(cl.display_currency({"project": {}}), ("USD", 1.0))
        self.assertEqual(cl.display_currency({"project": {"locale": "ko"}}), ("KRW", 1400.0))
        self.assertEqual(cl.display_currency({"project": {"currency": {"display": "JPY", "usd_to_display": 150}}}), ("JPY", 150))
        self.assertEqual(cl.fmt_local(140000, "KRW", "ko"), "140,000원")
        self.assertEqual(cl.fmt_local(140000, "KRW", "en"), "₩140,000")
        self.assertEqual(cl.fmt_local(1234, "TWD"), "1,234 TWD")

    def test_korean_dashboard(self):
        with tempfile.TemporaryDirectory() as d:
            build_diagrams.build(str(korean_example(d)), d, draft=True)
            html = (Path(d) / "dashboard.html").read_text(encoding="utf-8")
            self.assertIn('<html lang="ko">', html)
            self.assertIn("초안·단가 미확인", html)
            self.assertIn("원", html)
            mmd = (Path(d) / "architecture-budget.mmd").read_text(encoding="utf-8")
            self.assertIn("사용자", mmd)


if __name__ == "__main__":
    unittest.main()
