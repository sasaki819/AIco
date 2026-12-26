# 作業計画

## 合意した仕様

### 1. 2 チケット分割方針（Part 1 / Part 2）

変更対象が約 45〜55 ファイルに及ぶため、レビュー規模の適正化と後続チケット依存の先行解除を目的に 2 チケットへ縦割り分割する。

- **Part 1（本チケット `20261223-050409-ticket-pr-only-workflow-mode`）**：
  - `integration_policy` 基盤・ブランチガード・一覧 5 ファイルの静的案内文固定・片方向参照と逆参照（Backlinks）共通ライブラリ・`pr-only` → `local-update` 切替時の双方向参照一括補完・`update` / `upgrade` 対応・マージ方式非依存判定を実装する。
  - 方針および基盤仕様書（`docs/02.policy/05.branching.md`・`docs/03.spec/01.directory-and-naming.md`・`02.records-and-templates.md`・`04.branching.md`・`07.scripts.md`・`08.adoption-and-migration.md`）を更新する。
  - 自動テスト（`tests/test_lib.py`・`tests/test_daily_scripts.py`・`tests/test_lifecycle.py`）を拡充し、Linux および Windows 11 で検証する。
  - 本チケット完了時点で、後続チケット（`20261223-050409-ticket-dashboard-html-json-and-pages`）の逆参照共通ライブラリ依存を解除する。
- **Part 2（後続チケットとして統合ブランチ `main` 反映時に新規起票）**：
  - 本チケットの DoD 完了時点では、下記「Part 2 切り出し仕様・起票対象一覧」が本節へ確定済みであることをもって AC 6 の切り出し要件を達成とし、Part 2 チケット自体の起票は統合ブランチ（`main`）反映後の後続運用で実施する。
  - **起票タイトル案**：保護ブランチ向け PR 型運用（`integration_policy: pr-only`）のスキル・`AGENTS.md`・ワークフロー仕様・ユーザーガイドを更新する
  - **対象範囲**：
    - `template/AGENTS.md`（40 行以内制約を維持し、`integration_policy` 別のブランチ責務と一覧方針を追記）
    - 該当 `template/.agents/skills/aico-*` および `template/management/templates/optional-skills/`（`aico-ticket-plan` の PR サイズ確認観点追加、`aico-create-ticket` / `aico-ticket-start` / `aico-ticket-close` / `aico-ticket-cancel` / `aico-ticket-status` / `aico-discuss` / `aico-create-adr` / `aico-create-runbook` / `aico-runbook-run` / `aico-archive` / `aico-ticket-pr` / `aico-doctor` の `pr-only` 手順反映）
    - 仕様書（`docs/03.spec/03.workflow.md`・`docs/03.spec/06.skills.md`）
    - ポリシー文書（Part 1 の完了確認で、`pr-only` に対応していない記述が見つかったため追加した）
      - `docs/02.policy/01.core-concepts.md` 5 章：ブランチの責務と共有ファイルの更新制限を、統合ポリシー別の記述にする。
      - `docs/02.policy/03.information-management.md` 5 章：`pr-only` では一覧とダッシュボードを自動集計せず、静的な案内文に固定することを加える。
      - `docs/02.policy/02.glossary-and-overview.md` 5.1 節：用語表へ「統合ポリシー」と「管理用ブランチ」を加える。
    - ユーザーガイド（`docs/04.user-guide/` および `template/management/01.manual/` 完全一致同期：作業ブランチは統合ブランチから切る・短命化・「区切って閉じる」手順・PR 型 `update` 手順・`local-update` ⇔ `pr-only` 切替手順・`pr-only` 時の片側 `--remove` 制約・初期設定ウィザードの質問一覧［`01.getting-started.md` Step 2］への統合ポリシー追加）
    - ガイド整合テスト（`tests/test_user_guide.py`）拡充およびクロスプラットフォーム検証
- **対象外**：
  - ルート直下の AIco 運営領域（`management/`・`.agents/` 等）の手作業改造は行わず、次版リリース前の `tools/aico update --source .` へ委ねる。
  - 既存の `update_frontmatter.py:235`（`runbook_record.followups` の許容 5 種別）と `docs/03.spec/02.records-and-templates.md:107` / `_lib/validation.py:744`（`discussion` / `ticket` のみ）の既存不整合は本チケットのスコープ外とし、`_lib/references.py` 側では仕様どおり `discussion` / `ticket` のみを逆参照対象とする。
- **別チケット候補（変更前からある問題）**：実装・レビュー中に見つけたが、本チケットでは直さない。上記「対象外」の `followups` の不整合とあわせて、[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) として起票した。
  - `update.py` がブランチ違反で停止したとき、自身にない `--allow-non-integration` を案内する。
  - `installer/upgrade.py` のステップ 5 が、診断エラー時に `doctor.py` の修復案内を表示しない。
  - `doctor.py` が、自分自身を `parent`・`children` に指定した記録を検出しない。
  - `doctor.py` が記録を読み込めないとき、検査していない一覧鮮度も「正常」と表示する（読込失敗自体は `ERROR` になる）。
  - `_lib/validation.py` の `require_integration_branch()` が、`local-update` で `integration_branch` が `null` かつ detached HEAD のときに通過する。
  - `integration_branch` の前後に空白がある値では、`installer/upgrade.py` がガードを通過し、書き換え後の `rebuild_indexes.py` または `doctor.py` で失敗する。

### 2. マニフェスト設定（`integration_policy`）と後方互換

- `template/management/aico-manifest.json` の `integration_branch` 直下に任意キー `"integration_policy"` を追加する。
- 許容値は `"local-update"`（既定・直接コミット／ローカルマージ型）と `"pr-only"`（PR / MR 専用型）の 2 値とする。
- `schema_version` は `1` を維持する。  
  旧版マニフェストでキー未記載時は `"local-update"` 扱いとし、既存導入先との後方互換を 100% 維持する。
