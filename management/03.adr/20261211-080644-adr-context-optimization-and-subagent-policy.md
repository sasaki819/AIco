---
id: 20261211-080644-adr-context-optimization-and-subagent-policy
title: コンテキスト効率化のためのサブエージェント運用・セッションリセット・スキル分離およびスクリプト出力方針
status: accepted
created: 2026-12-11 08:06:44
updated: 2026-12-11 08:38:36
superseded_by: null
discussions:
  - 20261208-135810-discussion-context-window-and-subagent-usage
tickets:
  - 20261211-080653-ticket-context-policy-subagent-and-session-reset
  - 20261211-080653-ticket-write-markdown-references-and-dir-optional-skills
  - 20261211-080653-ticket-compact-script-json-and-dedup-output
---

# コンテキスト効率化のためのサブエージェント運用・セッションリセット・スキル分離およびスクリプト出力方針

## 概要

AIco 導入先プロジェクトの開発作業におけるコンテキストウィンドウ逼迫を構造的に解消する。  
以下の 5 方針を採用する。

* スキル共通ポリシーを 3 層で分担し、委譲基準・スリム委譲規約・返却プロトコルを定義する
* レビュー指摘ファイルの作成と一覧更新を独立ワーカーへ委譲する
* フェーズ境界での `/clear` セッションリセット導線を組み込む
* `aico-write-markdown` を用途別の参照条件つきで `references/` 分離する
* 管理スクリプトの `--json` 出力をコンパクト化し、重複出力と開始時確認の重複を解消する

## 背景

AIco を導入したプロジェクトでは、1 チケットの遂行中にコンテキストウィンドウが逼迫する課題が発生していた。  
配布原本（`template/`・`docs/`・`installer/`）の横断調査により、以下の構造的要因を確認した。

* **委譲の曖昧さ**：必須委譲はレビュー 2 スキルのみで、調査・実装・テスト実行を親セッションが抱え込みやすい。
* **返却制御の欠如**：ワーカーの返却上限やファイル外出し規律がなく、`aico-review` でも親側でスクリプト連打とファイル編集を行っていた。
* **共通ボイラープレートの重複**：5 項目委譲規約（17 スキル・計 3,502 文字）と 3 段階入力解決（12 スキル・計 2,316 文字）が各スキルへ複製されていた。
* **セッションリセット導線の不在**：成果物がファイルへ永続化される節目でも、`/clear` や新規セッション切替の案内が 0 件であった。
* **`aico-write-markdown` の肥大**：NG→OK 手本を含む 176 行（9,581B）が単一ファイルのまま他 10 スキルから都度参照されていた。
* **スクリプト出力と開始確認の冗長性**：常時 `indent=2` の整形 JSON に加え、二重出力や全件展開、および `AGENTS.md` と `aico-ticket-status` の取得重複があった。

## 決定事項

既存 ADR（[20261204-215304-adr-skill-customization-and-optional-skills.md](20261204-215304-adr-skill-customization-and-optional-skills.md)）の優先順位・`optional_skills`・オーバーレイ機構は維持する。  
そのうえで、以下の 5 方針を補完・拡張として採用する。

### 1. スキル共通ポリシーの 3 層分担と委譲・返却設計

親セッション・各スキル・ワーカー定義で責務を 3 層に分離し、17 スキルの 5 項目規約コピペと 12 スキルの 3 段階入力解決コピペを削除する。

| 層（配置先） | 担う責務 |
| :--- | :--- |
| `template/AGENTS.md` | ・親セッションの委譲基準（主語を明記）<br>・スリム委譲規約と入力解決の共通原則 |
| 各 `SKILL.md` | ・工程固有の委譲先ワーカー（`high`/`middle`/`low`）<br>・強制力（必須／原則）と許可編集範囲 |
| `worker-{high,middle,low}.md` | ・返却プロトコル（短文サマリ＋ファイル外出し）<br>・共通停止条件 |

#### 親セッションの委譲基準（`template/AGENTS.md`）

`AGENTS.md` はワーカーも読み込むため、「親セッションは」と主語を明記し、サブエージェント起動時は再委譲せず直接遂行する旨を併記する。

* **原則委譲**：途中経過を保持する必要がなく、結論・成果物だけ得られればよい作業
* **検証可能な目安**：3 ファイル以上の横断調査・編集、試行錯誤を伴う実装・修正、テスト・ビルド等の出力が大きい検証
* **必須委譲**：独立レビューおよび再確認
* **親実行の許容**：方針判断、人間合意、軽量な管理操作、今後の判断に途中経過が活きる 1〜2 ファイルの確認・軽微な修正

