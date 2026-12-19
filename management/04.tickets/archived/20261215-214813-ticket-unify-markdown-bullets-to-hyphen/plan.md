# 作業計画

## 合意した仕様

### 1. 変換対象とファイル内訳

配布原本・公開および仕様ドキュメント・自動テスト・ルート文書に含まれる Markdown 箇条書き記号を `* ` から `- ` へ全面統一する（対象計 66 ファイル：Markdown 63 ファイル＋テストコード 3 ファイル）。

* **配布原本（`template/`：35 ファイル）**：
  * `template/AGENTS.md`（1 ファイル：14 行）
  * `template/.agents/skills/*/SKILL.md`（15 ファイル：157 行）
  * `template/management/01.manual/*.md`（4 ファイル：24 行＋`markdown` フェンス内 10 行）
  * `template/management/templates/*.md`（5 ファイル：22 行）
  * `template/management/templates/optional-skills/`（7 ファイル：単一 `.md` 5 件＋`aico-write-markdown/SKILL.md` 21 行＋`references/writing-guide.md` 引用内 7 行）
  * `template/management/templates/workers/worker-{high,middle,low}.md`（3 ファイル：19 行）
* **インストーラー文書（`installer/`：1 ファイル）**：
  * `installer/migrations/README.md`（1 ファイル：9 行）
* **公開・仕様ドキュメント（`docs/`：25 ファイル）**：
  * `docs/01.tips/`（3 ファイル：通常 33 行＋引用内 7 行＋`markdown` フェンス内 38 行）
  * `docs/02.policy/`（9 ファイル：117 行）
  * `docs/03.spec/`（9 ファイル：527 行）
  * `docs/04.user-guide/`（4 ファイル：`template/management/01.manual/` とバイト完全一致を維持）
* **ルート文書（2 ファイル）**：
  * `README.md`（18 行）
  * `AGENTS.md`（**`<!-- AICO:BEGIN -->` 〜 `<!-- AICO:END -->` マーカー外のみ** 4 行。マーカー内は配布原本分離規約に従い未変更とし、リリース前の `tools/aico.sh update --source .` による自己適用へ委ねる）
* **自動テスト（`tests/`：3 ファイル）**：
  * `tests/test_daily_scripts.py`・`tests/test_lifecycle.py`・`tests/test_user_guide.py`

### 2. 変換ルールと誤変換防止

* **通常の箇条書き行**：`^([ \t]*)\* ` → `\1- `（ネスト箇条書きおよびチェックボックス `* [ ]` / `* [x]` を含む）。
* **引用ブロック内の箇条書き行**：`^([ \t]*>[ \t]*)\* ` → `\1- `（`aico-write-markdown/references/writing-guide.md` および `docs/01.tips/write-markdown.md` 各 7 行）。
* **コードフェンス内**：言語識別子が `markdown` のフェンス内のみ `^([ \t]*)\* ` → `\1- ` を適用する（`01.getting-started.md`・`04.user-guide.md`・`ai-agent-tips.md`・`recommended-agents-md.md`）。`markdown` 以外のコードブロック（例：`01.getting-started.md` の `.gitattributes` 例における `*.md` 等）は変換しない。
* **非箇条書き記法の非破壊**：強調（`**...**`）・斜体（`*...*`）・水平線・ファイルグロブ・計算記号等は変換対象外とし破損させない。

### 3. 文書作成規約・仕様記述の更新と後方互換維持

* **`aico-write-markdown`（`template/management/templates/optional-skills/aico-write-markdown/SKILL.md` L61）**：`* **箇条書き記号の統一**：箇条書き記号は `- ` を標準とし、同一ファイル内で統一すること。` へ更新する（ファイル行数は現行 73 行を維持し、`test_user_guide.py` の 65〜75 行予算に収める）。
* **`docs/01.tips/write-markdown.md`**：`### 改行・体言止め・記号の用途` 配下へ `#### 箇条書き記号` を追加し、箇条書き記号は `- ` を標準とし同一ファイル内で統一する旨を明記する。
* **`docs/03.spec/06.skills.md`（4.3 節）**：表内「文とリスト」または「文字コード・改行・表セル・リスト」の要点へ `- ` 標準および同一ファイル内統一を反映する。
* **後方互換のため意図的に維持する箇所**：
  * `template/management/scripts/doctor.py`（`UNCHECKED_AC_RE`）および `ticket_status.py`（`CHECKLIST_RE`）の `^\s*[-*]\s+...` 両対応。
  * `docs/03.spec/07.scripts.md`（L303）・`docs/04.user-guide/04.user-guide.md`（L198）の未チェック検出構文例 `（- [ ] / * [ ]）`。
  * `docs/01.tips/ai-agent-tips.md`（L62）の一般構文説明 `（-  や * ）`。

### 4. 対象外（スコープ外）

* ルート直下の運営領域（`AGENTS.md` マーカー内・`CLAUDE.md`・`.agents/`・`.claude/`・`.github/`・`.codex/`・`management/01.manual/`・`management/templates/`・`management/scripts/`・`tools/`）。リリース前の自己適用（`tools/aico.sh update --source .`）で一括反映する。
* 既存の過去管理記録（`management/02.discussions/`・`03.adr/`・`04.tickets/`・`05.runbooks/`）および `CHANGELOG.md`（過去リリース履歴保持のため）。
* `doctor.py`・`ticket_status.py` における旧来 `* [ ]` / `* [x]` 互換サポートの削除。

