"""取得 → ランキング → 解説生成 → 静的HTML出力 までを行う。

使い方:
  python -m autosite.build          # 本番（楽天APIから取得）
  python -m autosite.build --demo   # サンプルデータでローカル確認
"""
import argparse
import json
import os
import re
import shutil
import tomllib
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from . import kerosene, links, osechi, power, prices, rakuten, rank, social, writer
from .writer import JST

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"


POPULAR_REVIEWS = 1000  # 「定番」ページに載せるレビュー件数の下限
MIN_SUBPAGE_ITEMS = 5   # これ未満しか集まらない条件のページは作らない（中身の薄いページを増やさない）
SAME_AS_MAIN = 8        # 元のランキングとこの数以上同じ商品なら、条件別ページは作らない（ほぼ同じページを増やさない）


def load_items(category, cfg, demo, max_price=None):
    if demo:
        fixtures = json.loads((ROOT / "fixtures" / "sample_items.json").read_text(encoding="utf-8"))
        items = [dict(i) for i in fixtures.get(category["slug"], [])]
        return [i for i in items if not max_price or i["price"] <= max_price]
    return rakuten.search(
        category["keyword"],
        site_url=cfg["site"].get("rakuten_url", cfg["site"]["url"]),
        hits=cfg["build"]["fetch_hits"],
        ng_keyword=category.get("ng", ""),
        min_price=category.get("min_price"),
        max_price=max_price,
    )


def mark_points(items):
    """各商品の「推しポイント」を、ほかの商品より優れている点から1つだけ選ぶ。"""
    for i in items:
        i["point"] = ""
    candidates = [
        ("レビュー数No.1", max(items, key=lambda i: i["review_count"])),
        ("上位でいちばん手頃", min(items, key=lambda i: i["price"])),
        ("評価がいちばん高い", max(items, key=lambda i: i["review_avg"])),
    ]
    for label, item in candidates:
        if not item["point"]:
            item["point"] = label


def prepare(items, cfg, category=None, price_db=None):
    if items:
        mark_points(items)
    if category:
        power.annotate(items, category)
    for i in items:
        i["links"] = links.store_links(i, cfg.get("affiliate", {}))
        i["short_name"] = links.search_query(i["name"], max_words=5)
        i["display_name"] = links.display_name(i["name"])
        i["price_hist"] = prices.summary(price_db, i) if price_db is not None else None
    return items


def build_subpages(cat, pool, cfg, demo, price_db=None, main_codes=(), skipped=None):
    """価格帯別（〇円以下）と、レビューの多い定番だけを集めたページを作る。

    中身が元のランキングとほぼ同じになったページは作らず、skipped に入れる
    （検索で表示されているページは config の build.keep_subpages に書いて残す）。
    """
    bcfg = cfg["build"]
    keep = set(bcfg.get("keep_subpages", []))

    def same_as_main(slug, ranked):
        if f"{cat['slug']}/{slug}" in keep:
            return False
        if sum(1 for i in ranked if i["code"] in main_codes) >= SAME_AS_MAIN:
            if skipped is not None:
                skipped.append(slug)
            return True
        return False

    min_reviews = cat.get("min_reviews", bcfg["min_review_count"])
    subpages = []
    for band in cat.get("bands", []):
        try:
            found = load_items(cat, cfg, demo, max_price=band)
        except Exception as e:
            print(f"  ! {band}円以下の取得に失敗: {e}")
            continue
        found = filter_items(found, {**cat, "max_price": min(band, cat.get("max_price", band))})
        ranked = rank.rank(found, limit=bcfg["items_per_page"], min_reviews=min_reviews)
        if len(ranked) < MIN_SUBPAGE_ITEMS or same_as_main(f"under-{band}", ranked):
            continue
        lo, hi = min(i["price"] for i in ranked), max(i["price"] for i in ranked)
        subpages.append({
            "slug": f"under-{band}", "title": f"{band:,}円以下の{cat['title']}", "items": prepare(ranked, cfg, cat, price_db),
            "description": f"{band:,}円以下で買える{cat['title']}のおすすめを、楽天市場の口コミ（レビュー）の評価と件数で比較。ランキングは毎日更新しています。",
            "intro": (f"楽天市場で販売されている{band:,}円以下の{cat['title']}から、レビューの多い人気商品を、"
                      f"評価と件数のバランスでランキングにしました。今回の{len(ranked)}商品の価格は"
                      f"{lo:,}円〜{hi:,}円です。予算を決めてから選びたい人は参考にしてください。"),
        })
    popular = [dict(i) for i in pool if i["review_count"] >= POPULAR_REVIEWS]
    ranked = rank.rank(popular, limit=bcfg["items_per_page"], min_reviews=POPULAR_REVIEWS)
    if len(ranked) >= MIN_SUBPAGE_ITEMS and not same_as_main("popular", ranked):
        subpages.append({
            "slug": "popular", "title": f"レビュー{POPULAR_REVIEWS:,}件以上の定番{cat['title']}",
            "items": prepare(ranked, cfg, cat, price_db),
            "description": f"楽天市場でレビューが{POPULAR_REVIEWS:,}件以上ついている定番の{cat['title']}だけを集めたランキングです。",
            "intro": (f"楽天市場の{cat['title']}のうち、レビューが{POPULAR_REVIEWS:,}件以上ついている、"
                      "たくさんの人に選ばれてきた定番商品だけを集めてランキングにしました。"
                      "はじめて買うので失敗したくない、という人は参考にしてください。"),
        })
    return subpages


