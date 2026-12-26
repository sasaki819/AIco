---
id: planning-round1-003-doctor-cat7-pr-only-skip-and-remediation-conflict
title: doctor.py Cat 7 のスキップ分岐・remediation・テキスト出力が pr-only 仕様と衝突
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# doctor.py Cat 7 のスキップ分岐・remediation・テキスト出力が pr-only 仕様と衝突

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§4「一覧 5 ファイルの静的案内文固定と `doctor.py` 鮮度検査」）
- `template/management/scripts/doctor.py`（L1068-L1097、L1114-L1129）
- `template/management/scripts/_lib/indexes.py`（L506-L547）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`target_branch is None` 時の全スキップ分岐との衝突（`doctor.py:1068`）**：`plan.md` §4 は `pr-only` 時に `target_branch is None` を含む全診断モードで一覧 5 ファイルの静的案内文一致を検証する仕様だが、現行 `doctor.py:1068` は `if mode_res.mode == "pr" and mode_res.target_branch is None:` で `check_index_freshness()` の呼び出し自体をスキップする。`pr-only` 時は呼び出しをスキップしない（`review/index.md` のみスキップする）改修を `plan.md` に明記する必要がある。
- **`remediation` 3 分岐の誤案内（`doctor.py:1080-1089`）**：現行 `doctor.py` は `if mode_res.mode == "pr":` のときすべて `tools/aico rebuild_indexes --scope reviews --target <チケットID>` を返す。このままでは `pr-only` かつ `mode == "pr"` で一覧 5 ファイルがズレた場合に誤ったコマンドが案内される。一覧 5 ファイルと `review/index.md` で分岐を分け、さらに `pr-only` の統合ブランチ上で検出した際は `rebuild_indexes` が統合ブランチで拒否されるため、非統合ブランチ上で実行する旨を案内する必要がある。また `is_ambiguous_detached` 時の `--mode pr` 補足ヒント（`doctor.py:1084-1087`）も一覧 5 ファイルズレには有効でないため整理が必要である。
- **テキスト出力 OK メッセージの矛盾（`doctor.py:1114-1129`）**：現行のスキップ時は「一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップ」と全スキップ扱いで出力する。`pr-only` で一覧 5 ファイルを検査済みの場合は「一覧 5 ファイルは検査済み、`review/index.md` のみスキップ」と正確に区別する出力仕様を定義する必要がある。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`doctor.py` Cat 7 の `target_branch is None` 分岐・`remediation` 案内・スキップ表示の衝突を解消する仕様を `plan.md` へ明記するため。

## 修正内容

- **修正概要**：`plan.md` §4 を改訂し、`pr-only` 時は `mode == "pr" and target_branch is None` でも `check_index_freshness()` をスキップせず一覧 5 ファイルの静的案内文一致を必ず検証し、`review/index.md` のみスキップ（`review_freshness_skipped = True`）する仕様を明記した。併せて `remediation` を `review/index.md` と一覧 5 ファイル・診断モード・現在ブランチ別に完全分岐させ（一覧 5 ファイルズレへ `--mode pr` ヒントを付けない）、テキスト出力の OK メッセージ区別も定義した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §4 において、`resolved_policy == "pr-only"` では `mode_res.mode == "pr" and mode_res.target_branch is None`（現行 `doctor.py:1068`）でも `check_index_freshness()` をスキップせず一覧 5 ファイルの静的案内文一致を必ず検証し、`review/index.md` のみスキップ（`review_freshness_skipped = True`）する仕様が明記されている。
  - `remediation` 分岐が対象 `s`（`review/index.md` / 一覧 5 ファイル）・診断モード・現在ブランチ別に完全整理され、`is_ambiguous_detached` 時も一覧 5 ファイルズレに `--mode pr` ヒントを付けないことが現行 `doctor.py:1080-1089` と整合している。
  - テキスト出力 OK メッセージが、`local-update` 全スキップ時と `pr-only` での `review/index.md` のみスキップ時（Cat 7 他項目あり時の文言含む）で区別されている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
