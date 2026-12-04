#!/usr/bin/env python3
"""ランキングのカテゴリごとに「ガイドの有無以外の違い」を並べる（準備用。サイトは読むだけ）。

    python3 category_attributes.py
入力：url-groups.csv、git の履歴（origin/main）、公開中のページ（1秒に1ページ、out/html に保存）
出力：category-attributes.csv、category-attributes.md

並べるもの：
- 公開日（config.toml に入った日）と、11月コアアップデート開始（太平洋時間11/10 10:06）までの日数
- 表示する月の指定（config の months。冬だけ表示などの季節もの）
- サイト上のグループ（config の group）と、管理人の分類による季節（冬・防災・年末の食品・通年）
- 本文の文字数、ほかのページからの内部リンク数（12/4 時点）
- 条件別ページの数、上位10件のレビュー件数（中央値）
"""
import csv, json, re, statistics as st, subprocess, tomllib, datetime as dt
from collections import defaultdict
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent))  # python3 -I でも同じフォルダの page_overlap を読めるように
from page_overlap import fetch, text  # noqa: E402  同じ読み方・同じ保存場所を使う

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
JST = dt.timezone(dt.timedelta(hours=9))
UPDATE_START_JST = dt.datetime(2026, 11, 11, 3, 6, tzinfo=JST)

# 管理人（調査担当）の分類。カテゴリ名からの判断で、Google の需要データではない
SEASON = {
    "冬・暖房": {"electric-blanket", "kerosene-fan-heater", "small-ceramic-heater", "kerosene-stove", "kiru-moufu", "desk-panel-heater",
                "touyu-polytank", "touyu-pump", "window-insulation", "steam-humidifier", "desk-humidifier", "camp-wood-stove",
                "hot-sand-maker", "futon-dryer", "foot-massager"},
    "防災": {"bousai-set", "bousai-radio", "emergency-toilet", "hijoushoku", "hozonsui", "led-lantern", "headlight",
            "kagu-tentou-boushi", "portable-power", "cassette-stove", "gas-stove", "slim-mobile-battery"},
    "年末の食品": {"mikan", "osechi-for-one", "toshikoshi-soba", "frozen-bento", "hitori-nabe"},
}


def season_of(c):
    return next((k for k, v in SEASON.items() if c in v), "通年")


def git(*a):
    return subprocess.check_output(["git", *a], text=True, cwd=ROOT)


def main():
    groups = list(csv.DictReader(open(HERE / "url-groups.csv", encoding="utf-8-sig")))
    rank = {g["parent"]: g for g in groups if g["kind"] == "ランキング"}
    subs = defaultdict(int)
    for g in groups:
        if g["kind"] == "条件別" and g["last_seen"] >= "2026-11-09" and g["first_seen"] <= "2026-11-09":
            subs[g["parent"]] += 1  # 11/9 にあった条件別ページの数
    cfg = {c["slug"]: c for c in tomllib.loads(git("show", "origin/main:config.toml"))["categories"]}

    # 11/9 のランキング（レビュー件数）
    h = git("rev-list", "-1", "--before=2026-11-09 23:59 +0900", "origin/main", "--", "data/ranking.json").strip()
    r1109 = json.loads(git("show", f"{h}:data/ranking.json"))["ranking"]

    # 内部リンク：サイトマップの全ページを読む
    sm = fetch("/sitemap.xml", HERE / "out" / "html")
    paths = [u.replace("https://hitorigurashi-kaden.net", "") for u in re.findall(r"<loc>(.*?)</loc>", sm)]
    inbound = defaultdict(set)
    for p in paths:
        b = fetch(p, HERE / "out" / "html")
        b = re.sub(r"<(nav|header|footer)[^>]*>.*?</\1>", " ", b, flags=re.S)  # 全ページ共通のメニューは数えない
        for c in rank:
            if p != f"/{c}/" and not p.startswith(f"/{c}/") and f'href="/{c}/"' in b:
                inbound[c].add(p)

    rows = []
    for c, g in sorted(rank.items(), key=lambda kv: (kv[1]["group"], kv[0])):
        added = dt.date.fromisoformat(g["category_added"])
        days = (UPDATE_START_JST.date() - added).days
        b = fetch(f"/{c}/", HERE / "out" / "html")
        rv = [i["review_count"] for i in r1109.get(c, [])[:10]]
        rows.append(dict(category=c, group=g["group"], guide_added=g.get("guide_added", ""), added=g["category_added"],
                         days_before_update=days, months=",".join(map(str, cfg.get(c, {}).get("months", []))) or "通年表示",
                         site_group=cfg.get(c, {}).get("group", ""), season=season_of(c), chars=len(text(b)),
                         inbound_links=len(inbound[c]), subpages_1109=subs[c],
                         review_median_1109=int(st.median(rv)) if rv else ""))
    with open(HERE / "category-attributes.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    def summ(gname):
        x = [r for r in rows if r["group"] == gname]
        sea = defaultdict(int)
        for r in x:
            sea[r["season"]] += 1
        return [gname, len(x), f"{min(r['added'] for r in x)[5:]}〜{max(r['added'] for r in x)[5:]}",
                f"{st.median(r['days_before_update'] for r in x):.0f}", "、".join(f"{k}{v}" for k, v in sorted(sea.items())),
                sum(1 for r in x if r["months"] != "通年表示"), f"{st.median(r['chars'] for r in x):,.0f}",
                f"{st.median(r['inbound_links'] for r in x):.0f}", f"{st.median(r['subpages_1109'] for r in x):.0f}",
                f"{st.median([r['review_median_1109'] for r in x if r['review_median_1109'] != '']):,.0f}"]

    def md_table(h, rs):
        return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(map(str, r)) + " |" for r in rs])

    L = ["# カテゴリの特徴（ガイドの有無以外の違い）", "",
         "> 準備用。**ガイドの有無で差が出ても、因果関係の証明にはならない**（下のとおり、公開日・季節・内部リンクなども違う）。",
         "> 季節は調査担当がカテゴリ名から分類したもので、検索需要のデータではない。内部リンクは12/4時点で、全ページ共通のメニュー（nav・header・footer）を除いて、そのランキングへリンクしているページの数（過去の数は記録がない）。", "",
         "## 1. 群ごとのまとめ（中央値）", "",
         md_table(["群", "カテゴリ数", "公開日", "アップデート開始までの日数", "季節（数）", "表示月の指定あり", "本文の文字数",
                   "内部リンク", "11/9の条件別ページ", "上位10件のレビュー件数"], [summ(g) for g in ("G2", "G3-A", "G3-B")]), "",
         "## 2. カテゴリごと", "",
         md_table(["カテゴリ", "群", "公開日", "ガイド追加日", "開始までの日数", "季節", "表示月", "文字数", "内部リンク", "条件別(11/9)", "レビュー中央値"],
                  [[r["category"], r["group"], r["added"][5:], (r["guide_added"] or "なし")[5:] if r["guide_added"] else "なし",
                    r["days_before_update"], r["season"], r["months"], f"{r['chars']:,}", r["inbound_links"], r["subpages_1109"],
                    r["review_median_1109"]] for r in rows]), ""]
    (HERE / "category-attributes.md").write_text("\n".join(L), encoding="utf-8")
    print("書き出し：category-attributes.csv / .md", len(rows))


if __name__ == "__main__":
    main()