- `template/management/scripts/_lib/manifest.py` に以下を追加し、`validate_manifest()` で型・許容値を検証する（未記載時は正常、非文字列・`null`・空文字・許容値外は `ERROR`）。
  - `INTEGRATION_POLICIES = ("local-update", "pr-only")`
  - `DEFAULT_INTEGRATION_POLICY = "local-update"`
  - `resolve_integration_policy(manifest, *, strict=True) -> str`：キー未記載時は `"local-update"` を返す。  
    不正値（非文字列・`null`・空文字・許容値外）時は `strict=True` なら `AicoError` を送出し、`strict=False` なら既定値 `"local-update"` を返す（`resolve_optional_skills(..., strict=False)` と一貫）。
- **standalone（stdlib-only）制約下の `installer/install.py`・`installer/upgrade.py`**：
  - 両ファイルは単体実行前提のため `_lib/` を import せず、各ファイル内に `INTEGRATION_POLICIES = ("local-update", "pr-only")`・`DEFAULT_INTEGRATION_POLICY = "local-update"` および独立の型・許容値検証ヘルパー（非文字列・`null`・空文字・未知値を fail-closed 拒否）を実装する。
  - `installer/install.py`：ファイル書き込み前（`optional_skills` 事前検証付近）に配布元 `tpl_manifest["integration_policy"]` を検証し（未記載時は `"local-update"` を補完して展開、不正値時は `InstallError` でゼロ書き込み停止）、初期値 `"local-update"` を展開する。
  - `installer/upgrade.py`：現行 `optional_skills` 検証直後（Step 1・ブランチガードより前）に、導入先 `cur_manifest["integration_policy"]`（存在時のみ検証、未記載時は `"local-update"` 扱い）および配布元 `tpl_manifest["integration_policy"]`（存在時のみ検証、未記載時は `"local-update"` 扱い）の双方を fail-closed 検証する（不正値時は `UpgradeError` で停止）。  
    Step 4 では既存値を保持し、欠損時は `integration_branch` の直後へ `"integration_policy": "local-update"` を後方互換補完する（JSON キー順を維持して挿入する）。
  - `installer/upgrade.py` のブランチガードは、現行の `git rev-parse --abbrev-ref HEAD`（detached HEAD 時に非空文字列 `"HEAD"` を返し `pr-only` を素通りする欠陥）を廃止し、`_lib/git_utils.py` と同様に `git symbolic-ref --quiet --short HEAD` を用いて detached HEAD および非 Git 状態を `None`（拒否対象）として判定する。

### 3. ブランチガード仕様（`local-update` / `pr-only`）

- `_lib/validation.py` に以下の 2 関数を定義し、既存シグネチャ後方互換を維持したままポリシー別のブランチ制約を強制する。

```python
def require_integration_branch(
    ctx: AicoContext,
    *,
    allow_non_integration: bool = False,
) -> str | None: ...

def require_non_integration_in_pr_only(ctx: AicoContext) -> str | None: ...
```

- `require_integration_branch()`：`local-update` 時は現行どおり統合ブランチ必須・`allow_non_integration=True` で解除可とする。  
  `pr-only` 時は `allow_non_integration` の値に関わらず統合ブランチ・detached HEAD・非 Git 作業ツリーを `AicoError` で拒否し、解除フラグ案内を含まない `pr-only` 専用エラーメッセージ（例：`PR 型運用（integration_policy: pr-only）では統合ブランチ '<integ>' 上および detached HEAD（または非 Git 環境）での実行は禁止されています。作業ブランチまたは管理用ブランチへ切り替えてから実行してください`）を返す。
- `require_non_integration_in_pr_only()`：`local-update` 時は無検査で `None` を返し、`pr-only` 時のみ統合ブランチ・detached HEAD・非 Git 作業ツリーを上記 `pr-only` 専用 `AicoError` で拒否する。
- `--dry-run` 指定時でも、全変更系スクリプト（`init.py`・`installer/upgrade.py` を含む）でブランチガードを実行する。

| ポリシー | 対象スクリプト（明示列挙） | 使用関数・制約・解除可否 |
| :--- | :--- | :--- |
| **`local-update`** | `create_discussion.py`・`create_adr.py`・`create_ticket.py`・`create_runbook.py`・`create_runbook_record.py`・`archive_record.py`・`rebuild_indexes.py`（`--scope reviews --target` 指定時除く） | `require_integration_branch`：統合ブランチ必須（`--allow-non-integration` で解除可）。現行挙動を 100% 維持する |
| **`local-update`** | `update.py`（`--check` 除く）・`installer/upgrade.py` | 統合ブランチ必須（解除不可）。`installer/upgrade.py` は `symbolic-ref` で detached HEAD も拒否する |
| **`local-update`** | `create_ticket_note.py`・`create_review_finding.py`・`record_review_run.py`・`update_frontmatter.py`・`update_changed_files.py`・`sync_agents.py`（`--check` 除く）・`rebuild_indexes.py`（`--scope reviews --target` 指定時） | `require_non_integration_in_pr_only`：`local-update` では制限なし |
| **`pr-only`** | `create_discussion.py`・`create_adr.py`・`create_ticket.py`・`create_runbook.py`・`create_runbook_record.py`・`archive_record.py`・`rebuild_indexes.py`（**`--scope`・`--target` の有無を問わず全呼び出し**）・`create_ticket_note.py`・`create_review_finding.py`・`record_review_run.py`・`update_frontmatter.py`・`update_changed_files.py`・`sync_agents.py`（`--check` 除く）・`update.py`（`--check` 除く）・`installer/upgrade.py` | 統合ブランチおよび detached HEAD（非 Git 作業ツリー含む）での実行を拒否し、非統合ブランチ（作業ブランチまたは管理用ブランチ）を要求する。強制解除オプションは設けない（`--allow-non-integration` が渡されても拒否する） |
| **`init.py`** | 更新後マニフェストの `integration_policy` に従う | 更新後が `"pr-only"` の場合のみ、`--dry-run` 含め統合ブランチおよび detached HEAD（非 Git 作業ツリー含む）を拒否する（`local-update` → `local-update` および `pr-only` → `local-update` は統合／非統合いずれでも実行可） |