## ステップ一覧

* [x] `template/`（35 ファイル）・`installer/migrations/README.md`（1 ファイル）の `* ` 箇条書き（通常・引用内・`markdown` フェンス内）を `- ` へ変換し、`aico-write-markdown/SKILL.md` の規約を更新する
* [x] `docs/`（25 ファイル）・ルート文書（`README.md`・`AGENTS.md` マーカー外）の `* ` 箇条書きを `- ` へ変換し、`docs/01.tips/write-markdown.md`・`docs/03.spec/06.skills.md` を更新する（`docs/04.user-guide/` と `template/management/01.manual/` のバイト完全一致を維持）
* [x] `tests/test_daily_scripts.py`・`tests/test_lifecycle.py` の `- [ ]` / `- ` 期待値適合更新（`doctor.py` / `ticket_status.py` の旧 `* [ ]` 後方互換確認を含む）と、`tests/test_user_guide.py` への `* ` 再混入防止回帰テスト追加を行う
* [x] 対象全ファイルの `* ` 残存 0 件スキャン・非箇条書き記法の非破壊差分確認・UTF-8/LF/Markdown 構造チェック・`doctor.py --strict` を実施する
* [x] `python3 -m unittest discover -s tests -v`（Linux）および Windows 11 検証 VM（`ssh win11`：管理者権限＋`gsudo -i Medium` 一般権限）で全件通過を確認する

## 検証方針

### 自動テスト観点

* **文書同期・回帰（`tests/test_user_guide.py`）**：
  * `docs/04.user-guide/` と `template/management/01.manual/` の全 6 ファイルのバイト完全一致。
  * `template/AGENTS.md`（40 行以内）・`aico-write-markdown/SKILL.md`（65〜75 行）・`references/writing-guide.md`（90〜100 行）の行数予算と構造チェック通過。
  * 追加回帰テスト：対象全 Markdown（`template/`・`docs/`・`installer/`・`README.md`・`AGENTS.md` マーカー外）で通常・引用・`markdown` フェンス内の `* ` 箇条書き残存が 0 件であること、および `aico-write-markdown/SKILL.md` が `- ` 標準を明記していること。
* **日次・ライフサイクル（`tests/test_daily_scripts.py`・`tests/test_lifecycle.py`・`tests/test_lib.py`）**：
  * 新規起票・計画・PR テンプレートの `- [ ]` 展開、`update_changed_files.py` / `doctor.py` AC チェックゲート（`- [ ]` の新規作成時と既存 `* [ ]` 後方互換の双方）、および `custom/skills/` オーバーレイ注入テストの全件通過。

### 変換品質チェック

* 対象 63 Markdown ファイルの残存 `* ` 箇条書き（通常・引用・`markdown` フェンス内）が **0 件**であること。
* `git diff` において行頭箇条書き記号以外の意図せぬ改変（強調・斜体・非 `markdown` コードブロック・`AGENTS.md` マーカー内・ルート運営領域）が **0 件**であること。
* `uv run management/scripts/doctor.py --strict --json` が `OK=9 / WARN=0 / ERROR=0` で通過すること。

### 対象環境

* **Linux（Ubuntu）**：`python3 -m unittest discover -s tests -v` を実行し、全件通過を確認する。
* **Windows 11 検証 VM（`ssh win11`・`C:\Users\sasaki\data\aico`）**：作業内容を転送して管理者権限および通常ユーザー権限（`gsudo -i Medium`）で `uv run -m unittest discover -s tests -v` を実行し、検証後に作業ツリーと一時ファイルをクリーンな状態へ戻す（既知の `WinError 1314` シンボリックリンク権限スキップがある場合は実測結果を記録する）。

## 判断ログ

* **`CHANGELOG.md`・過去管理記録を対象外とする理由**：過去の履歴記録まで書き換えると変更差分が膨大になり履歴改変を招くほか、配布原本分離規約とも整合するため、配布原本・公開/仕様文書・ルート文書（マーカー外）に対象を限定した。
* **引用内（`> * `）および `markdown` フェンス内も変換し、非 `markdown` フェンスを除外する理由**：コピペ用の例示（`recommended-agents-md.md` や `ai-agent-tips.md`・`writing-guide.md`）まで `- ` に統一して一貫性を保つ一方、`.gitattributes` 例の `*.md` 等の誤変換を防ぐため `markdown` 識別子付きフェンスのみに限定する。
* **`doctor.py` / `ticket_status.py` の `[-*]` 両対応を維持する理由**：すでに導入済みの既存プロジェクトにある `* [ ]` チェックリストとの後方互換を保つため。
* **設計フェーズ省略を推奨する理由**：本チケットは新機能・CLI・スキーマ追加を伴わない表記およびテンプレート記号の統一であり、合意仕様から直接 `implementation / working` へ進めるのが適切であるため。
