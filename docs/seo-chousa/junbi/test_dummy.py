#!/usr/bin/env python3
"""analyze_gsc.py の動作確認。**架空の数字**で Search Console 風の zip を作り、集計できるか確かめる。

    python3 test_dummy.py
出力は out/dummy/（.gitignore で除外）。実データではないので、分析には使わない。
"""
import csv, io, random, subprocess, sys, zipfile, datetime as dt
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out" / "dummy"
NEW = "https://hitorigurashi-kaden.net"
random.seed(1)

PAGES = ["/", "/desk-panel-heater/", "/electric-blanket/", "/kerosene-fan-heater/", "/desk-humidifier/popular/",
         "/single-microwave/under-15000/", "/guide/touyu-kakaku/", "/guide/gasoline-kakaku/", "/guide/denkidai-keisan/",
         "/guide/denki-moufu-denkidai/", "/guide/touyu-18l-nannichi/", "/column/dyson-hp03/",
         "/kiru-moufu/under-5000/", "/bousai-set/", "/small-washer/popular/"]
QUERIES = ["灯油 価格", "パネルヒーター 電気代", "電気毛布 電気代", "石油ファンヒーター おすすめ", "灯油 18l 何日"]


def csv_bytes(rows):
    s = io.StringIO()
    csv.writer(s).writerows(rows)
    return ("﻿" + s.getvalue()).encode("utf-8")


def make_zip(path, files):
    with zipfile.ZipFile(path, "w") as z:
        for name, rows in files.items():
            z.writestr(name, csv_bytes(rows))


def main():
    inp = OUT / "in"
    inp.mkdir(parents=True, exist_ok=True)
    A, B = "2026/11/01～2026/11/09", "2026/11/25～2026/12/03"
    hdr = lambda first: [first] + [f"{p} {m}" for p in (B, A) for m in ("クリック数", "表示回数", "CTR", "掲載順位")]

    def row(key, ia, pa, ib, pb):
        return [key, 0, ib, "0%", pb, 1, ia, "1%", pa]
    make_zip(inp / "1-hikaku.zip", {
        "クエリ.csv": [hdr("上位のクエリ")] + [row(q, random.randint(20, 200), 12.0, random.randint(0, 10), 45.0) for q in QUERIES],
        "ページ.csv": [hdr("上位のページ")] + [row(NEW + p, random.randint(10, 300), random.uniform(8, 20), random.randint(0, 15), random.uniform(30, 60)) for p in PAGES],
        "国.csv": [hdr("国")] + [row("日本", 1400, 14.0, 70, 46.0), row("アメリカ合衆国", 10, 30.0, 2, 50.0)],
        "デバイス.csv": [hdr("デバイス")] + [row("モバイル", 1100, 13.0, 50, 45.0), row("パソコン", 310, 16.0, 22, 48.0)],
        "日付.csv": [hdr("日付")] + [row(f"2026-11-{d:02d}", 160, 14.0, 8, 46.0) for d in range(1, 10)],
        "フィルタ.csv": [["フィルタ", "値"], ["検索タイプ", "ウェブ"], ["日付", f"比較: {B} vs {A}"]],
    })
    day0 = dt.date(2026, 10, 17)
    days = [day0 + dt.timedelta(n) for n in range(48)]
    imp = lambda d: 20 if d < dt.date(2026, 10, 23) else (170 if d < dt.date(2026, 11, 10) else 8)
    make_zip(inp / "2-hibetsu.zip", {
        "日付.csv": [["日付", "クリック数", "表示回数", "CTR", "掲載順位"]] + [[d.isoformat(), 1, imp(d), "1%", 14.0] for d in days],
        "フィルタ.csv": [["フィルタ", "値"], ["検索タイプ", "ウェブ"], ["日付", "2026/10/17～2026/12/03"]],
    })
    make_zip(inp / "3-jokenbetsu.zip", {
        "日付.csv": [["日付", "クリック数", "表示回数", "CTR", "掲載順位"]] + [[d.isoformat(), 0, imp(d) // 10, "0%", 20.0] for d in days],
        "フィルタ.csv": [["フィルタ", "値"], ["検索タイプ", "ウェブ"], ["ページ", "カスタム（正規表現）: /(under-[0-9]+|popular)/$"]],
    })
    out = OUT / "report.md"
    subprocess.run([sys.executable, "-I", str(HERE / "analyze_gsc.py"), "--in", str(inp), "--out", str(out), "--exclude-after", "2026-12-02",
                    "--groups", str(HERE / "url-groups.csv")], check=True)
    text = out.read_text(encoding="utf-8")
    for must in ("1-2. ページの種類別", "条件別", "燃料価格", "1-5. 検索語句", "2. 日別の推移", "条件別の割合", "1-4. 代表5ページの候補", "1-2b. 群ごと", "G1", "G3"):
        assert must in text, f"レポートに「{must}」がない"
    assert "12/03" not in text.split("## 2.")[1].split("## 3.")[0], "確定前として外した日が残っている"
    print("OK：ダミーデータで集計できた →", out)


if __name__ == "__main__":
    main()
