# ChatGPT・Claude への正式な接続ルートと収益化の可能性（調査）

> 確認日：**2026-12-04**。OpenAI・Anthropic の公式資料を取得して読んだ（主要な引用は保存した原文で再確認済み）。
> アカウント作成・申請・フォーム送信・問い合わせは**していない**。ログインが必要な画面（OpenAI Business Hub、Claude の開発者ポータル）の中身は見ていない。
> **事実**＝公式資料で確認（原文を英語のまま引用）／**推測**＝そこからの判断／**未確認**＝資料で確かめられなかったこと。
> 仕様は短い間隔で変わっている（例：OpenAI の「Apps SDK」は「plugins」に改称、旧 Instant Checkout の資料は撤去・転送）。古い情報を前提にしないこと。

---

## 1. ChatGPT（OpenAI）

### ルートA：公開Webサイトが検索で見つけられ、引用される

| 項目 | 結論 | 根拠（原文）| URL |
|---|---|---|---|
| 参加条件 | 申請不要。クローラー（OAI-SearchBot）を拒否しなければよい | "To make a website eligible for inclusion, allow OAI-Searchbot to crawl the site" | https://help.openai.com/en/articles/9237897 |
| 個人・日本 | 可（ウェブ検索は日本でも使える）| "Web search is available on ChatGPT Free, Go, Plus, Pro…" | 同上 |
| 掲載の保証 | なし | "Placement is not guaranteed." | 同上 |
| 費用 | 無料（料金の記載なし）| — | — |
| ショッピング（商品カード）表示 | **米国のみ**。日本は未確認 | "Shopping is currently live for ChatGPT users in the U.S." | https://chatgpt.com/merchants/ （日付なし）|
| 商品カードでの販売店の順位 | メーカー・主な販売者が有利 | "Merchants are ranked based on factors like availability, price, quality, and whether they are the maker or primary seller of that item." | https://help.openai.com/en/articles/11128490 |
| 当サイトのアフィリエイトリンク | OpenAI の規約の対象外（禁止する文言は見当たらない）| — | （推測）|

### ルートB：OpenAI の商品フィード登録（Business Hub）

| 項目 | 結論 | 根拠（原文）| URL |
|---|---|---|---|
| 日本向け | **現時点では実質不可** | "The standard OpenAI-format upload currently targets the US." | https://developers.openai.com/commerce/specs/file-upload/products |
| 米国外の事業者 | 事業者プロフィールの登録（claim）は可能になった | "Ecommerce and online service businesses based outside the U.S. are now eligible to claim…" | https://openai.com/index/introducing-businesses-chatgpt |
| 本人確認 | 必須 | "verify your identity. This is a requirement to be able to upload your products." | https://developers.openai.com/commerce/guides/submit-product-feeds |
| 誰が出せるか | 販売店（Merchant）本人。**代理人（agent）経由は可** | "Merchant may submit (itself or through its agent(s))" | https://openai.com/policies/merchant-feed-terms-of-service （2026-10-13更新）|
| 第三者が自分名義で他社商品を出す | **不可と推測**（商品URLのドメインがプロフィールのサイトと一致する必要）| "compare the full hostname in the link with the website on this profile" | https://help.openai.com/en/articles/20001635 |
| 審査・契約 | claim の審査＋ Merchant Feed Terms への同意 | "OpenAI reviews your claim" | 同上 |
| 費用 | 無料 | "There are no fees on purchases that start in ChatGPT." | https://chatgpt.com/merchants/ |
| 計測 | Business Hub の集計値（言及数・クリック数）のみ | — | https://help.openai.com/en/articles/20001635 |

### ルートC：MCPサーバーによる ChatGPT プラグイン（旧「アプリ」）

| 項目 | 結論 | 根拠（原文）| URL |
|---|---|---|---|
| 個人 | 可（本人確認が必要）| "If you want to publish under your own name, complete individual verification." | https://developers.openai.com/plugins/deploy/app-review |
| 審査 | 必要 | 提出 → 審査 → 承認後に公開 | 同上 |
| 自動で使われるか | **使われない**。ユーザーが探してインストールする必要 | "Developers cannot request enhanced distribution." | 同上 |
| 物販 | 決済は**自社ドメイン**の外部決済 | "Plugins should use external checkout, directing users to complete purchases on your own domain." | https://developers.openai.com/plugins/plugin-guidelines |
| 広告目的 | 不可 | "Plugins must not serve advertisements and must not exist primarily as an advertising vehicle." | 同上 |
| 中継型 | 不可 | "We cannot approve plugins that primarily function as unofficial connectors… including pass-through intermediary software layers." | 同上 |
| 費用 | 現状無料（将来の有料化の可能性の記載あり）| "We reserve the right to require fees… in the future" | https://openai.com/policies/developer-apps-terms |
| 日本での公開 | 未確認（公開国は開発者が指定する仕組み）| — | https://developers.openai.com/plugins/deploy/submission |

