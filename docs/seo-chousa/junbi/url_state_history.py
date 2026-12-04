#!/usr/bin/env python3
"""条件別ページのURLが、作り直し（ビルド）ごとにどの状態だったかを再現する（調査用。サイトは変更しない）。

    python3 url_state_history.py
入力：GitHub Actions の実行記録とログ（gh コマンドで読む。out/logs に保存）、git の履歴（origin/main）
出力：url-state-history.csv（URL × 公開できたビルドごとの状態）、url-state.md（まとめ）

状態：
    通常   … ページを作った（11/13より前は検索の対象。11/13以降は noindex。ただし build.keep_subpages は検索の対象）
    簡易   … 元のランキングと8商品以上同じなので作らず、noindex＋canonical＋0秒で移動する簡易ページ（11/10以降の仕組み）
    なし   … どちらも作らない → GitHub Pages の404（商品が5件未満、または楽天APIの取得に失敗）
"""
import csv, json, re, subprocess, tomllib, datetime as dt
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
LOGS = HERE / "out" / "logs"
JST = dt.timezone(dt.timedelta(hours=9))
STUB_COMMIT = "4da02ee"      # 11/10 簡易ページの仕組み
NOINDEX_COMMIT = "599a567"   # 11/13 条件別ページを noindex


def sh(*a, **k):
    return subprocess.check_output(list(a), text=True, cwd=ROOT, **k)


def is_ancestor(a, b):
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ROOT).returncode == 0


