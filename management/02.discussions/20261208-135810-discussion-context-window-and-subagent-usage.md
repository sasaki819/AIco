---
id: 20261208-135810-discussion-context-window-and-subagent-usage
title: コンテキストウィンドウ圧迫要因とサブエージェント活用方針の検討
status: done
created: 2026-12-08 13:58:10
updated: 2026-12-11 08:08:17
tickets:
  - 20261211-080653-ticket-context-policy-subagent-and-session-reset
  - 20261211-080653-ticket-write-markdown-references-and-dir-optional-skills
  - 20261211-080653-ticket-compact-script-json-and-dedup-output
adrs:
  - 20261211-080644-adr-context-optimization-and-subagent-policy
---

# コンテキストウィンドウ圧迫要因とサブエージェント活用方針の検討

## 概要

AIco 導入先プロジェクトでの開発時にコンテキストウィンドウが逼迫する原因を調査し、対策方針を合意した。  
配布原本の全 21 スキル・設定・スクリプトを分析した結果、以下の 5 方針を採用する結論に至った。

* インパクト小の項目（複数ツール展開等）は今回は対応しない
* スキル共通ポリシーを 3 層で分担し、委譲基準・返却プロトコル・レビュー編集委譲を整備する
* フェーズ境界での `/clear` セッションリセット導線を組み込む
* `aico-write-markdown` を用途別の参照条件つきで `references/` 分離する
* 管理スクリプトの `--json` 出力をコンパクト化し、二重出力と開始時確認の重複を解消する

## 背景

AIco を導入したプロジェクトで作業を進めると、毎回の開発でコンテキストウィンドウが逼迫する課題があった。  
サブエージェントを有効活用できていないのではないかという問題意識から、以下の 2 点を調査した。

* 現行のスキル定義におけるサブエージェント指示の実態
* サブエージェント以外にコンテキストを圧迫している構造的要因

## 確認した事実と仮説

### 確認した事実

#### 全 21 スキルのサブエージェント指示状況

配布原本（コア 15 スキル・オプショナル 6 スキル）の委譲指定は以下の通りである。

| 区分 | 件数 | 対象スキル | 記載の特徴 |
| :--- | ---: | :--- | :--- |
| 必須委譲 | 2 | ・`aico-review`（独立 AI レビュー時）<br>・`aico-review-recheck` | 自己追認を禁止し、独立ワーカーへ必須委譲 |
| 積極委譲（基準なし） | 3 | ・`aico-ticket-plan`<br>・`aico-ticket-design`<br>・`aico-ticket-implement` | 「積極委譲」と記載するが、親実行禁止や規模目安なし |
| 任意・推奨 | 12 | `aico-review-fix`・`aico-ticket-close`・`aico-ticket-status` 他 9 件 | 「必要時可」「メインセッションでも可」と親実行を許容 |
| 言及なし | 4 | `aico-create-ticket`・`aico-review-triage`・`aico-ticket-cancel`・`aico-write-markdown` | メタ管理・トリアージ・文書規約のため対象外 |

全スキルおよびワーカー定義を通じて、コンテキスト節約を目的とした委譲基準は未記載であった。  
ワーカーからの返却サイズ上限やファイル外出し規律も規定されていなかった。  
また、`aico-review` はワーカーが指摘全文を親へ返し、親が `create_review_finding.py` とファイル編集を回す構造になっていた。

#### 定量計測結果（配布原本 `template/`）

| 計測対象 | 実測値 | 確認された特徴 |
| :--- | :--- | :--- |
| 初期常駐メタデータ合計 | 約 3,264 文字 | `AGENTS.md`（23 行）・全 21 スキル `description`・ワーカー `description` の合算。単体では軽い |
| 1 チケット完走時のスキル総量 | 509 行 / 19,740 文字 | 基本 9 工程の合計。`create-ticket` 等を含む 12 スキルでは 666 行 / 25,127 文字 |
| `aico-write-markdown` | 176 行 / 9,581B | 全スキル最大のバイト数。`references/` 未使用のまま他 10 スキルから都度参照 |
| 5 項目委譲規約の重複 | 17 スキル / 計 3,502 文字 | 同一の 6 行を各 `SKILL.md` へ複製 |
| 3 段階入力解決の重複 | 12 スキル / 計 2,316 文字 | 同一の 4 行を各 `SKILL.md` へ複製 |
| `references/` の利用数 | 0 件 / 全 21 スキル | 仕様書（`06.skills.md`）の分離方針が未活用 |

#### セッション境界と `/clear` 対応状況

* `template/`・`docs/`・`installer/` の全体に、`/clear` や計画的な新規セッション切替の案内は 0 件であった。
* 別セッション再開（`aico-ticket-status`）は「中断時のリカバリ」としてのみ案内されていた。
* AIco 対応の 4 ツール（Claude Code・Codex・Antigravity・GitHub Copilot）すべてで `/clear` がサポートされていることを確認した。

