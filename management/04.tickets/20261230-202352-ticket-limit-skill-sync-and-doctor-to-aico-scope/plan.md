# 作業計画

## 合意した仕様

[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) および調査メモ [001-impact-analysis.md](notes/001-impact-analysis.md) にもとづき、以下を仕様とする。

### 1. スキル同期・削除・診断の `aico-*` 限定化

- **同期と掃除（`_lib/agents_sync.py`・`sync_agents.py`）**：
  - `.agents/skills/` の収集・ミラー同期・同期先（`.claude/skills/`・`.github/skills/`）の孤児削除・空ディレクトリ掃除は `aico-*` 実ディレクトリ配下のみを対象とし、非 `aico-*` 独自スキルには一切触れない。
  - `_plan_skills_and_overlays()` のコアスキル `SKILL.md` 処理（`agents_sync.py` L801）にもオプショナルスキル側（L718）と同等の `not dst_md.is_symlink()` ガードを追加し、シンボリックリンクの追跡読込・上書き・同期を防ぐ（`aico-*` の `SKILL.md` シンボリックリンク異常は `doctor.py` および `plan.errors` で検知する）。
  - `.agents/skills/aico-*` 内の読込不可ファイルは初期走査で番兵を保持し、オプショナルスキルの展開・無効化削除およびコアスキル処理の完了後に最終 `effective_skills` へ残存する読込不可エントリのみをエラー計上する（無効化済みオプショナルスキル残存や孤児破損ファイルの自己修復を阻害せず、重複エラーを防ぐ）。
  - 上記のエラー振分けでは、トップレベル `aico-<name>/SKILL.md` のみを `plan.skill_md_errors` へ入れ、ネスト `SKILL.md` を含むその他の `aico-*` 配下読込不可ファイルは `plan.errors` へ計上する。
  - 同期先ルート（`.claude/skills`・`.github/skills`）自体がシンボリックリンクまたは通常ファイルの場合、ツール有効時は導入先資産の誤削除を防ぐため削除せず `plan.errors`（fail-closed）で停止し、ツール無効化時は触らず保護する。
  - 同期先の `aico-*` 配下にある破損シンボリックリンクおよび同名通常ファイルは孤児削除・無効化削除の対象として安全に除去する。
  - ツール無効化時（`claude` / `copilot` 除外）は `.claude/skills/`・`.github/skills/` 配下の `aico-*` のみ削除対象とし、`aico-*` 削除（`deleted_paths` または `delete_dirs`）が発生した結果として空になった親ディレクトリのみ `stop_roots={repo_root}` まで遡って `rmdir()` する（非 `aico-*` が残っていれば温存し、元々 `aico-*` を含まない空ディレクトリにも触れない）。
  - 独自スキル読込不可時の退避機構（`SyncPlan.unsynced` および `sync_agents.py` 分岐）と関連テストを撤去する。
- **診断（`doctor.py`）**：
  - `.agents/skills/` 自体がシンボリックリンクの場合は `iter_skill_files()` と揃えて実ディレクトリ走査をスキップする（期待 `aico-*` スキル欠落は `agents_sync.py` 側で検知する）。
  - Category 3 の `scripts/`・禁止拡張子検査、Category 4 の `SKILL.md` 規約・UTF-8/LF・frontmatter 検査、Category 5 の `AICO:OVERRIDE` マーカー検査をすべて `.agents/skills/aico-*` 実ディレクトリ限定とする。
  - `aico-*` 実ディレクトリ配下に存在するシンボリックリンク（`scripts`・禁止拡張子・`SKILL.md`）は AIco 管理範囲内の異常として検知対象に含める。
  - 非トップ `SKILL.md` 検査ループと独自スキル向け `NO_FRONTMATTER` / 複雑 YAML `WARN` 分岐を撤去する。
  - `_sync_error_remediation()` に `.agents/skills/aico-` 配下の読込不可エラー向け修復案内（`_ENCODING_REMEDIATION` または `tools/aico update` 復元案内）を追加する。

