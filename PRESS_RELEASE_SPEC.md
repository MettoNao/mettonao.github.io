# プレスリリース／プレスキット 仕様

決定日: 2026-12-20（同日改訂: 素材と ZIP をすべてサイト内に置く方式へ変更）　対象: `FFFF: Fatal Five Finger Fillet`（genman-games.com）

このファイルはリポジトリ直下にあるため GitHub Pages では公開されない（公開対象は `docs/` 配下）。

---

## 1. 調査時点の Drive 構成

`マイドライブ / FFFF-Marketing/`（**フォルダ全体が「リンクを知っている全員が閲覧可」**）

| パス | 中身 | 備考 |
|---|---|---|
| `PressKit/00_Info/` | `FFFF_Press_Info_<言語>.txt` ×10言語 | 2026-12-17 更新。発売日 2027-01-05、価格、受賞を追記済み。**ファクトシートの原本** |
| `PressKit/01_Logos/` | FFFF_Logo / FFFF_Logo_Black / GenmanGames_Logo（PNG） | |
| `PressKit/02_KeyArts/` | Capsule 各種、LibraryHero、Kuroko、Bosses（PNG） | |
| `PressKit/03_Screenshots/` | `01_FirstRound.png` 〜 `14_TitleScreen.png`（14点） | |
| `PressKit/04_Clips/` | FFFFLaunchPV.mp4、FFFFLaunchPVGreen.mp4（流血を緑にした表現規制版）、Store_GIF_01〜03 | |
| `PressKit/PressKit_Images.zip` | 100 MB（12-19） | 一括DL |
| `PressKit/PressKit_Clips.zip` | 208 MB（12-20） | 一括DL |
| `PressKit/_old/` | 旧 v6 PDF、旧 JPG | ゴミ箱入り |
| `MailImages/`、`Build/`、`Gameplay Video/`、`講談社様ゲームラボ月例賞10月/` | メール用画像、デモビルドZIP、応募資料 | 親フォルダの公開設定を継承している |
| `PressReleases_Drafts（非公開・解禁前原稿）/` | （2026-12-20 新設） | 継承オフ。オーナーのみ閲覧可 |

リリース本文そのものは Drive に単体で存在しなかった。

- 2026-11-10 配信「FFFF launches on Steam December 14 — free demo available now」
  - 英語版: Gmail 送信済み（`contact@genman-games.com` から海外媒体へ個別送信）
  - 日・韓・露・印尼・葡・西語版: Doc `FFFF_プレスリリース_メール原文バックアップ_2026-11-10`（27通の MIME バックアップ）
- 本文中の素材導線は Drive のフォルダ直リンク（Screenshots / KeyArts / Logos / PressKit）

### 見つかった問題

1. 日付付きで公開されているリリースのアーカイブがない。記者が後から参照・引用できない
2. 発売日が 12/14 から 2027/1/5 に変わったが、配信済みリリースにも公式サイトにも反映されていなかった（Steam は 2027/1/5 表示）
3. 記者向けの案内先が Drive の URL で、権限変更・ID 変更に弱い。**中国本土からは Google Drive に接続できない**
4. 連絡先が二つあった（プレス資料は `contact@genman-games.com`、公式サイトは `genman.game@gmail.com`）→ 2026-12-20 に前者へ統一済み
5. FFFF-Marketing 全体がリンク公開になっている。解禁前の原稿を置くと漏れる

## 2. 調査で確認した要件

