"""Googleトレンド（日本の急上昇ワード）のRSSを、trends.jsonl に1行ずつ足していく。
使い方: python trends_log.py <rss.xml> <trends.jsonl>
同じワードは1日に1回だけ記録し、14日より古い行は消す。
"""
import json
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

NS = {"ht": "https://trends.google.com/trending/rss"}
JST = timezone(timedelta(hours=9))


def main(rss_path, log_path):
    now = datetime.now(JST)
    try:
        rows = [json.loads(l) for l in open(log_path, encoding="utf-8") if l.strip()]
    except FileNotFoundError:
        rows = []
    seen = {(r["date"], r["word"]) for r in rows}
    for item in ET.parse(rss_path).getroot().iter("item"):
        word = (item.findtext("title") or "").strip()
        if not word or (now.strftime("%Y-%m-%d"), word) in seen:
            continue
        news = [n.findtext("ht:news_item_title", default="", namespaces=NS)
                for n in item.findall("ht:news_item", NS)][:2]
        rows.append({"date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M"), "word": word,
                     "traffic": item.findtext("ht:approx_traffic", default="", namespaces=NS), "news": news})
    cutoff = (now - timedelta(days=14)).strftime("%Y-%m-%d")
    rows = [r for r in rows if r["date"] >= cutoff]
    with open(log_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
