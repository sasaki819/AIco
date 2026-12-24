---
id: planning-round1-001-pr-mode-active-filter-regression
title: prモードのreview/index.md対象を進行中チケットに絞るとdone直後のPRで漏れが生じる
status: done
created: 2026-12-23 20:32:48
updated: 2026-12-24 01:44:11
severity: major
reviewer: worker-high
---

# prモードのreview/index.md対象を進行中チケットに絞るとdone直後のPRで漏れが生じる

## 対象

- [plan.md](../../plan.md) 41 行目（合意した仕様 3. 一覧鮮度チェック）
- 比較基点：`main`（`3f3ee48`）
- 照合先：`template/management/scripts/_lib/indexes.py` 334〜353 行目

## 指摘内容と根拠

`plan.md` 41 行目は、`pr` モードでの `review/index.md` 鮮度検査対象を「`branch == 対象ブランチ名` に一致する進行中チケット」と定義している。  
しかし、現行の `template/management/scripts/_lib/indexes.py` 339〜343 行目は以下のとおり `is_active_status()` で絞り込んでおらず、未アーカイブの全チケット（`done` / `cancelled` を含む）を検査している。

```python
records = collect_records(ctx.management_root, include_archived=False)
matching = [
    r for r in records if r.kind == "ticket" and r.data.get("branch") == current_branch
]
```

PR 提出・マージ直前はチケットが `status: done`（`closing / done`、未アーカイブ）へ確定済みであるケースが基本である。  
記述どおり `is_active_status()` で絞ると、クローズ PR 時点で `review/index.md` の鮮度ドリフトを見逃す後方退行が発生する。

- **改善提案**：現行挙動に合わせ、「未アーカイブのチケット（`include_archived=False` かつ `branch == 対象ブランチ名`、`done` / `cancelled` 含む）」と明記すること。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`status: done` 確定直後のクローズ PR で `review/index.md` 鮮度ドリフトを見逃す後方退行を防ぐため、現行挙動どおり未アーカイブの全チケット（`done` / `cancelled` 含む）を対象とする仕様へ修正する。

## 修正内容

- **修正概要**：[plan.md](../../plan.md) の「合意した仕様 4. 一覧鮮度チェック」および「検証方針」を更新し、`pr` モードの `review/index.md` 検査対象を現行 `indexes.py` と同じ「未アーカイブの全チケット（`include_archived=False`、`done` / `cancelled` を含む）」へ修正した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261223-050409-ticket-ci-doctor-detached-head-fix` 上の作業ツリー差分）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **照合根拠**：[plan.md](../../plan.md) 95 行目・128 行目・137 行目で、`pr` モードの `review/index.md` 鮮度検査対象を現行 `template/management/scripts/_lib/indexes.py` 339〜343 行目と同じ「未アーカイブの全チケット（`include_archived=False`、`done` / `cancelled` を含む）」へ統一し、単体・結合テスト観点にも `status: done` 未アーカイブチケットが明記されたことを確認した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：計画再確認のため実装・自動テスト実行・Windows 11 実機（`ssh win11`）・GitHub Actions / GitLab CI 実環境動作は未確認。
