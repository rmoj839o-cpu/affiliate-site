"""AI・プログラム向けの公開データ（JSON）を作る。第1段階：燃料価格（技術検証用）。

出力（dist/ の下）:
  api/v1/index.json         … このAPIの入口（使えるデータの一覧）
  api/v1/fuel.json          … 灯油・ガソリンの今週の値段（全国・47都道府県、前週比・去年比）
  api/v1/fuel-history.json  … 全国平均の週ごとの動き（記録している期間ぶん）
  api/openapi.json          … APIの説明書（OpenAPI 3.1）
  llms.txt                  … AI向けのサイトの説明

元データは資源エネルギー庁「石油製品価格調査」（kerosene.py が取りこんだ data/kerosene.json）。
楽天・Amazonの商品データはここに入れない（外部への再配信はしない方針）。
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import kerosene

SCHEMA_VERSION = "1.0"
JST = timezone(timedelta(hours=9))
SOURCE = {
    "name": "石油製品価格調査",
    "publisher": "経済産業省 資源エネルギー庁",
    "url": kerosene.RESULTS_URL,
    "schedule": "原則、毎週月曜日に調査し、水曜日14時に公表",
    "note": "給油所の店頭現金価格（消費税込み）。灯油は18Lあたり、ガソリン・軽油は1Lあたり。",
}
ATTRIBUTION = "出典：資源エネルギー庁「石油製品価格調査」をもとに、ひとり暮らし家電えらびが加工して作成"


def _pref_code(i):
    return f"{i + 1:02d}"  # kerosene.PREFS は JIS の都道府県コード順


def fuel(kero, gas, site_url, now):
    """今週の燃料価格。kero / gas は kerosene.summary / gas_summary の結果（どちらか None でもよい）。"""
    out = {
        "schema_version": SCHEMA_VERSION,
        "dataset": "fuel-prices-japan",
        "generated_at": now.isoformat(timespec="seconds"),
        "source": SOURCE,
        "attribution": ATTRIBUTION,
        "kerosene": None,
        "gasoline": None,
    }
    if kero and kero.get("national"):
        nat, yoy = kero["national"], kero.get("yoy")
        out["kerosene"] = {
            "unit": "円/18L（消費税込み）",
            "survey_date": kero["day"],
            "published_date": kero["pub"],
            "page_url": f"{site_url}/guide/touyu-kakaku/",
            "national": {
                "store": nat["store"], "delivery": nat["deliv"], "store_per_liter": nat["liter"],
                "change_from_last_week": nat["diff"],
                "year_ago": {"survey_date": yoy["day"], "store": yoy["store"], "delivery": yoy["deliv"],
                             "change": yoy["diff"]} if yoy else None,
            },
            "prefectures": [
                {"code": _pref_code(kerosene.PREFS.index(r["pref"])), "name": r["pref"],
                 "store": r["store"], "delivery": r["deliv"], "store_per_liter": r["liter"],
                 "change_from_last_week": r["diff"], "change_from_year_ago": r.get("yoy"),
                 "rank_cheapest": r["rank"]}
                for r in kero["rows"]
            ],
        }
    if gas and gas.get("national"):
        nat, yoy = gas["national"], gas.get("yoy")
        out["gasoline"] = {
            "unit": "円/L（消費税込み）",
            "survey_date": gas["day"],
            "published_date": gas["pub"],
            "page_url": f"{site_url}/guide/gasoline-kakaku/",
            "national": {
                "regular": nat["reg"], "high_octane": nat["hi"], "diesel": nat["diesel"],
                "regular_change_from_last_week": nat["diff"],
                "year_ago": {"survey_date": yoy["day"], "regular": yoy["reg"], "change": yoy["diff"]} if yoy else None,
            },
            "prefectures": [
                {"code": _pref_code(kerosene.PREFS.index(r["pref"])), "name": r["pref"],
                 "regular": r["reg"], "high_octane": r["hi"], "diesel": r["diesel"],
                 "regular_change_from_last_week": r["diff"], "regular_change_from_year_ago": r.get("yoy"),
                 "rank_cheapest": r["rank"]}
                for r in gas["rows"]
            ],
        }
    return out


def fuel_history(db, now):
    """全国平均の週ごとの動き（古い順）。"""
    kero = [{"survey_date": d, "store": v["全国"][0], "delivery": v["全国"][1]}
            for d, v in sorted(db.get("weeks", {}).items()) if "全国" in v]
    gas = [{"survey_date": d, "regular": v["全国"][0], "high_octane": v["全国"][1], "diesel": v["全国"][2]}
           for d, v in sorted(db.get("gas_weeks", {}).items()) if "全国" in v]
    return {
        "schema_version": SCHEMA_VERSION,
        "dataset": "fuel-prices-japan-history",
        "generated_at": now.isoformat(timespec="seconds"),
        "source": SOURCE,
        "attribution": ATTRIBUTION,
        "kerosene": {"unit": "円/18L（消費税込み）", "weeks": kero},
        "gasoline": {"unit": "円/L（消費税込み）", "weeks": gas},
    }


def index(site_url, now):
    base = f"{site_url}/api/v1"
    return {
        "schema_version": SCHEMA_VERSION,
        "name": "ひとり暮らし家電えらび 公開データAPI",
        "generated_at": now.isoformat(timespec="seconds"),
        "status": "experimental",
        "read_only": True,
        "datasets": [
            {"id": "fuel", "url": f"{base}/fuel.json",
             "description": "灯油18Lとガソリン1Lの今週の店頭価格（全国平均と47都道府県）。前週比・去年の同じ週との差つき。毎週水曜の公表後に更新。"},
            {"id": "fuel-history", "url": f"{base}/fuel-history.json",
             "description": "灯油・ガソリンの全国平均の週ごとの推移。"},
        ],
        "openapi": f"{site_url}/api/openapi.json",
        "attribution": ATTRIBUTION,
        "notes": "商品データ（楽天・Amazon等）はこのAPIでは提供していません。",
    }


def openapi(site_url):
    def ref(name):
        return {"$ref": f"#/components/schemas/{name}"}
    return {
        "openapi": "3.1.0",
        "info": {"title": "ひとり暮らし家電えらび 公開データAPI", "version": SCHEMA_VERSION,
                 "description": "灯油・ガソリンの都道府県別価格（資源エネルギー庁「石油製品価格調査」を加工）。"
                                "読み取り専用の静的JSON。認証不要。" + ATTRIBUTION},
        "servers": [{"url": site_url}],
        "paths": {
            "/api/v1/index.json": {"get": {"summary": "使えるデータの一覧", "responses": {"200": {"description": "OK"}}}},
            "/api/v1/fuel.json": {"get": {
                "summary": "今週の灯油・ガソリン価格（全国・47都道府県）",
                "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": ref("Fuel")}}}}}},
            "/api/v1/fuel-history.json": {"get": {
                "summary": "全国平均の週ごとの推移", "responses": {"200": {"description": "OK"}}}},
        },
        "components": {"schemas": {
            "Fuel": {"type": "object", "required": ["schema_version", "source", "kerosene", "gasoline"], "properties": {
                "schema_version": {"type": "string"},
                "generated_at": {"type": "string", "format": "date-time"},
                "source": {"type": "object"},
                "attribution": {"type": "string"},
                "kerosene": {"type": ["object", "null"], "properties": {
                    "unit": {"type": "string"}, "survey_date": {"type": "string", "format": "date"},
                    "published_date": {"type": "string", "format": "date"},
                    "national": {"type": "object"},
                    "prefectures": {"type": "array", "items": ref("KerosenePref")}}},
                "gasoline": {"type": ["object", "null"], "properties": {
                    "unit": {"type": "string"}, "survey_date": {"type": "string", "format": "date"},
                    "published_date": {"type": "string", "format": "date"},
                    "national": {"type": "object"},
                    "prefectures": {"type": "array", "items": ref("GasolinePref")}}},
            }},
            "KerosenePref": {"type": "object", "properties": {
                "code": {"type": "string", "description": "JIS都道府県コード（01〜47）"}, "name": {"type": "string"},
                "store": {"type": "integer", "description": "店頭価格（円/18L）"},
                "delivery": {"type": "integer", "description": "配達価格（円/18L）"},
                "store_per_liter": {"type": "number"},
                "change_from_last_week": {"type": ["integer", "null"]},
                "change_from_year_ago": {"type": ["integer", "null"]},
                "rank_cheapest": {"type": "integer", "description": "店頭価格の安い順（1〜47）"}}},
            "GasolinePref": {"type": "object", "properties": {
                "code": {"type": "string"}, "name": {"type": "string"},
                "regular": {"type": "number"}, "high_octane": {"type": "number"}, "diesel": {"type": "number"},
                "regular_change_from_last_week": {"type": ["number", "null"]},
                "regular_change_from_year_ago": {"type": ["number", "null"]},
                "rank_cheapest": {"type": "integer"}}},
        }},
    }


def llms_txt(site, kero, gas):
    url = site["url"]
    lines = [
        f"# {site['name']}",
        "",
        f"> {site['description']}",
        "",
        "## 主なページ",
        f"- [灯油18Lの都道府県別価格（毎週更新）]({url}/guide/touyu-kakaku/): 資源エネルギー庁の調査をもとにした今週の灯油価格と去年との比較",
        f"- [ガソリンの都道府県別価格（毎週更新）]({url}/guide/gasoline-kakaku/): レギュラー・ハイオク・軽油",
        f"- [電気代・灯油代の計算ツール]({url}/guide/denkidai-keisan/): 家電の消費電力と時間から電気代を計算",
        f"- [暮らしの豆知識]({url}/guide/): 電気代・節約・冬の暖房・防災の記事（国や公的機関の資料で確認した内容）",
        "",
        "## 機械で読めるデータ（読み取り専用・認証不要・実験的）",
        f"- [APIの入口]({url}/api/v1/index.json)",
        f"- [燃料価格 JSON]({url}/api/v1/fuel.json): 灯油・ガソリンの全国平均と47都道府県、前週比・去年比",
        f"- [燃料価格の推移 JSON]({url}/api/v1/fuel-history.json)",
        f"- [OpenAPI]({url}/api/openapi.json)",
        "",
        "## 利用上の注意",
        f"- 燃料価格の{ATTRIBUTION}。数字を使うときは調査日（survey_date）と出典を添えてください。",
        "- 家電ランキングの商品情報は楽天市場のデータで、このAPIでは提供していません。",
        "- このサイトはアフィリエイト広告を含みます。",
    ]
    if kero and kero.get("national"):
        lines.insert(4, f"灯油18Lの全国平均（店頭）は{kero['national']['store']:,}円（{kero['day']}調査）。")
        lines.insert(5, "")
    return "\n".join(lines) + "\n"


def write(dist: Path, site, db, kero, gas, now=None):
    """dist/ の下に JSON と llms.txt を書き出す。"""
    now = now or datetime.now(JST)
    url = site["url"]
    v1 = dist / "api" / "v1"
    v1.mkdir(parents=True, exist_ok=True)

    def dump(path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    dump(v1 / "index.json", index(url, now))
    dump(v1 / "fuel.json", fuel(kero, gas, url, now))
    dump(v1 / "fuel-history.json", fuel_history(db, now))
    dump(dist / "api" / "openapi.json", openapi(url))
    (dist / "llms.txt").write_text(llms_txt(site, kero, gas), encoding="utf-8")
