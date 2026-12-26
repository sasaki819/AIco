---
id: planning-round2-001-init-invalid-policy-repair-strict-mode
title: init.py の不正 integration_policy 修復ルートで旧ポリシー取得時の strict 挙動が未定義
status: done
created: 2026-12-25 08:32:20
updated: 2026-12-25 08:43:04
severity: minor
reviewer: worker-high
---

# init.py の不正 integration_policy 修復ルートで旧ポリシー取得時の strict 挙動が未定義

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§2 `resolve_integration_policy`、§5 `init.py` 切替・修復仕様）
- `template/management/scripts/init.py`（L139、L267）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **旧 `integration_policy` 取得時のクラッシュリスク**：round1-002 修正で `plan.md` §5 へ「既存 `aico-manifest.json` の `integration_policy` が不正値だった場合、`--integration-policy <有効値>` 指定または対話ウィザード選択による上書き修復を許可する」およびステップ 5「旧有効ポリシーが `"pr-only"` かつ新ポリシーが `"local-update"`」が追記された。
- 一方、`plan.md` §2 は `resolve_integration_policy(manifest, *, strict=True) -> str` のみを定義し、`strict=False` 時の返り値（`"local-update"` か `None` か）が未定義である。既存 `init.py`（L139・L267）は `resolve_optional_skills(manifest, strict=True)` を呼んでおり、同様に `strict=True` で旧マニフェストを読むと上書き修復ルートが `AicoError` で停止する。
- **改善案**：`plan.md` §2 で `strict=False` 時の返り値仕様（例：不正値時は既定値 `"local-update"`）を明記するか、§5 で `init.py` の対話既定値およびステップ 5 の旧ポリシー判定では `try/except AicoError` で不正値時に `None` 扱い（自動補完なし・必要なら `--sync-refs`）とする旨を明記すること。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`resolve_integration_policy(..., strict=False)` の返り値と `init.py` 不正値修復時の旧ポリシー判定（`try/except AicoError` で `None` 扱い）を `plan.md` へ明記し、修復時のクラッシュを防ぐため。

## 修正内容

- **修正概要**：`plan.md` §2 に `resolve_integration_policy(..., strict=False)` の返り値仕様（未記載・不正値時は既定値 `"local-update"`）を明記し、§5 の `init.py` 修復ルートで旧ポリシー取得を `try/except AicoError` により不正値時 `old_policy = None` 扱い（対話既定表示は `old_policy or "local-update"`、自動補完対象外で必要時のみ `--sync-refs`）とする仕様を確定した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消（`status: done` へ更新）
- **確認結果**：
  - `plan.md` §2（L36）に `resolve_integration_policy(manifest, *, strict=True) -> str` の `strict=True` 時 `AicoError` 送出および `strict=False` 時既定値 `"local-update"` 返却が明記されたことを確認した。
  - `template/management/scripts/_lib/manifest.py`（L213）の `resolve_optional_skills(..., strict=False)` と返り値方針が一貫していることを確認した。
  - `plan.md` §5（L207 以降）で `init.py` の旧ポリシー取得を `resolve_integration_policy(ctx.manifest, strict=True)` の `try/except AicoError` 捕捉により不正値時 `old_policy = None` とし、対話ウィザード既定表示を `old_policy or "local-update"`、ステップ 5 の自動補完条件を `old_policy == "pr-only"` かつ `new_policy == "local-update"`（`old_policy is None` 修復時は `--sync-refs` 明示実行時のみ）とする旨が矛盾なく規定されたことを確認した。
  - 未指定のまま不正値が残る場合はステップ 2 の `validate_manifest(new_manifest)` で停止し、§4 `doctor.py`（L114）の `try/except AicoError` 捕捉方針とも整合していることを確認した。
  - 軽微な誤記として、本指摘 `## 対象`・`## 指摘内容と根拠` に記載された `template/management/scripts/init.py` の行番号 `L139、L267` は、現行実物では `L142`・`L271` であった。
- **新規指摘**：なし
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画フェーズの再確認のため、`init.py` / `_lib/manifest.py` の実装コード・自動テスト実行・Windows 11 検証は未実施。
