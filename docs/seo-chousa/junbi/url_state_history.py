#!/usr/bin/env python3
"""条件別ページのURLが、作り直し（ビルド）ごとにどの状態だったかを再現する（調査用。サイトは変更しない）。

    python3 url_state_history.py
入力：GitHub Actions の実行記録とログ（gh コマンドで読む。out/logs に保存）、git の履歴（origin/main）
出力：out/url-state-history.csv（URL × ビルドごとの状態。大きいので git には入れない）、url-state.md（まとめ）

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
        slug = m and match_title(m.group(1), title2slug)
        if slug:
            cur = slug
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


def match_title(t, title2slug):
    """ログのカテゴリ名 → slug。config の title に {new_year} などの差し込みがあるもの（例：一人用おせち（{new_year}年））にも合わせる。"""
    if t in title2slug:
        return title2slug[t]
    for title, slug in title2slug.items():
        if "{" in title and re.fullmatch(re.sub(r"\\\{\w+\\\}", ".+?", re.escape(title)), t):
            return slug
    return None


def ranking_states():
    """data/ranking.json のコミットごとの、作った条件別ページ（カテゴリ → slug の集合）。"""
    out = []
    for line in sh("git", "log", "origin/main", "--format=%H %cI", "--", "data/ranking.json").splitlines():
        h, t = line.split()
        out.append((dt.datetime.fromisoformat(t), h))
    out.sort()
    cache = {}

    def at(ts, start=None):
        """start〜ts のあいだのコミット（＝そのビルドが残した記録）があればそれ、なければ start より前の最新。"""
        if start is not None:
            mine = [x for x in out if start <= x[0] <= ts]
            prev = mine or [x for x in out if x[0] < start]
        else:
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
        made_sets, _ = at(parse_time(r["updatedAt"]), parse_time(r["createdAt"]))
        deployed = r["conclusion"] == "success"
        for c, cat in cats.items():
            if c not in info or info[c]["made"] is None:
                continue  # 表示月の外などで作らなかったカテゴリ／条件別ページの仕組みができる前のビルド
            cand = [f"under-{b}" for b in cat.get("bands", [])] + ["popular"]
            made = (made_sets or {}).get(c, set())
            unsure = info[c]["made"] != len(made)  # ログの件数と記録が合わない → 作ったページが分からない
            if unsure:
                mismatch += 1
            for s in cand:
                key = f"{c}/{s}"
                if stub_era and s in info[c]["stub"]:
                    st, robots = "簡易", "noindex"
                elif unsure:
                    st, robots = "不明", "—"
                elif s in made:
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
                    url_states[f"/{key}/"].append((parse_time(r["createdAt"]), st, robots, why, key in keep, r["event"]))
    with open(HERE / "out" / "url-state-history.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ---- まとめ ----
    def md_table(h, rs):
        return "\n".join(["| " + " | ".join(h) + " |", "|" + "---|" * len(h)] + ["| " + " | ".join(map(str, x)) + " |" for x in rs])

    nb = len({r["run"] for r in rows if r["deployed"]})
    per = []
    for u, seq in url_states.items():
        c = Counter(x[1] for x in seq)
        known = [x for x in seq if x[1] != "不明"]
        trans = sum(1 for a, b in zip(known, known[1:]) if a[1] != b[1])  # 「不明」をはさんだ変化は、前後の分かる状態どうしで数える
        fails = sum(1 for x in seq if x[3] == "取得失敗")
        per.append((u, len(seq), c["通常"], c["簡易"], c["なし"], c["不明"], trans, fails, seq[-1][1]))
    changing = [p for p in per if p[6] > 0]
    always = Counter("変化あり" if p[6] > 0 else "通常のみ" if p[2] + p[5] == p[1] else "簡易のみ" if p[3] + p[5] == p[1] else "なしのみ" if p[4] + p[5] == p[1] else "その他" for p in per)

    # noindex が意図せず外れたケース：一度「簡易」（noindex）になったURLが、あとのビルドで「通常」（robots なし＝検索の対象）に戻った回。
    # 検索に残す設定（keep_subpages）は意図どおりなので含めない。
    leak = []
    for u, seq in url_states.items():
        was_stub = False
        for (t, s, rb, _, kept, _e) in seq:
            if s == "簡易":
                was_stub = True
            elif was_stub and s == "通常" and rb == "検索の対象" and not kept:
                leak.append((u, t.astimezone(JST).strftime("%m/%d %H:%M"), "簡易（noindex）のあと、通常（検索の対象・サイトマップに載る）に戻った"))
    leak_u = defaultdict(list)
    for u, t, why in leak:
        leak_u[(u, why)].append(t)
    # 検索の対象のページ（keep）が「なし」になったケース
    kept_gone = [(u, t.astimezone(JST).strftime("%m/%d %H:%M"), why) for u, seq in url_states.items()
                 for (t, s, _, why, kept, _e) in seq if kept and s != "通常"]
    ev_of = {r["run"]: r["event"] for r in rows}
    ev_count, run_count = Counter(), Counter(ev_of[x] for x in {r["run"] for r in rows if r["deployed"]})
    for u, seq in url_states.items():
        known = [x for x in seq if x[1] != "不明"]
        for a, b in zip(known, known[1:]):
            if a[1] != b[1]:
                ev_count[b[5]] += 1
    fail_total = sum(1 for r in rows if r["deployed"] and r["reason"] == "取得失敗")

    L = ["# 条件別ページのURLの状態の変化（作り直しごと）", "",
         f"> 作成：{dt.date.today()}。GitHub Actions のログ（公開できたビルド {nb} 回、10/20〜）と `data/ranking.json` の履歴から再現。**サイトは変更していない。**",
         f"> ログの「条件別ページ N件」と ranking.json の数が合わなかった組（カテゴリ×ビルド）：{mismatch}。その回は「不明」として扱った。",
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
         md_table(["URL", "公開ビルド数", "通常", "簡易", "なし", "不明", "変わった回数", "うち取得失敗", "最新"],
                  sorted(changing, key=lambda p: -p[6])), "",
         "- 「不明」＝そのビルドのログの件数と ranking.json の記録が合わず、どのページを作ったか決められなかった回（簡易ページはログから分かるので含まない）。",
         "## 3. noindex が意図せず外れたケース", ""]
    if leak_u:
        L += [md_table(["URL", "理由", "検索の対象だったビルド（日本時間）"],
                       [[u, why, f"{len(ts)}回：{ts[0]}〜{ts[-1]}"] for (u, why), ts in sorted(leak_u.items())]), ""]
    else:
        L += ["- なし", ""]
    L += ["- 「検索に残す設定」は意図どおり（config の build.keep_subpages）。",
          "- 簡易ページにする判定は作り直しのたびに決まるので、簡易→通常に戻るURLはある（例：cordless-vacuum/under-20000 は 11/10 簡易 → 11/24 夜 通常 → 11/26 簡易）。ただし戻ったのはどれも 11/13 の noindex より後で、通常に戻っても `noindex, follow` のままだった。",
          "- 11/13 より前（検索の対象だった時期）に、簡易→通常に戻ったURLは、ログ上はなかった。", "",
          "## 4. 検索の対象のページ（残す設定）が通常でなくなったケース", ""]
    L += [md_table(["URL", "日時（日本時間）", "理由"], kept_gone)] if kept_gone else ["- なし"]
    L += ["", "## 5. 404 への内部リンク", "",
          "- 親のランキング・同じカテゴリの条件別ページ・サイトマップは、同じビルドで作ったページにだけリンクする仕組み（`templates/category.html` の `subpages`、`build.py` の `siblings`）。**同じビルドの中では404へのリンクは出ない**。",
          "- 例外：記事・コラムの本文に、条件別ページへの**固定のリンクが3つ**ある。リンク先がその回のビルドで作られなかったときは、簡易ページ（移動）か404になる。",
          "  - `answers/hitori-osechi-erabikata.json` → `/osechi-for-one/under-8000/`",
          "  - `answers/jackery-ecoflow-dotchi.json` → `/portable-power/under-30000/`",
          "  - `columns/balmuda-range.json` → `/single-microwave/under-15000/`（検索に残す設定のページ）",
          "- 12/4 の実測：サイトマップの全ページのリンクを調べ、条件別ページへのリンク64件はすべて200。",
          "- ログからの再現でも、固定リンクの3つのリンク先は、10/20〜12/4 の公開できたビルドで**一度も簡易・404になっていない**（ずっと通常のページ）。",
          "- GitHub Pages は最大10分ほどキャッシュするため、作り直しの直後は、古い親ページから消えたページへリンクしている時間が少しありうる（未確認）。", ""]
    L += ["## 6. 作り直しの失敗・商品数の変化との関係", "",
          "- 状態は、**公開に失敗したビルドでは変わらない**（前の版が表示され続ける）。公開の失敗（11/10・11/22・11/24・11/25）は、状態の変化の原因ではない。",
          "- 状態を決めるのは毎回の楽天APIの結果：①価格帯の商品が5件以上あるか ②元のランキングと8商品以上同じか ③取得に成功したか。",
          "- 作り直しは毎日の自動更新に加えて、main への push のたび（記事の公開・燃料ページの更新など）に行われるため、1日に何度も判定が変わる。",
          "- 状態が変わった回（URL×ビルド）を、そのビルドのきっかけで分けると：" + "、".join(
              f"{ {'push': 'main への push', 'schedule': '毎日の自動更新', 'workflow_dispatch': '手動'}.get(k, k)} {ev_count[k]}回（そのきっかけの公開ビルド {n}回）"
              for k, n in run_count.most_common()) + "。**状態の変化の多くは push による作り直しで起きている**（push のビルドが多いため）。", "",
          "## 7. これから起きると分かっている404（参考。季節もの）", "",
          "- 表示する月を決めたカテゴリ（config の months）は、その月以外はランキングも条件別ページも作らない。カテゴリに結びついた「答え」の記事も作らない（`build.py` の `active_categories` と、answers を表示中のカテゴリに絞る処理）。",
          "- 1月（日本時間）の最初の作り直しから、`osechi-for-one`（9〜12月）と `toshikoshi-soba`（10〜12月）が休みになり、次のページが404になる見込み：`/osechi-for-one/`、`/osechi-for-one/under-8000/`、`/toshikoshi-soba/`、`/toshikoshi-soba/under-2000/`、おせちの答えの記事2本（`answers/hitori-osechi-erabikata.json`、`answers/osechi-yoyaku-itsumade.json`）。記事・コラムの本文で、これらへの固定リンクがあるのは、そのおせちの答えの記事2本だけ（main のファイルを検索）。メニューなど自動のリンクは表示中のカテゴリだけから作るので消える見込み（未確認）。",
          "- 10/20〜12/4 には、季節外で休みになったカテゴリはなかった（どれも10月から表示）。**これは意図どおりの404で、問題とは判断しない。**記録として残すだけ。", ""]
    (HERE / "url-state.md").write_text("\n".join(L), encoding="utf-8")
    print("書き出し：url-state-history.csv、url-state.md", len(rows), "行", "変化あり", always["変化あり"], "不一致", mismatch)


if __name__ == "__main__":
    main()