#### スリム委譲規約と入力解決（`template/AGENTS.md`）

親の会話履歴が引き継がれない前提で、依頼プロンプトの必須要素を冒頭から簡潔に伝える 3 語へ絞る。

* **必須 3 語**：ゴール・対象範囲・変更可否（読取専用／編集許可範囲）
* **必要時のみ添える項目**：参照手順書、特有の制約や停止条件、ファイル出力先
* **入力省略時の解決順**：現在ブランチ → 引数／直近文脈 → `aico-ticket-status` 確認

#### 返却プロトコルと共通停止条件（`worker-{high,middle,low}.md`）

* **短文サマリ返却**：チャット返却は結論・作成／変更ファイルパス・実行環境・未確認事項に留める
* **ファイル外出し**：長文の調査結果やコマンド生ログは許可されたファイル（`notes/`・`artifacts/` 等）へ書き出す
* **共通停止条件**：仕様矛盾・許可範囲外の変更が必要・解消できないブロッカー時は深追いせず報告して停止する

### 2. レビュー指摘作成・一覧更新のワーカー委譲（案 3-1）

`aico-review` および `aico-review-recheck` では、許可編集範囲をチケット配下の `review/`（および Runbook 実施記録のレビュー領域）へ限定してワーカーへ編集を許可する。  
ワーカー自身が `create_review_finding.py` による指摘ファイル作成・記入・一覧更新まで完結させ、親セッションへは件数・重要度・各指摘の 1 行サマリ一覧のみを返す。

### 3. フェーズ境界でのセッションリセット導線（統一案 1）

AIco 対応 4 ツール（Claude Code・Codex・Antigravity・GitHub Copilot）すべてで `/clear` が利用可能であることを踏まえ、ルール本体を一元化する。

* **`template/AGENTS.md`（ルール本体・1 箇所）**：成果物が永続化された節目ややり取りが長引いた工程完了時は、「このまま続行」と「`/clear`（または新規セッション）後に次スキル実行」を並べて案内する
* **該当 4 スキルの `## 報告形式`**：`aico-ticket-plan`・`aico-ticket-design`・`aico-ticket-implement`・`aico-review-fix` へ、ルール本文を書かず「`AGENTS.md` のセッションリセット案内を適用」のトリガー 1 行のみを置く
* **マニュアル（`02.tutorial.md`・`04.user-guide.md`）**：節目での `/clear` 活用例と、次工程が明確な場合は作業ブランチ上で次スキルを直接実行できる旨を追記する

### 4. `aico-write-markdown` の `references/` 分離とディレクトリ型オプショナルスキル対応

既存 ADR の「ルールを縮小せず品質価値を保つ」方針を維持したまま、用途別の明確な参照条件つきで 2 層分離する。

| ファイル | 規模目安 | 収録内容 | 参照条件 |
| :--- | :--- | :--- | :--- |
| `SKILL.md` | 約 65〜75 行 | 読みやすさ原則の要点・形式規約・AIco 技術要件 | 常時適用。テンプレート付き定型管理記録はこれのみで完結し `references/` は読まない |
| `references/writing-guide.md` | 約 90〜100 行 | 読みやすさ原則の詳説・NG→OK 表現の手本 | テンプレートのない長文の新規執筆時、または既存文書の推敲・リライト・レビュー時のみ参照 |

あわせて、`sync_agents.py`・`doctor.py`・インストーラをディレクトリ型オプショナルスキル（`optional-skills/<skill-name>/`）へ対応させる。

### 5. スクリプト `--json` 出力のコンパクト化・重複削減と開始時確認の整理

* **`_lib/cli.py`**：`--json` の既定を 1 行コンパクト JSON とし、人間向けの整形出力は `--pretty` 等のオプションで提供する
* **`doctor.py`**：初期 `worker_models` 未設定による `WARN` 21 件の集約、および `checks` と `warnings`/`errors` の重複見直し・問題抽出を行う
* **更新系スクリプト**：`sync_agents.py`（`changed_files` 重複）、`update_changed_files.py`（`entries` 全件展開）、`update_frontmatter.py`（`frontmatter` 全キー展開）を簡素化する
* **開始時確認の整理**：`template/AGENTS.md` の作業開始・再開時確認を `aico-ticket-status` 起点へ整理し、`aico-manifest.json` や `management/index.md` の重複読込を削減する

