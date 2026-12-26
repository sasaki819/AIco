---
id: planning-round1-004-doctor-invalid-integration-policy-handling
title: doctor.py の integration_policy 不正値時の継続診断方針と出力仕様が未定義
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: major
reviewer: worker-high
---

# doctor.py の integration_policy 不正値時の継続診断方針と出力仕様が未定義

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§2 `manifest.py`、§4 `doctor.py` Cat 7、§5 `doctor.py` Cat 6）
- `template/management/scripts/doctor.py`（L296-L305、L811-L1190）
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **`integration_policy` 不正値時の継続診断・フォールバック方針が未定義**：`plan.md` §2 は `resolve_integration_policy(manifest, *, strict=True)` を定めているが、`doctor.py` が不正な `integration_policy` を受けた際の挙動が未記載である。`doctor.py` や `check_index_freshness()` が `strict=True` で呼び出すと Cat 2 の `ERROR` 報告だけで止まらず `AicoError` でクラッシュし、Cat 3〜7 の検査がスキップされる。
- **暗黙フォールバックの誤検知リスク**：逆に `strict=False` で `"local-update"` へ暗黙フォールバックすると、`pr-only` 導入先が誤って Cat 6 の双方向不一致 `ERROR`・Cat 7 の集計表鮮度 `WARN` を大量に出力する。既存 `integration_branch` 異常時の `invalid_manifest_fallback` 方針と同様に、Cat 2 で `ERROR` を報告しつつ Cat 6 双方向検査・Cat 7 一覧鮮度検査をスキップするか `"local-update"` 扱いとするかを確定すべきである。
- **`doctor.py` の JSON `data` およびテキスト出力への収録有無が未定義**：`init.py`（§5）と `ticket_status.py`（§6）には `data["integration_policy"]` の追加が明記されているが、`doctor.py` の `data`（現行：`mode` / `strict` / `summary`）および人間向けテキスト出力（`診断モード:` 行）に `integration_policy` を含めるか否かが記載されていない。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：`doctor.py` における `integration_policy` 不正値時の継続診断・誤検知防止方針および出力仕様を `plan.md` で確定するため。

## 修正内容

- **修正概要**：`plan.md` §4 および判断ログを改訂し、`doctor.py` で `integration_policy` 不正値時は例外クラッシュや暗黙フォールバックを行わず `resolved_policy = None`（出力文字列 `"invalid"`）として全カテゴリを継続診断する方針を明記した。Cat 2 で `ERROR` を報告しつつ偽陽性防止のため Cat 6 双方向一致チェックおよび Cat 7 一覧鮮度チェックをスキップし、JSON `data["integration_policy"]` およびテキスト出力冒頭の `統合ポリシー: <値>` へ収録する仕様を確定した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §4 および判断ログにおいて、`resolve_integration_policy(ctx.manifest, strict=True)` を `try/except AicoError` で包み、不正値時は例外クラッシュや暗黙フォールバックを避け `resolved_policy: str | None = None`（出力文字列 `"invalid"`）として全カテゴリを継続診断する方針が確定している。
  - Cat 2 での `ERROR` 報告と修復案内、Cat 6 での参照先実在チェック維持＋双方向一致チェックのスキップ明記、および Cat 7 での一覧鮮度検査スキップ＋相対リンク・Markdown 構造チェック継続が現行 `doctor.py`（Cat 2 / 6 / 7）構造と整合している。
  - JSON `data["integration_policy"]`（`"local-update"` / `"pr-only"` / `"invalid"`）とテキスト出力冒頭（`診断モード:` 行直後）の `統合ポリシー: <値>` 収録が明記されている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