- `create_ticket.py` の JSON / テキスト契約：
  - `--branch` 省略時は従来どおり `feature/{id}` を生成する。
  - 両ポリシー・全分岐で `data["integration_policy"]` および `data["branch_matches_current"]`（`bool`：`current_branch is not None and branch == current_branch`）を常に収録する。
  - `pr-only` かつ `not branch_matches_current` の場合は `status: "ok"` を維持したまま、テキスト出力へ以下を区別して補足案内する。
    - 「作成済みの本チケットを現在ブランチの 1 PR 完結とする場合は、`update_frontmatter.py --file <index.md> --set branch=<現在ブランチ>` で更新してください（次回以降は起票時に `--branch <現在ブランチ>` を指定できます）。起票のみの先行マージとする場合はこのまま進めてください。」

### 4. 一覧 5 ファイルの静的案内文固定と `doctor.py` 鮮度・継続診断

- `_lib/indexes.py` において、`integration_policy == "pr-only"` の場合は一覧 5 ファイル（`management/index.md`・`02.discussions/index.md`・`03.adr/index.md`・`04.tickets/index.md`・`05.runbooks/index.md`）の `AICO:AUTO` ブロックへ以下の確定固定案内文（常体・末尾半角スペース 2 個改行・未存在ファイルへの相対リンクなし）を出力する。
- `04.tickets/index.md` 内の `## 進行中（active）` / `## 完了・中止（closed）` 見出しは `AICO:AUTO` 内にあるため `pr-only` では固定案内文へ置換され、`local-update` 切替時に復元される。  
  `management/index.md` 冒頭の手書き領域は `AICO:AUTO` 外のため保持され、Cat 7 のリンク・Markdown 構造チェックを通過する。
- レコード増減による差分を 0 件とし、個別チケット・Runbook 実施記録配下の `review/index.md`（`findings`）およびチケット `index.md`（`changed-files`）は従来どおり動的生成する。

`PR_ONLY_DASHBOARD_SUMMARY`（`management/index.md` の `summary` ブロック）：

```markdown
PR 型運用（`integration_policy: pr-only`）のため、本ファイルでの自動集計は停止している。  
最新の一覧は各区分ディレクトリ配下の記録原本、またはダッシュボード出力（HTML / JSON）を参照すること。

| 区分 | 一覧 |
| :--- | :--- |
| 議事録 | [02.discussions/index.md](02.discussions/index.md) |
| ADR | [03.adr/index.md](03.adr/index.md) |
| チケット | [04.tickets/index.md](04.tickets/index.md) |
| Runbook | [05.runbooks/index.md](05.runbooks/index.md) |
```

`PR_ONLY_DASHBOARD_ACTIVE_TICKETS`（`management/index.md` の `active-tickets` ブロック）：

```markdown
PR 型運用（`integration_policy: pr-only`）のため、進行中チケットの自動集計は停止している。  
最新状況は `04.tickets/` 配下の記録原本、ダッシュボード出力（HTML / JSON）、または Git サーバーの PR / MR 一覧を参照すること。
```

`PR_ONLY_SECTION_LIST`（`02.discussions` / `03.adr` / `04.tickets` / `05.runbooks` 各 `index.md` の `list` ブロック共通）：

```markdown
PR 型運用（`integration_policy: pr-only`）のため、本ファイルでの自動集計は停止している。  
最新の一覧は本ディレクトリ配下の記録原本、またはダッシュボード出力（HTML / JSON）を参照すること。
```

- `doctor.py` 冒頭の `integration_policy` 解決と不正値時の継続診断方針：
  - `resolve_integration_policy(ctx.manifest, strict=True)` を `try/except AicoError` で包み、不正値時は例外クラッシュさせず `resolved_policy: str | None = None`（出力文字列 `"invalid"`）として全カテゴリを継続診断する。
  - JSON `data` へ `"integration_policy"`（`"local-update"` / `"pr-only"` / `"invalid"`）を追加し、テキスト出力冒頭（`診断モード:` 行の直後）へ `統合ポリシー: <値>` を出力する。
  - Cat 2：`validate_manifest()` により不正値 `ERROR` を報告する（修復案内：`management/aico-manifest.json を修正するか、tools/aico init --integration-policy <local-update|pr-only> を実行してください`）。
  - Cat 6：参照先 ID の実在・種別チェックは常に実行する。ポリシー依存の双方向一致チェックは、`resolved_policy == "local-update"` 時のみ実行し、`resolved_policy == "pr-only"` では免除、`resolved_policy is None`（`"invalid"`）では偽陽性防止のためスキップしてその旨を `[OK]` / 補足メッセージに明記する。
