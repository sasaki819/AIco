# 作業計画

## 合意した仕様

### 1. CLI オプション・JSON 出力・テキスト出力

- `template/management/scripts/doctor.py` に診断時のブランチ文脈判定モードを指定する `--mode {auto,pr,integration}` オプション（既定 `auto`）を追加すること（許容値以外の指定は `argparse` により終了コード `2` とする）。
  - `auto`：現在の Git ブランチおよび CI 環境変数から実行コンテキストを自動判別する。
  - `pr`：PR / MR（非統合ブランチ）コンテキストとして診断し、全体一覧 5 ファイル・対象外チケットおよび全 Runbook 実施記録の `review/index.md` の鮮度チェックを行わない。
  - `integration`：統合ブランチコンテキストとして診断し、全体一覧 5 ファイルおよび全 `review/index.md` を含む全一覧鮮度チェックを実行する。
- `--help` および仕様書では、後続チケット（`pr-only-workflow-mode`）の運用モード設定と区別し、「診断時のブランチ文脈判定モード」と明記すること。
- `--json` 出力の `data` へ判定結果 `"mode"`（`"integration"` または `"pr"`）を追加し、既存の `strict`・`summary`・`remediations`・`checks` は後方互換を維持すること。
- 人間向けテキスト出力（`--json` / `--pretty` なし）では、冒頭に判定モード（例：`診断モード: integration` / `診断モード: pr`）を表示すること。また `pr` モードかつ対象ブランチ未特定（`target_branch is None`）のため一覧鮮度検査をスキップした場合は、Category 7 のメッセージへスキップした事実を明記し、検査済み `OK` と判別できるようにすること（既存の `[OK]` / `[WARN]` / `[ERROR]` およびカテゴリ見出し形式は維持する）。
- ラッパー（`tools/aico`・`tools/aico.bat`）および `_launcher.py` は引数を透過転送しているため変更しない。

### 2. モジュール契約とインターフェース後方互換

- `template/management/scripts/_lib/git_utils.py` に Git 作業ツリー内かを判定する `is_inside_git_worktree(repo_root: Path) -> bool`（先頭で `is_git_available()` をガードしたうえで `git rev-parse --is-inside-work-tree` の終了コード `0` かつ標準出力 `"true"` を判定）を追加すること。
- `template/management/scripts/_lib/indexes.py` に診断モード判定の結果型および関数を追加すること。

```python
@dataclass(frozen=True)
class DoctorModeResolution:
    mode: Literal["integration", "pr"]
    target_branch: str | None
    source: str
    is_ambiguous_detached: bool

def resolve_doctor_mode(
    integration_branch: object,
    *,
    cli_mode: str = "auto",
    current_branch: str | None = None,
    env: Mapping[str, str] | None = None,
    in_git_worktree: bool = True,
) -> DoctorModeResolution: ...
```

- `env is None` の場合は `os.environ` を参照し、単体テストでは `env={...}` を明示注入して `os.environ` を汚染しないこと。
- 読み取るブランチ名および環境変数はいずれも `.strip()` で前後空白を正規化し、空文字は未設定（`None`）として扱うこと。また `GITHUB_REF` からブランチ名を取り出す場合は `"refs/heads/"` で始まる値のみプレフィックスを除去して使用し、`"refs/heads/"` で始まらない値（`refs/tags/`・`refs/pull/` 等）および除去後に空文字となる値は未設定（`None`）として次候補へ進むこと。
- `integration_branch` が非文字列または正規化後に空文字となる場合（マニフェスト異常）は `"develop"` への暗黙フォールバックを行わず、CLI 明示指定（`--mode pr` / `--mode integration`）があればそちらに従い、`--mode auto` 時は安全側で `mode="integration"`・`target_branch=None`・`source="invalid_manifest_fallback"`・`is_ambiguous_detached=False` を返すこと。
- `check_index_freshness()` は既存呼び出しとの後方互換を保ちつつ二重判定を防ぐため、以下のキーワード引数を追加すること。