**推測**：他社サイトで購入させて紹介料を得るプラグインは、「自社ドメインで決済」「広告目的の禁止」「中継型の禁止」と衝突する可能性が高い。

### ルートD：ChatGPT内の購入・決済（Instant Checkout／ACP／Wallet）

| 項目 | 結論 | 根拠（原文）| URL |
|---|---|---|---|
| 参加資格 | 一部の提携先のみ（beta）| "Instant Checkout, which is currently in beta, is currently available only to select marketplace partners" | https://developers.openai.com/plugins/plugin-guidelines |
| 方向性 | 縮小 | "We're moving away from a standalone Instant Checkout experience in ChatGPT" | https://chatgpt.com/merchants/ |
| 日本 | 不可（Wallet は米国居住者のみ）| "reside in the United States, have a U.S. billing address…" | https://openai.com/policies/chatgpt-wallet-terms （2026-11-12施行）|
| 第三者 | 不可（販売者＝merchant of record）| "The merchant is the seller and merchant of record." | 同上 |

---

## 2. Claude（Anthropic）

### 自分専用の接続（カスタムコネクター）

| 項目 | 結論 | 根拠（原文）| URL |
|---|---|---|---|
| 使える人 | 全プラン（無料プランは1つまで）| "Custom connectors using remote MCP are available on Claude, Cowork, and Claude Desktop for users on Free, Pro, Max, Ultra, Team, and Enterprise plans. Free users are limited to one custom connector." | https://support.claude.com/en/articles/11176164 |
| 個人開発者 | 可 | "anyone can build and host connectors using remote MCP" | https://support.claude.com/en/articles/11175166 |
| 審査 | なし | — | https://claude.com/docs/connectors/building/directory-vs-custom |
| Claude からの提案 | **されない** | "Custom connectors are never suggested." | 同上 |
| 配り方 | URLを手入力、または名前とURLを入力済みにしたインストール用リンク（利用者の確認が必要）| — | 同上 |
| 日本 | 提供地域に Japan が含まれる | — | https://www.anthropic.com/supported-countries |

### 一般ユーザー向けの公開（コネクターディレクトリ）

| 項目 | 結論 | 根拠（原文）| URL |
|---|---|---|---|
| 申請資格 | **有料プラン**の利用者 | "Anyone on a paid Claude plan can submit, there's no partner program to apply to first" | https://claude.com/docs/directory/publish |
| 審査 | 自動のポリシー確認 → 「Community」として掲載 | "scanned automatically for policy compliance and, by default, listed as a Community connector" | https://claude.com/docs/connectors/building/submission |
| 認証 | 公開データなら認証なしで可 | "OAuth 2.0 if your tools act on a user's account, or no authentication for public data" | 同上 |
| 必要なもの | 説明ページ・プライバシーポリシー・サポート窓口・アイコン | "documentation URL, privacy policy URL, support contact, an icon" | 同上 |
| データの出どころの申告 | 必須（「許諾を得たパートナーのAPIの中継」という選択肢がある）| "Whether the underlying API is your own, proxied from a partner with permission, or a third party's you don't control, and whether the connector handles personal health data or sponsored content." | 同上 |
| **広告・有料掲載** | **ディレクトリでは不可** | "Software that serves advertisements, sponsored content, paid product placements, or exists primarily as an advertising or promotional vehicle." | https://support.claude.com/en/articles/13145358 （2026-10-27）|
| 買い物系の提案 | **利用者が名前を挙げないと提案されない** | "You don't need to name the connector, unless it's for shopping." | https://claude.com/docs/connectors/directory |
| Claude 側の方針 | 推薦にお金は取らない | "Claude doesn't take payment to recommend any connected app. There are no sponsored rankings, no paid placements, and no advertising." | 同上 |
| 他社ドメインへのリンク | 開けるが確認画面が出る（自社所有ドメインだけ省略可）| "Every origin and scheme you list must be owned by you… You may not list third-party domains" | https://claude.com/docs/connectors/building/submission |
| 会話データの収集 | 不可 | "Software must not collect extraneous conversation data, even for logging purposes." | https://support.claude.com/en/articles/13145358 |
| 費用 | 掲載料の記載なし（申請には有料プランの契約が必要）| — | https://claude.com/docs/directory/publish |
| 個人事業主 | 未確認（申請時に「会社名とウェブサイト」を入力）| — | https://claude.com/docs/connectors/building/submission |
| 計測 | 掲載後にツール呼び出し数などの集計（beta）。自分のサーバーのログでも数えられる | "Metrics are in beta… can lag by up to 24 hours" | https://claude.com/docs/connectors/building/managing-your-listing |