- `check_index_freshness()` および `doctor.py` Cat 7 の振る舞い：
  - `resolved_policy is None`（`"invalid"`）：偽陽性防止のため一覧鮮度チェック（一覧 5 ファイル・`review/index.md`）をスキップし、相対リンク・Markdown 構造チェックのみ実行して「`integration_policy` 不正のため一覧鮮度検査をスキップしました」を明記する。
  - `resolved_policy == "local-update"`：現行（先行チケット `20261223-050409-ticket-ci-doctor-detached-head-fix` 仕様）を 100% 維持する。
  - `resolved_policy == "pr-only"`：`mode_res.mode == "pr" and mode_res.target_branch is None` の場合でも `check_index_freshness()` の呼び出しをスキップせず、一覧 5 ファイルの静的案内文一致を必ず検査する（`review/index.md` の鮮度検査のみスキップし、`review_freshness_skipped = True` で区別する）。
  - `doctor.py` Cat 7 の `remediation` 分岐（ドリフト対象 `s` の種別と現在ブランチで判定）：
    - `s` が `review/index.md`：
      - `mode_res.mode == "pr"`：`tools/aico rebuild_indexes --scope reviews --target <チケットID> を実行してください`
      - `mode_res.mode == "integration"` かつ `resolved_policy == "pr-only"`：`作業ブランチまたは管理用ブランチへ切り替えてから tools/aico rebuild_indexes --scope reviews --target <チケットID> を実行してください`
      - `mode_res.mode == "integration"` かつ `resolved_policy == "local-update"`：現行どおり `tools/aico rebuild_indexes を実行してください`（`is_ambiguous_detached` 時は `--mode pr` ヒント付き）
    - `s` が一覧 5 ファイル（`pr-only` 時）：
      - `current_branch` が非空かつ `current_branch != integ`：`tools/aico rebuild_indexes を実行してください（pr-only では一覧 5 ファイルを静的案内文へ揃えます）`
      - `current_branch == integ` または `current_branch is None`（detached HEAD / 非 Git）：`作業ブランチまたは管理用ブランチへ切り替えてから tools/aico rebuild_indexes を実行してください（pr-only では統合ブランチ上での直接実行は禁止されており、一覧 5 ファイルを静的案内文へ揃えます）`（`is_ambiguous_detached` 時も一覧 5 ファイルズレには `--mode pr` ヒントを付けない）
    - `s` が一覧 5 ファイル（`local-update` 時）：現行どおり。
  - `doctor.py` Cat 7 テキスト出力 OK メッセージの区別：
    - `local-update` で全鮮度検査スキップ：`相対リンク・Markdown構造は正常です（一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップ）`（現行維持）
    - `pr-only` で `review/index.md` のみスキップ：`一覧 5 ファイル（静的案内文）・相対リンク・Markdown構造は正常です（review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップ）`（Cat 7 他項目あり時は「`review/index.md` 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップしました」）

### 5. 片方向参照・逆参照（Backlinks）共通ライブラリ・双方向補完

- 新規モジュール `template/management/scripts/_lib/references.py` を実装する（後続チケット `20261223-050409-ticket-dashboard-html-json-and-pages` の HTML / JSON ダッシュボードが直接利用する共通基盤）。
- **依存方向**：`_lib/references.py` → `_lib/validation.py` の単方向依存とし、循環 import を禁止する。
- **正規キー規約**：`RecordKey = tuple[str, str]` とし、`runbook_record` の別 Runbook 間 ID 衝突を排除するため `canonical_record_key(rec)` を以下のとおり定義する。
  - `runbook_record`：`("runbook_record", f"{rec.runbook_slug}/{rec.record_id}")`
  - その他の種別（`discussion`・`adr`・`ticket`・`runbook`）：`(rec.kind, rec.record_id)`
- **公開型 `ResolvedRelations`**（frozen dataclass）：

```python
RecordKey = tuple[str, str]
BACKLINK_KEYS: tuple[str, ...] = (
    "parent",
    "children",
    "discussions",
    "adrs",
    "tickets",
    "supersedes",
    "followup_from",
)

@dataclass(frozen=True)
class ResolvedRelations:
    kind: str
    record_id: str
    canonical_id: str
    archived: bool
    parent: str | None
    children: tuple[str, ...]
    discussions: tuple[str, ...]
    adrs: tuple[str, ...]
    tickets: tuple[str, ...]
    superseded_by: str | None
    supersedes: tuple[str, ...]
    followups: tuple[str, ...]
    followup_from: tuple[str, ...]
    backlinks: dict[str, tuple[str, ...]]
```

- **公開関数契約**：
  - `canonical_record_key(rec: RecordInfo) -> RecordKey`
  - `build_relations_index(records: Iterable[RecordInfo]) -> dict[RecordKey, ResolvedRelations]`
  - `load_relations_index(management_root: Path, *, include_archived: bool = True) -> dict[RecordKey, ResolvedRelations]`
  - `get_record_relations(relations_index: Mapping[RecordKey, ResolvedRelations], kind: str, canonical_id: str) -> ResolvedRelations | None`
  - `sync_all_bidirectional_refs(ctx: AicoContext, *, timestamp: str, dry_run: bool = False) -> list[str]`
- **`build_relations_index()` の算出規則**：
  - 順方向と逆方向の和集合を重複排除し ID 昇順（`tuple[str, ...]`）で決定的に返す（`local-update` 時代の双方向記録と `pr-only` 時代の片方向記録が混在しても重複しない）。
  - `backlinks` には、対象記録自身の frontmatter に未記載で逆参照から算出された ID 群のみを `BACKLINK_KEYS` の該当キーで格納する（空のキーは含めない）。
  - `followup_from` の逆参照対象は `docs/03.spec/02.records-and-templates.md` と `_lib/validation.py` に合わせ `discussion` および `ticket` のみとし、他種別 ID は無視してクラッシュしない。  
    格納する要素は引き継ぎ元 `runbook_record` の `canonical_id`（`f"{rec.runbook_slug}/{rec.record_id}"`）を重複排除・昇順ソートしたタプルとし、`backlinks["followup_from"]` も同一形式とする。
  - `supersedes` は複数旧 ADR からの置換参照を考慮し `tuple[str, ...]` とする。
  - 複数親矛盾（例：子 C の `parent: P1` と親 P2 の `children: [C]`）が混在してもクラッシュせず、自身の `parent` があればそれを優先（なければ逆算親候補の昇順先頭を採用）して `parent` へ設定し、自身未記載の逆算親候補を `backlinks["parent"]` に保持する。実在しない壊れた参照 ID でもクラッシュさせず、`doctor.py` で検知する。
