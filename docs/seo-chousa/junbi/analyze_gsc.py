#!/usr/bin/env python3
"""Search Console のエクスポート（zip / CSV）を読み込んで、表示回数の減少を比べるスクリプト。

使い方：
    python3 analyze_gsc.py --in <受け取ったファイルを入れたフォルダ> --out <レポートの保存先.md>
        [--exclude-after 2026-12-03]   # この日より後を「確定前」として外す
        [--snapshot url-jotai-2026-12-04.csv]  # 現在のURLの状態（種類分けの確認に使う）

- 標準ライブラリだけで動く（追加のインストール不要）。
- サイトのコード（autosite/）は読み込まない・変更しない。
- 受け取ったデータとレポートは公開リポジトリに入れない（このフォルダの .gitignore で data/ と out/ を除外）。
- 原因の判定はしない。数字を並べるだけ。判定は人が report-template.md に書く。
"""
import argparse, csv, io, re, sys, zipfile, datetime as dt
from collections import defaultdict
from pathlib import Path

NEW = "https://hitorigurashi-kaden.net"
OLD = "https://rmoj839o-cpu.github.io/affiliate-site"

# ---------- 読み込み ----------

KIND_BY_HEADER = [
    ("query", ["上位のクエリ", "クエリ", "top queries", "query"]),
    ("page", ["上位のページ", "ページ", "top pages", "page"]),
    ("country", ["国", "country", "countries"]),
    ("device", ["デバイス", "device", "devices"]),
    ("appearance", ["検索での見え方", "search appearance"]),
    ("date", ["日付", "date", "dates"]),
    ("filter", ["フィルタ", "filter", "filters"]),
]
METRICS = [("clicks", ["クリック", "click"]), ("impressions", ["表示回数", "impression"]),
           ("ctr", ["ctr"]), ("position", ["掲載順位", "position"])]
DATE_PATTERNS = [
    re.compile(r"(20\d\d)[/\-.年](\d{1,2})[/\-.月](\d{1,2})"),   # 2026/11/25, 2026-11-25, 2026年11月25
    re.compile(r"(\d{1,2})/(\d{1,2})/(\d{2,4})"),                  # 11/25/26（米国式）
]


def read_csv_text(raw: bytes):
    for enc in ("utf-8-sig", "utf-16", "cp932"):
        try:
            return list(csv.reader(io.StringIO(raw.decode(enc))))
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError("文字コードが読めない")


def iter_sources(folder: Path):
    """フォルダの中の zip と csv を（出どころ, ファイル名, 行）で返す。"""
    for p in sorted(folder.rglob("*")):
        if p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if n.lower().endswith(".csv"):
                        yield p.name, n, read_csv_text(z.read(n))
        elif p.suffix.lower() == ".csv":
            yield p.parent.name if p.parent != folder else p.stem, p.name, read_csv_text(p.read_bytes())


def kind_of(header0: str, filename: str):
    h = header0.strip().lower()
    for kind, names in KIND_BY_HEADER:
        if h in [n.lower() for n in names]:
            return kind
    f = filename.lower()
    if any(k in f for k in ("chart", "グラフ")):
        return "index_chart"
    if any(k in f for k in ("critical", "重大", "issue", "問題", "metadata", "メタデータ", "table", "表")):
        return "index_table"
    return "unknown"


def parse_date(s):
    s = s.strip()
    for i, pat in enumerate(DATE_PATTERNS):
        m = pat.search(s)
        if m:
            a, b, c = (int(x) for x in m.groups())
            try:
                if i == 0:
                    return dt.date(a, b, c)
                return dt.date(c + 2000 if c < 100 else c, a, b)
            except ValueError:
                return None
    return None


