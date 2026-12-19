# 作業計画

## 合意した仕様

ADR（[20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)）に基づき、配布原本（`template/`・`docs/`・`tests/`）を対象に以下の仕様を実装する。  
ルート直下の運営領域（`management/`・`.agents/` 等）は手作業で変更しない（リリース前に `tools/aico.sh update --source .` で自己適用する方針に従う）。

### 1. `template/AGENTS.md` の整備

* **親セッションの委譲基準**：主語「親セッションは」を明記し、サブエージェント起動時は再委譲せず直接遂行する旨を併記する。
  * 原則委譲：途中経過を保持する必要がなく、結論・成果物だけ得られればよい作業（目安：3 ファイル以上の横断調査・編集、試行錯誤を伴う実装・修正、テスト・ビルド等の出力が大きい検証）
  * 必須委譲：独立レビューおよび再確認
  * 親実行の許容：方針判断、人間合意、軽量な管理操作、今後の判断に途中経過が活きる 1〜2 ファイルの確認・軽微な修正
* **スリム委譲規約と入力解決**：
  * 依頼プロンプトは親の会話履歴が引き継がれない前提で、必須 3 語（ゴール・対象範囲・変更可否［読取専用／編集許可範囲］）を冒頭から簡潔に明示し、参照手順書・特有の制約や停止条件・ファイル出力先は必要時のみ添える。
  * 対象 ID 等の入力省略時は「現在ブランチ → 引数／直近文脈 → `aico-ticket-status` 確認」の順で解決する。
* **セッションリセット案内（統一案 1・ルール本体）**：成果物が永続化された節目ややり取りが長引いた工程完了時は、「このまま続行」と「`/clear`（または新規セッション）後に次スキル実行」を並べて案内する。
* **開始時確認の整理**：`## 2. 作業開始時の確認と参照先` を `aico-ticket-status` 起点へ整理し、`management/aico-manifest.json`・`management/index.md` の毎回無条件な重複読込を避ける。

### 2. 全スキル（コア 15・オプショナル 6）の重複除去と個別更新

* **5 項目規約コピペの除去（17 スキル）**：
  * コア 12 スキル：`aico-discuss`・`aico-create-adr`・`aico-doctor`・`aico-ticket-start`・`aico-ticket-plan`・`aico-ticket-design`・`aico-ticket-implement`・`aico-ticket-status`・`aico-ticket-close`・`aico-review`・`aico-review-fix`・`aico-review-recheck`
  * オプショナル 5 スキル：`aico-archive`・`aico-create-runbook`・`aico-feedback`・`aico-runbook-run`・`aico-ticket-pr`
  * 各スキルには工程固有の委譲先ワーカー（`high`/`middle`/`low`）・強制力（必須／原則／必要時）・許可編集範囲のみを残す。
* **3 段階入力解決コピペの除去（12 スキル）**：
  * コア 11 スキル：`aico-ticket-start`・`aico-ticket-plan`・`aico-ticket-design`・`aico-ticket-implement`・`aico-ticket-status`・`aico-ticket-close`・`aico-ticket-cancel`・`aico-review`・`aico-review-triage`・`aico-review-fix`・`aico-review-recheck`
  * オプショナル 1 スキル：`aico-ticket-pr`
  * 省略時は `AGENTS.md` の入力解決規約に従う形へ簡素化する。
* **セッションリセット参照トリガーの配置（4 スキル）**：`aico-ticket-plan`・`aico-ticket-design`・`aico-ticket-implement`・`aico-review-fix` の `## 報告形式` に、ルール本文を書かず `AGENTS.md` のセッションリセット案内を適用するトリガー 1 行を配置する。
* **レビュー編集委譲（案 3-1）への更新（2 スキル）**：
  * `aico-review`（独立 AI レビュー）：対象配下の `review/` に限定してワーカーへ編集を許可し、ワーカー側で `create_review_finding.py` による指摘作成・記入、`record_review_run.py`、`rebuild_indexes.py --scope reviews` まで完結させ、親へは件数・重要度・各指摘の 1 行サマリ一覧・実行環境・未確認事項のみを返す。親セッションは返却結果を受けて `phase_status` 更新と人間への報告・次案内を行う（単一文書レビュー時は従来どおり読取専用）。
  * `aico-review-recheck`：対象配下の `review/` に限定してワーカーへ編集を許可し、ワーカー側で `## 独立再確認結果` 記入・解消指摘の `status: done` 更新・新規指摘作成・`record_review_run.py --kind recheck`・`rebuild_indexes.py --scope reviews` まで完結させ、親へは解消／差し戻し／新規の件数・1 行サマリ・実行環境・未確認事項のみを返す。親セッションは `phase_status` 更新と人間への報告・次案内を行う。

