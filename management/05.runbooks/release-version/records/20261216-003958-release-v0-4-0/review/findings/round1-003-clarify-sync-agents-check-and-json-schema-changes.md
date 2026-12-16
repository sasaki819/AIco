---
id: round1-003-clarify-sync-agents-check-and-json-schema-changes
title: CHANGELOG.md における sync_agents.py --check の drift_count および JSON 旧キー廃止に関する補足漏れ
status: done
created: 2026-12-16 21:03:06
updated: 2026-12-16 21:39:27
severity: minor
reviewer: Independent Release Reviewer (worker-high)
---

# CHANGELOG.md における sync_agents.py --check の drift_count および JSON 旧キー廃止に関する補足漏れ

## 対象

- `CHANGELOG.md`（行 18, 行 30）
- 照合先：`template/management/scripts/sync_agents.py`（行 53, 62）、`template/management/scripts/update_frontmatter.py`、`docs/03.spec/07.scripts.md`（行 287）
- 比較基点：`main`（`411b3a0`）

## 指摘内容と根拠

- **問題点**：`CHANGELOG.md` 行 18 の `sync_agents.py` 変更説明に `--check --json` 時の出力キー変更（旧 `data.drifts` 配列 → `data.drift_count`）が含まれていない。また、行 30 の移行要否注意において、`--pretty`・`--all-checks`・`--verbose` による互換オプション対象外となる `sync_agents.py`（`changed`/`deleted`/`drifts` → 件数キー）・`update_frontmatter.py`（`data.frontmatter` → `data.updated_fields`）の JSON キー変更への言及が抜けている。
- **根拠**：実物コードおよび `docs/03.spec/07.scripts.md` に上記スキーマ変更が実装されており、外部連携・自動化利用者が移行要否欄を読む際の読み替え情報が不足している。
- **修正案**：行 18 へ `（--check 時は drift_count）` を補い、行 30 の移行注意に `sync_agents.py` の配列キー廃止（`changed_count` / `deleted_count` / `drift_count` へ移行）および `update_frontmatter.py` の `data.frontmatter` → `data.updated_fields` 変更の読み替え注意を追記する。

## 採否判断（人間選別）

- 採用（`in-progress`）：2026-12-16 人間判断により採用。`sync_agents.py --check` の `drift_count` および `sync_agents.py`・`update_frontmatter.py` の JSON キー変更を `CHANGELOG.md` へ明記する。

## 修正内容

- `CHANGELOG.md` の変更内容（`sync_agents.py`）へ `（--check 時は drift_count）` を追記し、移行要否注記に `sync_agents.py` の旧配列キー廃止（`changed_count` / `deleted_count` / `drift_count`）および `update_frontmatter.py` の `data.frontmatter` → `data.updated_fields` 変更に関する読み替え注意を追記した（手順 3.4 コミット前の未コミット変更として反映済み）。

## 独立再確認結果

- **判定**：解消（2026-12-16、`Independent Release Recheck Reviewer (worker-high)` による実物照合）
- **照合根拠**：`CHANGELOG.md` 行 18 の `（--check 時は drift_count）` および行 30 の `sync_agents.py`（`changed_count` / `deleted_count` / `drift_count`）・`update_frontmatter.py`（`data.frontmatter` → `data.updated_fields`）の読み替え注記が、実コードと `docs/03.spec/07.scripts.md` に一致していることを確認。
- **実行環境**：Linux / `Python 3.14.4` / `uv 0.13.8`（`uv run` 実行系 `Python 3.13.18`） / `git 2.53.0` / `doctor --strict`（`OK=9 / WARN=0 / ERROR=0`） / `unittest` 81/81 OK（52.050s）
- **未確認事項**：手順 3.3〜6（全体一覧再生成・準備コミット・自己適用・Win11 実機検証・タグ公開確認・完了確定）および macOS・全 4 AI ツール横断実機確認