- `sync_bidirectional_ref()`（`_lib/validation.py`）：
  - 参照先の実在・種別・自己参照禁止チェックは両ポリシー共通で維持しつつ、`integration_policy == "pr-only"` では相手側既存記録への書き戻しを行わず `[]` を返す。
  - **制約**：`local-update` 時代等に双方向記録された参照を `pr-only` で片側だけ `--remove` すると相手側記録が残るため、逆参照（`build_relations_index`）から再出現する。完全解除には双方の記録から除去が必要であることを仕様書・Part 2 ガイドへ明記する。
- **例外として既存記録への更新を維持する操作**：
  - `create_adr.py` / `update_frontmatter.py` の `--supersedes`（旧 ADR を `status: deprecated`・`superseded_by` へ更新する意図的な置換操作）。
  - `create_ticket.py` / `create_discussion.py` の `--followup-from`（`runbook_record.followups` は単方向キーであり記録を失わないため維持）。
  - `archive_record.py` の移動に伴う相対リンク追従（リンク切れ防止のため管理用ブランチ上で従来どおり実施）。
- **`sync_all_bidirectional_refs()` の詳細仕様**：
  - `collect_records(ctx.management_root, include_archived=True)` でアーカイブ済み記録を含めて走査・補完対象とする（アーカイブ済み記録の参照配列および `updated` 補完を許容し、`pr-only` → `local-update` 切替後の `doctor.py` Cat 6 通過を保証）。
  - 補完対象は双方向ペア 4 組（`ticket.parent <-> ticket.children`・`discussion.tickets <-> ticket.discussions`・`discussion.adrs <-> adr.discussions`・`adr.tickets <-> ticket.adrs`）のみとし、`followups`・`superseded_by` は対象外とする。
  - **全書込前の事前検証（fail-closed）**：全記録を走査し、①壊れた参照 ID（不存在・種別違い）、②自己参照、③複数親矛盾（複数親の `children` が同一子を指す競合、および子 C の `parent: P1` に対し別親 P2 の `children` が C を含む食い違いの双方）を 1 件でも検出した場合は、検出エラーをすべて列挙して `AicoError` で停止する（部分更新ゼロ）。
  - **原子的・べき等な一括書込**：事前検証通過後に変更が必要なファイルのみ `updated = timestamp` を付与して `write_text_atomic()` で一括書き込みする（差分なしファイルは不変・完全べき等）。
  - 戻り値は `ctx.repo_root` からの POSIX 相対パス昇順リスト（`dry_run=True` 時は書込予定パス一覧）。
- `doctor.py` Cat 6 の双方向不一致 `remediation`（`local-update` 時）：
  - 欠落系（`children` / `tickets` / `adrs` / `discussions` の片側未登録）：`tools/aico init --sync-refs を実行するか、対象記録の frontmatter を修正してください`
  - 親子食い違い競合（別親への重複登録等）：`親子関係が競合しているため、対象チケットの parent / children を手動または update_frontmatter.py で整合させてください（init --sync-refs では複数親競合を自動解消しません）`
- **`init.py` の厳密な処理順序とエッジケース**：
  - CLI オプション `--integration-policy {local-update,pr-only}` および `--sync-refs` を追加し、対話ウィザードにも `integration_policy` 選択を追加する。
  - `has_setting_args` に `args.integration_policy is not None` および `bool(args.sync_refs)` を含め、TTY 上で `--sync-refs` 単独指定した際に対話ウィザードへ誤遷移させない。
  - 旧マニフェスト（`integration_policy` キー欠損）で `local-update` 維持のまま `init.py` を実行した場合は `"integration_policy": "local-update"` を明示補完して保存する。
  - 既存 `aico-manifest.json` から旧ポリシーを読み取る際は、`resolve_integration_policy(ctx.manifest, strict=True)` を `try/except AicoError` で捕捉し、不正値時は `old_policy = None` として扱う（`strict=True` 未捕捉による修復前クラッシュを防ぐ）。  
    対話ウィザードの既定表示値は `old_policy or "local-update"` とする。
  - 既存 `aico-manifest.json` の `integration_policy` が不正値だった場合、`--integration-policy <有効値>` 指定または対話ウィザード選択による上書き修復を許可する（指定なしで不正値が残る場合は `validate_manifest()` で停止）。
  - **実行順序（fail-closed）**：
    1. `new_manifest` 構築（非対話または対話ウィザード。対話内で `old_policy == "pr-only"` から `"local-update"` へ切り替えた場合も補完フラグを立てる）。
    2. `validate_manifest(new_manifest)`・`integration_branch` 実在確認・`pr_template` 事前検証。
    3. ブランチガード（`new_manifest["integration_policy"] == "pr-only"` 時は `--dry-run` 含め統合ブランチ／detached HEAD／非 Git を拒否）。
    4. `pr-only`（切替後・維持時）と `--sync-refs` の併用を `AicoError` で拒否。
    5. 双方向補完実行条件（`old_policy == "pr-only"` かつ `new_policy == "local-update"`、または `new_policy == "local-update"` かつ `--sync-refs` 指定）を満たす場合、**`save_manifest()` 前に** `sync_all_bidirectional_refs(new_ctx, timestamp=ts, dry_run=True)` で全競合事前検証を実行する（`old_policy is None` からの修復時は自動補完を行わず、必要な場合のみ `--sync-refs` で明示実行する）。
    6. `plan_sync(new_ctx, only="all")` で同期事前検証を実行する。
    7. 書込一式：条件該当時に `sync_all_bidirectional_refs(new_ctx, timestamp=ts, dry_run=args.dry_run)` → `save_manifest()` → `pr_template` 配置 → `apply_sync()` → `rebuild_indexes()`。
    8. 非 `--dry-run` 時に `doctor.py` を実行し、エラー時は各エラーに修復案内を併記する。
  - JSON 出力 `data`（正常時・`--dry-run` 時・`doctor` エラー終了時すべて）へ `"integration_policy"` および `"synced_ref_files"`（未実行時は `[]`、`--dry-run` 時は予定パス一覧）を収録し、`changed_files` へも `synced_ref_files` を重複なく含める。