#### スクリプト出力と開始時確認の冗長性

* 全スキルが `--json` を既定例示しており、`_lib/cli.py` は常に `indent=2` の整形 JSON を出力していた。
* `doctor.py` は `data.checks` と `warnings`/`errors` で同一内容を二重出力し、初期 `worker_models` 未設定の `WARN` 21 件もそのまま展開していた。
* `sync_agents.py`・`update_changed_files.py`・`update_frontmatter.py` にも、フィールドの二重出力や全件展開が存在した。
* `template/AGENTS.md` の開始時確認（`aico-manifest.json`・現在ブランチ・`management/index.md`）と `aico-ticket-status` の取得情報が重複していた。
* 初期導入時は 4 ツールすべて有効かつオプショナル 6 スキルすべて有効のため、3 ディレクトリへ計 63 スキルフォルダが展開されていた。

### 仮説（構造的要因のインパクト分析）

| インパクト | 要因 | 圧迫のメカニズム |
| :--- | :--- | :--- |
| 大 | セッションリセット導線の不在 | 永続化済みの節目でも 1 セッションのまま連続実行しやすく、全工程の履歴が蓄積する |
| 大 | 最大消費工程の親抱え込み | 調査・実装・テスト・修正の委譲が任意のため、大量のソース読込や生ログが親に残る |
| 大 | ワーカー返却のサイズ制御欠如 | 委譲しても長文報告や `aico-review` のファイル編集往復が親コンテキストを膨らませる |
| 中 | `aico-write-markdown` の肥大・反復読込 | NG→OK 例を含む 176 行が記録作成のたびに繰り返し読まれる |
| 中 | スキル共通ボイラープレートの重複 | 5 項目規約と 3 段階入力解決がスキル切替ごとに約 10 回繰り返し読まれる |
| 中 | スクリプト `--json` の冗長・二重出力 | 整形 JSON や重複・全件出力がツール履歴としてセッション後半まで残る |
| 小 | 複数ツールディレクトリ展開・一覧蓄積 | 複数ハーネス同時スキャン時の重複リスクや、長期運用での完了履歴肥大 |

## 議論・合意事項と理由

### 合意 1：インパクト小の項目は対応しない

複数ツールディレクトリ展開や不要オプショナルスキル常駐など、インパクト小の項目は対策対象外とする。  
通常は `aico-manifest.json`（`tools`・`optional_skills`）で制御可能であるためである。

複数人による異種ハーネス併用など manifest で止められない場合もあるが、レアケースとしてコンテキスト消費を許容する。

### 合意 2：スキル共通ポリシーの 3 層分担と委譲・返却設計

委譲基準・返却制御・共通ボイラープレート重複は、すべてスキル共通ポリシーの論点として一体で設計する。  
`AGENTS.md` はワーカー側も読み込むため、主語の明示と役割の 3 層分担を行う。

#### 3 層の役割分担

| 配置先 | 担う責務 |
| :--- | :--- |
| `template/AGENTS.md` | 親セッション向けの最小共通原則（委譲基準・スリム委譲規約・入力解決） |
| 各 `SKILL.md` | 工程固有の委譲先ワーカー・強制力・許可編集範囲のみ（重複コピペは削除） |
| `worker-{high,middle,low}.md` | ワーカー向けの返却プロトコルおよび共通停止条件 |

#### 親セッションの委譲基準

本質（途中経過が今後の判断に活きるか）を主原則とし、検証可能な目安を併記する。

* **原則委譲**：途中経過を保持する必要がなく、結論や成果物だけ得られればよい作業
* **検証可能な目安**：3 ファイル以上の横断調査・編集、試行錯誤を伴う実装・修正、テスト・ビルド等の出力が大きい検証
* **必須委譲**：独立レビューおよび再確認
* **親実行の許容**：方針判断、人間との合意形成、軽量な管理操作、今後の判断に活きる 1〜2 ファイルの確認・軽微な修正

#### スリム委譲規約と停止条件の配置

積極委譲時の親プロンプト肥大と指示衝突を防ぐため、必須要素を冒頭から簡潔に伝える 3 語へ絞る。

* **必須 3 語**：ゴール・対象範囲・変更可否（読取専用／編集許可範囲）
* **必要時のみ添える項目**：参照手順書、特有の制約や停止条件、ファイル出力先
* **再委譲の禁止**：サブエージェントとして起動された場合は再委譲せず直接遂行する

#### ワーカー返却プロトコルと共通停止条件

ワーカー定義（`worker-{high,middle,low}.md`）へ以下の原則を常設する。

