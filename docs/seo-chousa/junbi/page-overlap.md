# ページどうしの重なり（12/4 の公開中のページ）

> 読むだけで、サイトは変更していない。商品は楽天のリンク（店／商品コード）で数えた。ページの中には、ランキング以外の箇所の商品リンク（管理人の機種など）も含む。
> 本文の似かたは、8文字ずつ区切った文字の重なり（Jaccard、0〜1）。共通の案内文・注意書きも含むため、まったく別の内容でも0にはならない。

## 1. 条件別ページ と 元のランキング

- 比べたページ：64。条件別ページの商品のうち、元のランキングにも載っている割合：平均 45%
- 本文の似かた：平均 0.35、最大 0.55、最小 0.15

| 条件別ページ | 群 | 親の群 | 商品数 | うち親にもある | 本文の似かた |
|---|---|---|---|---|---|
| `/headlight/under-2000/` | G4 | G3 | 10 | 7 | 0.55 |
| `/sleep-earphones/under-3000/` | G4 | G2 | 7 | 7 | 0.55 |
| `/coffee-maker/under-20000/` | G4 | G3 | 6 | 6 | 0.52 |
| `/dehumidifier/under-25000/` | G4 | G3 | 10 | 7 | 0.50 |
| `/mikan/under-3000/` | G4 | G2 | 10 | 7 | 0.50 |
| `/mini-projector/under-40000/` | G4 | G3 | 10 | 7 | 0.50 |
| `/slim-mobile-battery/popular/` | G4 | G2 | 10 | 7 | 0.50 |
| `/hozonsui/under-3000/` | G4 | G3 | 10 | 7 | 0.49 |
| `/foot-massager/under-15000/` | G4 | G3 | 10 | 6 | 0.48 |
| `/small-fridge/under-30000/` | G4 | G2 | 10 | 7 | 0.48 |
| `/single-microwave/under-15000/` | 残し | G2 | 10 | 7 | 0.47 |
| `/smart-remote/under-5000/` | G4 | G3 | 10 | 4 | 0.44 |
| `/window-insulation/under-2000/` | G4 | G3 | 10 | 6 | 0.44 |
| `/slim-mobile-battery/under-2000/` | G4 | G2 | 10 | 5 | 0.43 |
| `/steam-humidifier/under-20000/` | G4 | G3 | 10 | 6 | 0.43 |
| `/toaster/under-10000/` | G4 | G3 | 10 | 6 | 0.43 |
| `/desk-humidifier/under-3000/` | G4 | G2 | 10 | 7 | 0.42 |
| `/futon-dryer/under-10000/` | G4 | G2 | 10 | 6 | 0.42 |
| `/gas-stove/under-15000/` | G4 | G3 | 7 | 5 | 0.42 |
| `/camp-wood-stove/under-30000/` | G4 | G2 | 10 | 6 | 0.41 |
| `/hair-dryer/popular/` | G4 | G3 | 10 | 5 | 0.41 |
| `/kagu-tentou-boushi/under-2000/` | G4 | G3 | 6 | 2 | 0.41 |
| `/small-rice-cooker/under-10000/` | G4 | G2 | 9 | 6 | 0.41 |
| `/sous-vide/under-10000/` | G4 | G3 | 8 | 4 | 0.41 |
| `/osechi-for-one/under-8000/` | G4 | G2 | 10 | 6 | 0.40 |
| `/hijoushoku/under-5000/` | G4 | G3 | 7 | 4 | 0.39 |
| `/camp-wood-stove/under-20000/` | G4 | G2 | 9 | 5 | 0.38 |
| `/hair-dryer/under-10000/` | G4 | G3 | 10 | 4 | 0.38 |
| `/kerosene-fan-heater/under-25000/` | G4 | G2 | 6 | 5 | 0.38 |
| `/led-lantern/under-3000/` | G4 | G3 | 10 | 5 | 0.38 |
| `/mini-projector/popular/` | G4 | G3 | 6 | 4 | 0.38 |
| `/mini-projector/under-20000/` | G4 | G3 | 10 | 5 | 0.38 |
| `/small-ceramic-heater/under-5000/` | G4 | G2 | 10 | 5 | 0.38 |
| `/emergency-toilet/under-5000/` | G4 | G3 | 10 | 5 | 0.37 |
| `/bousai-set/popular/` | G4 | G3 | 6 | 3 | 0.35 |
| `/desk-panel-heater/under-5000/` | 残し | G3 | 10 | 4 | 0.35 |
| `/kiru-moufu/popular/` | G4 | G3 | 5 | 3 | 0.33 |
| `/small-ceramic-heater/popular/` | G4 | G2 | 10 | 4 | 0.33 |
| `/desk-humidifier/popular/` | G4 | G2 | 10 | 5 | 0.32 |
| `/electric-blanket/under-8000/` | G4 | G2 | 10 | 5 | 0.32 |
| `/mikan/under-2000/` | G4 | G2 | 10 | 3 | 0.30 |
| `/single-microwave/under-10000/` | G4 | G2 | 10 | 3 | 0.30 |
| `/futon-dryer/popular/` | G4 | G2 | 5 | 1 | 0.29 |
| `/hijoushoku/under-3000/` | G4 | G3 | 6 | 2 | 0.29 |
| `/hot-sand-maker/under-5000/` | G4後 | G2 | 5 | 2 | 0.29 |
| `/mikan/popular/` | G4 | G2 | 9 | 3 | 0.29 |
| `/toaster/under-5000/` | G4 | G3 | 9 | 3 | 0.29 |
| `/emergency-toilet/under-3000/` | G4 | G3 | 10 | 3 | 0.28 |
| `/setsuden-tap/under-1500/` | G4 | G3 | 5 | 2 | 0.28 |
| `/bousai-radio/under-3000/` | G4 | G3 | 10 | 2 | 0.26 |
| `/frozen-bento/under-5000/` | G4 | G2 | 6 | 2 | 0.26 |
| `/desk-humidifier/under-2000/` | G4 | G2 | 10 | 3 | 0.25 |
| `/small-ceramic-heater/under-3000/` | G4 | G2 | 10 | 2 | 0.25 |
| `/electric-kettle/under-5000/` | G4 | G2 | 10 | 2 | 0.24 |
| `/toshikoshi-soba/under-2000/` | G4 | G2 | 10 | 2 | 0.24 |
| `/dehumidifier/under-15000/` | G4 | G3 | 10 | 1 | 0.23 |
| `/hair-dryer/under-5000/` | 残し | G3 | 10 | 1 | 0.23 |
| `/electric-blanket/under-5000/` | G4 | G2 | 10 | 2 | 0.22 |
| `/kiru-moufu/under-3000/` | G4 | G3 | 10 | 1 | 0.21 |
| `/portable-power/under-50000/` | G4 | G3 | 10 | 1 | 0.19 |
| `/bousai-set/under-10000/` | G4 | G3 | 10 | 0 | 0.18 |
| `/steam-humidifier/under-10000/` | G4 | G3 | 7 | 0 | 0.18 |
| `/electric-kettle/under-3000/` | G4 | G2 | 10 | 0 | 0.17 |
| `/portable-power/under-30000/` | G4 | G3 | 10 | 0 | 0.15 |

