---
id: planning-round1-002-cancel-changed-files-update-scope-and-clean-precondition
title: 統合ブランチ上 update_changed_files.py（#6）の適用条件・クリーン前提漏れ
status: done
created: 2027-01-01 22:09:38
updated: 2027-01-01 22:22:39
severity: major
reviewer: worker-high
---

# 統合ブランチ上 update_changed_files.py（#6）の適用条件・クリーン前提漏れ

## 対象

- **対象ファイル**：[plan.md](../../plan.md) §2（`aico-ticket-cancel` `#6`）・§3、[001-gap-analysis.md](../../notes/001-gap-analysis.md) §1（`#6`）
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`#6` の「記録のみ取り込みをコミットした後、統合ブランチ上で `update_changed_files.py --ticket <チケットID> --json` を実行して残さなかった成果物を `## 変更ファイル` から除く」に、以下の適用条件・実行前提・順序が抜けている。

- **「記録のみ取り込んだ場合」限定の欠落**：`#5` では成果物の一部を残して統合するケースも扱う。  
  一部成果物を残して統合コミットした後に統合ブランチ上で `update_changed_files.py` を実行すると、`base_branch == HEAD` となり残した成果物まで `## 変更ファイル` から消えて「変更されたプロジェクト資産はない。」になる。
- **作業ツリークリーン前提の欠落**：`update_changed_files.py` は既定で `include_uncommitted=True` である。  
  統合ブランチ上に他作業の未コミット変更や未追跡ファイルが存在すると、それらが `## 変更ファイル` に混入する（コミット済み差分限定なら `--committed-only` が必要）。
- **一覧再生成との順序の欠落**：`update_changed_files.py` は `index.md` を更新するため、`local-update` の「2. 統合ブランチ側」手順 2（`rebuild_indexes.py`）の前に実行し、手順 1・2 の変更とまとめてコミットする順序を明記すべきである。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `template/management/scripts/update_changed_files.py:86-103` | `base_branch` 省略時は `integration_branch` を比較基点とし、既定で `include_uncommitted=True` として未コミット変更・未追跡ファイルを含める |
| `template/management/scripts/_lib/git_utils.py:93-118` | `include_uncommitted=True` では `merge-base(base, HEAD)` から作業ツリーまでを比較する |
| `template/.agents/skills/aico-ticket-cancel/SKILL.md:61-70` | `local-update` 統合ブランチ側は手順 1 で確認・修正し、手順 2 で `rebuild_indexes.py` を実行してまとめてコミットする |

**推奨修正**：

- `#6` の適用対象を「成果物を残さず記録のみ取り込んでコミットした場合」に限定し、一部成果物を残す場合は作業ブランチ側で取り込み・統合前に更新する旨を対比明記する。
- 実行前提として「他作業の未コミット変更がないクリーンな状態で実行する（または `--committed-only` を指定する）」旨を加える。
- 更新後の `index.md` を手順 2（`rebuild_indexes.py`）より前に済ませ、まとめてコミットする順序を明記する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：`#6` の統合ブランチ上 `update_changed_files.py` 実行で「記録のみ取り込み」限定・クリーン作業ツリー前提（または `--committed-only`）・`rebuild_indexes.py` 前の順序を明記するため。

## 修正内容

- `plan.md` §2（`aico-ticket-cancel` `#6`）および `notes/001-gap-analysis.md` §1（`#6`）・§4（`#6`）へ、統合ブランチ上での `update_changed_files.py --ticket <チケットID> --json` 実行を「成果物を残さず記録のみ取り込んでコミットした場合」に限定し、一部成果物を残す場合は作業ブランチ側で統合前に更新する旨を対比明記した。
- 実行前提として「他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリーで実行する（または `--committed-only` を指定する）」旨を追記した。
- `local-update` 統合ブランチ側手順 2（`rebuild_indexes.py`）より前に実行し、手順 1・2 の変更とまとめてコミットする順序を明記した。
- 関連コミット：作業ブランチ未コミット（再確認後にコミット予定）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **確認結果**：
  - [plan.md](../../plan.md) §2（`aico-ticket-cancel` `#6`）および [001-gap-analysis.md](../../notes/001-gap-analysis.md) §1・§4 で、適用対象が「成果物を残さず記録のみ取り込んでコミットした場合」に限定され、一部成果物を残す場合は作業ブランチ側で統合前に更新する対比が明記されたことを確認した。
  - 他作業の未コミット変更・未追跡ファイルがないクリーンな作業ツリー前提（または `--committed-only` 指定）が `update_changed_files.py:90-103`・`_lib/git_utils.py:96-108` の実物動作と一致している。
  - `local-update` 統合ブランチ側手順 2（`rebuild_indexes.py`）より前に `update_changed_files.py --ticket <チケットID> --json` を実行し、手順 1・2 の変更とまとめてコミットする順序が `aico-ticket-cancel/SKILL.md:61-70` と整合している。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）