```python
def check_index_freshness(
    ctx: AicoContext,
    *,
    current_branch: str | None,
    mode: str | None = None,
    target_branch: str | None = None,
) -> list[str]: ...
```

- `doctor.py` は `resolve_doctor_mode()` を 1 回のみ実行し、その `resolution.mode` と `resolution.target_branch` を `check_index_freshness()` と `data["mode"]` の双方へ渡すこと。
- `check_index_freshness()` が `mode=None` で直接呼ばれた場合は後方互換として `env={}` 相当で判定する（`integration_branch` 欠落・空文字時は安全側で `integration` 扱い）。

### 3. 実行コンテキストの判定優先順位

#### 優先 1：CLI 明示指定（`--mode pr` / `--mode integration`）

- `--mode integration`：`mode="integration"`、`target_branch=None`、`source="cli"`、`is_ambiguous_detached=False`。
- `--mode pr`：`mode="pr"`、`source="cli"`、`is_ambiguous_detached=False`。`target_branch` は以下の優先順で最初に非空（かつ `integration_branch` が非空文字列の場合は `!= integration_branch`）となった値を採用し、該当なしなら `None` とする。
  1. `in_git_worktree` が `True` の場合の `current_branch`（統合ブランチ上で `--mode pr` を指定した場合は一致除外され次候補へ進む）
  2. `GITHUB_ACTIONS == "true"` の場合：`GITHUB_HEAD_REF` ＞ `GITHUB_REF` が `"refs/heads/"` で始まる場合のみプレフィックス除去したブランチ名（`refs/tags/`・`refs/pull/` 等は `None` として次候補へ進む） ＞ `GITHUB_REF_NAME`（`GITHUB_REF_TYPE == "branch"` 時）
  3. `GITLAB_CI == "true"` の場合：`CI_MERGE_REQUEST_SOURCE_BRANCH_NAME` ＞ `CI_COMMIT_BRANCH`
  4. 該当なし：`None`

#### 優先 2〜4：`--mode auto` 時の自動判別

| 優先順位 | 条件 | 判定モード | `target_branch` | `is_ambiguous_detached` |
| :--- | :--- | :--- | :--- | :---: |
| 2a | `not in_git_worktree`（`git` コマンド不在または `.git` 管理外） | `integration` | `None` | `False` |
| 2b | `integration_branch` が非文字列または空文字 | `integration` | `None` | `False` |
| 2c | `current_branch` が非空かつ `== integration_branch` | `integration` | `current_branch` | `False` |
| 2d | `current_branch` が非空かつ `!= integration_branch` | `pr` | `current_branch` | `False` |
| 3a | detached HEAD かつ `GITHUB_ACTIONS == "true"` かつ `GITHUB_EVENT_NAME == "merge_group"` | `pr` | `None` | `False` |
| 3b | detached HEAD かつ `GITHUB_ACTIONS == "true"` かつ `GITHUB_EVENT_NAME == "pull_request"` | `pr` | `GITHUB_HEAD_REF`（`!= integration_branch`、空なら `None`） | `False` |
| 3c | detached HEAD かつ `GITHUB_ACTIONS == "true"` かつ（`GITHUB_REF` が `"refs/tags/"` 始まり、または `GITHUB_REF_TYPE == "tag"`） | `integration` | `None` | `False` |
| 3d | detached HEAD かつ `GITHUB_ACTIONS == "true"` かつ（`GITHUB_REF == "refs/heads/<integration>"` または（`GITHUB_REF_TYPE == "branch"` かつ `GITHUB_REF_NAME == "<integration>"`）） | `integration` | `None` | `False` |
| 3e | detached HEAD かつ `GITHUB_ACTIONS == "true"` かつ（`GITHUB_REF` が `"refs/pull/"` 始まり、または `"refs/heads/"` 始まりで統合ブランチ以外、または（`GITHUB_REF_TYPE == "branch"` かつ `GITHUB_REF_NAME` 非空で統合ブランチ以外）、または（`GITHUB_EVENT_NAME` 未設定かつ `GITHUB_HEAD_REF` 非空で統合ブランチ以外）） | `pr` | 優先順：`GITHUB_HEAD_REF` ＞ `GITHUB_REF` が `"refs/heads/"` で始まる場合のみプレフィックス除去したブランチ名（`refs/tags/`・`refs/pull/` 等は `None` として次候補へ進む） ＞ `GITHUB_REF_NAME`（`GITHUB_REF_TYPE == "branch"` 時）。いずれも `!= integration_branch` でない場合は次候補、なければ `None` | `False` |
| 3f | detached HEAD かつ `GITLAB_CI == "true"` かつ（`CI_PIPELINE_SOURCE == "merge_request_event"` または `CI_MERGE_REQUEST_IID` 非空） | `pr` | `CI_MERGE_REQUEST_SOURCE_BRANCH_NAME`（`!= integration_branch`、空なら `None`） | `False` |
| 3g | detached HEAD かつ `GITLAB_CI == "true"` かつ `CI_COMMIT_TAG` 非空 | `integration` | `None` | `False` |
| 3h | detached HEAD かつ `GITLAB_CI == "true"` かつ `CI_COMMIT_BRANCH == "<integration>"` | `integration` | `None` | `False` |
| 3i | detached HEAD かつ `GITLAB_CI == "true"` かつ `CI_COMMIT_BRANCH` 非空（統合ブランチ以外） | `pr` | `CI_COMMIT_BRANCH` | `False` |
| 4 | 上記以外の detached HEAD（CI 環境変数未設定・汎用 `CI` のみ・他社 CI 等） | `integration` | `None` | `True` |

