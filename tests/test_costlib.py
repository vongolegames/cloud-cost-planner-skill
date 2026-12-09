"""cloud-cost-planner 계산 엔진과 산출물 스크립트 테스트. 표준 라이브러리 unittest만 쓴다.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "cloud-cost-planner" / "scripts"
EXAMPLE = ROOT / "skills" / "cloud-cost-planner" / "assets" / "example-plan.json"
sys.path.insert(0, str(SCRIPTS))

import costlib as cl  # noqa: E402
import build_diagrams  # noqa: E402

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
        cl.require_verified(plan)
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
        bad["catalog"][1]["source"] = "기억"
        with self.assertRaises(SystemExit):
            cl.require_verified(load(bad))

    def test_draft_allows_and_marks(self):
        bad = copy.deepcopy(BASE_PLAN)
        bad["catalog"][0]["verified"] = False
        plan = load(bad)
        cl.require_verified(plan, draft=True)
        self.assertTrue(plan["_draft"])
        self.assertEqual(cl.unverified(plan), ["vm-s"])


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
            self.assertIn("초안·단가 미확인", html)
            mmd = sorted(p.name for p in Path(d).glob("architecture-*.mmd"))
            self.assertEqual(mmd, ["architecture-budget.mmd", "architecture-lowest.mmd", "architecture-performance.mmd"])
            self.assertTrue((Path(d) / "architecture-budget.mmd").read_text(encoding="utf-8").startswith("flowchart LR"))

    def test_summary_markdown_runs(self):
        md = cl.summary_markdown(cl.load_plan(EXAMPLE))
        self.assertIn("용량 한계 MAU", md)

    @unittest.skipUnless(HAS_OPENPYXL, "openpyxl 없음 (uv run --with openpyxl python3 -m unittest ...)")
    def test_workbook_from_example(self):
        import build_workbook
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.xlsx"
            build_workbook.build(str(EXAMPLE), str(out), draft=True)
            wb = load_workbook(out)
            self.assertEqual(wb.sheetnames[:2], ["요약", "구성안 비교"])
            self.assertIn("규모별 비용", wb.sheetnames)
            self.assertTrue(str(wb["요약"]["A1"].value).startswith("[초안·단가 미확인]"))


if __name__ == "__main__":
    unittest.main()
