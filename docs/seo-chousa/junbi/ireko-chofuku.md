# ランキングの入れ替わり率とカテゴリ間の重なり（準備）

> 作成：2026-12-04。出典：`data/ranking.json` の毎日の記録（git 履歴、2026-10-20〜2026-12-04、45日分）。
> 商品は「店名＋商品名（セール文句を除いた先頭40文字）」で見分けるため、**商品名の書きかえを入れ替わりと数えることがある**（実際より多めに出る）。
> 原因の判定はしていない。

## 1. URL の群（[url-groups.csv](url-groups.csv)）

| 群 | 種類 | 数 |
|---|---|---|
| G1 | 条件別 | 7 |
| G2 | ランキング | 21 |
| G3-A | ランキング | 19 |
| G3-B | ランキング | 10 |
| G4 | 条件別 | 65 |
| G4後 | 条件別 | 2 |
| 残し | 条件別 | 3 |

- G2（10/27までの21カテゴリ）：air-purifier、camp-wood-stove、circulator、cordless-vacuum、desk-humidifier、electric-blanket、electric-kettle、frozen-bento、futon-dryer、hitori-nabe、hot-sand-maker、kerosene-fan-heater、mikan、osechi-for-one、single-microwave、sleep-earphones、slim-mobile-battery、small-ceramic-heater、small-fridge、small-rice-cooker、toshikoshi-soba
- G3-A（10/28〜11/9に追加・選び方ガイドあり）：bousai-set、cassette-stove、coffee-maker、dehumidifier、emergency-toilet、foot-massager、gas-stove、hair-dryer、hijoushoku、hozonsui、kerosene-stove、kiru-moufu、led-lantern、mini-projector、portable-power、pressure-cooker、small-washer、sous-vide、toaster
- G3-B（10/28〜11/9に追加・選び方ガイドなし）：bousai-radio、desk-panel-heater、headlight、kagu-tentou-boushi、setsuden-tap、smart-remote、steam-humidifier、touyu-polytank、touyu-pump、window-insulation
- G1（11/10）：air-purifier/under-20000、cordless-vacuum/under-20000、foot-massager/under-30000、kiru-moufu/under-5000、small-fridge/under-40000、small-washer/under-30000、small-washer/under-50000
- 条件別ページの数（毎日の記録）：11-06 68、11-07 68、11-08 72、11-09 72、11-10 67、11-11 64、11-12 65、11-13 65、11-14 66、11-15 65
- 「8商品以上同じなら作らない」は毎日判定されるため、条件別ページは日によって増減する（`days_listed` 列）。

## 2. 毎日の入れ替わり率（上位10件）

| 群 | 1日あたりの入れ替わり（平均） | 11/9時点 → 12/3時点で入れ替わった割合（平均） |
|---|---|---|
| G2 | 4.2% | 25.8% |
| G3-A | 5.5% | 30.8% |
| G3-B | 2.6% | 21.1% |

| カテゴリ | 群 | 1日あたり | 11/9→12/3 | 比べた日数 |
|---|---|---|---|---|
| gas-stove | G3-A | 12.6% | 60% | 35 |
| mini-projector | G3-A | 11.8% | 40% | 34 |
| hijoushoku | G3-A | 10.6% | 33% | 35 |
| dehumidifier | G3-A | 9.4% | 50% | 34 |
| hozonsui | G3-A | 9.1% | 40% | 35 |
| mikan | G2 | 8.0% | 40% | 44 |
| cordless-vacuum | G2 | 7.3% | 60% | 44 |
| electric-kettle | G2 | 7.0% | 30% | 44 |
| emergency-toilet | G3-A | 6.9% | 30% | 35 |
| camp-wood-stove | G2 | 6.8% | 30% | 44 |
| cassette-stove | G3-A | 6.6% | 0% | 35 |
| desk-humidifier | G2 | 6.1% | 40% | 44 |
| electric-blanket | G2 | 6.1% | 40% | 44 |
| kerosene-stove | G3-A | 6.0% | 40% | 35 |
| slim-mobile-battery | G2 | 5.9% | 40% | 44 |
| frozen-bento | G2 | 5.7% | 30% | 44 |
| small-fridge | G2 | 5.2% | 20% | 44 |
| desk-panel-heater | G3-B | 5.0% | 50% | 28 |
| touyu-pump | G3-B | 5.0% | 30% | 26 |
| air-purifier | G2 | 4.6% | 40% | 39 |
| bousai-set | G3-A | 4.6% | 40% | 35 |
| hair-dryer | G3-A | 4.4% | 40% | 34 |
| window-insulation | G3-B | 4.1% | 20% | 29 |
| small-rice-cooker | G2 | 4.1% | 10% | 44 |
| futon-dryer | G2 | 3.9% | 20% | 44 |
| osechi-for-one | G2 | 3.9% | 20% | 44 |
| kiru-moufu | G3-A | 3.8% | 40% | 34 |
| bousai-radio | G3-B | 3.6% | 20% | 25 |
| sous-vide | G3-A | 3.6% | 30% | 34 |
| led-lantern | G3-A | 3.4% | 30% | 35 |
| foot-massager | G3-A | 3.2% | 40% | 34 |
| pressure-cooker | G3-A | 3.2% | 20% | 34 |
| toshikoshi-soba | G2 | 3.2% | 30% | 44 |
| hot-sand-maker | G2 | 3.0% | 40% | 44 |
| small-ceramic-heater | G2 | 3.0% | 0% | 44 |
| steam-humidifier | G3-B | 2.8% | 40% | 32 |
| setsuden-tap | G3-B | 2.4% | 20% | 25 |
| portable-power | G3-A | 2.3% | 20% | 35 |
| circulator | G2 | 1.8% | 20% | 44 |
| kagu-tentou-boushi | G3-B | 1.8% | 11% | 25 |
| toaster | G3-A | 1.8% | 10% | 34 |
| single-microwave | G2 | 1.6% | 10% | 44 |
| sleep-earphones | G2 | 1.4% | 11% | 44 |
| coffee-maker | G3-A | 1.3% | 11% | 34 |
| smart-remote | G3-B | 0.9% | 0% | 28 |
| headlight | G3-B | 0.8% | 20% | 25 |
| small-washer | G3-A | 0.3% | 10% | 34 |
| hitori-nabe | G2 | 0.3% | 0% | 44 |
| kerosene-fan-heater | G2 | 0.3% | 11% | 44 |
| touyu-polytank | G3-B | 0.0% | 0% | 26 |

## 3. カテゴリ間で同じ商品が載っている組（上位10件どうし）

**2026-11-08**（重なりのある組：1）

| カテゴリA | カテゴリB | 同じ商品の数（10件中） |
|---|---|---|
| pressure-cooker | small-rice-cooker | 1 |

**2026-12-04**（重なりのある組：1）

| カテゴリA | カテゴリB | 同じ商品の数（10件中） |
|---|---|---|
| pressure-cooker | small-rice-cooker | 1 |