- `CI=true`・`GITHUB_ACTIONS=true`・`GITLAB_CI=true` の単独設定では `pr` 判定を行わないこと。
- GitHub Actions の `pull_request_target` は既定でベースブランチを checkout するため、`GITHUB_EVENT_NAME` 単独での無条件 `pr` 判定は行わず 3d 以降の `GITHUB_REF` 判定へ委ねること（PR ヘッドを明示 checkout する場合は `--mode pr` を使用する。優先 1 の解決順により `GITHUB_HEAD_REF` が対象ブランチとなる）。
- `GITHUB_ACTIONS == "true"` と `GITLAB_CI == "true"` が同時に立つ場合は、GitHub Actions 側（3a〜3e）を先に評価し、いずれにも一致しなければ GitLab CI 側（3f〜3i）へフォールスルーし、それでも一致しなければ優先 4 へ進むこと。

### 4. 一覧鮮度チェック・修復案内・他カテゴリとの関係

- `check_index_freshness()` は判定モードに応じて以下を実行すること。
  - `integration` モード：従来どおり `rebuild_indexes(ctx, scope="all", dry_run=True)` を実行する。
  - `pr` モード：全体一覧 5 ファイル・対象ブランチに一致しない他チケットの `review/index.md`・および全 Runbook 実施記録の `review/index.md` は検査しない。`target_branch` が非空の場合は、現行挙動どおり未アーカイブの全チケット（`include_archived=False`、`done` / `cancelled` を含む）から `branch == target_branch` に一致するチケットの `review/index.md` 鮮度のみ検査し、`target_branch is None` の場合は鮮度検査をスキップする。
- 一覧鮮度ドリフト `WARN` の `remediation` は以下の方針で分岐すること。
  - `mode == "pr"` の場合：ドリフトした `review/index.md` の親チケット ID を抽出し、`tools/aico rebuild_indexes --scope reviews --target <チケットID> を実行してください` を案内する（非統合ブランチのブランチガードに抵触しないコマンドを提示する）。
  - `mode == "integration"` かつ `is_ambiguous_detached == False` の場合：従来どおり `tools/aico rebuild_indexes を実行してください` を案内する。
  - `mode == "integration"` かつ `is_ambiguous_detached == True`（優先 4）の場合：`tools/aico rebuild_indexes を実行してください（PR / 非統合ブランチでの実行時は tools/aico doctor --mode pr を指定してください）` を案内する。