def active_categories(categories, now):
    """季節もの（months を指定したカテゴリ）は、その月だけ表示する。

    タイトルや検索語の {new_year} は「次に迎える正月の年」に置き換える
    （9〜12月なら翌年、1〜8月ならその年）。おせちの年号を毎年書き換えなくて済むように。
    """
    new_year = now.year + 1 if now.month >= 9 else now.year
    active = []
    for c in categories:
        if c.get("months") and now.month not in c["months"]:
            print(f"[{c['title']}] 季節外のためお休み")
            continue
        active.append({k: v.replace("{new_year}", str(new_year)) if isinstance(v, str) else v for k, v in c.items()})
    return active


def off_season_answer(q, resting):
    """お休み中のランキングの記事を、URLを残したまま広告なしの読み物にする（記事の off_season に書いた内容を使う）。

    お休み中のランキングへのリンクは文字だけにして、404へのリンクを残さない。
    季節が来てランキングが戻れば、もとの記事がそのまま出る。
    """
    off = q["off_season"]
    q = {k: v for k, v in q.items() if k not in ("off_season", "show_services", "products", "service")}
    link = r"\[([^\]]+)\]\(/(?:" + "|".join(map(re.escape, sorted(resting))) + r")/[^)]*\)"

    def clean(x):
        if isinstance(x, list):
            return [clean(v) for v in x if not (isinstance(v, str) and any(d in v for d in off.get("drop", [])))]
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items()}
        return re.sub(link, r"\1", x) if isinstance(x, str) else x

    q = clean({**q, "answer": off.get("answer", q["answer"]), "updated": off.get("updated") or q.get("updated"),
               "sections": [{"h": off["h"], "body": off["body"]}] + q["sections"]})
    q["category"] = ""
    return q


# 文章の中に置ける広告（services/*.json の "inline": "名前" がついたテキスト広告）。広告主のコードはそのまま使う
INLINE_ADS = {}


def mark_text(text):
    """文章の中の ==ここ== を黄色いマーカーに、[文字](/サイト内のパス/) をリンクに、[[ad:名前]] を広告にする（ほかはふつうにエスケープ）。"""
    html = re.sub(r"==(.+?)==", r'<mark class="mk">\1</mark>', str(escape(text)))
    html = re.sub(r"\[\[ad:([a-z0-9-]+)\]\]", lambda m: (
        f'<span class="inline-ad"><span class="inline-ad-pr">PR</span>{INLINE_ADS[m.group(1)]}</span>'
        if m.group(1) in INLINE_ADS else ""), html)
    html = re.sub(r"\[([^\[\]]+?)\]\((/[^)\s]*)\)", r'<a href="\2">\1</a>', html)
    return Markup(html)


def plain(text):
    return re.sub(r"\[(.+?)\]\((/[^)\s]*)\)", r"\1", text.replace("==", ""))