def num(s):
    s = (s or "").strip().replace(",", "").replace("%", "")
    if s in ("", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def split_columns(header):
    """指標の列を（期間のラベル, 指標）に分ける。比較のエクスポートは期間が2つある。"""
    cols = {}
    for idx, h in enumerate(header[1:], start=1):
        hl = h.lower()
        metric = next((m for m, keys in METRICS if any(k in hl for k in keys)), None)
        if not metric:
            continue
        label = h
        for _, keys in METRICS:
            for k in keys:
                label = re.sub(re.escape(k) + r"[^\s]*", "", label, flags=re.I)
        label = label.strip(" :：-_")
        cols[idx] = (label, metric)
    return cols


class Table:
    def __init__(self, source, filename, rows):
        self.source, self.filename = source, filename
        self.header = rows[0] if rows else []
        self.kind = kind_of(self.header[0] if self.header else "", filename)
        self.cols = split_columns(self.header)
        self.labels = []
        for lab, _ in self.cols.values():
            if lab not in self.labels:
                self.labels.append(lab)
        self.rows = [r for r in rows[1:] if r and any(x.strip() for x in r)]

    def data(self):
        """{期間ラベル: {キー: {指標: 値}}}"""
        out = defaultdict(dict)
        for r in self.rows:
            key = r[0].strip()
            for idx, (lab, metric) in self.cols.items():
                if idx < len(r):
                    out[lab].setdefault(key, {})[metric] = num(r[idx])
        return out


def period_order(labels):
    """期間ラベルを古い順に並べる。日付が読めなければ、列の順番のまま（注意を出す）。"""
    dated = [(parse_date(l), l) for l in labels]
    if all(d for d, _ in dated) and len(labels) > 1:
        return [l for _, l in sorted(dated)], True
    return list(labels), False


# ---------- 種類分け ----------

def page_type(url):
    old = url.startswith(OLD) or "github.io" in url
    path = url.replace(NEW, "").replace(OLD, "")
    path = re.sub(r"[?#].*$", "", path) or "/"
    if not path.endswith("/") and "." not in path.split("/")[-1]:
        path += "/"
    if path in ("/", "/index.html"):
        t = "トップ"
    elif re.search(r"/(under-\d+|popular)/$", path):
        t = "条件別"
    elif re.fullmatch(r"/guide/(touyu|gasoline)-kakaku/", path):
        t = "燃料価格"
    elif path == "/guide/denkidai-keisan/":
        t = "ツール"
    elif path.startswith("/guide/"):
        t = "記事"
    elif path.startswith("/column/"):
        t = "体験コラム"
    elif re.fullmatch(r"/[a-z0-9-]+/", path) and path not in ("/matome/", "/about/", "/notrack/"):
        t = "ランキング"
    else:
        t = "その他"
    return ("旧URL:" if old else "") + t, path


# 条件別ページのうち、検索に残している（noindex にしていない）もの。config.toml の build.keep_subpages（2026-12-04 時点）
KEPT_SUBPAGES = {"/single-microwave/under-15000/", "/desk-panel-heater/under-5000/", "/hair-dryer/under-5000/"}

def norm_url(u):
    """同じページの書き方の違い（http/https、www、index.html、末尾の / のあるなし）をそろえる。旧URLは旧URLのまま。"""
    u = u.strip()
    u = re.sub(r"^http://", "https://", u)
    u = u.replace("https://www.hitorigurashi-kaden.net", NEW)
    u = re.sub(r"[?#].*$", "", u)
    u = re.sub(r"/index\.html$", "/", u)
    if not u.endswith("/") and "." not in u.rsplit("/", 1)[-1]:
        u += "/"
    return u


def merge_variants(data, warnings):
    """書き方だけ違う同じページを1つにまとめる（表示回数・クリックは足し、順位は表示回数で重みづけ）。二重に数えないため。"""
    out, merged = {}, 0
    for lab, rows in data.items():
        acc = {}
        for k, v in rows.items():
            nk = norm_url(k)
            if nk in acc:
                merged += 1
                a = acc[nk]
                ia, ib = a.get("impressions") or 0, v.get("impressions") or 0
                pos = [(ia, a.get("position")), (ib, v.get("position"))]
                w = sum(i for i, p in pos if p is not None)
                a["position"] = sum(i * p for i, p in pos if p is not None) / w if w else None
                a["impressions"] = ia + ib
                a["clicks"] = (a.get("clicks") or 0) + (v.get("clicks") or 0)
            else:
                acc[nk] = dict(v)
        out[lab] = acc
    if merged:
        warnings.append(f"書き方だけ違う同じページを {merged} 件まとめた（http/www/index.html/末尾の / ）。")
    return out


TYPE_ORDER = ["ランキング", "条件別", "記事", "体験コラム", "燃料価格", "ツール", "トップ", "その他"]


# ---------- 集計 ----------

def agg(items):
    """[(表示回数, 掲載順位, クリック)] → 合計と、表示回数で重みをつけた平均掲載順位。"""
    imp = sum(i or 0 for i, _, _ in items)
    clk = sum(c or 0 for _, _, c in items)
    w = sum((i or 0) * p for i, p, _ in items if p is not None)
    return imp, clk, (w / imp if imp else None)


def f0(x):
    return "—" if x is None else f"{x:,.0f}"


def f1(x):
    return "—" if x is None else f"{x:.1f}"


def pct(a, b):
    if not a:
        return "—"
    return f"{(b - a) / a * 100:+.0f}%"


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exclude-after", default=None, help="この日より後の日別データを外す（確定前の日）")
    ap.add_argument("--snapshot", default=None)
    ap.add_argument("--groups", default=None, help="url-groups.csv（G1〜G4 の分類）")
    a = ap.parse_args()
    cutoff = dt.date.fromisoformat(a.exclude_after) if a.exclude_after else None
    kept = set(KEPT_SUBPAGES)
    if a.snapshot:  # 現在の状態の記録があれば、そちらの noindex を使う
        with open(a.snapshot, encoding="utf-8-sig") as fh:
            snap = list(csv.DictReader(fh))
        kept = {r["path"] for r in snap if r["type"] == "条件別" and r["noindex"] == "False" and r["status"] == "200"}
    groups = {}
    if a.groups:
        with open(a.groups, encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                groups[r["url"]] = r

    def group_of(path):
        """G1〜G4 の群。表に無い条件別ページは G4 とみなす（注意書きを出す）。"""
        r = groups.get(path)
        if r:
            g = r["group"]
            return (g + ("（親G2）" if r["parent_group"] == "G2" else "（親G3）")) if g.startswith("G4") else g
        if re.search(r"/(under-\d+|popular)/$", path):
            return "G4?（表に無い条件別）"
        return None

    tables = [Table(s, f, r) for s, f, r in iter_sources(Path(a.inp))]
    L = ["# Search Console データの集計（自動）", "",
         f"> 作成：{dt.datetime.now():%Y-%m-%d %H:%M}。**数字を並べただけで、原因の判定はしていない。**",
         "> 日付は米国太平洋時間。" + (f"{cutoff} より後の日は確定前として外した。" if cutoff else "確定前の日の除外：指定なし。"), ""]

    # 読み込んだファイル
    L += ["## 0. 読み込んだファイル", ""]
    L.append(md_table(["出どころ", "ファイル", "種類", "行数", "期間ラベル"],
                      [[t.source, t.filename, t.kind, len(t.rows), " / ".join(t.labels) or "—"] for t in tables]))
    filters = [t for t in tables if t.kind == "filter"]
    for t in filters:
        L += ["", f"**{t.source} の絞り込み条件**：" + "；".join(": ".join(c for c in r if c) for r in t.rows)]
    L.append("")

    # エクスポートごとにまとめる
    by_src = defaultdict(dict)
    for t in tables:
        by_src[t.source][t.kind] = t

    def is_compare(src):
        d = by_src[src].get("date") or by_src[src].get("page") or by_src[src].get("query")
        return bool(d and len(d.labels) >= 2)

    def has_page_filter(src):
        f = by_src[src].get("filter")
        return bool(f and any(re.search(r"ページ|page", " ".join(r), re.I) for r in f.rows))

    compare_srcs = [s for s in by_src if is_compare(s)]
    daily_srcs = [s for s in by_src if not is_compare(s) and "date" in by_src[s]]

    warnings = []
    for t in tables:
        if t.kind in ("query", "page") and len(t.rows) >= 1000:
            warnings.append(f"{t.source}/{t.filename} は {len(t.rows)} 行。**1,000行の上限で切れている可能性**がある。")

    # ---------- 1. 期間の比較 ----------
    L += ["## 1. 期間の比較（ファイル①）", ""]
    if not compare_srcs:
        L += ["（比較のエクスポートが見つからない）", ""]
    for src in compare_srcs:
        T = by_src[src]
        base = T.get("date") or T.get("page")
        labels, ok = period_order(base.labels)
        if not ok:
            warnings.append(f"{src}：期間ラベルから日付が読めず、列の順番で古い・新しいを決めた。**要確認**：{labels}")
        A, B = labels[0], labels[-1]
        L += [f"- 期間A（前）＝`{A}`、期間B（後）＝`{B}`", ""]

        # 1-1 合計の突き合わせ（匿名化・行数上限の影響）
        rows = []
        for kind, name in (("date", "日付の表（＝グラフの合計に近い）"), ("page", "ページ別の行の合計"),
                           ("query", "検索語句別の行の合計"), ("country", "国別の合計"), ("device", "デバイス別の合計")):
            t = T.get(kind)
            if not t:
                continue
            d = t.data()
            sA = sum((v.get("impressions") or 0) for v in d.get(A, {}).values())
            sB = sum((v.get("impressions") or 0) for v in d.get(B, {}).values())
            rows.append([name, f0(sA), f0(sB), pct(sA, sB)])
        L += ["### 1-1. 合計の突き合わせ", "",
              md_table(["集計", "期間A 表示", "期間B 表示", "増減"], rows), "",
              "- 検索語句別の合計がほかより少ない分は、**匿名化された検索語句**（表には出ないがグラフの合計には入る）と考えられる。",
              "- ページ別の合計は**ページ単位**で数えるため、サイト全体の合計と一致しないことがある。",
              "- 全体の増減は「日付の表」を正とし、内訳は割合で比べる。", ""]

        # 1-2 ページの種類別
        page = T.get("page")
        if page:
            d = merge_variants(page.data(), warnings)
            keys = set(d.get(A, {})) | set(d.get(B, {}))
            bytype = defaultdict(lambda: {"A": [], "B": [], "n": 0})
            perpage = []
            for k in keys:
                tp, path = page_type(k)
                va, vb = d.get(A, {}).get(k, {}), d.get(B, {}).get(k, {})
                bytype[tp]["A"].append((va.get("impressions"), va.get("position"), va.get("clicks")))
                bytype[tp]["B"].append((vb.get("impressions"), vb.get("position"), vb.get("clicks")))
                bytype[tp]["n"] += 1
                perpage.append((tp, path, va, vb))
            totA = sum(agg(v["A"])[0] for v in bytype.values())
            rows = []
            for tp in sorted(bytype, key=lambda x: (x.startswith("旧URL"), TYPE_ORDER.index(x.replace("旧URL:", "")) if x.replace("旧URL:", "") in TYPE_ORDER else 99)):
                ia, ca, pa = agg(bytype[tp]["A"])
                ib, cb, pb = agg(bytype[tp]["B"])
                rows.append([tp, bytype[tp]["n"], f0(ia), f"{ia / totA * 100:.0f}%" if totA else "—", f0(ib), pct(ia, ib), f1(pa), f1(pb), f0(ca), f0(cb)])
            L += ["### 1-2. ページの種類別", "",
                  md_table(["種類", "ページ数", "A 表示", "A の割合", "B 表示", "増減", "A 平均順位", "B 平均順位", "A クリック", "B クリック"], rows), "",
                  "- 平均順位は、ページごとの順位を表示回数で重みづけした平均（Search Console の全体の平均順位とは計算が違う）。",
                  "- 「条件別」の A の割合が、11/10・11/13 に検索から外した条件別ページの寄与の目安。", ""]

            # 1-2b 群ごと（G1〜G4）
            if groups:
                gb = defaultdict(lambda: {"A": [], "B": [], "n": 0, "nA": 0})
                for tp, path, va, vb in perpage:
                    g = group_of(path)
                    if not g:
                        continue
                    gb[g]["A"].append((va.get("impressions"), va.get("position"), va.get("clicks")))
                    gb[g]["B"].append((vb.get("impressions"), vb.get("position"), vb.get("clicks")))
                    gb[g]["n"] += 1
                    gb[g]["nA"] += 1 if va.get("impressions") else 0
                allA = sum(agg(v["A"])[0] for v in bytype.values())
                allB = sum(agg(v["B"])[0] for v in bytype.values())
                rows = []
                for g in sorted(gb):
                    ia, _, pa = agg(gb[g]["A"])
                    ib, _, pb = agg(gb[g]["B"])
                    share = (ia - ib) / (allA - allB) * 100 if allA != allB else None
                    rows.append([g, gb[g]["n"], gb[g]["nA"], f0(ia), f"{ia / allA * 100:.0f}%" if allA else "—", f0(ib), pct(ia, ib),
                                 f1(pa), f1(pb), "—" if share is None else f"{share:.0f}%"])
                L += ["### 1-2b. 群ごと（G1：11/10 noindex、G2：以前からの21カテゴリ、G3-A／G3-B：10/28〜11/9追加の29カテゴリのうちガイドあり19／なし10、G4：11/13 noindex）", "",
                      md_table(["群", "データに出たURL", "うちAに表示", "A 表示", "A の割合", "B 表示", "増減", "A 平均順位", "B 平均順位", "全体の減少のうち"], rows), "",
                      "- 「全体の減少のうち」＝その群の減少（A−B）÷ ページ別の合計の減少（A−B）。ページ単位の数字なので**目安**。",
                      "- 期間A（11/1〜11/9）は、G1・G4 の noindex より前。期間Bは後。変更の前後をくわしく見るには日別（第2便）を使う。",
                      "- G4（親G2）／G4（親G3-A）／G4（親G3-B）は、親のランキングの群。",
                      "- **各URLはどれか1つの群にだけ入る**（G1 と G4 は別のURL。書き方の違いはまとめ済み）。③（条件別ページ全部）と群ごとの数字は足さない。",
                      "- G1 の簡易ページは canonical が元のランキングを指すため、期間Bでは**表示が元のランキングのURLにまとめられている可能性**がある（Google の判断しだい）。",
                      "- G3-B は11/1〜11/8 公開で、期間A（11/1〜11/9）に検索に出られた日数が G2・G3-A より短い。下の「公開日と表示日数」も見る。",
                      "- **ガイドの有無で差があっても、公開日・季節・内部リンクなども違うので、因果関係とは扱わない**（[category-attributes.md](category-attributes.md)）。", ""]
                # 1-2c noindex 対象（G1・G4）と、検索の対象に残したページを分ける（最優先の確認 2・3）
                def side(path):
                    g = group_of(path)
                    if g and (g.startswith("G1") or g.startswith("G4")):
                        return "noindex", "G1" if g.startswith("G1") else "G4（11/13 noindex。G4後・表に無い条件別を含む）"
                    return "残した", g or "群なし（トップ・記事・コラム・燃料・ツールなど）"
                sb = defaultdict(lambda: {"A": [], "B": [], "n": 0, "up": 0, "down": 0})
                for tp, path, va, vb in perpage:
                    for key in (side(path), (side(path)[0], "小計")):
                        x = sb[key]
                        x["A"].append((va.get("impressions"), va.get("position"), va.get("clicks")))
                        x["B"].append((vb.get("impressions"), vb.get("position"), vb.get("clicks")))
                        x["n"] += 1
                        da, db = va.get("impressions") or 0, vb.get("impressions") or 0
                        x["up"] += db > da
                        x["down"] += db < da
                order = {"noindex": ["G1", "G4（11/13 noindex。G4後・表に無い条件別を含む）", "小計"],
                         "残した": ["G2", "G3-A", "G3-B", "残し", "群なし（トップ・記事・コラム・燃料・ツールなど）", "小計"]}
                rows2 = []
                for s_, names in order.items():
                    for name in names:
                        if (s_, name) not in sb:
                            continue
                        x = sb[(s_, name)]
                        ia, _, qa = agg(x["A"])
                        ib, _, qb = agg(x["B"])
                        share = (ia - ib) / (allA - allB) * 100 if allA != allB else None
                        label = ("**noindex 対象 小計**" if s_ == "noindex" else "**検索の対象に残したページ 小計**") if name == "小計" else name
                        rows2.append([label, x["n"], f0(ia), f0(ib), pct(ia, ib), "—" if share is None else f"{share:.0f}%",
                                      f1(qa), f1(qb), f"{x['down']}／{x['up']}"])
                rows2.append(["**合計（ページ別）**", len(perpage), f0(allA), f0(allB), pct(allA, allB), "100%" if allA != allB else "—", "", "", ""])
                L += ["### 1-2c. noindex 対象のページ と 検索の対象に残したページ（分けて見る）", "",
                      md_table(["区分", "データに出たURL", "A 表示", "B 表示", "増減", "全体の減少のうち", "A 平均順位", "B 平均順位", "減ったURL／増えたURL"], rows2), "",
                      "- **noindex 対象**＝G1（11/10 簡易ページ）と G4（11/13 noindex の条件別）。検索に残している3ページ（残し）は含まない。",
                      "- 「全体の減少のうち」は、noindex 対象の減少が、ページ別の合計の減少のどれだけに当たるかの**目安**。noindex が原因だとは断定しない（同じ時期にコアアップデートがあった）。",
                      "- 検索の対象に残したページも減っているなら、noindex だけでは説明できない部分がある。平均順位の変化も合わせて見る。",
                      "- G1 の簡易ページは canonical が元のランキングを指すため、表示がランキング側（残した側）に移っている可能性がある。",
                      "- ページ別の合計は、匿名化された検索語句の分も含むが、グラフの合計とは一致しないことがある（1-1 を見る）。", ""]
                # 公開日と、期間Aに表示があった日数（日別×ページのデータがないので、期間Aの表示回数を公開後の日数で割った目安）
                if groups:
                    cr = []
                    for g in ("G2", "G3-A", "G3-B"):
                        cats = [r for r in groups.values() if r["kind"] == "ランキング" and r["group"] == g]
                        live = []
                        for r in cats:
                            add = dt.date.fromisoformat(r["category_added"])
                            live.append(max(0, (dt.date(2026, 11, 9) - max(add, dt.date(2026, 11, 1))).days + 1))
                        ia = sum((d.get(A, {}).get(NEW + r["url"], {}).get("impressions") or 0) for r in cats)
                        cr.append([g, len(cats), min(r["category_added"] for r in cats)[5:] + "〜" + max(r["category_added"] for r in cats)[5:],
                                   sum(live), f0(ia), f1(ia / sum(live)) if sum(live) else "—"])
                    L += ["**公開日と、期間Aに検索に出られた日数（ランキング本体だけ）**", "",
                          md_table(["群", "カテゴリ数", "公開日", "期間A中に公開していた日数の合計", "A 表示", "公開1日・1カテゴリあたりの表示"], cr), "",
                          "- 公開してすぐに検索に出るとは限らないため、目安。", ""]
                if any(g.startswith("G4?") for g in gb):
                    warnings.append("url-groups.csv に無い条件別ページがデータにある（G4? として数えた）。")

            # 1-3 減ったページ
            def loss(x):
                return (x[2].get("impressions") or 0) - (x[3].get("impressions") or 0)
            top = sorted(perpage, key=loss, reverse=True)[:30]
            L += ["### 1-3. 表示回数が大きく減ったページ（上位30）", "",
                  md_table(["種類", "ページ", "A 表示", "B 表示", "増減", "A 順位", "B 順位"],
                           [[tp, f"`{p}`", f0(va.get("impressions")), f0(vb.get("impressions")),
                             pct(va.get("impressions"), vb.get("impressions") or 0), f1(va.get("position")), f1(vb.get("position"))]
                            for tp, p, va, vb in top]), ""]

            # 代表5ページの候補
            def cand(tp_name, key, n, reverse=True, cond=lambda va, vb: True):
                c = [x for x in perpage if x[0] == tp_name and (x[2].get("impressions") or 0) > 0 and cond(x[2], x[3])]
                return sorted(c, key=key, reverse=reverse)[:n]

            def drop(x):
                pa, pb = x[2].get("position"), x[3].get("position")
                return ((pb if pb is not None else 100) - (pa or 0)) * (x[2].get("impressions") or 0)

            def stable(x):
                pa, pb = x[2].get("position"), x[3].get("position")
                if pa is None or pb is None:
                    return 999
                return abs(pb - pa)

            groups = [
                ("大きく順位を落としたランキング（2件）", cand("ランキング", drop, 5)),
                ("比較的安定している記事（1件）", cand("記事", stable, 5, reverse=False, cond=lambda va, vb: (vb.get("impressions") or 0) > 0)),
                ("灯油・ガソリン価格（1件）", cand("燃料価格", lambda x: x[2].get("impressions") or 0, 2)),
                ("noindex にした条件別ページ（1件）",
                 [x for x in cand("条件別", lambda x: x[2].get("impressions") or 0, 100) if x[1] not in kept][:5]),
            ]
            L += ["### 1-4. 代表5ページの候補（機械的に並べただけ。最終的な選定は人が行う）", ""]
            for name, c in groups:
                L.append(f"**{name}**")
                if not c:
                    L += ["", "- 当てはまるページがない（期間Aに表示がない）。無理に選ばない。", ""]
                    continue
                L += ["", md_table(["ページ", "A 表示", "B 表示", "A 順位", "B 順位"],
                                   [[f"`{p}`", f0(va.get("impressions")), f0(vb.get("impressions")), f1(va.get("position")), f1(vb.get("position"))]
                                    for _, p, va, vb in c]), ""]

        # 1-5 検索語句
        q = T.get("query")
        if q:
            d = q.data()
            keys = set(d.get(A, {})) | set(d.get(B, {}))
            rows = []
            for k in keys:
                va, vb = d.get(A, {}).get(k, {}), d.get(B, {}).get(k, {})
                rows.append((k, va, vb, (va.get("impressions") or 0) - (vb.get("impressions") or 0)))
            lost = sorted(rows, key=lambda x: x[3], reverse=True)[:30]
            gained = sorted(rows, key=lambda x: x[3])[:10]
            both = [r for r in rows if r[1].get("position") is not None and r[2].get("position") is not None]
            L += ["### 1-5. 検索語句", "",
                  f"- 期間Aに表示のあった語句：{sum(1 for r in rows if r[1].get('impressions'))}、期間B：{sum(1 for r in rows if r[2].get('impressions'))}、両方に表示：{len(both)}",
                  "", "**表示回数が大きく減った語句（上位30）**", "",
                  md_table(["語句", "A 表示", "B 表示", "A 順位", "B 順位"],
                           [[k, f0(va.get("impressions")), f0(vb.get("impressions")), f1(va.get("position")), f1(vb.get("position"))] for k, va, vb, _ in lost]),
                  "", "**増えた語句（上位10）**", "",
                  md_table(["語句", "A 表示", "B 表示", "A 順位", "B 順位"],
                           [[k, f0(va.get("impressions")), f0(vb.get("impressions")), f1(va.get("position")), f1(vb.get("position"))] for k, va, vb, _ in gained if _ < 0]),
                  "",
                  "- **順位が変わらず表示だけ減った語句が多い → 季節・需要の変化の可能性。順位が大きく下がった語句が多い → 評価の変化の可能性。**",
                  "- 両方に表示のある語句の順位の変化（中央値）：" + (f1(sorted(r[2]['position'] - r[1]['position'] for r in both)[len(both) // 2]) if both else "—"),
                  "- 検索語句×ページは、この表から語句を選んで画面の絞り込み（方法A）で確認する。", ""]

        # 1-6 国・デバイス・見え方
        for kind, name in (("country", "国"), ("device", "デバイス"), ("appearance", "検索での見え方")):
            t = T.get(kind)
            if not t:
                continue
            d = t.data()
            keys = sorted(set(d.get(A, {})) | set(d.get(B, {})), key=lambda k: -(d.get(A, {}).get(k, {}).get("impressions") or 0))[:10]
            L += [f"### 1-6. {name}別", "",
                  md_table([name, "A 表示", "B 表示", "増減", "A 順位", "B 順位"],
                           [[k, f0(d.get(A, {}).get(k, {}).get("impressions")), f0(d.get(B, {}).get(k, {}).get("impressions")),
                             pct(d.get(A, {}).get(k, {}).get("impressions"), d.get(B, {}).get(k, {}).get("impressions") or 0),
                             f1(d.get(A, {}).get(k, {}).get("position")), f1(d.get(B, {}).get(k, {}).get("position"))] for k in keys]), ""]

    # ---------- 2. 日別 ----------
    MARK = {dt.date(2026, 10, 23): "独自ドメインへ移転", dt.date(2026, 11, 9): "条件別7ページを noindex に（日本時間11/10 8:56）",
            dt.date(2026, 11, 10): "11月コアアップデート開始（太平洋時間10:06）",
            dt.date(2026, 11, 12): "条件別ページを全部 noindex に（日本時間11/13 13:10）", dt.date(2026, 11, 24): "コアアップデート終了（太平洋時間6:03）",
            dt.date(2026, 11, 28): "条件別2ページを検索に戻す（日本時間11/29 16:45）"}
    L += ["## 2. 日別の推移（ファイル②・③）", ""]
    series = {}
    for src in daily_srcs:
        t = by_src[src]["date"]
        d = t.data()
        lab = t.labels[0] if t.labels else ""
        s = {}
        for k, v in d.get(lab, {}).items():
            day = parse_date(k)
            if day and (not cutoff or day <= cutoff):
                s[day] = v
        ftxt = " ".join(" ".join(r) for r in by_src[src]["filter"].rows) if "filter" in by_src[src] else ""
        if "kiru-moufu/under-5000" in ftxt:
            name = "G1（第2便）"
        elif "bousai-radio" in ftxt:
            name = "G3（第2便）"
        elif "camp-wood-stove" in ftxt:
            name = "G2（第2便）"
        elif "single-microwave/under-15000" in ftxt and "hair-dryer" in ftxt:
            name = "残した3ページ（第2便）"
        else:
            name = "条件別ページだけ（③）" if has_page_filter(src) else "サイト全体（②）"
        if name in series:
            name += f"（{src}）"
        series[name] = s
    if not series:
        L += ["（日別のエクスポートが見つからない）", ""]
    else:
        days = sorted(set().union(*[set(s) for s in series.values()]))
        names = list(series)
        total_name = next((n for n in names if n.startswith("サイト全体")), None)
        sub_name = next((n for n in names if n.startswith("条件別")), None)
        hdr = ["日付（太平洋時間）"] + [f"{n} 表示" for n in names] + [f"{n} 順位" for n in names]
        if total_name and sub_name:
            hdr.append("条件別の割合")
        hdr.append("出来事")
        rows = []
        for day in days:
            r = [day.strftime("%m/%d") + ("　◀" if dt.date(2026, 11, 8) <= day <= dt.date(2026, 11, 15) else "")]
            r += [f0(series[n].get(day, {}).get("impressions")) for n in names]
            r += [f1(series[n].get(day, {}).get("position")) for n in names]
            if total_name and sub_name:
                ti = series[total_name].get(day, {}).get("impressions") or 0
                si = series[sub_name].get(day, {}).get("impressions") or 0
                r.append(f"{si / ti * 100:.0f}%" if ti else "—")
            r.append(MARK.get(day, ""))
            rows.append(r)
        L += ["◀ は 11/8〜11/15（詳しく見る期間）。出来事の日付は太平洋時間に直したもの。", "", md_table(hdr, rows), "",
              "- 条件別の割合は、ページで絞り込んだ数字（ページ単位）÷全体（サイト単位）なので**目安**。", ""]
        # 変更の前後（日別の各系列）
        wins = [("11/3〜11/9（変更前）", dt.date(2026, 11, 3), dt.date(2026, 11, 9)),
                ("11/10〜11/12（G1後・G4前）", dt.date(2026, 11, 10), dt.date(2026, 11, 12)),
                ("11/13〜11/19（G4後）", dt.date(2026, 11, 13), dt.date(2026, 11, 19)),
                ("11/25〜（アップデート後）", dt.date(2026, 11, 25), dt.date(2030, 1, 1))]

        def wmean(s, d0, d1, m):
            v = [s[d].get(m) for d in s if d0 <= d <= d1 and s[d].get(m) is not None]
            return sum(v) / len(v) if v else None
        L += ["**変更の前後（1日あたりの平均。日付は太平洋時間）**", "",
              md_table(["系列"] + [w[0] + " 表示" for w in wins] + [w[0] + " 順位" for w in wins],
                       [[n] + [f1(wmean(series[n], x, y, "impressions")) for _, x, y in wins] +
                        [f1(wmean(series[n], x, y, "position")) for _, x, y in wins] for n in names]), "",
              "- G1 の変更は太平洋時間 11/9 15:56、G4 の変更は 11/12 20:10。コアアップデートは 11/10 10:06〜11/24 6:03。**G1 の変更とアップデート開始は1日違いなので、日別だけでは分けにくい**。", ""]
        if total_name:
            s = series[total_name]

            def avg(d0, d1):
                v = [s[d]["impressions"] or 0 for d in s if d0 <= d <= d1]
                return sum(v) / len(v) if v else None
            spans = [("移転前 10/17〜10/22", dt.date(2026, 10, 17), dt.date(2026, 10, 22)),
                     ("移転後 10/23〜11/9", dt.date(2026, 10, 23), dt.date(2026, 11, 9)),
                     ("11/1〜11/9", dt.date(2026, 11, 1), dt.date(2026, 11, 9)),
                     ("アップデート中 11/10〜11/24", dt.date(2026, 11, 10), dt.date(2026, 11, 24)),
                     ("終了後 11/25〜", dt.date(2026, 11, 25), dt.date(2030, 1, 1))]
            L += ["**1日あたりの平均表示回数（サイト全体）**", "",
                  md_table(["期間", "1日平均"], [[n, f1(avg(x, y))] for n, x, y in spans]), ""]
            peak = max(s.items(), key=lambda kv: kv[1].get("impressions") or 0) if s else None
            if peak:
                L += [f"- 最大の日：{peak[0]}（{f0(peak[1].get('impressions'))}回）", ""]

    # ---------- 3. インデックス登録 ----------
    idx = [t for t in tables if t.kind in ("index_chart", "index_table")]
    L += ["## 3. インデックス登録（エクスポートがあれば）", ""]
    if not idx:
        L += ["（インデックス登録のエクスポートは見つからない。スクショは人が確認する）", ""]
    for t in idx:
        L += [f"**{t.source}/{t.filename}**", "", md_table(t.header, t.rows[:40]), ""]
        urls = [c.strip() for r in t.rows for c in r if c.strip().startswith("http")]
        if urls and groups:
            cnt = defaultdict(int)
            for u in urls:
                cnt[group_of(page_type(u)[1]) or page_type(u)[0]] += 1
            L += [f"このファイルのURLを群・種類で数えたもの（例のURLは最大1,000件のため、全部ではないことがある）：", "",
                  md_table(["群・種類", "URL数"], sorted(cnt.items())), ""]

    # ---------- 4. 注意 ----------
    L += ["## 4. 注意（自動で見つけたもの）", ""]
    L += [f"- {w}" for w in warnings] or ["- なし"]
    L += ["", "## 5. この集計でわからないこと", "",
          "- Google が選んだ正規URL（URL検査のスクショで確認）",
          "- 手動による対策・セキュリティの問題（スクショで確認）",
          "- 旧URLのプロパティの数字（別のエクスポートが必要）",
          "- 検索語句×ページの組み合わせ（画面の絞り込みで確認）", ""]

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L), encoding="utf-8")
    print(f"書き出し：{a.out}（ファイル {len(tables)} 個を読み込み）")


if __name__ == "__main__":
    main()
