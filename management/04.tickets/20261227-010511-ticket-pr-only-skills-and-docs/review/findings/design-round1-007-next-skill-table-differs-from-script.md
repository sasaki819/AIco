---
id: design-round1-007-next-skill-table-differs-from-script
title: "`pr-only` の完了・中止済みチケットで、決定表と `ticket_status.py` の推奨が一致しない"
status: done
created: 2026-12-27 18:40:00
updated: 2026-12-27 23:40:55
severity: minor
reviewer: worker-high
---

# `pr-only` の完了・中止済みチケットで、決定表と `ticket_status.py` の推奨が一致しない

## 対象

- `docs/03.spec/06.skills.md` 2.2 節の決定表（`done` または `cancelled` の 2 行）
- 照合先：`determine_next_skill()`（`template/management/scripts/_lib/validation.py`）、`docs/03.spec/07.scripts.md` 4 章 `ticket_status.py` の「ポリシー別判定とマージ方式非依存」
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- `pr-only` で完了済み・未統合の場合、決定表は「PR / MR の統合待ちとして案内」とする。一方、`ticket_status.py` は推奨次スキルとして `aico-ticket-close`（中止では `aico-ticket-cancel`）を返す。
- 返されたスキルの前提条件は `closing / working`（中止では `active`）のため、推奨どおりに実行すると前提条件で止まる。
- 決定表は、統合済みなら「追加作業不要」とする。しかし、スクリプトは現在のブランチが統合ブランチかどうかだけで判定する。模擬リポジトリでは、統合済みのチケットを別の管理用ブランチから `--ticket` で照会すると、「未統合・PR / MR マージ待ち」と返った。
- 現在の `aico-ticket-status` は、対応表を「`ticket_status.py` の判定結果と一致」と説明している。食い違いを仕様に書かないと、表とスクリプトのどちらに従うかがスキルの書き手によって変わる。

### 推奨する直し方

- スクリプトは変えず、決定表に注記を加える。
  - `pr-only` では、スクリプトが `aico-ticket-close`・`aico-ticket-cancel` を返しても、スキルを再実行せず、「PR / MR の統合待ち」と案内する。
  - 統合ブランチ以外では、統合済みでも統合待ちと判定される。統合されたかどうかは、最新の統合ブランチまたは PR / MR 一覧で確認する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-27、人間が承認）
- **理由・方針**：スクリプトは変えず、判定結果の読み替えを決定表に加える。

## 修正内容

- **修正概要**：`docs/03.spec/06.skills.md` 2.2 節の決定表の下に、`pr-only` での判定結果の読み替え（推奨次スキルと統合の有無）を加えた。スクリプトは変えていない。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - `06.skills.md` 2.2 節の読み替えを、`determine_next_skill()` の実装と `07.scripts.md` の `ticket_status.py` の仕様に照合した。推奨次スキルと、統合の有無の判定条件の説明は、どちらも実装と一致する。
  - 模擬リポジトリで、完了済みチケットを作業ブランチ、統合ブランチ、統合後の別の管理用ブランチから照会した。順に `aico-ticket-close`、`none`、`aico-ticket-close`（未統合と判定）が返り、読み替えの対象と一致した。中止済みでは `aico-ticket-cancel` が返った。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8
- **未確認事項**：実際の GitHub / GitLab での PR / MR 操作（squash マージで模擬）と Windows 11 での動作。