* **短文返却**：チャット返却は結論・作成／変更ファイルパス・実行環境・未確認事項の短文サマリに留める
* **ファイル外出し**：長文の調査結果や生ログは許可されたファイル（`notes/`・`artifacts/` 等）へ書き出す
* **共通停止条件**：仕様矛盾・許可範囲外の変更が必要・解消できないブロッカー時は深追いせず報告して止まる

#### レビュー指摘作成のワーカー委譲（案 3-1）

`aico-review` および `aico-review-recheck` では、許可編集範囲を `review/` 配下へ限定してワーカーへ編集を許可する。  
ワーカー自身が `create_review_finding.py` で指摘ファイル作成・記入・一覧更新まで完結させ、親へは件数とサマリ一覧のみを返す。

`aico-review-triage` で親が指摘内容を読む必要は残るが、レビュー時のスクリプト連打とファイル編集の往復トークンを親から排除できる。

### 合意 3：フェーズ境界でのセッションリセット導線

全 4 ツールで `/clear` が利用できる事実を踏まえ、ルール本体を一元化する統一案 1 を採用する。  
工程ごとの負荷は案件により異なるため、使用率を把握している人間側が選べる 2 択提示とする。

* **`template/AGENTS.md`（ルール本体・1 箇所）**：成果物が永続化された節目ややり取りが長引いた工程完了時は、「そのまま続行」と「`/clear`（または新規セッション）後に次スキル実行」を並べて案内する
* **該当 4 スキルの `## 報告形式`**：`aico-ticket-plan`・`aico-ticket-design`・`aico-ticket-implement`・`aico-review-fix` へ「`AGENTS.md` のセッションリセット案内を適用」のトリガー 1 行のみを置く
* **マニュアル（`02.tutorial.md`・`04.user-guide.md`）**：節目での `/clear` 活用例と、次工程が明確な場合は作業ブランチ上で次スキルを直接実行できる旨を追記する

### 合意 4：`aico-write-markdown` の `references/` 分離

ルール縮小を行わずに反復読込を半減させるため、用途別の明確な参照条件つきで 2 層分離する。  
毎回読込と死蔵の双方を防ぐため、対象文書の種類で参照有無を明確に分岐させる。

| ファイル | 規模目安 | 収録内容 | 参照条件 |
| :--- | :--- | :--- | :--- |
| `SKILL.md` | 約 65〜75 行 | 読みやすさ原則の要点・形式規約・AIco 技術要件 | 常時適用。テンプレート付き定型管理記録はこれのみで完結し `references/` は読まない |
| `references/writing-guide.md` | 約 90〜100 行 | 読みやすさ原則の詳説・NG→OK 表現の手本 | テンプレートのない長文の新規執筆時、または既存文書の推敲・リライト・レビュー時のみ参照 |

あわせて、`sync_agents.py` と `doctor.py` をディレクトリ型オプショナルスキル（`optional-skills/<skill-name>/`）へ対応させる。

### 合意 5：スクリプト出力の軽量化と開始時確認の整理

ツール実行履歴の肥大を抑えるため、コンパクト JSON 化と冗長出力の整理を行う。

* **`_lib/cli.py`**：`--json` の既定を 1 行コンパクト JSON とし、人間向けの整形表示は `--pretty` 等のオプションへ分離する
* **`doctor.py`**：初期 `worker_models` 未設定による `WARN` 21 件の集約、および `checks` と `warnings`/`errors` の重複見直し・問題抽出に対応する
* **更新系スクリプト**：`sync_agents.py`・`update_changed_files.py`・`update_frontmatter.py` の二重出力や不要な全件展開を簡素化する
* **開始時確認の整理**：`template/AGENTS.md` の開始・再開時確認を `aico-ticket-status` 起点へ整理し、`aico-manifest.json` や `management/index.md` の重複読込をなくす

## 未決事項

* 各チケット着手時の DoR 合意・詳細スキーマ調整・旧テスト影響の洗い出し

## 関連

* 過去の関連議事録：[20261204-015540-discussion-antigravity-subagent-compat.md](20261204-015540-discussion-antigravity-subagent-compat.md)
* 作成 ADR：[20261211-080644-adr-context-optimization-and-subagent-policy.md](../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)
* 関連 ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](../03.adr/20261204-215304-adr-skill-customization-and-optional-skills.md)
* チケット 1：[20261211-080653-ticket-context-policy-subagent-and-session-reset](../04.tickets/archived/20261211-080653-ticket-context-policy-subagent-and-session-reset/index.md)
* チケット 2：[20261211-080653-ticket-write-markdown-references-and-dir-optional-skills](../04.tickets/archived/20261211-080653-ticket-write-markdown-references-and-dir-optional-skills/index.md)
* チケット 3：[20261211-080653-ticket-compact-script-json-and-dedup-output](../04.tickets/archived/20261211-080653-ticket-compact-script-json-and-dedup-output/index.md)
