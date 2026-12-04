"""燃料価格JSON（autosite/api.py）のテスト。python -m unittest discover -s tests"""
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from autosite import api, kerosene

ROOT = Path(__file__).resolve().parent.parent
SITE = {"name": "テストサイト", "description": "説明", "url": "https://example.com"}
NOW = datetime.fromisoformat("2026-12-04T12:00:00+09:00")


def sample_db():
    """2週分＋1年前の週がある小さな記録（47都道府県と全国）。"""
    def week(store, reg):
        w = {p: [store + i, store + 200 + i] for i, p in enumerate(kerosene.PREFS)}
        w["全国"] = [store, store + 190]
        g = {p: [reg + i / 10, reg + 11, reg - 10] for i, p in enumerate(kerosene.PREFS)}
        g["全国"] = [reg, reg + 11, reg - 10]
        return w, g
    db = {"weeks": {}, "gas_weeks": {}, "file": "xlsx/261202.xlsx", "gas_file": "xlsx/261202.xlsx"}
    for day, store, reg in (("2025-12-01", 2200, 164.8), ("2026-11-24", 2597, 169.9), ("2026-11-30", 2598, 170.0)):
        db["weeks"][day], db["gas_weeks"][day] = week(store, reg)
    return db


class FuelApiTest(unittest.TestCase):
    def setUp(self):
        self.db = sample_db()
        self.kero = kerosene.summary(self.db)
        self.gas = kerosene.gas_summary(self.db)

    def test_fuel_national_and_year_ago(self):
        f = api.fuel(self.kero, self.gas, SITE["url"], NOW)
        k = f["kerosene"]
        self.assertEqual(k["survey_date"], "2026-11-30")
        self.assertEqual(k["published_date"], "2026-12-02")
        self.assertEqual(k["national"]["store"], 2598)
        self.assertEqual(k["national"]["change_from_last_week"], 1)
        self.assertEqual(k["national"]["year_ago"]["survey_date"], "2025-12-01")
        self.assertEqual(k["national"]["year_ago"]["change"], 398)
        self.assertEqual(f["gasoline"]["national"]["regular"], 170.0)
        self.assertEqual(f["gasoline"]["national"]["year_ago"]["change"], 5.2)

    def test_prefecture_codes_follow_jis_order(self):
        prefs = api.fuel(self.kero, self.gas, SITE["url"], NOW)["kerosene"]["prefectures"]
        self.assertEqual(len(prefs), 47)
        by_name = {p["name"]: p["code"] for p in prefs}
        self.assertEqual(by_name["北海道"], "01")
        self.assertEqual(by_name["東京都"], "13")
        self.assertEqual(by_name["愛知県"], "23")
        self.assertEqual(by_name["沖縄県"], "47")
        self.assertEqual(sorted(p["rank_cheapest"] for p in prefs), list(range(1, 48)))

    def test_source_and_attribution_are_always_present(self):
        f = api.fuel(self.kero, self.gas, SITE["url"], NOW)
        self.assertIn("資源エネルギー庁", f["source"]["publisher"])
        self.assertTrue(f["source"]["url"].startswith("https://www.enecho.meti.go.jp/"))
        self.assertIn("出典", f["attribution"])

    def test_missing_data_gives_null_not_made_up_numbers(self):
        f = api.fuel(None, None, SITE["url"], NOW)
        self.assertIsNone(f["kerosene"])
        self.assertIsNone(f["gasoline"])
        empty = kerosene.summary({"weeks": {"2026-11-30": self.db["weeks"]["2026-11-30"]}})
        k = api.fuel(empty, None, SITE["url"], NOW)["kerosene"]
        self.assertIsNone(k["national"]["year_ago"])
        self.assertIsNone(k["national"]["change_from_last_week"])

    def test_history_is_sorted_oldest_first(self):
        h = api.fuel_history(self.db, NOW)
        days = [w["survey_date"] for w in h["kerosene"]["weeks"]]
        self.assertEqual(days, sorted(days))
        self.assertEqual(h["gasoline"]["weeks"][-1]["regular"], 170.0)

    def test_write_creates_valid_json_files_and_no_product_data(self):
        with tempfile.TemporaryDirectory() as d:
            api.write(Path(d), SITE, self.db, self.kero, self.gas, now=NOW)
            for rel in ("api/v1/index.json", "api/v1/fuel.json", "api/v1/fuel-history.json", "api/openapi.json"):
                json.loads((Path(d) / rel).read_text(encoding="utf-8"))
            text = "".join(p.read_text(encoding="utf-8") for p in Path(d).rglob("*") if p.is_file())
            self.assertNotIn("affiliate", text.lower().replace("アフィリエイト", ""))
            self.assertNotIn("rakuten.co.jp", text)
            self.assertIn("api/v1/fuel.json", (Path(d) / "llms.txt").read_text(encoding="utf-8"))

    def test_real_cache_builds(self):
        db = kerosene.load(ROOT / "data" / "kerosene.json")
        f = api.fuel(kerosene.summary(db), kerosene.gas_summary(db), SITE["url"], NOW)
        self.assertEqual(len(f["kerosene"]["prefectures"]), 47)
        self.assertEqual(len(f["gasoline"]["prefectures"]), 47)


if __name__ == "__main__":
    unittest.main()