def filter_items(items, category):
    # 検索語だけだと関係ない商品（炊飯器で検索したお米など）が混ざるので、商品名と価格でふるい落とす
    must = category.get("must", "").split()
    min_price = category.get("min_price", 0)
    max_price = category.get("max_price", float("inf"))
    # 違う種類の商品（炊飯器のランキングに入る電気圧力鍋など）を、商品名の先頭付近の言葉で外す
    ng_name = category.get("ng_name", "").split()
    # 名前の後ろのほうに検索よけの言葉を並べた商品もあるので、宣伝文句を除いた名前の先頭付近だけを見る
    kept = [i for i in items
            if (not must or any(w in links.clean_name(i["name"])[:40] for w in must))
            and not any(w in links.clean_name(i["name"])[:40] for w in ng_name)
            and min_price <= i["price"] <= max_price]
    if len(kept) < len(items):
        print(f"  関係なさそうな商品を{len(items) - len(kept)}件除外しました")
    return kept


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="楽天APIを使わずサンプルデータで生成")
    args = parser.parse_args()

    cfg = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
    site, bcfg = cfg["site"], cfg["build"]
    # ランキングのページに出す「管理人が実際に使っている機種」
    owners_path = ROOT / "owners.json"
    owners = json.loads(owners_path.read_text(encoding="utf-8")) if owners_path.exists() else {}
    # ランキングのページに出す「選び方に迷ったら」の案内
    guides_path = ROOT / "guides.json"
    guides = json.loads(guides_path.read_text(encoding="utf-8")) if guides_path.exists() else {}
    now = datetime.now(JST)
    all_slugs = {c["slug"] for c in cfg["categories"]}
    cfg["categories"] = active_categories(cfg["categories"], now)
    resting = all_slugs - {c["slug"] for c in cfg["categories"]}  # 季節外でお休み中のランキング

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters["mk"] = mark_text
    env.globals.update(site=site, updated=now.strftime("%Y年%m月%d日"), year=now.year, today=now.strftime("%Y-%m-%d"),
                       categories=cfg["categories"], demo=args.demo,
                       base="" if args.demo else urlparse(site["url"]).path.rstrip("/"))

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST / "static")

    # A8.net などのサービス広告（services/<カテゴリのslug>.json）
    services = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "services").glob("*.json")}
    INLINE_ADS.update({x["inline"]: x["text_html"] for v in services.values() for x in v.get("services", [])
                       if x.get("inline") and x.get("text_html")})
    # 家電の豆知識（電気代やサイズの目安など、検索されやすい話題を1ページずつ）も新しい順
    answers = sorted((json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "answers").glob("*.json")),
                     key=lambda q: q.get("date", ""), reverse=True)
    # 管理人のコラムは新しい順に並べる（date: "YYYY-MM-DD"）
    columns = sorted((json.loads(f.read_text(encoding="utf-8")) for f in (ROOT / "columns").glob("*.json")),
                     key=lambda c: c.get("date", ""), reverse=True)
    history = {} if args.demo else social.load_history()
    # 値段の記録。今日の値段を先に足してから、記録日数・最安値を計算する
    price_path = ROOT / "data" / "prices.json"
    price_db = {} if args.demo else prices.load(price_path)
    today = now.strftime("%Y-%m-%d")
    # 都道府県別の灯油価格。週に1回の公表を、毎日の更新のついでに確かめて取りこむ
    kero_path = ROOT / "data" / "kerosene.json"
    kero_db = kerosene.load(kero_path)
    if not args.demo and kerosene.update(kero_db):
        kerosene.save(kero_path, kero_db)
    kero = kerosene.summary(kero_db)
    gas = kerosene.gas_summary(kero_db)  # ガソリン価格も、同じ国の調査のExcelから

    pages = []
    page_dates = {}  # 中身を書き足した日（記事・コラム）。毎日変わるランキングなどは今日の日付
    built = []
    for cat in cfg["categories"]:
        print(f"[{cat['title']}]")
        try:
            items = load_items(cat, cfg, args.demo)
        except Exception as e:  # 1カテゴリの失敗でサイト全体を止めない
            print(f"  ! 取得失敗: {e}")
            if os.environ.get("GITHUB_ACTIONS"):  # Actions画面の注釈にも出して、原因を見つけやすくする
                print(f"::error title={cat['title']}::{type(e).__name__}: {e}")
            continue
        items = filter_items(items, cat)
        pool = [dict(i) for i in items]  # rank() が順位を書き込むので、条件別ページ用に元の状態を残す
        ranked = rank.rank(items, limit=bcfg["items_per_page"], min_reviews=cat.get("min_reviews", bcfg["min_review_count"]))
        if not ranked:
            print("  ! 条件を満たす商品がありません")
            continue
        if not args.demo:
            prices.record(price_db, pool, today)  # 条件別ページの商品も含めて記録する
        prepare(ranked, cfg, cat, price_db)
        content = writer.write(cat, ranked, refresh_days=bcfg["ai_refresh_days"], demo=args.demo)
        notes = {c["code"]: c for c in content["items"]}
        hl = rank.highlights(ranked, history.get(cat["slug"], {}))

        skipped = []
        subpages = build_subpages(cat, pool, cfg, args.demo, price_db,
                                  main_codes={i["code"] for i in ranked}, skipped=skipped)
        # 作らなくなったページは、元のランキングへ案内するだけのページにする（サイトマップには載せない）
        for slug in skipped:
            stub = DIST / cat["slug"] / slug / "index.html"
            stub.parent.mkdir(parents=True, exist_ok=True)
            to = f"{site['url']}/{cat['slug']}/"
            stub.write_text(f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">'
                            f'<link rel="canonical" href="{to}"><meta http-equiv="refresh" content="0; url={to}">'
                            f'<p><a href="{to}">{cat["title"]}のランキングへ</a></p>', encoding="utf-8")
        if skipped:
            print(f"  元のランキングとほぼ同じなので作らない: {', '.join(skipped)}")
        # おせちは「早割・締め切り・冷凍か冷蔵か・何人前で何品か」を表にする
        osechi_rows = osechi.rows(ranked) if cat.get("osechi_table") else None
        if osechi_rows and not args.demo:
            (ROOT / "data" / "osechi.json").write_text(json.dumps(
                {"date": today, "rows": osechi_rows, "evidence": [osechi.evidence(i.get("caption", "")) for i in ranked]},
                ensure_ascii=False, indent=1), encoding="utf-8")
        out = DIST / cat["slug"] / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(env.get_template("category.html").render(
            cat=cat, items=ranked, notes=notes, content=content, hl=hl, subpages=subpages, owner=owners.get(cat["slug"]), guide=guides.get(cat["slug"]),
            columns=[c for c in columns if c["category"] == cat["slug"]],
            answers=[q for q in answers if q["category"] == cat["slug"]],
            services=services.get(cat["slug"]), osechi_rows=osechi_rows,
            kero=kero if cat["slug"] in ("kerosene-fan-heater", "kerosene-stove") else None,
            path=f"/{cat['slug']}/",
        ), encoding="utf-8")
        pages.append(f"/{cat['slug']}/")
        for sp in subpages:
            sp_notes = {**{c["code"]: c for c in writer.item_notes(cat, sp["items"])}, **notes}
            sp_out = DIST / cat["slug"] / sp["slug"] / "index.html"
            sp_out.parent.mkdir(parents=True)
            # 条件別ページは元のランキングと中身が近いので、検索には出さない（noindex）。
            # 検索で表示されているページだけ、config の build.keep_subpages に書いて残す
            indexable = f"{cat['slug']}/{sp['slug']}" in set(bcfg.get("keep_subpages", []))
            sp_out.write_text(env.get_template("subpage.html").render(
                cat=cat, sp=sp, items=sp["items"], notes=sp_notes, noindex=not indexable,
                osechi_rows=osechi.rows(sp["items"]) if cat.get("osechi_table") else None,
                siblings=[o for o in subpages if o is not sp], path=f"/{cat['slug']}/{sp['slug']}/",
            ), encoding="utf-8")
            if indexable:  # 検索に出さないページは、サイトマップにも入れない
                pages.append(f"/{cat['slug']}/{sp['slug']}/")
        cat_subpages = [{"slug": sp["slug"], "title": sp["title"], "count": len(sp["items"])} for sp in subpages]
        built.append({**cat, "subpages_summary": cat_subpages, "group_key": cat.get("group", "kaden"), "top": ranked[0], "count": len(ranked), "items": ranked, "highlights": hl,
                      "tips": content["how_to_choose"], "intro": content["intro"]})
        print(f"  {len(ranked)}件で生成しました（条件別ページ {len(subpages)}件）")

    if not args.demo:
        # 毎日のランキングを記録に残す（変な商品が混ざっていないか後から確認できるように）
        snapshot = {c["slug"]: [{k: i[k] for k in ("rank", "name", "price", "review_avg", "review_count", "shop")}
                                for i in c["items"]] for c in built}
        (ROOT / "data" / "ranking.json").write_text(
            json.dumps({"date": now.strftime("%Y-%m-%d"), "ranking": snapshot,
                        "subpages": {c["slug"]: c["subpages_summary"] for c in built}}, ensure_ascii=False, indent=1),
            encoding="utf-8")

    if not args.demo:
        prices.prune(price_db, today)
        prices.save(price_path, price_db)
        # 消費電力をどれだけ読み取れたか（読み取りの精度を後から確認するための記録）
        (ROOT / "data" / "power.json").write_text(json.dumps(
            {c["slug"]: [[i["rank"], i.get("watts"), i["name"][:60]] for i in c["items"]] for c in built if c.get("power")},
            ensure_ascii=False, indent=1), encoding="utf-8")

    if not built:
        # 全カテゴリ失敗（APIキー未設定など）のときは、空のサイトで上書き公開しないよう止める
        raise SystemExit("どのカテゴリも生成できませんでした。楽天APIの設定を確認してください。")
    # 季節外れなどでカテゴリが出ていないコラムは、リンク切れにならないよう載せない
    by_slug = {c["slug"]: c for c in built}
    columns = [c for c in columns if c["category"] in by_slug]
    # category が空のページは、ランキングや広告とは結びつけない読み物（防災など）
    # ただし off_season を書いた記事は、ランキングがお休みでもURLを残す
    answers = [off_season_answer(q, resting) if q["category"] in resting and q.get("off_season") else q for q in answers]
    answers = [q for q in answers if not q["category"] or q["category"] in by_slug]

    # トップページは毎日ちがう特集カテゴリを出して、値下がり・急上昇もまとめる
    featured = built[now.toordinal() % len(built)]
    tip = featured["tips"][(now.toordinal() // len(built)) % len(featured["tips"])] if featured["tips"] else None
    drops = [(c, i, old) for c in built for i, old in c["highlights"]["drops"]]
    trending = sorted(((c, *c["highlights"]["trending"]) for c in built if c["highlights"]["trending"]),
                      key=lambda t: t[2], reverse=True)
    (DIST / "index.html").write_text(
        env.get_template("index.html").render(built=built, featured=featured, tip=tip, columns=columns, answers=answers[:5], drops=drops[:8], kero=kero, gas=gas,
                                              trending=trending[:5], path="/"), encoding="utf-8")
    # まとめページ：全ジャンルの1位と予算重視の1品を1ページで見比べられるように
    season = {12: "冬", 1: "冬", 2: "冬", 3: "春", 4: "春", 5: "春", 6: "夏", 7: "夏", 8: "夏"}.get(now.month, "秋冬")
    for c in built:
        c["summary"] = plain(c["intro"]).split("。")[0] + "。" if c.get("intro") else ""
    (DIST / "matome").mkdir()
    (DIST / "matome" / "index.html").write_text(
        env.get_template("matome.html").render(
            built=built, season=f"{now.year}年{season}", path="/matome/",
            groups=[("kaden", "便利家電・グッズ"), ("bousai", "防災・備え"), ("zeitaku", "小さなぜいたく"), ("outdoor", "アウトドア"), ("food", "季節の食べ物")]), encoding="utf-8")
    pages.append("/matome/")

    # 管理人のコラム（体験談）。該当カテゴリの今の上位3商品もあわせて載せる
    for col in columns:
        cat = by_slug[col["category"]]
        out = DIST / "column" / col["slug"] / "index.html"
        out.parent.mkdir(parents=True)
        out.write_text(env.get_template("column.html").render(
            col=col, cat=cat, items=cat["items"], path=f"/column/{col['slug']}/"), encoding="utf-8")
        pages.append(f"/column/{col['slug']}/")
        page_dates[f"/column/{col['slug']}/"] = col.get("updated") or col.get("date")
    if columns:
        (DIST / "column" / "index.html").write_text(
            env.get_template("column_index.html").render(columns=columns, by_slug=by_slug, path="/column/"),
            encoding="utf-8")
        pages.append("/column/")

    for q in answers:
        if q.get("kero_fill") and kero:
            q = kerosene.fill(q, kero)  # {K_STORE} などを、今週の灯油価格に置きかえる
        cat = by_slug.get(q["category"])
        out = DIST / "guide" / q["slug"] / "index.html"
        out.parent.mkdir(parents=True)
        # 同じジャンルの豆知識を先に並べる
        related = sorted((o for o in answers if o is not q), key=lambda o: o["category"] != q["category"])[:5]
        out.write_text(env.get_template("answer.html").render(
            q=q, cat=cat, items=cat["items"] if cat else [], related=related, path=f"/guide/{q['slug']}/",
            # products: 記事に出てきたジャンル（なければ記事のジャンルの上位3つ）
            products=[by_slug[s] for s in q.get("products", []) if s in by_slug] if cat else [],
            services=services.get(q.get("service") or cat["slug"]) if cat and q.get("show_services") else None,  # service: ジャンルとは別の広告を選ぶとき（services/<名前>.json）
            no_ads=not cat), encoding="utf-8")
        pages.append(f"/guide/{q['slug']}/")
        page_dates[f"/guide/{q['slug']}/"] = q.get("updated") or q.get("date")
    if kero:
        out = DIST / "guide" / "touyu-kakaku" / "index.html"
        out.parent.mkdir(parents=True)
        products = [by_slug[s] for s in ("kerosene-fan-heater", "kerosene-stove") if s in by_slug]
        out.write_text(env.get_template("kerosene.html").render(
            k=kero, gas=gas, cat=by_slug.get("kerosene-fan-heater"), path="/guide/touyu-kakaku/",
            related=[q for q in answers if "touyu" in q["slug"] or q["category"] == "kerosene-fan-heater"][:5],
            products=products, no_ads=not products), encoding="utf-8")
        pages.append("/guide/touyu-kakaku/")
        page_dates["/guide/touyu-kakaku/"] = kero["pub"]
    if gas:
        out = DIST / "guide" / "gasoline-kakaku" / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(env.get_template("gasoline.html").render(
            g=gas, kero=kero, path="/guide/gasoline-kakaku/",
            related=[q for q in answers if "touyu" in q["slug"] or "denkidai" in q["slug"]][:5],
            products=[]), encoding="utf-8")
        pages.append("/guide/gasoline-kakaku/")
        page_dates["/guide/gasoline-kakaku/"] = gas["pub"]
    # 電気代・灯油代の計算ツール（灯油の値段は今週の都道府県別の数字を使う）
    out = DIST / "guide" / "denkidai-keisan" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(env.get_template("calc.html").render(
        kero=kero, path="/guide/denkidai-keisan/",
        products=[by_slug[s] for s in ("electric-blanket", "setsuden-tap", "kerosene-fan-heater") if s in by_slug]),
        encoding="utf-8")
    pages.append("/guide/denkidai-keisan/")
    if answers:
        (DIST / "guide" / "index.html").write_text(
            env.get_template("answer_index.html").render(answers=answers, by_slug=by_slug, kero=kero, gas=gas, path="/guide/"),
            encoding="utf-8")
        pages.append("/guide/")

    # 管理人が自分の訪問をアナリティクスに数えないようにするページ（検索に出さない・サイトマップに入れない）
    (DIST / "notrack").mkdir()
    (DIST / "notrack" / "index.html").write_text(
        env.get_template("notrack.html").render(path="/notrack/", noindex=True, no_ads=True, skip_ga=True), encoding="utf-8")
    (DIST / "about").mkdir()
    (DIST / "about" / "index.html").write_text(
        env.get_template("about.html").render(path="/about/"), encoding="utf-8")
    pages += ["/", "/about/"]

    lastmod = now.strftime("%Y-%m-%d")
    urls = "".join(f"<url><loc>{site['url']}{p}</loc><lastmod>{page_dates.get(p) or lastmod}</lastmod></url>" for p in pages)
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding="utf-8")
    robots = "User-agent: *\nDisallow: /\n" if args.demo else f"User-agent: *\nAllow: /\nSitemap: {site['url']}/sitemap.xml\n"
    (DIST / "robots.txt").write_text(robots, encoding="utf-8")
    (DIST / ".nojekyll").write_text("")
    # IndexNow：今日書いた・育てた記事を、公開のあとで Bing などに知らせる（送るのは workflow の最後）
    key = bcfg.get("indexnow_key")
    notify = ROOT / "indexnow.json"
    notify.unlink(missing_ok=True)
    if key and not args.demo:
        (DIST / f"{key}.txt").write_text(key, encoding="utf-8")
        fresh = [f"{site['url']}{p}" for p in pages if page_dates.get(p) == lastmod]
        if fresh:
            notify.write_text(json.dumps({"host": urlparse(site["url"]).netloc, "key": key,
                                          "keyLocation": f"{site['url']}/{key}.txt", "urlList": fresh}), encoding="utf-8")
            print(f"IndexNow: {len(fresh)}ページを知らせます")
    social.run(built, site, site["url"], ROOT / "drafts.md", DIST, demo=args.demo,
               drafts=bcfg.get("sns_drafts", True))
    print(f"完了: {DIST}")


if __name__ == "__main__":
    main()