### 6. マージ方式非依存（merge / squash / rebase）および PR 型 `update` / 切替手順

- 状態・完了判定は Git 履歴（`git branch --merged` 等）に依存せず、チケット `index.md` の frontmatter を基準とする。
- `determine_next_skill()`（`_lib/validation.py`）に `integration_policy: str = "local-update"` を追加し、`ticket_status.py` から渡す。
  - `pr-only` かつ `status in ("done", "cancelled")` 時：統合ブランチ上なら即 `("none", ...)`（統合完了済み・一覧再生成不要）、作業ブランチ上なら `("aico-ticket-close" / "aico-ticket-cancel", ...)`（PR / MR マージ待ち・マージ後の一覧再生成不要）を返す。
- `check_ticket_reflected_in_indexes(ctx, ticket)`（`_lib/indexes.py`）側でポリシー分岐を一元化し、`integration_policy == "pr-only"` 時は `True`（個別チケットの一覧反映不要）を返す。
- `ticket_status.py` はチケット未特定時・特定時の双方の JSON `data` へ `"integration_policy"` を収録する。
- `update.py` / `installer/upgrade.py`：`pr-only` では `tools/aico update --check`（任意ブランチ可）→ 統合ブランチから管理用ブランチ作成 → `tools/aico update` 実行 → PR マージで完了する（Step 4 の `rebuild_indexes.py`・Step 5 の `doctor.py` とも非統合ブランチ上で正常完了する）。
- 切替運用の原則：`integration_policy` の変更は他チケット作業に混ぜず専用コミット／PR で単独実施する。

### 7. Part 1 で更新するポリシー・基盤仕様書

- `docs/02.policy/05.branching.md`：`local-update` / `pr-only` の 2 ポリシー、ゼロコンフリクト 3 原則、成果物と記録の一体管理と「区切って閉じる」方針、マージ方式非依存。
- `docs/03.spec/01.directory-and-naming.md`：マニフェスト仕様へ `integration_policy` を追加する。
- `docs/03.spec/02.records-and-templates.md`：`pr-only` 時の一覧 5 ファイル静的案内文固定および片方向参照・逆参照算出。
- `docs/03.spec/04.branching.md`：`local-update` / `pr-only` のブランチ責務、起票〜統合手順（1 PR 完結／起票のみ先行マージ）、モード切替手順、マージ方式非依存。
- `docs/03.spec/07.scripts.md`：`_lib/references.py` 追加、ブランチガード、対象スクリプト群の `integration_policy` 仕様、必須検証項目。
- `docs/03.spec/08.adoption-and-migration.md`：`install.py`・`init.py`（`--integration-policy`・`--sync-refs`）・`update.py`・`upgrade.py` の `pr-only` 対応とテスト仕様。

## ステップ一覧

- [x] 方針・基盤仕様書（`docs/02.policy/05.branching.md`・`docs/03.spec/01,02,04,07,08`）を `integration_policy`（`local-update` / `pr-only`）仕様へ更新する（`design` フェーズ）
- [x] `template/management/aico-manifest.json`・`_lib/manifest.py`・`_lib/references.py`（新規）を実装し、`integration_policy` 検証・正規キーによる逆参照算出・双方向一括補完を整備する
- [x] `_lib/validation.py`・`_lib/indexes.py` を更新し、モード別ブランチガード・一覧 5 ファイル固定案内文・`check_index_freshness()`・`check_ticket_reflected_in_indexes()`・`sync_bidirectional_ref()` 片方向分岐・`determine_next_skill()` を実装する
- [x] 日次・設定・更新スクリプト群（`init.py`・`update.py`・`rebuild_indexes.py`・`doctor.py`・`ticket_status.py`・`create_*.py`・`update_frontmatter.py`・`update_changed_files.py`・`archive_record.py`・`record_review_run.py`・`sync_agents.py`）へ `integration_policy` 対応を実装する
- [x] `installer/install.py`・`installer/upgrade.py` へ standalone の `integration_policy` 事前検証・`symbolic-ref` ブランチガード・後方互換補完を実装する
- [x] `tests/test_lib.py`・`tests/test_daily_scripts.py`・`tests/test_lifecycle.py` へ `local-update` / `pr-only` 双方の単体・結合・ライフサイクルテスト（merge / squash / rebase 3 方式・切替往復・異常系・衝突含む）を追加する
- [x] Linux および Windows 11（`ssh win11` の `C:\Users\sasaki\data\aico`・管理者権限および通常ユーザー権限 `gsudo -i Medium`）で自動テスト全件通過と `tools/aico doctor --strict` / `tools\aico.bat doctor --strict` 通過を確認し、Windows 側作業ツリーをクリーンへ戻す
- [x] 独立レビュー（設計・実装）を経て Part 1 を完了確定する（完了時点で Part 2 起票内容が `plan.md` §1 に確定済みであることを DoD で確認）
- [x] 統合ブランチ（`main`）反映後の後続運用として Part 2 チケットを起票する（[20261227-010511-ticket-pr-only-skills-and-docs](../20261227-010511-ticket-pr-only-skills-and-docs/index.md)）

## 検証方針

