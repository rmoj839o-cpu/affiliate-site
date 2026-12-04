#!/usr/bin/env python3
"""ランキング関係のURLを4つの群に分け、毎日の商品の入れ替わりとカテゴリ間の重なりを数える（準備用）。

    python3 groups_and_turnover.py           # git の履歴（origin/main）だけを読む。サイトは変更しない
出力：
    url-groups.csv            … URL ごとの群・親カテゴリ・追加日・条件別ページがあった日数
    ireko-chofuku.md          … 入れ替わり率・カテゴリ間の商品の重なり

群：
    G1 = 11/10 に noindex（簡易ページ）にした条件別7ページ
    G2 = 10/27 までにあったランキング21カテゴリ
    G3 = 10/28〜11/9 に追加したランキング29カテゴリ
    G4 = 11/13 に noindex にした条件別ページ（G1 と、検索に残したページを除く）
    残し = 検索に残した条件別ページ（config の build.keep_subpages）
"""
import csv, json, re, subprocess, statistics as st, tomllib, itertools, datetime as dt
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
REF = "origin/main"
JST = dt.timezone(dt.timedelta(hours=9))
G1 = {"small-fridge/under-40000", "cordless-vacuum/under-20000", "air-purifier/under-20000", "small-washer/under-30000",
      "small-washer/under-50000", "kiru-moufu/under-5000", "foot-massager/under-30000"}
KEPT = {"single-microwave/under-15000": "11/13以前から残す", "desk-panel-heater/under-5000": "11/29に検索へ戻す",
        "hair-dryer/under-5000": "11/29に検索へ戻す"}


def git(*a):
    return subprocess.check_output(["git", *a], text=True, cwd=HERE.parents[2])  # リポジトリの一番上で実行


def config_at(ts):
    h = git("rev-list", "-1", f"--before={ts}", REF).strip()
    return [c["slug"] for c in tomllib.loads(git("show", f"{h}:config.toml"))["categories"]]


def first_seen_dates():
    """カテゴリが config.toml に初めて出た日（日本時間）。"""
    seen = {}
    for line in reversed(git("log", REF, "--format=%H %ct", "--", "config.toml").split("\n")):
        if not line.strip():
            continue
        h, t = line.split()
        try:
            slugs = [c["slug"] for c in tomllib.loads(git("show", f"{h}:config.toml")).get("categories", [])]
        except Exception:
            continue
        d = dt.datetime.fromtimestamp(int(t), JST).date().isoformat()
        for s in slugs:
            seen.setdefault(s, d)
    return seen


def guide_dates():
    """選び方ガイド（guides/<カテゴリ>.json）が初めて main に入った日（日本時間）。12/4 時点で残っているものだけ。"""
    now = {p.split("/")[-1][:-5] for p in git("ls-tree", "--name-only", REF, "guides/").split()}
    out = {}
    cur = None
    for line in git("log", REF, "--diff-filter=A", "--name-only", "--format=@%ct", "--", "guides/").split("\n"):
        line = line.strip()
        if line.startswith("@"):
            cur = dt.datetime.fromtimestamp(int(line[1:]), JST).date().isoformat()
        elif line.endswith(".json"):
            slug = line.split("/")[-1][:-5]
            if slug in now:
                out[slug] = cur  # 新しい順に見るので、最後に入るのが一番古い日
    return out


def daily_rankings():
    """data/ranking.json の、日本時間の1日ごとの最後の版。"""
    by = {}
    for line in git("log", REF, "--format=%H %ct", "--", "data/ranking.json").split("\n"):
        if line.strip():
            h, t = line.split()
            by.setdefault(dt.datetime.fromtimestamp(int(t), JST).date().isoformat(), h)
    out = {}
    for d in sorted(by):
        j = json.loads(git("show", f"{by[d]}:data/ranking.json"))
        out[d] = {"ranking": {k: [(i["shop"], i["name"]) for i in v] for k, v in j["ranking"].items()},
                  "subpages": {k: [s["slug"] for s in v] for k, v in j.get("subpages", {}).items()}}
    return out


def key(shop, name):
    """店名＋商品名（【】などのセール文句を除いた先頭40文字）。商品名の書きかえで別の商品と数えることがある。"""
    n = re.sub(r"[【\[＼<＜《].*?[】\]／>＞》]", "", name)
    return shop + "|" + re.sub(r"\s+", " ", n).strip()[:40]