### 2. `tools/aico update` 時の既存独自スキルコピー移行案内

- `installer/upgrade.py` に `LAST_CUSTOM_SKILL_SYNC_VERSION = (0, 5, 1)` を定義し、`cur_t <= (0, 5, 1) < tgt_t` を満たすアップグレード時（`--dry-run` 含む）のみ、Step 2 開始前（事前検証通過後・`aico_version` 更新前）に検出を実行する。
- 検出条件は、`cur_manifest["tools"]` の有効／無効にかかわらず実在する `.agents/skills`・`.claude/skills`・`.github/skills` の各ルートと直下エントリのすべてが `is_dir() and not is_symlink()` を満たす非 `aico-*` ディレクトリとし、原本側と同期先側の双方に存在する同名スキルを抽出する（導入先が既にシンボリックリンクで管理しているスキルは誤検知しない）。
- 通知粒度は検出スキルごとに 1 件（残存コピー先一覧を列挙）とし、自動削除せず `warnings` 本文自体へ各自管理への移行案内文を含めて出力する（正常完了時は `--json` / `--pretty` 含め `status: "warn"`・終了コード `0`・`warnings` 配列として欠落なく出力する）。
- `UpgradeError` に `warnings` リストを任意保持できるように拡張し、Step 4（`sync_agents.py` / `rebuild_indexes.py`）または Step 5（`doctor.py`）が失敗して `UpgradeError` で終了する場合も `except UpgradeError` で JSON の `warnings` 配列およびテキスト出力へ検出済みの移行案内を必ず出力する（`aico_version` 更新後の失敗で移行案内が永久に失われるのを防ぐ）。
- 同版再実行や `0.5.1` より新しい版同士の更新、および `doctor.py` では警告を出さない。

### 3. `GEMINI.md`・`.github/copilot-instructions.md` 存在 `WARN` 撤廃

- `doctor.py` Category 3 から両ファイルの存在のみを理由とする `WARN` ブロックを削除する。
- ポリシー・仕様書では両ファイルの共存を許容しつつ、共通規約の重複記載を避ける運用指針として記述を整える。

### 4. 管理ルート配下の導入先任意領域の検査・書換除外

- `_lib/validation.py` へ `resolve()` 前の論理相対パスのみで分類する共通ヘルパー（`classify_managed_markdown` / `is_managed_markdown`）を新設し、既存の `resolve()` 依存の `detect_record_kind()` に頼らず管理対象 `.md` をホワイトリスト判定する。
- 論理相対パスによる管理対象 `.md` の範囲は以下のとおりとする。
  - 除外先行：`custom/` 配下は常に非対象とする。
  - 管理記録・一覧：`index.md`、`02.discussions/(index.md|(archived/)?*.md)`、`03.adr/(index.md|(archived/)?*.md)`、`04.tickets/(index.md|(archived/)?<ticket>/(index.md|plan.md|notes/*.md|review/index.md|review/findings/*.md))`、`05.runbooks/(index.md|(archived/)?<rb>/(runbook.md|records/(archived/)?<rec>/(index.md|review/index.md|review/findings/*.md)))`。
  - マニュアル・テンプレート：`01.manual/**/*.md`（Cat 6・Cat 7・`archive_record.py` 対象）、`templates/**/*.md`（Cat 6 のみ対象）。
  - 上記以外（チケット `artifacts/**`、Runbook 実施記録の `index.md`・`review/` 以外の添付物、`custom/**`、その他任意配置 `.md`）はシンボリックリンクを含めすべて非対象とする。