- `doctor.py` の Category 7 では、247 行目の既存 `git_ok = is_git_available()` を再利用し、`git_ok` が `True` かつ `is_inside_git_worktree(ctx.repo_root)` が `True` のときのみ `get_current_branch(ctx.repo_root)` を呼び出すこと（`git` コマンド不在時の例外終了および `.git` 管理外での誤ヒントを防ぐ）。
- `pr` モードでも、Category 1〜6 および Category 7 の相対リンク切れ・Markdown 構造チェックは一切スキップせず実行すること。
- Category 2 の `branch_exists(integration_branch)` による `ERROR` 検査は誤設定検知のため維持すること。

### 5. ドキュメント整備と対象外

- **仕様書更新**：`docs/03.spec/07.scripts.md` の第 5 章（`doctor.py` の `--mode` 引数・JSON `data.mode`・テキスト出力・Category 7 検査基準とスキップ範囲・CI 自動判別優先順・`remediation` 分岐）および第 6.2 節（必須検証項目）を更新すること。
- **ユーザーガイドおよび配布マニュアル同期**：`docs/04.user-guide/04.user-guide.md` の第 6 章（CI への `doctor.py` 組み込み）を拡充し、`template/management/01.manual/04.user-guide.md` へ完全一致で同期すること。以下を明記する。
  - GitHub Actions 最小構成例（`pull_request` / 統合ブランチ `push`、`fetch-depth: 0`）
  - GitLab CI 最小構成例（`rules:` による `merge_request_event` および統合ブランチ `push` 実行と二重実行防止、`GIT_DEPTH: 0`）
  - `--mode {auto,pr,integration}` による自動判別・他社 CI や `pull_request_target` 時の明示指定
  - `branch_exists()` はローカルに `refs/heads/<integration_branch>` または `refs/remotes/origin/<integration_branch>` が存在することを確認するため、single-branch や refspec 制限等で統合ブランチ ref が取得されない環境では `ERROR` になる点と、`fetch-depth: 0` / `GIT_DEPTH: 0` または `git fetch origin <integration_branch>` による対処
  - `--strict` 併用時の前提（`uv` 導入・`worker_models` 設定・`pr_template` 実ファイル）
- **対象外**：ルート直下の運営領域（`management/scripts/`・`management/01.manual/` 等）の手作業改造は行わず、次版リリース時の `tools/aico update --source .` へ委ねる。

## ステップ一覧

- [x] `docs/03.spec/07.scripts.md`・`docs/04.user-guide/04.user-guide.md`・`template/management/01.manual/04.user-guide.md` へ CI 実行モード仕様と GitHub Actions / GitLab CI 最小設定例（`rules:`・ref 取得条件・スキップ範囲含む）を反映する
- [x] `template/management/scripts/_lib/git_utils.py` および `_lib/indexes.py` に `is_inside_git_worktree()`・`DoctorModeResolution`・`resolve_doctor_mode()`・`check_index_freshness()` のモード対応を実装する
- [x] `template/management/scripts/doctor.py` に `--mode {auto,pr,integration}`・`data.mode` 出力・テキスト出力のモード／スキップ表示・`remediation` 分岐・既存 `git_ok` および `is_inside_git_worktree()` ガードを実装する
- [x] `tests/test_lib.py`・`tests/test_daily_scripts.py`（必要に応じ `tests/test_user_guide.py`）へ CI 環境変数分離ヘルパー付きの単体・結合・ガイド整合テストを追加する
- [x] Linux および Windows 11（`ssh win11` の `C:\Users\sasaki\data\aico` にて管理者権限・通常権限 `gsudo -i Medium`）で自動テスト全件通過と `tools/aico doctor --strict` / `tools\aico.bat doctor --strict` 通過を確認し、Windows 側作業ツリーをクリーンへ戻す

