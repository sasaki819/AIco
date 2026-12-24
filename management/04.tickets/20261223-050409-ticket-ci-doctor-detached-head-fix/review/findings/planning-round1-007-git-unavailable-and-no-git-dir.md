---
id: planning-round1-007-git-unavailable-and-no-git-dir
title: git不在・.git不在時の優先4誤案内とgit_ok再利用が未規定
status: done
created: 2026-12-23 20:32:49
updated: 2026-12-24 01:44:12
severity: minor
reviewer: worker-high
---

# git不在・.git不在時の優先4誤案内とgit_ok再利用が未規定

## 対象

- [plan.md](../../plan.md) 42〜43 行目・57 行目
- 比較基点：`main`（`3f3ee48`）
- 照合先：`template/management/scripts/doctor.py` 250 行目・294 行目・1037〜1049 行目

## 指摘内容と根拠

`plan.md` 43 行目は「Category 7 の `get_current_branch()` 呼び出しは `is_git_available()` でガードし、`git` コマンド不在時の例外終了を防ぐこと」と記載している。  
`doctor.py` 250 行目には既に `git_ok = is_git_available()` が存在しており（126 行目・517 行目はガード済み）、未ガードなのは 1037 行目のみであることを確認した。  
ただし、`git` 不在時および `.git` 不在時（展開済みアーカイブ等、`git` コマンドはあるがリポジトリ外）の以下が未規定である。

- **`current_branch = None` のまま優先 4 へ落ちる誤案内**：`git` 不在または `.git` 不在では detached HEAD と区別されず優先 4 となり、一覧鮮度 `WARN` の `remediation` に「PR / 非統合ブランチでの実行時は `tools/aico doctor --mode pr` を指定してください」という不適切な案内が表示される。
- **`git` 不在かつ CI 環境変数あり時の扱い**：`current_branch = None` で CI 環境変数判定へ進み `pr` 判定になるのか、`git` 不在時は一律 `integration` 扱いとするのかが未規定である。

- **改善提案**：既存の `git_ok` を再利用する旨と、`git` 不在・`.git` 不在時の優先 4 `--mode pr` ヒント抑止（および CI 環境変数併用時の期待挙動）を追記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：既存 `git_ok` の再利用を明記し、`git` 不在および `.git` 管理外では detached HEAD 扱いによる `--mode pr` 誤ヒントを抑止するとともに、`--mode auto` 時の安全側（`integration`）挙動を `plan.md` へ規定する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 2〜4」および「ステップ一覧」「検証方針」を更新し、既存 `git_ok` の再利用、`is_inside_git_worktree()` 追加、`git` 不在・`.git` 管理外での `is_ambiguous_detached=False`（`--mode pr` 誤ヒント抑止）および `--mode auto` 時の安全側 `integration` 挙動を明記した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 19 行目・72 行目（優先 2a）・100 行目・139 行目で、既存 `git_ok` の再利用、`is_inside_git_worktree()` 追加、`git` 不在・`.git` 管理外での `--mode auto` 時 `integration` 判定および `is_ambiguous_detached=False`（`--mode pr` 誤ヒント抑止）が定義されたことを確認した。
- **事実補足（誤記・実装留意）**：[plan.md](../../plan.md) 100 行目（および本指摘本文）は `git_ok = is_git_available()` を「250 行目」と記載しているが、`template/management/scripts/doctor.py` 実物は **247 行目** である（250 行目はエラー項目追加行）。また `is_inside_git_worktree()` は `run_git()` が `git` 不在時に `AicoError` を送出するため、`find_git_root()` と同様に関数先頭で `if not is_git_available(): return False` とする配慮が望ましい（`doctor.py` 側は `git_ok` ガードがあるためクラッシュしない）。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