### 3. ワーカー定義の更新

* `template/management/templates/workers/worker-{high,middle,low}.md` を更新する。
* 旧 5 項目記述をスリム委譲規約（ゴール・対象範囲・変更可否等）と再委譲禁止（直接遂行）へ整合させる。
* **返却プロトコル**（短文サマリ返却：結論・作成／変更ファイルパス・実行環境・未確認事項、長文結果・コマンド生ログの許可ファイルへの外出し）と**共通停止条件**（仕様矛盾・許可範囲外の変更が必要・解消できないブロッカー時は深追いせず報告して停止）を明記する。

### 4. マニュアル・仕様書・テストの更新

* **マニュアル**（`template/management/01.manual/` と `docs/04.user-guide/` をバイト完全一致で同期更新）：`02.tutorial.md` と `04.user-guide.md` に、節目での `/clear` 活用例と、次工程が明確な場合は作業ブランチ上で次スキルを直接実行できる旨を追記する。
* **ポリシー・仕様書**：`docs/02.policy/06.agent-and-skills.md`、`docs/03.spec/03.workflow.md`、`docs/03.spec/05.agent-config.md`、`docs/03.spec/06.skills.md` を本チケットの仕様へ整合させる（チケット 2・3 の範囲である `aico-write-markdown` の `references/` 分離や `--json` コンパクト化はスコープ外として変更しない）。
* **テスト**：`tests/test_user_guide.py` の `template/AGENTS.md` 行数上限（現行 28 行）を新構成に合わせて更新（目安 45 行以下）し、3 層分担・スリム委譲規約・セッションリセット・旧ボイラープレート除去・4 スキルトリガー・`worker-*.md` 返却プロトコル／停止条件を検証する回帰テストを追加する。

## ステップ一覧

* [x] `template/AGENTS.md` を 3 層分担・親の委譲基準・スリム委譲規約・入力解決・セッションリセットルール・`aico-ticket-status` 起点の開始時確認へ更新する
* [x] `template/management/templates/workers/worker-{high,middle,low}.md` へ返却プロトコル・共通停止条件・スリム委譲整合を反映する
* [x] コア 15 スキル・オプショナル 6 スキルから 5 項目規約（17 スキル）および 3 段階入力解決（12 スキル）の重複を除去し、4 スキルへセッションリセット参照トリガーを配置する
* [x] `aico-review` および `aico-review-recheck` を `review/` 編集許可・ワーカー完結（案 3-1）の手順へ更新する
* [x] `02.tutorial.md`・`04.user-guide.md`（`template/management/01.manual/` と `docs/04.user-guide/` の双方）へ `/clear` 活用例と次スキル直接実行を追記する
* [x] 関連ポリシー・仕様書（`docs/02.policy/06.agent-and-skills.md`・`docs/03.spec/03.workflow.md`・`05.agent-config.md`・`06.skills.md`）を更新する
* [x] `tests/test_user_guide.py` の上限更新・回帰テスト追加を行い、`python3 -m unittest discover -s tests -v` 全件通過を確認する

## 検証方針

* **自動テスト**：`python3 -m unittest discover -s tests -v` を実行し、既存テストおよび追加回帰テストが全件通過することを確認する。
* **実物照合（AC 検証）**：
  * 全 21 スキルに旧 5 項目規約および旧 3 段階フォールバックの重複が残っていないことを `rg` で確認する。
  * `docs/04.user-guide/` と `template/management/01.manual/` のバイト完全一致・禁止用語なし・ソフト改行末尾スペース 2 個をテストで確認する。
  * `template/AGENTS.md` の行数・必須規約・Markdown 構造・リンク整合をテストで確認する。
  * `aico-review` / `aico-review-recheck` の編集許可範囲とワーカー完結手順、4 スキルのリセットトリガー、`worker-*.md` の返却プロトコル・停止条件を実物確認する。

## 判断ログ

* **旧 5 項目規約・3 段階フォールバックのテスト影響**：既存 `tests/` を横断検索した結果、旧 5 項目規約や 3 段階フォールバックの文言を直接アサートしているテストは存在しなかった。一方、`tests/test_user_guide.py` L239 に `template/AGENTS.md` の行数上限アサート（`<= 28`）があるため、本チケットで新構成に合わせた上限更新と回帰テスト追加を行う。
* **他チケットとのスコープ分離**：関連 ADR に含まれるチケット 2（`aico-write-markdown` の `references/` 分離・ディレクトリ型オプショナルスキル）とチケット 3（スクリプト `--json` コンパクト化）に関する仕様書・コード変更は本チケットでは行わない。