## 検証方針

- **単体テスト（`tests/test_lib.py`）**：
  - `resolve_doctor_mode()` へ `env={...}` を明示注入し、優先 1〜4 の全分岐を検証する：
    - `--mode pr` 明示時の解決順（ローカル作業ブランチ、統合ブランチ上での `--mode pr` 除外、GitHub `pull_request_target` での `GITHUB_HEAD_REF` 採用、`GITHUB_REF="refs/tags/..."` や `GITHUB_REF="refs/pull/..."` が誤採用されず次候補／`None` となること、GitLab 変数、該当なし `None`、空白／`"refs/heads/"` 正規化）
    - `--mode integration` 明示、`integration_branch` 欠落・空文字・非文字列、`in_git_worktree=False`
    - ローカル統合ブランチ・ローカル作業ブランチ
    - GitHub Actions：`merge_group`（`pr`・`target_branch=None`）、`pull_request`、タグ push（`refs/tags/`・`GITHUB_REF_TYPE=tag` → `integration` かつ `is_ambiguous_detached=False`）、`GITHUB_REF` 統合／非統合、`GITHUB_REF_TYPE=branch`＋`GITHUB_REF_NAME` 単独（統合／非統合）、`pull_request_target`（`--mode auto` 時は `GITHUB_REF` 委譲）、`GITHUB_EVENT_NAME` 未設定＋`GITHUB_HEAD_REF`
    - GitLab CI：`merge_request_event`、`CI_MERGE_REQUEST_IID`、`CI_COMMIT_TAG`（`integration` かつ `is_ambiguous_detached=False`）、統合 `CI_COMMIT_BRANCH`、非統合 `CI_COMMIT_BRANCH`
    - `GITHUB_ACTIONS=true` と `GITLAB_CI=true` 両立時のフォールスルー、汎用 `CI=true` / `GITHUB_ACTIONS=true` / `GITLAB_CI=true` 単独、環境変数未設定 detached HEAD（`is_ambiguous_detached=True`）
  - `check_index_freshness()` の `integration` / `pr`（`target_branch` あり・なし・`status: done` 未アーカイブチケット含む・他チケットおよび Runbook `review/index.md` スキップ）と `mode=None` 後方互換呼び出し。
- **結合テスト（`tests/test_daily_scripts.py`）**：
  - サブプロセス起動時の `env` から `GITHUB_*`・`GITLAB_CI`・`CI`・`CI_*` を一括除外するヘルパーを設け、CI ランナー上でのテスト実行時でも親環境変数の継承による誤判定を防ぐ。
  - detached HEAD リポジトリ＋一覧ドリフト状態で、環境変数なし（`WARN`＋`--mode pr` ヒント）、GitHub Actions PR・`merge_group`（ドリフト非検知・`--strict` 終了コード `0`）、GitLab CI MR（ドリフト非検知・`--strict` 終了コード `0`）、GitLab CI 統合ブランチ detached HEAD（`WARN` 検知）、タグ push（`WARN` かつ `--mode pr` ヒントなし）、`--mode pr` / `--mode integration` 明示切替（`tools/aico` / `tools/aico.bat` ラッパー経由含む）、`--mode invalid`（終了コード `2`）。
  - `pr` モード時に対象チケット（`status: in-progress` および `status: done` 未アーカイブ）の `review/index.md` 鮮度ドリフトが検知され、修復案内が `rebuild_indexes --scope reviews --target <チケットID>` となること。
  - `pr` モード時でも、frontmatter 不正・改行コード（CRLF 混入）・Category 3（`tools/aico` 改行／属性・配置構造）・Category 4（スキル同期ドリフト）・Category 5（マーカー破損）・Category 6（レビュー指摘不備）・Category 7（相対リンク切れ・Markdown 構造）がスキップされず検知されること。
  - `.git` 不在・`git` コマンド不在時の非クラッシュと `--mode pr` 誤ヒント抑止、統合／作業ブランチ通常実行の後方互換、`data.mode` 出力、テキスト出力でのモード・スキップ表示。
