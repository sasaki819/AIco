---
id: planning-round1-004-skills-symlink-and-cleanup-boundaries
title: スキル同期・無効化掃除・doctor Cat 3/4/5 の symlink 境界と親掃除範囲が未定義である
status: done
created: 2026-12-30 22:44:49
updated: 2026-12-30 23:18:14
severity: major
reviewer: worker-high
---

# スキル同期・無効化掃除・doctor Cat 3/4/5 の symlink 境界と親掃除範囲が未定義である

## 対象

<!-- 対象ファイル・行範囲・比較基点を記載する -->

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L10-16）
- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/notes/001-impact-analysis.md`（L21-23）
- `template/management/scripts/_lib/agents_sync.py`（L838-841, L861-887, L922-942, L1129-1142）
- `template/management/scripts/doctor.py`（L549-568, L768-800, L937-953）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` および `notes/001-impact-analysis.md` を対象）

## 指摘内容と根拠

<!-- 問題点と仕様・実物に基づく根拠を記載する -->

スキル同期・無効化掃除・診断の `aico-*` 限定化にあたり、以下のシンボリックリンク境界および空ディレクトリ掃除範囲が計画で未定義である。

1. **同期先ルート（`.claude/skills` / `.github/skills`）自体がシンボリックリンク／通常ファイルの場合**：  
   現行 `_plan_skills_mirror_from_map()`（`agents_sync.py` L838-841）および `_plan_remove_tree()`（L873-887）は、`dst_dir` がシンボリックリンクまたは通常ファイルの場合に `dst_dir` ごと削除対象へ追加する。  
   ツール無効化時に `.claude/skills` が導入先管理のシンボリックリンク（リンク先に非 `aico-*` スキルを含む）だった場合、リンク削除を許容するか、保護／エラー停止するかの境界が未規定である。

2. **`.agents/skills/` および `aico-*` 配下のシンボリックリンク境界**：  
   - `doctor.py` Category 3（L549-568）および Category 4（L778-800）・Category 5（L937-953）で、`skills_root` 自体がシンボリックリンクの場合にスキップするか（`iter_skill_files()` L649 と揃えるか）が明記されていない。
   - `aico-*` 実ディレクトリ配下に `scripts` シンボリックリンク・禁止拡張子シンボリックリンク・`SKILL.md` シンボリックリンクが存在する場合の検査有無が曖昧である（`is_dir()` / `is_file()` はシンボリックリンクを追跡する）。
   - 同期先 `.claude/skills/aico-*` / `.github/skills/aico-*` に破損シンボリックリンクや同名通常ファイルが存在する場合の孤児削除・無効化削除の扱いも整理が必要である。

3. **ツール無効化時の空親ディレクトリ掃除範囲**：  
   `_cleanup_empty_dirs()`（`agents_sync.py` L1138）は `stop_roots` が `repo_root` のため、`.claude/skills/` が空になった後に `.claude/` 自体まで削除され得る。  
   また、元々 `aico-*` を含まず空だった `.claude/skills/` を残すか消すかを含め、掃除対象の境界（`aico-*` 削除の結果空になった親ディレクトリのみ掃除する等）を計画へ明記すべきである。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：シンボリックリンク境界とツール無効化時の空親ディレクトリ掃除範囲を事前に明確化し、導入先資産の誤削除を防ぐため。

## 修正内容

- `plan.md` 第 1 節・ステップ 2 および `notes/001-impact-analysis.md` 第 1 節を更新し、同期先ルートが symlink／通常ファイル時の扱い（有効時 fail-closed 停止・無効化時保護）、`.agents/skills/` 自体が symlink 時の `doctor` スキップ、`aico-*` 配下の symlink 異常検知・同期先破損 symlink／同名ファイル掃除、およびツール無効化時に `aico-*` 削除の結果空になった親ディレクトリのみ掃除する境界を明記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定**：解消（`status: done`、2026-12-30）
- **確認結果**：
  - `plan.md` 第 1 節・ステップ 2 および `notes/001-impact-analysis.md` 第 1 節で、同期先ルート（`.claude/skills`・`.github/skills`）がシンボリックリンクまたは通常ファイルの場合の扱い（有効時 `plan.errors` で fail-closed 停止、無効化時保護）が明記されている。
  - `.agents/skills/` 自体がシンボリックリンクの場合の `doctor.py` スキップ、`aico-*` 実ディレクトリ配下シンボリックリンク（`scripts`・禁止拡張子・`SKILL.md`）の異常検知、および同期先 `aico-*` 配下の破損シンボリックリンク／同名通常ファイル除去が明記されている。
  - ツール無効化時に `aico-*` 削除（`deleted_paths` または `delete_dirs`）が発生した結果空になった親ディレクトリのみ `stop_roots={repo_root}` まで遡って `rmdir()` する境界が明記され、`apply_sync()` L1129-1142 の `delete_dirs` 後の親掃除漏れも捉えられている。
  - なお、コア `aico-*` の `SKILL.md` シンボリックリンクに対する `agents_sync.py` 側の除外漏れは、新規指摘 `planning-round2-002` として分離登録する。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施。`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）。