## 採用理由

* **誤解釈防止とトークン純減**：主語明記と再委譲禁止によりワーカーの孫委譲を防ぎつつ、全スキルから約 5,800 文字の重複を削減できる。
* **本質と安定性の両立**：途中経過の要否という本質に検証可能な目安を併記することで、過委譲による遅延と親の抱え込みを両方防げる。
* **依頼プロンプトの軽量化**：必須要素を 3 語へ絞り出力先を任意化することで、積極委譲時のプロンプト肥大とワーカー返却原則の衝突を防げる。
* **案内の確実性と一貫性**：`/clear` ルールを `AGENTS.md` に一元化し 4 スキルへトリガーを置くことで、コンテキスト後半での案内漏れと微妙に異なる指示の干渉を両方回避できる。
* **毎回読込と死蔵の防止**：定型記録と新規長文執筆・推敲で `references/` 参照を明確に分岐させることで、品質手本を保ちつつ反復読込を半減できる。

## 採用しなかった案

| 代替案 | 不採用の理由 |
| :--- | :--- |
| 複数ツールディレクトリ展開の削減（インパクト小） | 通常は `aico-manifest.json` で制御でき、異種ハーネス併用はレアケースのため許容する |
| 共通ポリシーを別ファイルへ外出し＋スキルからリンク | 毎回 Read すると消費と手数が増え、読まれない場合は規約が無視される |
| 現行 5 項目規約（出力先必須・期待成果が最後尾）の維持 | 積極委譲時に親プロンプトが肥大化し、ワーカー側の自律的な返却判断とも衝突する |
| レビューワーカーの読み取り専用維持（案 3-2） | 親セッションへ指摘全文・スクリプト連打・ファイル編集の往復トークンが残る |
| `/clear` 導線を `AGENTS.md` のみへ記載（案 A） | コンテキストが膨らんだ終盤に冒頭の指示が埋もれ、案内が漏れやすい |
| `aico-write-markdown` の単一ファイル圧縮（中-1-B） | NG→OK 手本の情報量を落としやすく、将来の他スキル向け `references/` 基盤も整わない |

## 影響と見直し条件

### 影響

* **変更対象**：`template/AGENTS.md`・`template/.agents/skills/`・`template/management/templates/optional-skills/`・`template/management/templates/workers/`・`template/management/01.manual/`・`template/management/scripts/`・`installer/`・`docs/`・`tests/`
* **チケット 1**：スキル共通ポリシー（3 層分担・委譲基準・案 3-1）・セッションリセット導線・開始時確認の整備
* **チケット 2**：`aico-write-markdown` の `references/` 分離とディレクトリ型オプショナルスキル対応
* **チケット 3**：スクリプト `--json` 出力のコンパクト化と二重・全件出力のスリム化（`sync_agents.py` 競合回避のためチケット 2 と直列実施）

### 見直し条件

* 小規模タスクでのワーカー起動遅延・コストがボトルネックになる場合は、委譲目安（3 ファイル以上等）や親実行許容範囲を調整する。
* `references/writing-guide.md` が定型記録時に誤読込される、または新規長文執筆時に参照されない事象が続く場合は、参照トリガー表現を見直す。
* スクリプト `--json` スキーマ変更により導入先連携で互換性課題が生じた場合は、互換オプションや出力モードの追加を検討する。

## 関連

* 議事録：[20261208-135810-discussion-context-window-and-subagent-usage.md](../02.discussions/20261208-135810-discussion-context-window-and-subagent-usage.md)
* 関連 ADR：[20261204-215304-adr-skill-customization-and-optional-skills.md](20261204-215304-adr-skill-customization-and-optional-skills.md)
* 関連ポリシー：[06. エージェント・スキル方針](../../docs/02.policy/06.agent-and-skills.md)
* チケット 1：[20261211-080653-ticket-context-policy-subagent-and-session-reset](../04.tickets/archived/20261211-080653-ticket-context-policy-subagent-and-session-reset/index.md)
* チケット 2：[20261211-080653-ticket-write-markdown-references-and-dir-optional-skills](../04.tickets/archived/20261211-080653-ticket-write-markdown-references-and-dir-optional-skills/index.md)
* チケット 3：[20261211-080653-ticket-compact-script-json-and-dedup-output](../04.tickets/archived/20261211-080653-ticket-compact-script-json-and-dedup-output/index.md)
