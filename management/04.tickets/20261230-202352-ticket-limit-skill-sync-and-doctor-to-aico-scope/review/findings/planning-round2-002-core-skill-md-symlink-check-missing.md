---
id: planning-round2-002-core-skill-md-symlink-check-missing
title: agents_sync.py コアスキル処理の SKILL.md に symlink 除外が抜けている
status: done
created: 2026-12-30 23:18:15
updated: 2026-12-30 23:23:08
severity: minor
reviewer: worker-high
---

# agents_sync.py コアスキル処理の SKILL.md に symlink 除外が抜けている

## 対象

- `management/04.tickets/20261230-202352-ticket-limit-skill-sync-and-doctor-to-aico-scope/plan.md`（L10-12, L20）
- `template/management/scripts/_lib/agents_sync.py`（L718, L798-820）
- 比較基点：`4f9e40a`（チケット配下の未コミット `plan.md` を対象）

## 指摘内容と根拠

`_plan_skills_and_overlays()` における `SKILL.md` のシンボリックリンク扱いに、オプショナルスキル側とコアスキル側の非対称性がある。

- オプショナルスキル側（`agents_sync.py` L718）は `dst_md.is_file() and not dst_md.is_symlink()` とし、シンボリックリンクを除外している。
- コアスキル側（`agents_sync.py` L801）は `if not dst_md.is_file() or skill_name in errored_skills:` のみであり、シンボリックリンクを追跡する。

そのため、`.agents/skills/aico-<name>/SKILL.md` がリポジトリ外や別ファイルを指すシンボリックリンクだった場合、コアスキル処理がリンク先を読み込んで `effective_skills` へ格納し、同期先へのコピーや `write_text_atomic()` による `os.replace` 上書きを起こし得る。  
`plan.md` L20 の「`aico-*` 実ディレクトリ配下の `SKILL.md` シンボリックリンクを異常検知対象に含める」方針と整合させるため、コアスキル側（L801）にも `not dst_md.is_symlink()` ガードを追加して読み込み・書換・同期から除外する（異常報告は `doctor.py` または `plan.errors` へ集約する）方針を計画へ明記すべきである。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`、2026-12-30 人間承認）
- **理由**：コアスキル側の `SKILL.md` シンボリックリンク追跡読込・上書きを防ぎ、オプショナルスキル側と挙動を統一するため。

## 修正内容

- `plan.md` 第 1 節および `notes/001-impact-analysis.md` 第 1 節を更新し、`_plan_skills_and_overlays()` のコアスキル `SKILL.md` 処理（`agents_sync.py` L801）へ `not dst_md.is_symlink()` ガードを追加し、異常検知は `doctor.py` および `plan.errors` へ集約する方針を明記した（作業ツリー上・未コミット）。

## 独立再確認結果

- **判定（2026-12-30・round2 再確認）**：解消（`status: done` へ更新）
- **確認内容**：
  - `plan.md` 第 1 節（L12）および `notes/001-impact-analysis.md` 第 1 節（L20）に、`_plan_skills_and_overlays()` のコアスキル `SKILL.md` 処理（`agents_sync.py` L801）へオプショナルスキル側（L718）と同等の `not dst_md.is_symlink()` ガードを追加し、シンボリックリンクの追跡読込・上書き・同期を防ぐ方針が明記された。
  - `aico-*` の `SKILL.md` シンボリックリンク異常を `doctor.py` および `plan.errors` で検知する方針も `plan.md` 第 1 節（L12, L21）と整合していることを確認した。
- **実行環境**：Linux 7.0.0-56-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0（独立コンテキスト worker-high・静的実物照合）
- **未確認事項**：計画再確認のため実装・自動テスト（Linux / Windows 11）・`tools/aico doctor --strict`・AI ツール実機動作確認は未実施であり、`plan.md` および `notes/001-impact-analysis.md` はコミット前の作業ツリー差分（`4f9e40a` 基点）である。