- 管理対象論理パス上のシンボリックリンク境界：
  - `doctor.py` Cat 6・7 の管理対象走査条件を `p.is_file() or p.is_symlink()` とし、管理対象論理パス上のシンボリックリンクは破損・リポジトリ外・リポジトリ内を問わず通常ファイル違反（`ERROR`）として報告し、任意領域のシンボリックリンクは無視する。
  - `_lib/markdown_links.py`（`archive_record.py` の `plan_link_rewrites_for_move`）は、管理対象論理パス（記録・一覧・`01.manual/`）上の `not is_symlink()` な通常ファイルのみを走査・書換対象とし、移動対象フォルダ配下の任意領域 `.md` も含めて書き換えない（任意領域内の相対リンクはアーカイブ時に自動追従しないトレードオフを仕様書 `07.scripts.md`・`02.records-and-templates.md` へ明記し、管理対象 `.md` の非 UTF-8 は従来どおり fail-closed で停止する）。

### 5. 対象外（別チケットへ分離）

- `CLAUDE.md` のマーカー共存化および `AGENTS.md`・`.gitattributes` のマーカー外改行コード保持は [20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence](../20261230-202352-ticket-preserve-eol-and-claude-md-marker-coexistence/index.md) のスコープとし、本チケットでは変更しない。

## ステップ一覧

- [x] 1. ポリシー（`docs/02.policy/`）・仕様書（`docs/03.spec/01`, `02`, `05`, `06`, `07`, `08`）・ユーザーガイドおよびテンプレートマニュアル（`docs/04.user-guide/`・`template/management/01.manual/`）の T1 対象箇所を更新する
- [x] 2. `template/management/scripts/_lib/agents_sync.py`・`sync_agents.py` を `aico-*` 限定同期・削除・無効化掃除・symlink 境界対応へ改定し、`plan.unsynced` を撤去する
- [x] 3. 論理パス基準の AIco 管理対象 `.md` 判定ヘルパーを `_lib/validation.py` へ導入し、`doctor.py`（Category 3・4・5・6・7 および `_sync_error_remediation`）と `_lib/markdown_links.py` を更新する
- [x] 4. `installer/upgrade.py` に `cur_t <= (0, 5, 1) < tgt_t` 条件での既存独自スキルコピー移行案内（symlink 除外・非削除・1 スキル 1 件 `warnings` 出力・`--dry-run` 対応）を追加する
- [x] 5. `tests/`（`test_daily_scripts.py`・`test_lifecycle.py`・`test_lib.py`・`test_user_guide.py`）の既存テスト更新・不要テスト撤去・新規テスト追加を行う
- [x] 6. 独立レビューおよび Linux・Windows 11（管理者／通常権限）での全自動テスト通過と `tools/aico doctor --strict` 通過を確認する

## 検証方針

- **自動テスト（Linux）**：`python3 -m unittest discover -s tests -v` 全件通過、`tools/aico doctor --strict` 通過を確認する。
- **自動テスト（Windows 11）**：`ssh win11` 検証環境で管理者権限および `gsudo -i Medium`（通常ユーザー権限）の双方で `python3 -m unittest discover -s tests -v` 全件通過を確認し、検証後に作業ツリーをクリーンへ戻す。
- **ガイド同期確認**：`tests/test_user_guide.py` により `docs/04.user-guide/` と `template/management/01.manual/` のバイト完全一致を確認する。
- **独立レビュー**：設計・実装完了後に `aico-review` で独立コンテキストのワーカーへ委譲し、仕様整合・境界ケース・回帰漏れを検証する。

## 判断ログ

- **移行案内の実装方式（2026-12-30）**：`installer/migrations/` は `warnings` 返却契約がなく連結 BFS で過去版ジャンプ更新が停止するため、`installer/upgrade.py` 本体の `cur_t <= (0, 5, 1) < tgt_t` 判定＋`warnings` 出力方式を採用する（リリース番号に依存せず、初回 1 回のみ `--dry-run` 含め案内できる）。
- **管理ルート任意領域の除外方式（2026-12-30）**：Runbook 実施記録の添付物は固定フォルダ名を持たず記録直下配置が仕様上許可されているため、ブラックリストではなく `detect_record_kind()` ベースの共通ホワイトリスト判定を採用し、`doctor.py` Cat 6/7 と `archive_record.py` の双方へ統一適用する。