- **単体テスト（`tests/test_lib.py`）**：
  - `resolve_integration_policy` / `validate_manifest`（未記載時既定値・許容値・非文字列 / `null` / 空文字 / 未知値）を検証する。
  - `build_relations_index` / `canonical_record_key`（全参照種別・混在重複排除・`backlinks`・別 Runbook 間同 ID `runbook_record` 衝突解消・`include_archived` / `archived` 属性・`followup_from` 種別限定・複数親矛盾・壊れた参照耐性）を検証する。
  - `sync_all_bidirectional_refs`（正常補完・`archived/` 記録対象化・べき等・`dry_run`・壊れた参照 / 自己参照 / 複数親 `children` 競合 / `parent` と別親 `children` 食い違いの fail-closed 停止・戻り値 POSIX パス昇順）を検証する。
  - `require_integration_branch` / `require_non_integration_in_pr_only`、`rebuild_indexes` / `check_index_freshness` / `check_ticket_reflected_in_indexes` の `pr-only` 動作、および `determine_next_skill` の `pr-only` 分岐を検証する。
- **結合テスト（`tests/test_daily_scripts.py`）**：
  - 全変更系スクリプト（`rebuild_indexes.py --scope reviews --target` および `--dry-run` 含む）の `pr-only` 統合ブランチ・detached HEAD 拒否と非統合ブランチ成功を検証する。
  - 1 PR 完結および起票のみ先行マージの流れ、`create_ticket.py` の `data["integration_policy"]` / `data["branch_matches_current"]`（`True` / `False` 双方）と補足案内を検証する。
  - 片方向参照（書き戻しなし＋存在検証あり、`--supersedes` / `--followup-from` 例外維持）、一覧 5 ファイル静的案内文固定と手書き領域保持を検証する。
  - `doctor.py` の `integration_policy` 不正値（非文字列・許容値外・`null`）時の完走・Cat 2 `ERROR`・Cat 6/7 スキップ・`data["integration_policy"] == "invalid"`、Cat 6（双方向免除・実在 `ERROR` 維持・親子競合 `remediation`）、Cat 7（`pr-only` かつ `merge_group` / `target_branch is None` 時の一覧 5 ファイル検査＋`review/index.md` のみスキップ、ズレ時 `remediation` 分岐、テキスト出力区別）を検証する。
  - `ticket_status.py` のチケット未特定時・特定時双方の `data["integration_policy"]`、および `pr-only` で `branch != current_branch` の `done` / `cancelled` チケット判定を検証する。
  - `archive_record.py`（非統合ブランチ実行・リンク追従・一覧差分ゼロ）を検証する。
  - merge（`--no-ff`）・squash（`git merge --squash`）・rebase（`git rebase` + ff）の 3 方式で `ticket_status.py` / `doctor.py --strict` が破綻しないことを検証する。
- **ライフサイクルテスト（`tests/test_lifecycle.py`）**：
  - `install.py` の `integration_policy` 初期配置および不正値 fail-closed 停止を検証する。
  - `init.py` の `--integration-policy pr-only`、旧キー欠損時補完、`local-update` → `pr-only` 切替、`pr-only` → `local-update` 切替時の `save_manifest()` 前競合検査・自動双方向補完＋一覧復元、`--sync-refs` 単独（TTY 対話誤遷移なし含む）・`pr-only` 併用拒否、対話ウィザード切替、不正値からの上書き修復、`--dry-run` 非変更・エラー時 JSON `data` を検証する。
  - `update.py` / `upgrade.py` の `pr-only` 導入先での次版アップグレード（`integration_policy: "pr-only"` 保持・非統合ブランチ実行）、統合ブランチ・detached HEAD 拒否（非常口 `installer/upgrade.py` 直実行含む）、`--check` 任意ブランチ、および旧版マニフェスト（`integration_policy` 欠損）からの後方互換補完を検証する。
- **クロスプラットフォーム検証**：
  - Linux および Windows 11（`ssh win11`・`C:\Users\sasaki\data\aico`・管理者権限および `gsudo -i Medium` 通常権限）で全自動テスト通過を確認し、検証後は Windows 側作業ツリーをクリーンへ戻す。
  - Windows 11 通常権限では開発者モード無効時にシンボリックリンク系テストが skip となり得るため、管理者権限での実検証結果と区別して記録する。
  - ルート直下の `tools/aico doctor --strict` / `tools\aico.bat doctor --strict` は現行運営領域（v0.5.1）の健全性確認であり、`template/` 新版の動作確認は `tests/` 配下の一時リポジトリ結合テストで担保する。
- **独立レビュー**：計画・設計・実装の各節目で `aico-review` による独立レビューを実施する。

## 判断ログ

- **2026-12-25（2 チケット分割）**：全 AC を 1 チケットで実施すると変更対象が約 45〜55 ファイルに及びレビュー負荷が過大なため、Part 1（コア実装・基盤仕様・テスト）と Part 2（`AGENTS.md`・スキル・ワークフロー仕様・ユーザーガイド）へ縦割り分割する方針で合意した。  
  Part 1 完了で後続のダッシュボードチケット依存を先行解除できる。
- **2026-12-25（設定キー名・値）**：`workflow_mode` は意味が広すぎ、`merge_method` は Git の `merge/squash/rebase` と衝突し、`direct-commit` はローカルマージ運用と噛み合わないため、`integration_branch` と対になる `integration_policy`（`"local-update"`［既定］ / `"pr-only"`）を採用した。  
  完全ローカル開発・直接コミット・ローカルマージのすべてを過不足なく包含する。
