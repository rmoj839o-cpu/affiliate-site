# 群ごとの絞り込み（Search Console の「ページ」→「カスタム（正規表現）」に貼り付ける）

> 第2便（①〜③を見たあとに、必要ならお願いする）。期間は「10/17〜最新」、比較なし。

## G1：11/10 に noindex にした7ページ（180文字）

```
/(air-purifier/under-20000|cordless-vacuum/under-20000|foot-massager/under-30000|kiru-moufu/under-5000|small-fridge/under-40000|small-washer/under-30000|small-washer/under-50000)/$
```

## G2：以前からの21カテゴリ（ランキング本体）（356文字）

```
^https://hitorigurashi-kaden\.net/(air-purifier|camp-wood-stove|circulator|cordless-vacuum|desk-humidifier|electric-blanket|electric-kettle|frozen-bento|futon-dryer|hitori-nabe|hot-sand-maker|kerosene-fan-heater|mikan|osechi-for-one|single-microwave|sleep-earphones|slim-mobile-battery|small-ceramic-heater|small-fridge|small-rice-cooker|toshikoshi-soba)/$
```

## G3-A：追加29カテゴリのうちガイドあり（ランキング本体）（276文字）

```
^https://hitorigurashi-kaden\.net/(bousai-set|cassette-stove|coffee-maker|dehumidifier|emergency-toilet|foot-massager|gas-stove|hair-dryer|hijoushoku|hozonsui|kerosene-stove|kiru-moufu|led-lantern|mini-projector|portable-power|pressure-cooker|small-washer|sous-vide|toaster)/$
```

## G3-B：追加29カテゴリのうちガイドなし（ランキング本体）（184文字）

```
^https://hitorigurashi-kaden\.net/(bousai-radio|desk-panel-heater|headlight|kagu-tentou-boushi|setsuden-tap|smart-remote|steam-humidifier|touyu-polytank|touyu-pump|window-insulation)/$
```

## 検索に残した条件別3ページ（84文字）

```
/(desk-panel-heater/under-5000|hair-dryer/under-5000|single-microwave/under-15000)/$
```

- G4（11/13 に noindex）は、③（条件別ページ全部）から G1 と「残した3ページ」を引いて出す。