def md_table(h, rows):
    return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    g2 = set(config_at("2026-10-27 23:59 +0900"))
    g3 = set(config_at("2026-11-09 23:59 +0900")) - g2
    guide_added = guide_dates()
    # G3 を「選び方ガイドあり（G3-A）」「なし（G3-B）」に分ける（12/4 時点の main にガイドがあるか）
    def grp(c):
        if c in g2:
            return "G2"
        if c in g3:
            return "G3-A" if c in guide_added else "G3-B"
        return "?"
    added = first_seen_dates()
    D = daily_rankings()
    days = sorted(D)

    # ---- URL の群 ----
    sub_days = defaultdict(list)
    for d in days:
        for c, slugs in D[d]["subpages"].items():
            for s in slugs:
                sub_days[f"{c}/{s}"].append(d)
    rows = []
    for c in sorted(g2 | g3):
        rows.append(dict(url=f"/{c}/", group=grp(c), kind="ランキング", parent=c,
                         parent_group=grp(c), category_added=added.get(c, ""), guide_added=guide_added.get(c, ""),
                         first_seen="", last_seen="", days_listed="", note=""))
    for sp in sorted(set(sub_days) | G1 | set(KEPT)):
        c = sp.split("/")[0]
        ds = sub_days.get(sp, [])
        if sp in G1:
            g, note = "G1", "11/10 8:56 に noindex＋自動移動の簡易ページ"
        elif sp in KEPT:
            g, note = "残し", KEPT[sp]
        else:
            existed_1112 = any(d <= "2026-11-13" for d in ds)
            g, note = ("G4", "11/13 13:10 に noindex") if existed_1112 else ("G4後", "11/13より後に初めて作られた（最初から noindex）")
        rows.append(dict(url=f"/{sp}/", group=g, kind="条件別", parent=c, parent_group=grp(c),
                         category_added=added.get(c, ""), guide_added=guide_added.get(c, ""), first_seen=ds[0] if ds else "", last_seen=ds[-1] if ds else "",
                         days_listed=len(ds), note=note))
    with open(HERE / "url-groups.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    cnt = defaultdict(int)
    for r in rows:
        cnt[(r["group"], r["kind"])] += 1

    # ---- 毎日の入れ替わり（上位10件のうち、前の日にいなかった商品の割合）----
    tv = defaultdict(list)
    for a, b in zip(days, days[1:]):
        for c, items in D[b]["ranking"].items():
            if c in D[a]["ranking"]:
                ka = {key(*i) for i in D[a]["ranking"][c][:10]}
                kb = {key(*i) for i in items[:10]}
                if ka and kb:
                    tv[c].append(1 - len(ka & kb) / len(kb))

    def period_set(c, d0, d1):
        s = set()
        for d in days:
            if d0 <= d <= d1 and c in D[d]["ranking"]:
                s |= {key(*i) for i in D[d]["ranking"][c][:10]}
        return s

    def last_list(c, d0, d1):
        ds = [d for d in days if d0 <= d <= d1 and c in D[d]["ranking"]]
        return {key(*i) for i in D[ds[-1]]["ranking"][c][:10]} if ds else set()

    per_cat = []
    for c in sorted(tv):
        a_last = last_list(c, "2026-11-01", "2026-11-09")
        b_last = last_list(c, "2026-11-25", "2026-12-03")
        changed = (1 - len(a_last & b_last) / len(b_last)) if a_last and b_last else None
        per_cat.append((c, grp(c), st.mean(tv[c]), changed, len(tv[c])))

    def grp_mean(g, idx):
        v = [p[idx] for p in per_cat if p[1] == g and p[idx] is not None]
        return f"{st.mean(v) * 100:.1f}%" if v else "—"

    # ---- カテゴリ間の商品の重なり ----
    def overlaps(d):
        sets = {c: {key(*i) for i in v[:10]} for c, v in D[d]["ranking"].items()}
        out = []
        for a, b in itertools.combinations(sorted(sets), 2):
            n = len(sets[a] & sets[b])
            if n:
                out.append((a, b, n))
        return sorted(out, key=lambda x: -x[2])

    L = ["# ランキングの入れ替わり率とカテゴリ間の重なり（準備）", "",
         f"> 作成：{dt.date.today()}。出典：`data/ranking.json` の毎日の記録（git 履歴、{days[0]}〜{days[-1]}、{len(days)}日分）。",
         "> 商品は「店名＋商品名（セール文句を除いた先頭40文字）」で見分けるため、**商品名の書きかえを入れ替わりと数えることがある**（実際より多めに出る）。",
         "> 原因の判定はしていない。", "",
         "## 1. URL の群（[url-groups.csv](url-groups.csv)）", "",
         md_table(["群", "種類", "数"], [[g, k, n] for (g, k), n in sorted(cnt.items())]), "",
         "- G2（10/27までの21カテゴリ）：" + "、".join(sorted(g2)),
         "- G3-A（10/28〜11/9に追加・選び方ガイドあり）：" + "、".join(sorted(c for c in g3 if grp(c) == "G3-A")),
         "- G3-B（10/28〜11/9に追加・選び方ガイドなし）：" + "、".join(sorted(c for c in g3 if grp(c) == "G3-B")),
         "- G1（11/10）：" + "、".join(sorted(G1)),
         "- 条件別ページの数（毎日の記録）：" + "、".join(f"{d[5:]} {sum(len(v) for v in D[d]['subpages'].values())}" for d in days if "2026-11-06" <= d <= "2026-11-15"),
         "- 「8商品以上同じなら作らない」は毎日判定されるため、条件別ページは日によって増減する（`days_listed` 列）。", "",
         "## 2. 毎日の入れ替わり率（上位10件）", "",
         md_table(["群", "1日あたりの入れ替わり（平均）", "11/9時点 → 12/3時点で入れ替わった割合（平均）"],
                  [[g, grp_mean(g, 2), grp_mean(g, 3)] for g in ("G2", "G3-A", "G3-B")]), "",
         md_table(["カテゴリ", "群", "1日あたり", "11/9→12/3", "比べた日数"],
                  [[c, g, f"{m * 100:.1f}%", "—" if ch is None else f"{ch * 100:.0f}%", n] for c, g, m, ch, n in sorted(per_cat, key=lambda x: -x[2])]), "",
         "## 3. カテゴリ間で同じ商品が載っている組（上位10件どうし）", ""]
    for d in ("2026-11-08", days[-1]):
        if d in D:
            ov = overlaps(d)
            L += [f"**{d}**（重なりのある組：{len(ov)}）", "",
                  md_table(["カテゴリA", "カテゴリB", "同じ商品の数（10件中）"], ov[:20]) if ov else "なし", ""]
    (HERE / "ireko-chofuku.md").write_text("\n".join(L), encoding="utf-8")

    # ---- Search Console の画面で群ごとに絞り込むための正規表現（第2便用）----
    def alt(xs):
        return "|".join(sorted(xs))
    g1_re = "/(" + alt(G1) + ")/$"
    g2_re = r"^https://hitorigurashi-kaden\.net/(" + alt(g2) + ")/$"
    g3_re = r"^https://hitorigurashi-kaden\.net/(" + alt(g3) + ")/$"
    g3a_re = r"^https://hitorigurashi-kaden\.net/(" + alt(c for c in g3 if grp(c) == "G3-A") + ")/$"
    g3b_re = r"^https://hitorigurashi-kaden\.net/(" + alt(c for c in g3 if grp(c) == "G3-B") + ")/$"
    kept_re = "/(" + alt(KEPT) + ")/$"
    F = ["# 群ごとの絞り込み（Search Console の「ページ」→「カスタム（正規表現）」に貼り付ける）", "",
         "> 第2便（①〜③を見たあとに、必要ならお願いする）。期間は「10/17〜最新」、比較なし。", ""]
    for name, rx in (("G1：11/10 に noindex にした7ページ", g1_re), ("G2：以前からの21カテゴリ（ランキング本体）", g2_re),
                     ("G3-A：追加29カテゴリのうちガイドあり（ランキング本体）", g3a_re),
                     ("G3-B：追加29カテゴリのうちガイドなし（ランキング本体）", g3b_re), ("検索に残した条件別3ページ", kept_re)):
        F += [f"## {name}（{len(rx)}文字）", "", "```", rx, "```", ""]
    F += ["- G4（11/13 に noindex）は、③（条件別ページ全部）から G1 と「残した3ページ」を引いて出す。", ""]
    (HERE / "gun-filter.md").write_text("\n".join(F), encoding="utf-8")
    print("書き出し：url-groups.csv、ireko-chofuku.md", dict(cnt))


if __name__ == "__main__":
    main()