- 記者が最も重視するのは、トレーラー・素材にすぐアクセスできること。プレスキットは自社ドメインの固定 URL（`/press`）に置き、権限が変わりうる共有フォルダを直接案内しない。全素材を一括で落とせる ZIP をサインイン不要で用意する（[impress.games](https://impress.games/blog/indie-game-press-kit-master-the-basics)、[Steam Page Analyzer](https://www.steampageanalyzer.com/blog/indie-game-press-kit-guide)）
- ファクトシートで基本的な質問に即答できるようにする。ロゴは透過 PNG、スクリーンショットは原寸（同上）
- リリース本文は逆ピラミッド構成。見出し・日付（dateline）・リード・本文・製品情報・素材・連絡先の順。最新のものを上に並べ、年ごとにアーカイブする（[Semrush](https://semrush.com/blog/how-to-write-a-press-release)、[PR Newswire](https://www.prnewswire.com/in/resources/articles/components-of-press-release/)、[NN/g](https://www.nngroup.com/articles/online-press-releases-and-news/)）
- プレスページはトップから 1 クリックで行けるようにする（[5WPR](https://www.5wpr.com/glossary/corporate-newsroom/)）
- 多言語ページは言語ごとに別 URL にし、`hreflang` で相互に結ぶ
- 中国本土では Google Drive と YouTube に接続できない。素材・動画は自社ドメインから配る

### 2.1 無料で全素材をサイト内に置くための制約（GitHub Pages）

| 制約 | 値 | 出典 |
|---|---|---|
| 公開サイトの容量 | 1 GB まで | [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) |
| 転送量 | 月 100 GB（ソフトリミット） | 同上 |
| デプロイ | 10 分でタイムアウト | 同上 |
| 1 ファイル | 50 MiB 超で警告、100 MiB 以上は push 不可 | [About large files on GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) |
| Git LFS | GitHub Pages では配信されない | 同上 |

この制約から、ZIP の作り方を次のように決めた。

- **完成品の ZIP をリポジトリに置く案は不採用**。10 言語 × 3 種類の ZIP を置くと 1 GB を超える。一括 ZIP（308 MB）は 1 ファイル 100 MiB の上限も超える
- **ZIP は閲覧者のブラウザ内で組み立てる**（`docs/press/presskit.js`）。サイト上の個別ファイルを `fetch` で取得し、無圧縮（store）の ZIP にまとめて保存させる。ファイル名は UTF-8（フラグ 0x0800）。PNG・MP4・GIF は既に圧縮済みなので、無圧縮でも容量はほとんど変わらない
- 素材の実体は 1 か所（`docs/press/kit/`）だけになり、10 言語・3 種類の ZIP はすべて同じファイルを参照する
- 最大のファイルは `Store_GIF_02.gif`（63.5 MB）。100 MiB 未満なので、そのまま置ける

転送量の目安: 一括 ZIP（308 MB）だけで数えると、月約 320 回で 100 GB に達する。ソフトリミットなので即停止はしないが、超え続けると GitHub から連絡が来る。

### 2.2 中国からの到達性

- genman-games.com は GitHub Pages の IP（185.199.108–111.153）に解決される。`*.github.io` は中国で断続的に遮断されてきたが、独自ドメインでの配信は影響を受けにくいとされる
- GreatFire Analyzer では genman-games.com は「未テスト」（[en.greatfire.org/genman-games.com](https://en.greatfire.org/genman-games.com)）。**中国本土から実際に開けるかは未検証**
- 確認方法（協力者なし・無料）: 中国国内の複数拠点からアクセスを試す測定サイトを使う。公開後（push 後）に行う
  1. **ITDOG**（itdog.cn）の「HTTP 测速」に `https://genman-games.com/press/zh-hans/` を入れて実行。各省・各回線（电信／联通／移动）の HTTP 状態が 200 で、応答時間が出ればページは届いている
  2. 同じ画面で素材ファイルの URL（例: `https://genman-games.com/press/kit/03_Screenshots/01_FirstRound.png`）も測る。ZIP は個別ファイルの取得の集まりなので、ファイルが 200 なら ZIP も作れる
  3. ITDOG の「DNS 查询」で genman-games.com が 185.199.108–111.153 に解決されるか確認する。別の IP（偽の応答）が返る場合は DNS 汚染
  4. 補助として **boce.com** や **ping.chinaz.com**（站长工具）でも同じ URL を測り、結果が一致するか見る
  5. **GreatFire Analyzer**（en.greatfire.org）で genman-games.com のテストを依頼し、数日後に結果を確認する
  - 判定: 大半の拠点で 200 なら問題なし。タイムアウトや接続リセットが多い場合は遮断・不安定と判断し、4 章の代替策を検討する
  - 限界: 測定サイトはデータセンターからの測定で、家庭回線とは差がある。1 回だけでなく日を変えて 2〜3 回測る
- ページ内の外部依存: なし。CSS・JS・画像・動画・フォント指定はすべて同じドメインから読み込む（外部フォントや CDN は使っていない）。YouTube・Steam・X・Discord へのリンクはあるが、読み込みはしない。Launch PV はサイト内の MP4 を再生する

## 3. 決定事項

### 3.1 置き場所

| もの | 原本（作業場所） | 公開・配布 | 理由 |
|---|---|---|---|
| リリース本文（公開済み） | **リポジトリ** `docs/press/releases/<YYYY-MM-DD>-<slug>/` | genman-games.com | 固定URL・履歴管理・訂正注記ができる |
| リリース原稿（解禁前） | **Drive** `FFFF-Marketing/PressReleases_Drafts（非公開…）/` | 公開しない | リポジトリは公開なので、push した時点で解禁前の内容が漏れる |
| ファクトシート（10言語 TXT） | **Drive** `PressKit/00_Info/*.txt` | `docs/press/kit/00_Info/` に同名で複製し、各言語ページを生成 | 10言語の文面管理は既存の Drive 運用を引き継ぐ |
| 素材（原寸画像・動画・GIF） | **Drive** `PressKit/0x_*/` | `docs/press/kit/0x_*/` に同名で複製 | 中国から Drive に届かないため、配布はサイトから行う |
| ZIP | 作らない | 閲覧者のブラウザ内で生成 | 2.1 の容量制限 |
| サムネイル | 生成物 | `docs/press/kit-thumbs/`（最大 960×720 の JPEG） | 原寸 4K PNG を一覧で読ませない |

`docs/Contents/FFFF_Press_Info_EN.txt` は公式サイト本体用の英語ミラーとして残す。

### 3.2 取得先（記者に渡す URL）

| 用途 | URL |
|---|---|
| **唯一の案内先**（メール署名・Steam・SNS・問い合わせ返信） | `https://genman-games.com/press/`（英語） |
| 言語別プレスキット | `/press/ja/`、`/press/zh-hans/`、`/press/zh-hant/`、`/press/ko/`、`/press/es/`、`/press/pt-br/`、`/press/ru/`、`/press/fr/`、`/press/de/` |
| 個別リリース（英語） | `https://genman-games.com/press/releases/<YYYY-MM-DD>-<slug>/` |
| 個別リリース（他言語） | 同フォルダの `<言語コード>.html`（例: `ja.html`、`ko.html`） |
| トレーラー | `https://genman-games.com/trailer`（既存。YouTube へ転送するので中国からは見られない） |

メールでは Drive の URL を案内しない。その言語の `/press/<言語>/` と該当リリースの URL の 2 本にする。

### 3.3 言語別プレスキットの構成（`tools/build_press.py` が生成）

1. ヘッダー、言語切替（10言語。各言語名はその言語で表記）
2. 冒頭: タイトル、タグライン、ダウンロード／ファクトシートへのボタン、最終更新日、発売日、取材窓口
3. Factsheet: その言語の TXT の FACTSHEET。URL の行は「リンク」にまとめ、メールは `mailto:` にする
4. About: TAGLINE / SHORT / LONG DESCRIPTION / KEY FEATURES（TXT 原文のまま）
5. Press releases: 新しい順。日付・見出し・言語リンク・更新注記
6. Downloads:
   - **一括**（`FFFF_PressKit_<言語>_All.zip`）: ファクトシート（その言語＋英語）、ロゴ、キーアート、スクリーンショット、動画、GIF
   - **動画・GIF のみ**（`FFFF_PressKit_Videos_GIFs.zip`）: MP4 2本、GIF 3点
   - **画像・インフォのみ**（`FFFF_PressKit_<言語>_Images_Info.zip`）: ファクトシート（その言語＋英語）、ロゴ、キーアート、スクリーンショット
   - 個別ファイル: 10言語の TXT と、全素材 1 点ずつ（サムネイル、形式、解像度、容量）
   - JavaScript が無効な環境では ZIP ボタンを出さず、個別ファイルの DL を案内する
7. Video: Launch PV をサイト内の MP4 で再生（`preload="none"`）。YouTube は補助リンク
8. Contact: `contact@genman-games.com`、X、Discord

UI の文言（見出し・ボタン名など）は `build_press.py` の `UI` 辞書にある。事実（発売日・価格・説明文）はすべて TXT から読むので、スクリプト側に事実を書かない。

### 3.4 リリース個別ページの構成

`docs/press/releases/2026-11-10-release-date-and-demo/index.html` を雛形にする。

1. 種別（Press release）／見出し（配信時の件名から `[Press Release]` を除いたもの）
2. 日付（`<time datetime>`）・発信者・言語切替
3. **訂正・更新注記**（配信後に事実が変わった場合のみ。本文は書き換えず、冒頭の注記と製品情報欄の取り消し線で示す）
4. 本文: 配信したメール本文から、宛名・送付の挨拶・結びの依頼文だけを除き、他は原文のまま
5. 製品情報（`dl.press-facts`）、その言語のプレスキットへの導線（`../../<言語>/index.html#assets`）、連絡先、`###`
6. `<head>`: canonical、`hreflang` 相互リンク、OGP、`NewsArticle` の JSON-LD（`datePublished` / `dateModified`）

URL 規則: `<配信日 YYYY-MM-DD>-<英小文字とハイフンの短い要約>`。一度公開した URL は変えない。

### 3.5 更新手順

**ファクトシート・素材を更新するとき**

1. Drive の `PressKit/` で TXT・素材を更新する（10言語の発売日・価格・メールをそろえる）
2. 変更したファイルを `docs/press/kit/<同じフォルダ名>/` に**同じファイル名で**上書きする。フォルダ名とファイル名がそのまま ZIP 内のパスになる
3. 生成する: `python -I -X utf8 tools/build_press.py --updated YYYY-MM-DD`
   - 10言語のページ、サムネイル（Pillow と ffmpeg がある場合）を作り直す
   - 100 MiB 以上のファイルがあると停止する。50 MiB 以上は注意を表示する。`docs/` の合計も表示する
4. 公式サイト本体（`docs/index.html`）の発売日・価格と、`docs/Contents/FFFF_Press_Info_EN.txt` も合わせる
5. 素材を差し替えるたびにリポジトリの履歴が大きくなる。不要な大容量ファイルの差し替えは避ける

**新しいリリースを出すとき**

1. Drive `PressReleases_Drafts` で原稿を作る（英語・日本語は必須、他言語は配信する分だけ）
2. 事実（発売日・価格など）が変わる場合は、先に上の手順でファクトシートを更新する
3. **解禁時刻を過ぎてから** リポジトリに追加する
   - 雛形フォルダをコピーして `docs/press/releases/<日付>-<slug>/` を作り、本文を差し替える
   - `tools/build_press.py` の `RELEASES` の先頭に 1 件追加し、生成し直す
4. push して公開を確認してから、メールを送信する。本文には `/press/<言語>/` と個別リリースの URL を入れる
5. 過去のリリースで事実が古くなったものには、冒頭に更新注記を付ける

### 3.6 Drive 側の運用ルール

- Drive は作業用の原本置き場。記者には案内しない
- `PressKit/` 配下は公開前提。解禁前のものは置かない
- `PressReleases_Drafts` は継承オフで作成済み。共有するときは個別のユーザー招待にする
- Drive 上の `PressKit_Images.zip` / `PressKit_Clips.zip` はサイトでは使わない。残すかは任意

### 3.7 採用しないもの

- **完成品 ZIP の配置**: 2.1 のとおり容量制限に収まらない
- **Git LFS**: GitHub Pages では配信されない
- **外部ストレージ（Cloudflare R2、Releases の添付など）**: 「今のままの構成」から外れる。GitHub Releases の添付は github.com 経由の配信で、中国での到達性も独自ドメインより悪い
- **Drive からの自動取得（Drive API・Apps Script 経由の動的表示）**: AGENTS.md が API の導入を禁じている。中国からも届かない
- **埋め込みフォルダビュー（iframe）**: 表示が遅く、権限エラー時に何も見えない。中国からも届かない
- **RSS/Atom フィード**: 本数が少ないうちは不要。月 1 本を超えたら追加を検討する

## 4. 未決事項（要判断）

1. `FFFF-Marketing` 全体のリンク公開を続けるか。デモビルド ZIP や講談社応募資料も、リンクを知っていれば誰でも見られる状態
2. 発売日変更（2027-01-05）を知らせるリリースを出すか。出す場合は 3.5 の手順で `/press/releases/` に追加する
3. 11/10 リリースの韓・露・印尼・葡・西語版を `/press/` に載せるか。原文は Doc バックアップにあり、同じ雛形の `<言語コード>.html` で追加できる
4. 各言語の UI 文言（見出し・ボタン名）はネイティブ確認をしていない
5. 受賞名の見出し「Awards」は、原本 TXT で日本語以外は英語のまま。翻訳するかは Drive 側で決める
6. 中国本土からの表示・DL は未検証（2.2 の手順で push 後に確認）。遮断・不安定だった場合の代替策は、中国向けに別 CDN を立てる必要があり「今のままの構成・無料」の範囲を外れるため、結果を見てから判断する