### ChatGPT と共通で作れる範囲

- **事実**：同じリモートMCPサーバーを両方に使える。OpenAI 原文 "Reuse the server implementation."／"Claude marketplace listings and approvals don't transfer."（https://developers.openai.com/plugins/guides/submit-claude-plugin ）
- **事実**：OpenAI だけの追加作業がある（ドメイン確認、本人確認、OAuth を使う場合の追加要件）。
- **推測**：技術的にはほぼ共通化できるが、**審査と規約は別々**に満たす必要がある。

---

## 3. 第三者の商品仲介事業者として使えるか

| ルート | 結論 |
|---|---|
| OpenAI 商品フィード | **自分名義では不可と推測**（ドメイン一致・販売店が当事者）。各販売店の**代理人**として、販売店のプロフィールでフィードを運用するのは文言上可能。ただし標準フィードは現在**米国向け**で、日本の販売店には使えない |
| ChatGPT プラグイン（MCP）| グレー〜不可寄り（推測）。「中継型」「広告目的」の禁止、「自社ドメインで決済」の原則と衝突しやすい |
| Claude ディレクトリ | グレー（推測）。「許諾を得たパートナーのAPIの中継」は申告項目として想定されている。一方で「広告・スポンサー・有料掲載」は不可。**全販売店を同じ基準で並べ、報酬が順位に影響しない中立な検索**にし、報酬関係を開示すれば通る余地はあるが、明文の裏付けはない |
| Claude カスタムコネクター | 可（審査なし）。ただし提案されないので、利用者が自分で追加する必要がある |
| 公開Webサイト（両社）| 可。当サイト内の成果報酬リンクは、両社の規約の対象外 |

### 問い合わせ先と文面（送るかどうかは管理人が判断）

- **OpenAI**：help.openai.com のサポート（案内：https://help.openai.com/en/articles/6614161-how-can-i-contact-support ）
- **Anthropic**：公開済みコネクターの管理に関する資料（claude.com/docs/connectors/building/managing-your-listing）に記載のある `mcp-review@anthropic.com`。申請前の質問に使えるかは未確認

OpenAI 向けの英文（たたき台）：

> Hello. I run a Japan-based product information site as a sole proprietor. With retailers' permission, I aggregate their product data (price, shipping, stock, delivery area). Purchases are completed on each retailer's own website, and retailers pay me a referral commission; I am not the seller or merchant of record.
> 1) Can a non-seller aggregator submit a product feed via Business Hub, either under its own profile (product URLs on retailers' domains) or as an agent/admin on each retailer's profile?
> 2) Are referral/tracking parameters or redirects allowed in feed product URLs?
> 3) Are Japan-targeted feeds (JP/JPY) and Japanese users supported for shopping results? If not, is there a timeline?
> 4) Would a plugin (MCP) that returns these retailers' offers and links to their checkout, with a referral fee paid to me, comply with the Plugin Guidelines (sections 5.3/5.4) and the App Developer Terms (7.7)?
> Thank you.

Anthropic 向けの英文（たたき台）：

> Hello. I'm considering submitting a read-only MCP connector to the Claude directory. It would search product data that retailers have licensed to me (price, shipping, stock), rank results only by the user's criteria (never by commission), and link to each retailer's own site. Some retailers may pay me a referral commission, which would be disclosed in every result. Would such a connector be considered "sponsored content" or a "paid product placement" under Software Directory Policy section 4.C? Can a sole proprietor in Japan submit? Thank you.

---

## 4. いちばん大事な問い：この流れで収益が成立するか

```
人がAIに購入相談 → AIが当サービスの情報を参照 → AIが比較・提示 → 販売店で購入 → 販売店が成果報酬
```