def parse_time(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def runs():
    r = json.loads(sh("gh", "run", "list", "--workflow", "build.yml", "--limit", "1000",
                      "--json", "databaseId,createdAt,updatedAt,conclusion,event,headSha"))
    return sorted(r, key=lambda x: x["createdAt"])


def log_of(rid):
    f = LOGS / f"{rid}.txt"
    if not f.exists():
        LOGS.mkdir(parents=True, exist_ok=True)
        try:
            f.write_text(sh("gh", "run", "view", str(rid), "--log"), encoding="utf-8")
        except subprocess.CalledProcessError:
            f.write_text("", encoding="utf-8")
    return f.read_text(encoding="utf-8")


def parse_log(text, title2slug):
    """カテゴリごとに：作った条件別ページの数、簡易ページにしたもの、取得に失敗した価格帯。"""
    out = {}
    cur = None
    for line in text.splitlines():
        m = re.search(r"Z \[(.+?)\]\s*$", line)
        if m and m.group(1) in title2slug:
            cur = title2slug[m.group(1)]
            out[cur] = {"made": None, "stub": [], "fail": []}
            continue
        if not cur:
            continue
        m = re.search(r"条件別ページ (\d+)件", line)
        if m:
            out[cur]["made"] = int(m.group(1))
        m = re.search(r"作らない: (.+)$", line)
        if m:
            out[cur]["stub"] += [s.strip() for s in m.group(1).split(",")]
        m = re.search(r"! (\d+)円以下の取得に失敗", line)
        if m:
            out[cur]["fail"].append(f"under-{m.group(1)}")
    return out


def ranking_states():
    """data/ranking.json のコミットごとの、作った条件別ページ（カテゴリ → slug の集合）。"""
    out = []
    for line in sh("git", "log", "origin/main", "--format=%H %cI", "--", "data/ranking.json").splitlines():
        h, t = line.split()
        out.append((dt.datetime.fromisoformat(t), h))
    out.sort()
    cache = {}

    def at(ts):
        prev = [x for x in out if x[0] <= ts]
        if not prev:
            return None, None
        t, h = prev[-1]
        if h not in cache:
            j = json.loads(sh("git", "show", f"{h}:data/ranking.json"))
            cache[h] = {c: {s["slug"] for s in v} for c, v in j.get("subpages", {}).items()}
        return cache[h], t
    return at


def config_at(sha):
    try:
        return tomllib.loads(sh("git", "show", f"{sha}:config.toml"))
    except subprocess.CalledProcessError:
        return None


def main():
    R = runs()
    at = ranking_states()
    rows, ev = [], []
    url_states = defaultdict(list)
    mismatch = 0
    for r in R:
        if r["createdAt"] < "2026-10-20":
            continue
        cfg = config_at(r["headSha"])
        if not cfg:
            continue
        title2slug = {c["title"]: c["slug"] for c in cfg["categories"]}
        cats = {c["slug"]: c for c in cfg["categories"]}
        keep = set(cfg["build"].get("keep_subpages", []))
        stub_era = is_ancestor(STUB_COMMIT, r["headSha"])
        noindex_era = is_ancestor(NOINDEX_COMMIT, r["headSha"])
        info = parse_log(log_of(r["databaseId"]), title2slug)
        if not info:
            continue  # ビルドまで進まなかった実行
        # このビルドのあとの ranking.json（ビルドの中でコミットされる。変化がなければ前の版のまま）
        made_sets, _ = at(parse_time(r["updatedAt"]))
        deployed = r["conclusion"] == "success"
        for c, cat in cats.items():
            if c not in info or info[c]["made"] is None:
                continue  # 表示月の外などで作らなかったカテゴリ／条件別ページの仕組みができる前のビルド
            cand = [f"under-{b}" for b in cat.get("bands", [])] + ["popular"]
            made = (made_sets or {}).get(c, set())
            if info[c]["made"] is not None and info[c]["made"] != len(made):
                mismatch += 1
            for s in cand:
                key = f"{c}/{s}"
                if s in made:
                    st = "通常"
                    robots = "noindex, follow" if (noindex_era and key not in keep) else "検索の対象"
                elif stub_era and s in info[c]["stub"]:
                    st, robots = "簡易", "noindex"
                else:
                    st, robots = "なし", "—"
                why = ""
                if st == "なし":
                    why = "取得失敗" if s in info[c]["fail"] else "5件未満など"
                rows.append(dict(url=f"/{key}/", run=r["databaseId"], time_jst=parse_time(r["createdAt"]).astimezone(JST).strftime("%m/%d %H:%M"),
                                 event=r["event"], deployed=deployed, state=st, robots=robots, reason=why, kept=key in keep))
                if deployed:
                    url_states[f"/{key}/"].append((parse_time(r["createdAt"]), st, robots, why, key in keep))
    with open(HERE / "url-state-history.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ---- まとめ ----
    def md_table(h, rs):
        return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(map(str, x)) + " |" for x in rs])

    nb = len({r["run"] for r in rows if r["deployed"]})
    per = []
    for u, seq in url_states.items():
        c = Counter(s for _, s, _, _, _ in seq)
        trans = sum(1 for a, b in zip(seq, seq[1:]) if a[1] != b[1])
        fails = sum(1 for x in seq if x[3] == "取得失敗")
        per.append((u, len(seq), c["通常"], c["簡易"], c["なし"], trans, fails, seq[-1][1]))
    changing = [p for p in per if p[5] > 0]
    always = Counter("通常のみ" if p[2] == p[1] else "簡易のみ" if p[3] == p[1] else "なしのみ" if p[4] == p[1] else "変化あり" for p in per)

    # noindex が外れた（検索の対象になった）ケース
    leak = []
    for u, seq in url_states.items():
        for (t, s, rb, _, kept) in seq:
            if s == "通常" and rb == "検索の対象" and t >= dt.datetime(2026, 11, 9, 23, 56, tzinfo=dt.timezone.utc):
                leak.append((u, t.astimezone(JST).strftime("%m/%d %H:%M"), "検索に残す設定" if kept else "簡易の判定から外れて通常に戻った（11/13の noindex 前）"))
    leak_u = defaultdict(list)
    for u, t, why in leak:
        leak_u[(u, why)].append(t)
    # 検索の対象のページ（keep）が「なし」になったケース
    kept_gone = [(u, t.astimezone(JST).strftime("%m/%d %H:%M"), why) for u, seq in url_states.items()
                 for (t, s, _, why, kept) in seq if kept and s != "通常"]
    fail_total = sum(1 for r in rows if r["deployed"] and r["reason"] == "取得失敗")

    L = ["# 条件別ページのURLの状態の変化（作り直しごと）", "",
         f"> 作成：{dt.date.today()}。GitHub Actions のログ（公開できたビルド {nb} 回、10/20〜）と `data/ranking.json` の履歴から再現。**サイトは変更していない。**",
         f"> ログの「条件別ページ N件」と ranking.json の数が合わなかった組：{mismatch}（多いと再現の精度が下がる）。",
         "> 正常な404があること自体を問題とは判断しない。検索順位との関係は Search Console のデータが届くまで未確定。", "",
         "## 1. 状態ごとの中身（12/4 の実測と仕組み）", "",
         md_table(["状態", "HTTP", "robots", "canonical", "移動のしかた", "サイトマップ", "親ページからのリンク"],
                  [["通常（11/13まで）", "200", "なし（検索の対象）", "自分自身", "—", "載る", "あり"],
                   ["通常（11/13から）", "200", "`noindex, follow`（検索に残す3ページは robots なし）", "自分自身", "—", "載らない（残す3ページは載る）", "あり"],
                   ["簡易（11/10から）", "200", "`noindex`", "元のランキング", "`<meta http-equiv=\"refresh\" content=\"0; url=…\">`（HTTPの301ではない）", "載らない", "なし"],
                   ["なし", "404（GitHub Pages の標準の404ページ）", "—", "—", "—", "載らない", "なし（同じビルドの中では）"]]), "",
         "- GitHub Pages は、サーバー側の301を個別のURLに設定できない。そのため簡易ページは「0秒で移動するHTML＋canonical」になっている。", "",
         "## 2. 状態が変わったURLと頻度", "",
         f"- 条件別ページのURL（候補）：{len(per)}。ずっと同じ状態：通常のみ {always['通常のみ']}、簡易のみ {always['簡易のみ']}、なしのみ {always['なしのみ']}。**状態が変わったURL：{always['変化あり']}**",
         f"- 楽天APIの取得に失敗して「なし」になった回数（URL×ビルド）：{fail_total}", "",
         md_table(["URL", "公開ビルド数", "通常", "簡易", "なし", "変わった回数", "うち取得失敗", "最新"],
                  sorted(changing, key=lambda p: -p[5])), "",
         "## 3. noindex が意図せず外れたケース", ""]
    if leak_u:
        L += [md_table(["URL", "理由", "検索の対象だったビルド（日本時間）"],
                       [[u, why, f"{len(ts)}回：{ts[0]}〜{ts[-1]}"] for (u, why), ts in sorted(leak_u.items())]), ""]
    else:
        L += ["- なし", ""]
    L += ["- 「検索に残す設定」は意図どおり（config の build.keep_subpages）。",
          "- 11/10〜11/13 は、簡易ページにする判定が毎回の作り直しで決まるため、11/10 に簡易ページになったURLが、次の作り直しで通常のページ（検索の対象・サイトマップに載る）に戻ることがあった。", "",
          "## 4. 検索の対象のページ（残す設定）が通常でなくなったケース", ""]
    L += [md_table(["URL", "日時（日本時間）", "理由"], kept_gone)] if kept_gone else ["- なし"]
    L += ["", "## 5. 404 への内部リンク", "",
          "- 親のランキング・同じカテゴリの条件別ページ・サイトマップは、同じビルドで作ったページにだけリンクする仕組み（`templates/category.html` の `subpages`、`build.py` の `siblings`）。**同じビルドの中では404へのリンクは出ない**。",
          "- 例外：記事・コラムの本文に、条件別ページへの**固定のリンクが3つ**ある。リンク先がその回のビルドで作られなかったときは、簡易ページ（移動）か404になる。",
          "  - `answers/hitori-osechi-erabikata.json` → `/osechi-for-one/under-8000/`",
          "  - `answers/jackery-ecoflow-dotchi.json` → `/portable-power/under-30000/`",
          "  - `columns/balmuda-range.json` → `/single-microwave/under-15000/`（検索に残す設定のページ）",
          "- 12/4 の実測：サイトマップの全ページのリンクを調べ、条件別ページへのリンク64件はすべて200。",
          "- GitHub Pages は最大10分ほどキャッシュするため、作り直しの直後は、古い親ページから消えたページへリンクしている時間が少しありうる（未確認）。", ""]
    L += ["## 6. 作り直しの失敗・商品数の変化との関係", "",
          "- 状態は、**公開に失敗したビルドでは変わらない**（前の版が表示され続ける）。公開の失敗（11/10・11/22・11/24・11/25）は、状態の変化の原因ではない。",
          "- 状態を決めるのは毎回の楽天APIの結果：①価格帯の商品が5件以上あるか ②元のランキングと8商品以上同じか ③取得に成功したか。",
          "- 作り直しは毎日の自動更新に加えて、main への push のたび（記事の公開・燃料ページの更新など）に行われるため、1日に何度も判定が変わる。", ""]
    (HERE / "url-state.md").write_text("\n".join(L), encoding="utf-8")
    print("書き出し：url-state-history.csv、url-state.md", len(rows), "行", "変化あり", always["変化あり"], "不一致", mismatch)


if __name__ == "__main__":
    main()