- **2026-12-25（`pr-only` → `local-update` 切替時の双方向参照補完）**：`pr-only` 運用中に蓄積した片方向参照をそのまま `local-update` へ戻すと `doctor.py` Cat 6 で大量 `ERROR` となるため、`_lib/references.py` に一括補完関数を備え `init.py` の切替時および `--sync-refs` 明示実行で自動補完して完全な可逆性を担保する方針を採用した。
- **2026-12-25（一覧 5 ファイルの残置方針）**：`pr-only` のみ削除する案は構造分岐・手書き消失・リンク切れを招き、全体廃止案は `local-update` のゼロ実行閲覧体験喪失と破壊的変更によるスケジュール圧迫が生じるため、ADR どおり 5 ファイルを残し `pr-only` では静的案内文で固定する方針を維持する（全体廃止の要否は `v0.6.0` 適用検証後の将来版課題とする）。
- **2026-12-25（`--supersedes` / `--followup-from` の扱い）**：`--supersedes` は旧 ADR の廃止状態遷移そのものであり、`--followup-from` は `runbook_record.followups` の単方向キーで他方に記録先がないため、いずれも `pr-only` でも更新を維持する。
- **2026-12-25（round1 計画レビュー反映）**：
  - `doctor.py` の `integration_policy` 不正値時はクラッシュや暗黙フォールバックを避け、`resolved_policy = None`（出力 `"invalid"`）として Cat 2 `ERROR` を報告しつつポリシー依存検査のみスキップして継続診断する。
  - `_lib/references.py` は別 Runbook 間 ID 衝突防止のため `runbook_record` の正規キーを `("runbook_record", "<runbook>/<record-id>")` とし、`followup_from` 逆参照対象は仕様どおり `discussion` / `ticket` のみとする（既存 `update_frontmatter.py:235` の差異はスコープ外とする）。
  - `sync_all_bidirectional_refs()` は `doctor.py` と整合させるため `archived/` 記録も補完対象に含め、事前検証完了後に原子的・べき等に一括書き込みする。`pr-only` での既存双方向参照の片側 `--remove` 時は逆参照から再出現する制約を仕様・ガイドへ明記する。
  - AC 6 は Part 1 完了時点で `plan.md` §1 に Part 2 切り出し仕様・起票対象が確定済みであれば達成とし、Part 2 チケット起票は `main` 反映後の後続運用で行う。
- **2026-12-25（design round1 設計レビュー反映による仕様精緻化）**：
  - `check_index_freshness()` は `integration_policy: str | None = None` を任意引数に追加しつつ戻り値 `list[str]` を維持し、`review_freshness_skipped` の判定は `doctor.py` 側、`pr-only` かつ `mode == "pr"` 時の一覧 5 ファイル鮮度検査は 5 スコープ限定走査とする契約を `docs/03.spec/07.scripts.md` 5.3 節へ確定した。
  - `doctor.py` Category 7 の `remediation` について、`review/index.md` ターゲット抽出をチケットおよび Runbook 実施記録（`<runbook>/<record-id>`）両対応（`_extract_review_target_from_path()`・`<対象ID>`）へ拡張し、`pr-only` 時の切替案内有無を `mode_res.mode` ではなく `needs_branch_switch = (current_branch is None or current_branch == integ)` で一覧 5 ファイル・`review/index.md` 双方へ統一した（`is_ambiguous_detached == True` 時は `review/index.md` ズレへ `--mode pr` ヒント付与・一覧 5 ファイルズレへは非付与）。実装は精緻化後の `docs/03.spec/07.scripts.md` を基準とする。
  - Category 6・7 の免除／スキップ確定文言、Category 6 の欠落系 vs 親子食い違い競合の判定境界、`sync_all_bidirectional_refs()` の決定的配列補完順序（既存順序維持＋不足 ID 昇順末尾追記）、`ticket_status.py` の `current_branch == integration_branch` 1 条件基準、および `install.py` / `init.py` / `upgrade.py` のキー挿入位置（`integration_branch` 直後・未存在時末尾）を仕様書へ確定した。
- **2026-12-26（実装時の確定事項）**：
  - `build_relations_index()` は、参照元の frontmatter に書かれた順方向 ID を実在の有無によらず保持し、逆参照の算出でのみ実在しない ID を無視する。  
    実在しない ID をすべて捨てると、`include_archived=False` の走査でアーカイブ済み記録への参照まで失われるためである（`docs/03.spec/07.scripts.md` 4.5 節の記述を明確化した）。
  - `init.py` は、`integration_policy` の不正値で停止する際に、ほかのスクリプトと同じ修復案内（`--integration-policy` の指定）を表示する。
  - `integration_policy` の日本語の呼び方は「統合ポリシー」に統一する（人間合意）。  
    仕様書に混在していた「運用ポリシー」「運用モード」を置き換えた。Part 2 のスキル・`AGENTS.md`・ユーザーガイドでも同じ呼び方を使う。
  - `update.py`・`archive_record.py`・`create_discussion.py`・`create_adr.py`・`create_runbook.py`・`create_runbook_record.py` は、共通関数（`require_integration_branch()`・`sync_bidirectional_ref()`・`rebuild_indexes()`）側の対応だけで仕様を満たすため、個別の変更を行わない。
- **2026-12-26（implementation round1 実装レビュー反映）**：
  - `init.py` の書込順を「参照補完 → `save_manifest()` → …」へ変更した（人間が承認）。  
    旧順序では、切替が途中で失敗するとマニフェストだけが `local-update` になり、同じコマンドを再実行しても参照が補完されなかったためである。
  - `init.py` は診断エラー時に、各エラーへ `doctor.py` の修復案内を併記する。
  - `installer/upgrade.py` は、`integration_branch` が非文字列または空文字の場合に、`_lib` 側のガードと同じく書き込み前に停止する。
- **2026-12-27（完了確認）**：
  - 未検証の 4 項目（`index.md` の DoD に記載）を受け入れ、Part 1 を完了とする（人間が承認）。
  - ポリシー 3 文書の `pr-only` 対応は、本チケットでは行わず Part 2 の対象へ加える（人間が承認）。  
    `AGENTS.md` とスキルも Part 2 で対応するため、3 文書だけを先に直しても `pr-only` を実運用に使えないためである。
