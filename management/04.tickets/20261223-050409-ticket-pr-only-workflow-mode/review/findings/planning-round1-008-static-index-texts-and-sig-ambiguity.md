---
id: planning-round1-008-static-index-texts-and-sig-ambiguity
title: 固定案内文の確定文言・ガード関数シグネチャ・JSON 契約が一部未確定
status: done
created: 2026-12-25 00:13:57
updated: 2026-12-25 08:32:16
severity: minor
reviewer: worker-high
---

# 固定案内文の確定文言・ガード関数シグネチャ・JSON 契約が一部未確定

## 対象

- `management/04.tickets/20261223-050409-ticket-pr-only-workflow-mode/plan.md`（§3、§4、§6）
- `template/management/scripts/_lib/cli.py`（L72）
- `template/management/scripts/_lib/validation.py`（L157-L166）
- `template/management/scripts/ticket_status.py`（L135-L141、L175-L189、L217-L239）
- `template/management/index.md`、`template/management/04.tickets/index.md`
- 比較基点：`4729985 (+uncommitted)`

## 指摘内容と根拠

- **ブランチガード関数とエラーメッセージの曖昧さ**：§3 で `require_integration_branch` と「新設 `require_policy_branch` / `require_non_integration_in_pr_only`」が並記されており、既存シグネチャ互換の保ち方と呼び出し先の使い分けが未確定である。また現行 `_lib/validation.py:165` のエラーメッセージは `--allow-non-integration` 指定を案内しているため、`pr-only` 時に解除不可である旨の別メッセージへ分岐する仕様（および `--dry-run` 時もガードを効かせるか）を明記すべきである。
- **一覧 5 ファイル固定案内文の確定文言・構造整合**：§4 の表は内容要約のみであり、確定文言・`04.tickets/index.md` 内の既存 `## 進行中（active）` / `## 完了・中止（closed）` 見出しの扱い・`management/index.md` 冒頭手書き文言との意味整合（`pr-only` でも残置される）および `doctor.py` Cat 7 の Markdown 構造・相対リンク検証を通過する保証が未記載である。なお、ダッシュボード出力への言及では未存在ファイルへの相対リンクを作らないこと。
- **`create_ticket.py` の JSON キーと案内文**：§3 は `pr-only` かつ `branch != current_branch` 時の `data["branch_matches_current"] = False` のみ規定しており、`branch == current_branch` 時や `local-update` 時に `True` を返すかキーを省略するかが未定義である。また作成完了後のテキスト補足案内で `--branch <現在ブランチ>` を単独案内すると再作成と誤解されやすいため、「次回以降は起票時に `--branch <現在ブランチ>`、作成済みの本チケットは `update_frontmatter.py --set branch=<現在ブランチ>`」と区別するのが正確である。
- **`ticket_status.py` の 2 箇所出力と `index_reflected` 分岐位置**：`ticket_status.py` にはチケット未特定時（L135-L141）と特定時（L217-L239）の 2 箇所に `emit_result` があり、双方へ `data["integration_policy"]` を入れるか明記が要る。また `index_reflected = True` の分岐を `ticket_status.py` 側と `check_ticket_reflected_in_indexes()` 側のどちらに置くかも統一すべきである。

## 採否判断（人間選別）

- **判断**：採用（2026-12-25 人間承認）
- **理由**：ブランチガード関数契約、一覧 5 ファイル固定案内文の確定文言、`create_ticket.py` / `ticket_status.py` の JSON・出力分岐を `plan.md` で確定するため。

## 修正内容

- **修正概要**：`plan.md` §3・§4・§6 を改訂し、`require_integration_branch` / `require_non_integration_in_pr_only` のシグネチャ・エラー文言・`--dry-run` 時適用、一覧 5 ファイル固定案内文 3 定数（`PR_ONLY_DASHBOARD_SUMMARY` / `PR_ONLY_DASHBOARD_ACTIVE_TICKETS` / `PR_ONLY_SECTION_LIST`）の確定全文と `04.tickets/index.md` 見出し・手書き領域の扱い、`create_ticket.py` の `data["integration_policy"]` / `data["branch_matches_current"]` 常時収録と区別された補足案内、および `ticket_status.py` の特定／未特定双方の `data["integration_policy"]` と `check_ticket_reflected_in_indexes()` への分岐一元化を確定した。
- **関連コミット**：未コミット（比較基点 `4729985`＋作業ツリー修正）

## 独立再確認結果

- **判定**：解消確認済み（2026-12-25、`worker-high`）
- **照合根拠**：
  - `plan.md` §3 に `require_integration_branch(ctx, *, allow_non_integration=False) -> str | None` と `require_non_integration_in_pr_only(ctx) -> str | None` のシグネチャ、解除フラグ案内を含まない `pr-only` 専用エラー文言、および `--dry-run` 時適用が確定している。
  - `plan.md` §4 に固定案内文 3 定数（`PR_ONLY_DASHBOARD_SUMMARY`・`PR_ONLY_DASHBOARD_ACTIVE_TICKETS`・`PR_ONLY_SECTION_LIST`）の確定全文が記載され、禁止語なし・常体・末尾半角スペース 2 個改行・実在相対リンクのみ・見出し／コードブロックなしの構造であることを `_lib/markdown_links.py` および `template/management/` 実物一覧と照合した。`04.tickets/index.md` の既存見出しが `AICO:AUTO` 内にあること（L3-L13）と、`management/index.md` の手書き領域保持も実物と一致する（参考：冒頭 L3「本ファイルは統合済み記録の一覧であり〜」の表現自体は `AICO:AUTO` 外のため保持される前提）。
  - `create_ticket.py` の `data["integration_policy"]` / `data["branch_matches_current"]` 常時収録と区別された補足案内、`ticket_status.py` の未特定時・特定時双方（L135-L141・L217-L239）の `data["integration_policy"]` 収録、および `check_ticket_reflected_in_indexes()` 側への分岐一元化が明記されている。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：計画レビュー再確認のため、実装コード・自動テスト実行・Windows 11 検証は未実施。