- **マニュアル整合テスト（`tests/test_user_guide.py`）**：`docs/04.user-guide/` と `template/management/01.manual/` の完全一致・相対リンク健全性・新記述の存在確認。
- **クロスプラットフォーム検証**：
  - Linux：`python3 -m unittest discover -s tests -v` 全件通過および本体運営領域の `tools/aico doctor --strict` 通過。
  - Windows 11（`ssh win11`・`C:\Users\sasaki\data\aico`）：管理者権限および通常ユーザー権限（`gsudo -i Medium`）の双方で `py -3 -m unittest discover -s tests -v`（または `uv run python -m unittest discover -s tests -v`）全件通過および本体運営領域の `tools\aico.bat doctor --strict` 通過を確認し、検証後は `git status` で作業ツリーがクリーンであることを確認して復帰する。
  - 補足：本体ルート直下の `tools/aico doctor --strict` / `tools\aico.bat doctor --strict` は現行運営領域（旧版スクリプト）の健全性確認であり、新版 `--mode` の POSIX / Windows ラッパー経由動作は `tests/test_daily_scripts.py` の一時リポジトリ結合テストで検証する。
- **独立レビュー**：設計・実装・検証完了後に `aico-review` で独立ワーカーによるレビューを実施する。

## 判断ログ

- **2026-12-23（オプション名）**：`--mode {auto,pr,integration}`（既定 `auto`）を採用。AC 例示と整合し短く直感的で、将来のモード拡張にも対応しやすいため。後続チケットの「運用モード」とは用語上「診断時のブランチ文脈判定モード」と区別する。
- **2026-12-23（ローカル detached HEAD の既定挙動）**：CI 環境変数未設定の detached HEAD は後方互換と安全側を優先して `integration` 扱いとし、一覧鮮度 `WARN` 時の `remediation` へ `--mode pr` 指定ヒントを添える方式を採用。未知 CI の統合ブランチやリリースコミットでの鮮度漏れサイレント見逃しを防ぐため。
- **2026-12-23（GitHub `pull_request_target` の扱い）**：既定ではベースブランチが checkout されるためイベント名単独での無条件 `pr` 判定を避け、`GITHUB_REF` 判定または明示 `--mode pr`（優先 1 で `GITHUB_HEAD_REF` を解決）に委ねる安全側設計を採用。
- **2026-12-24（GitHub `merge_group` の扱い）**：現行の直接コミット型では作業ブランチ PR に一覧更新を含めず統合ブランチマージ後に再生成するため、マージ前仮想コミットで実行される `merge_group` を `integration` 判定すると `doctor --strict` 失敗によりマージ不能となる恐れがある。そのため `merge_group` は `pr` 判定（`target_branch=None`）とし、全体一覧鮮度の検証はマージ後の統合ブランチ `push` で担保する方針を採用。
- **2026-12-23（shallow clone 時の `integration_branch` 不在）**：Category 2 の `branch_exists()` エラーは誤設定検知として維持し、CI 最小設定例と注意書き（`refs/heads/<integration>` または `refs/remotes/origin/<integration>` が必要である旨、`fetch-depth: 0` / `GIT_DEPTH: 0`・明示 `git fetch`）で解決する方針を採用。
- **2026-12-24（タグ push の扱い）**：GitHub Actions の `refs/tags/`・`GITHUB_REF_TYPE=tag` および GitLab CI の `CI_COMMIT_TAG` はリリース検収相当の確定コンテキストとして `integration` 判定（`is_ambiguous_detached=False`）とし、誤って `--mode pr` ヒントが出ないようにする方針を採用。
