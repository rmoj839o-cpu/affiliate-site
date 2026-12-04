#!/usr/bin/env python3
"""公開中のページを読んで（読むだけ）、ランキングと条件別ページの重なりを数える（準備用）。

    python3 page_overlap.py [--cache <HTMLを保存するフォルダ>]
入力：url-groups.csv（groups_and_turnover.py の出力）
出力：page-overlap.md
- 楽天の商品リンク（店／商品コード）で、条件別ページと元のランキングに同じ商品が何件あるかを数える。
- 本文の文字（8文字ずつ区切ったもの）の重なりで、ページどうしの似かたを数える（1.0＝同じ）。
- 1秒に1ページだけ読む。
"""
import argparse, csv, html, itertools, re, time, urllib.error, urllib.parse, urllib.request, statistics as st
from pathlib import Path

HERE = Path(__file__).parent
BASE = "https://hitorigurashi-kaden.net"


def fetch(path, cache):
    f = cache / (path.strip("/").replace("/", "_") or "home")
    if f.exists():
        return f.read_text(encoding="utf-8")
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "site-owner-audit/1.0"})
    try:
        body = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:  # 今はないページ（日によって作られなかった条件別ページなど）
        time.sleep(1)
        return f"__HTTP_{e.code}__"
    f.write_text(body, encoding="utf-8")
    time.sleep(1)
    return body


def items(body):
    out = set()
    for m in re.finditer(r'pc=([^&"]+)', body):
        u = urllib.parse.unquote(html.unescape(m.group(1)))
        m2 = re.search(r"item\.rakuten\.co\.jp/([^/]+)/([^/?]+)", u)
        if m2:
            out.add(f"{m2.group(1)}/{m2.group(2)}")
    return out


def text(body):
    body = re.sub(r"<(script|style|header|footer|nav)[^>]*>.*?</\1>", " ", body, flags=re.S)
    m = re.search(r"<main[^>]*>(.*?)</main>", body, re.S)
    t = re.sub(r"<[^>]+>", " ", m.group(1) if m else body)
    return re.sub(r"\s+", "", html.unescape(t))


def shingles(t, n=8):
    return {t[i:i + n] for i in range(0, max(len(t) - n + 1, 1))}


def jac(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def md_table(h, rows):
    return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(HERE / "out" / "html"))
    a = ap.parse_args()
    cache = Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    groups = list(csv.DictReader(open(HERE / "url-groups.csv", encoding="utf-8-sig")))
    rank = {g["parent"]: g for g in groups if g["kind"] == "ランキング"}
    subs = [g for g in groups if g["kind"] == "条件別" and g["group"] != "G1"]  # G1 は簡易ページなので中身がない

    data, missing = {}, []
    for g in list(rank.values()) + subs:
        b = fetch(g["url"], cache)
        if b.startswith("__HTTP_"):
            missing.append((g["url"], b.strip("_")))
            continue
        if 'http-equiv="refresh"' in b:
            continue
        data[g["url"]] = (items(b), shingles(text(b)), len(text(b)))

    # 条件別ページ と 元のランキング
    rows = []
    for g in subs:
        u, p = g["url"], f"/{g['parent']}/"
        if u not in data or p not in data:
            continue
        si, ss, _ = data[u]
        pi, ps, _ = data[p]
        rows.append([f"`{u}`", g["group"], g["parent_group"], len(si), len(si & pi), f"{jac(ss, ps):.2f}"])
    rows.sort(key=lambda r: -float(r[5]))
    shared = [r[4] / r[3] for r in rows if r[3]]
    sims = [float(r[5]) for r in rows]

    # ランキングどうし
    keys = [f"/{c}/" for c in sorted(rank) if f"/{c}/" in data]
    pair = []
    for x, y in itertools.combinations(keys, 2):
        pair.append((x, y, jac(data[x][1], data[y][1]), len(data[x][0] & data[y][0])))
    pair.sort(key=lambda p: -p[2])
    rs = [p[2] for p in pair]

    L = ["# ページどうしの重なり（12/4 の公開中のページ）", "",
         "> 読むだけで、サイトは変更していない。商品は楽天のリンク（店／商品コード）で数えた。ページの中には、ランキング以外の箇所の商品リンク（管理人の機種など）も含む。",
         "> 本文の似かたは、8文字ずつ区切った文字の重なり（Jaccard、0〜1）。共通の案内文・注意書きも含むため、まったく別の内容でも0にはならない。", "",
         "## 1. 条件別ページ と 元のランキング", "",
         f"- 比べたページ：{len(rows)}。条件別ページの商品のうち、元のランキングにも載っている割合：平均 {st.mean(shared) * 100:.0f}%" if shared else "",
         f"- 本文の似かた：平均 {st.mean(sims):.2f}、最大 {max(sims):.2f}、最小 {min(sims):.2f}" if sims else "", "",
         md_table(["条件別ページ", "群", "親の群", "商品数", "うち親にもある", "本文の似かた"], rows), "",
         "今は存在しないURL（記録にはあるが12/4に404など）：" + ("、".join(f"`{u}`（{c}）" for u, c in missing) or "なし"), "",
         "## 2. ランキングどうし（本文の似かた）", "",
         f"- 組の数：{len(pair)}。似かたの平均 {st.mean(rs):.2f}、中央値 {st.median(rs):.2f}、最大 {max(rs):.2f}" if rs else "", "",
         "**似ている組（上位15）**", "",
         md_table(["A", "B", "本文の似かた", "同じ商品の数"], [[f"`{x}`", f"`{y}`", f"{j:.2f}", n] for x, y, j, n in pair[:15]]), ""]
    # 選び方ガイド（guides/<カテゴリ>.json）の有無と本文の長さ
    import subprocess
    gl = {p.split("/")[-1][:-5] for p in subprocess.check_output(
        ["git", "ls-tree", "--name-only", "origin/main", "guides/"], text=True, cwd=HERE.parents[2]).split()}
    gr = []
    for c, g in sorted(rank.items()):
        u = f"/{c}/"
        if u in data:
            sim = [p[2] for p in pair if u in (p[0], p[1])]
            gr.append((c, g["group"], c in gl, data[u][2], st.mean(sim) if sim else 0))
    L += ["## 3. ランキング本体の「選び方ガイド」の有無と、ほかのランキングとの似かた", "",
          md_table(["群", "ガイドあり", "ガイドなし", "本文の文字数（中央値）", "ほかとの似かた（平均）ガイドあり", "同 ガイドなし"],
                   [[gname, sum(1 for x in gr if x[1] == gname and x[2]), sum(1 for x in gr if x[1] == gname and not x[2]),
                     f"{st.median([x[3] for x in gr if x[1] == gname]):,.0f}",
                     *[(f"{st.mean(v):.2f}" if v else "—") for v in (
                         [x[4] for x in gr if x[1] == gname and x[2]], [x[4] for x in gr if x[1] == gname and not x[2]])]] for gname in ("G2", "G3")]), "",
          "- ガイドのないランキング：" + "、".join(x[0] for x in gr if not x[2]),
          "- ガイドがないページは、共通の案内文の比率が高くなるため、ほかのページと似て見えやすい。", ""]
    (HERE / "page-overlap.md").write_text("\n".join(L), encoding="utf-8")
    print("書き出し：page-overlap.md", len(rows), "組の条件別、", len(pair), "組のランキング")


if __name__ == "__main__":
    main()