今は存在しないURL（記録にはあるが12/4に404など）：`/kerosene-stove/under-20000/`（HTTP_404）

## 2. ランキングどうし（本文の似かた）

- 組の数：1225。似かたの平均 0.16、中央値 0.16、最大 0.32

**似ている組（上位15）**

| A | B | 本文の似かた | 同じ商品の数 |
|---|---|---|---|
| `/touyu-polytank/` | `/touyu-pump/` | 0.32 | 0 |
| `/smart-remote/` | `/touyu-polytank/` | 0.31 | 0 |
| `/kagu-tentou-boushi/` | `/touyu-polytank/` | 0.30 | 0 |
| `/touyu-polytank/` | `/window-insulation/` | 0.27 | 0 |
| `/headlight/` | `/touyu-polytank/` | 0.27 | 0 |
| `/kagu-tentou-boushi/` | `/touyu-pump/` | 0.27 | 0 |
| `/bousai-radio/` | `/touyu-polytank/` | 0.27 | 0 |
| `/smart-remote/` | `/touyu-pump/` | 0.26 | 0 |
| `/kagu-tentou-boushi/` | `/smart-remote/` | 0.26 | 0 |
| `/touyu-pump/` | `/window-insulation/` | 0.26 | 0 |
| `/setsuden-tap/` | `/touyu-polytank/` | 0.25 | 0 |
| `/headlight/` | `/kagu-tentou-boushi/` | 0.25 | 0 |
| `/kagu-tentou-boushi/` | `/window-insulation/` | 0.25 | 0 |
| `/headlight/` | `/touyu-pump/` | 0.25 | 0 |
| `/desk-panel-heater/` | `/touyu-polytank/` | 0.25 | 0 |

## 3. ランキング本体の「選び方ガイド」の有無と、ほかのランキングとの似かた

| 群 | ガイドあり | ガイドなし | 本文の文字数（中央値） | ほかとの似かた（平均）ガイドあり | 同 ガイドなし |
|---|---|---|---|---|---|
| G2 | 21 | 0 | 5,722 | 0.15 | — |
| G3 | 19 | 10 | 5,373 | 0.16 | 0.18 |

- ガイドのないランキング：bousai-radio、desk-panel-heater、headlight、kagu-tentou-boushi、setsuden-tap、smart-remote、steam-humidifier、touyu-polytank、touyu-pump、window-insulation
- ガイドがないページは、共通の案内文の比率が高くなるため、ほかのページと似て見えやすい。