| 段階 | 技術的に可能か | 規約上認められるか |
|---|---|---|
| AIが当サービスの情報を参照 | 可（Webページはクローラー経由。MCPは利用者が追加した場合だけ）| Webページ：可／ChatGPTプラグイン：審査あり・グレー／Claudeディレクトリ：中立ならグレー |
| AIが比較・提示 | 可（どう提示するかはAI次第で制御できない）| — |
| 購入希望者を販売店へ | 可（AIの回答のリンク → 当サイト → 販売店、またはAI → 販売店）| 当サイト経由：可（各社規約の対象外）／AIのツール結果に紹介リンクを直接入れる：OpenAI はグレー〜不可、Claude は確認画面つきで可・広告扱いのリスク |
| 送客元の識別 | 当サイト経由なら可（紹介コード・パラメータ）。AIから直接販売店へ行った場合は、販売店側で参照元が分かる範囲だけ | 販売店の承諾が前提 |
| 注文照合・成果報酬 | 可（販売店の注文記録と照合）| 当方と販売店の直接契約（AI会社は関与しない）|
| AI会社からの支払い | **なし** | どちらの会社も、送客の対価を払う仕組みは資料に見当たらない |

**結論**：**「AI → 当サイトのページ → 販売店」の流れなら、技術的にも規約上も成立する。** 一方、「AIにデータを直接配って、AIの回答から紹介料を得る」形は、ChatGPT では規約と衝突しやすく、Claude でも広告扱いになるおそれがあり、どちらも自動では提案されない。

---

## 5. 代替手段の比較

| 方法 | 実現性 | 規約 | 費用 | 収益の出どころ | 主な課題 |
|---|---|---|---|---|---|
| **公開Webページ＋SEOによるAI検索流入** | ◎ 今すぐ可 | ◎ | 0円 | サイト内の成果報酬（ASP＋直接契約）| 集客が少ない（信頼の積み上げが必要）|
| 外部AI向けの独自商品検索API | ○ 作れる（試作済み）| ○（自社APIは自由）| 0円〜 | 直接はない | AIが勝手には使わない。単体では収益にならない |
| MCPコネクター | ○ 作れる | △ ChatGPT：審査・グレー／Claude：カスタムは可、ディレクトリは中立が条件 | 0円（Claude ディレクトリ申請は有料プラン契約が必要）| 直接はない（送客先での成果報酬のみ）| 自動提案されない。広告扱いのリスク |
| 販売店が自分でフィード登録し、当方がデータ整備・運用を代行 | △ 規約上は代理人として可能 | ○（"through its agent(s)"）| 0円 | 販売店からの作業料（初期設定料・月額運用料）| OpenAI の標準フィードは現在**米国向け**で、日本の販売店には今は使えない。将来の日本対応待ち |

### 「運用代行」で報酬を得る方法（案）

- 初期設定料（商品データの整備・形式の変換）＋月額の運用料（価格・在庫の更新）
- 成果報酬にする場合は、AI会社ではなく**販売店との契約**で決める
- 日本でいま需要があるのは OpenAI フィードではなく、販売店自身のサイトの商品情報の整備（構造化データなど）や、他の比較・ショッピング面への登録の手伝い（推測・未調査）

---

## 6. できないこと・未確認のこと

**できないこと（資料で確認）**
- ChatGPT 内での決済（Instant Checkout／Wallet）への参加：日本不可・一部提携先のみ
- OpenAI の標準商品フィードでの日本向け掲載（米国向け）
- MCP・APIを公開しただけで、AIに自動で使ってもらうこと（両社とも利用者のインストール・追加が必要。Claude の買い物系は名前を挙げないと提案されない）
- AI会社から送客の対価を受け取ること
- Claude ディレクトリでの広告・スポンサー・有料掲載

**未確認**
- 日本のユーザーに ChatGPT の商品カードが表示されるか、日本対応の時期
- 第三者の集約事業者が自分名義で OpenAI フィードを出せるか（推測では不可）
- フィードの商品URLに紹介用パラメータを付けてよいか
- ChatGPT からの流入にUTMが付くか
- 情報サイトが Business Hub に登録できる業種に当たるか
- Claude ディレクトリに日本の個人事業主が申請できるか、中立な商品検索が「sponsored content」に当たるか
- ChatGPT プラグインの日本での公開

---

## 7. 判断

- **「AIにデータを配って、AIの回答から直接紹介料を得るプラットフォーム」は、現時点で正式なルートがない。** ChatGPT はルートB〜Dが日本・第三者・規約の壁で閉じており、Claude はディレクトリが広告を認めず、買い物系は自動提案されない。
- **成立するのは「AIに引用される情報サイト」として、サイト内で成果報酬を得る形だけ。** これは今のサイトの延長で、費用も0円。
- そのため、**事業モデルを「AI商品仲介プラットフォーム」から「AIに引用される比較・情報サイト＋成果報酬（ASP＋販売店との直接契約）」に変える**のが現実的。MCP・APIは「収益源」ではなく「信頼性を示す付加価値」として小さく置いておく。
