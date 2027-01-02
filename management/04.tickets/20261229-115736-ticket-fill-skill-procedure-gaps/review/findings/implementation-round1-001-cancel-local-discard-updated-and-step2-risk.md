---
id: implementation-round1-001-cancel-local-discard-updated-and-step2-risk
title: local-update 起票破棄（#4）の Runbook updated 漏れ・手順 2 誤コミット懸念・復元コマンド欠如
status: done
created: 2027-01-01 23:27:55
updated: 2027-01-02 01:45:54
severity: major
reviewer: worker-high
---

# local-update 起票破棄（#4）の Runbook updated 漏れ・手順 2 誤コミット懸念・復元コマンド欠如

## 対象

- **対象ファイル**：`template/.agents/skills/aico-ticket-cancel/SKILL.md:40-42`、`docs/03.spec/06.skills.md:458`
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`#4`（`local-update` における未着手・未コミット起票破棄）の手順記述に、以下の 3 点の不備がある。

- **Runbook 実施記録の `updated` 復元漏れ**：`create_ticket.py:138-147` は `--followup-from` 指定時に Runbook 実施記録の `followups` とあわせて `updated` も現在時刻へ書き換える（[planning-round1-001](planning-round1-001-cancel-local-discard-lacks-bidir-restore-and-test-constraint.md) の独立再確認結果でも申し送り済み）。  
  しかし `aico-ticket-cancel/SKILL.md:41` は `frontmatter と議事録・ADR の updated` のみを挙げており、Runbook 実施記録の `updated` が抜けている。  
  `docs/03.spec/06.skills.md:458` も `followups・--parent / --discussion / --adr の相手側書き戻し` と省略している。
- **「『2. 統合ブランチ側』の手順 2 で行う」誘導による誤コミットのおそれ**：`aico-ticket-cancel/SKILL.md:42` は「他作業の未コミット変更がある場合は、該当追記だけを手動で元に戻し、一覧の更新は『2. 統合ブランチ側』の手順 2 で行う」と案内している。  
  一方、参照先の `aico-ticket-cancel/SKILL.md:73`（手順 2）は `rebuild_indexes.py` 実行直後に「手順 1・2 の変更は、まとめてコミットする。」と記載している。  
  未コミット起票を記録に残さず破棄し、かつ他作業の未コミット変更が混在している状態でそのまま手順 2 に従うと、他作業の未コミット変更まで誤ってコミットするリスクがある。
- **復元コマンド例の欠如**：[plan.md](../../plan.md) §1 および [001-gap-analysis.md](../../notes/001-gap-analysis.md) §3 では具体手順をインラインコード表記で示す方針としていたが、`aico-ticket-cancel/SKILL.md:42` には `git diff` しかなく、混在なし時の復元コマンド例（例：`git checkout -- <パス>` 等）が書かれていない。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `template/management/scripts/create_ticket.py:138-147` | `--followup-from` 実行時に `new_data["followups"]` と `new_data["updated"] = ts` を両方更新する |
| `template/management/scripts/_lib/validation.py:1013-1014` | 双方向書き戻しでは `dst_kind != "ticket"`（議事録・ADR）の `updated` を更新する |
| `template/.agents/skills/aico-ticket-cancel/SKILL.md:41-42` | 復元対象が「議事録・ADR の `updated`」に限定され、混在あり時にコミットを伴う手順 2 へ誘導しており、復元コマンド例がない |
| `template/.agents/skills/aico-ticket-cancel/SKILL.md:73` | 「2. 統合ブランチ側」の手順 2 に「手順 1・2 の変更は、まとめてコミットする。」と書かれている |

**推奨修正**：

- `aico-ticket-cancel/SKILL.md:41` および `docs/03.spec/06.skills.md:458` の復元対象へ、Runbook 実施記録の `updated` も含まれることを明記する（親チケットの `updated` のみ不変）。
- `aico-ticket-cancel/SKILL.md:42` の手順 ③ へ、混在なし時の復元コマンド例をインラインコード表記で補う（`bash` ブロック制限を回避するためインラインとする）。
- 混在あり時は「『2. 統合ブランチ側』の手順 2 の `rebuild_indexes.py` 実行のみを行い（または一覧更新だけを行い）、他作業の未コミット変更を含めてコミットしない」旨を明記する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-02）
- **理由**：`#4` の `local-update` 未コミット起票破棄で Runbook 実施記録の `updated` 復元漏れ・他作業未コミット変更の誤コミットリスク・復元コマンド例欠如を解消するため。

## 修正内容

- **変更対象**：`template/.agents/skills/aico-ticket-cancel/SKILL.md`、`docs/03.spec/06.skills.md`、`tests/test_user_guide.py`
- **修正概要**：`local-update` の未着手・未コミット起票破棄の復元対象へ Runbook 実施記録の `updated` を追加し、親チケットの `updated` のみ不変である旨を明記した。
- **手順と検査の補完**：手順 ③ へ混在なし時のインラインコマンド例（`git checkout -- <パス>` 等）を追記し、混在あり時は手順 2 の一覧再生成コマンドのみを実行して他作業の未コミット変更を含めてコミットしない旨へ改め、`test_user_guide.py` の `#4` 検査を同期更新した。
- **コミット状態**：作業ブランチ未コミット（独立再確認後にコミット予定）。

## 独立再確認結果

- **判定**：解消（`status: done`・2027-01-02）
- **確認内容**：
  - `template/.agents/skills/aico-ticket-cancel/SKILL.md:41` および `docs/03.spec/06.skills.md:458` へ、Runbook 実施記録の `followups` と `updated`、および双方向書き戻しの `updated`（親チケットのみ不変）が復元対象として明記されていることを実物照合し、`create_ticket.py:140-149`・`validation.py:1009-1010` の実装とも一致することを確認した。
  - `aico-ticket-cancel/SKILL.md:42` および `06.skills.md:458` で、混在なし時の復元コマンド例（`git checkout -- <パス>` 等）がインラインコード表記で補われ、混在あり時は手順 2 の一覧再生成コマンドのみを実行して他作業の未コミット変更を含めてコミットしない旨が明記されていることを確認した。
  - `python3 -m unittest tests/test_user_guide.py -v`（31 件）がすべて通過し、`test_procedure_gap_guidance_is_stated` の `#4` 検査が同期されていることを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）での検証・全件テストスイート再実行（親側で並列実施中）
