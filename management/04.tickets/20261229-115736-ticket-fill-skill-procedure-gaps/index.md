---
id: 20261229-115736-ticket-fill-skill-procedure-gaps
title: スキルに書かれていない手順と案内 21 件を補う
status: open
created: 2026-12-29 11:57:36
updated: 2026-12-30 15:47:52
phase: drafting
phase_status: working
branch: feature/20261229-115736-ticket-fill-skill-procedure-gaps
parent: null
children: []
discussions: []
adrs: []
---

# スキルに書かれていない手順と案内 21 件を補う

## 概要

スキルに書かれておらず、作業者や AI が迷う手順と案内を補う。  
[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) の「改善の候補」から分けた 13 件（1〜13）と、同じチケットの実装中に見つかった 3 件（14〜16）、実装レビューの再確認で見つかった 1 件（17）、完了前の 3 回目手順確認（流れ H〜L）で挙がった 4 件（18〜21）を扱う。  
発見時の記録は、次の場所にある。

- **1〜13**：[plan.md](../20261227-010511-ticket-pr-only-skills-and-docs/plan.md) の判断ログと、[確認結果](../20261227-010511-ticket-pr-only-skills-and-docs/notes/002-skill-scenario-check.md)
- **14〜16・18〜21**：[002-procedure-walkthrough.md](../20261227-010511-ticket-fix-guard-doctor-update-gaps/notes/002-procedure-walkthrough.md)
- **17 と、6 の直し方**：同チケットの実装レビューの 2 回目の再確認（2026-12-30）で見つけ、写しで再現した。内容は、次の表に書いた

| 番号 | 場所 | 補う内容 |
| :--- | :--- | :--- |
| 1 | `aico-ticket-close`（`local-update`） | PR / MR で統合した後は、ローカルの統合ブランチを最新にしてから一覧を再生成し、結果を push すること。最新にしないと、一覧が変わらないまま正常終了する。 |
| 2 | `aico-ticket-close`（共通） | 区切って閉じるときに、残りを起票済みのチケットへ引き継ぐ場合の手順。 |
| 3 | `aico-ticket-close`（`local-update`） | 完了後に PR / MR で修正を求められた場合の手順（今は `pr-only` の場合だけを書いている）。 |
| 4 | `aico-ticket-cancel`（`local-update`） | 起票を、記録に残さず破棄する手順。 |
| 5 | `aico-ticket-cancel`（共通） | 着手済みのチケットを中止するときに、成果物だけを取り消す方法（`pr-only` で分岐点の内容へ戻す具体コマンド、`local-update` で記録のみ取り込む具体コマンドとコミット時点を含む）と、AC・`plan.md` の扱い。 |
| 6 | `aico-ticket-cancel`（`local-update`） | 着手済みのチケットを中止したときの、`## 変更ファイル` の扱い。記録のみを統合ブランチへ取り込むと、残さなかった成果物が一覧に残り、`doctor.py` も示さない。取り込みをコミットした後に、統合ブランチで `update_changed_files.py` を実行すると、一覧から消えることを確かめた。 |
| 7 | `aico-discuss`（`pr-only`） | 現在の管理用ブランチが、統合済みでないことを確かめる方法。 |
| 8 | `aico-discuss`（`pr-only`） | 統合済みのチケットや ADR について後から議事録を作る場合は、参照を議事録の側に書くこと。 |
| 9 | `aico-ticket-status`（`pr-only`） | 完了後に PR / MR で修正を求められたときに、`aico-ticket-close` の手順へたどる案内。 |
| 10 | `aico-ticket-implement`（共通） | 実装の途中でコミットする時期。 |
| 11 | `aico-create-adr`（`pr-only`） | 作業ブランチに作成済みの ADR を、後から先に統合する場合の手順。 |
| 12 | `aico-ticket-status`・`aico-review`（共通） | 「統合ブランチとの差分」を、分岐した後の変更だけを比べる形（`git diff <統合ブランチ>...HEAD`）で明記すること。直接比べると、統合ブランチだけにある別の作業の変更が混ざる。 |
| 13 | スキルまたはガイド（共通） | 統合した後に手元に残るブランチの片付け（今は、導入先の運用に任せている）。 |
| 14 | `aico-archive`（共通） | アーカイブした後に、変更をコミットすること（`pr-only` では、PR / MR での統合も）。 |
| 15 | `aico-discuss`（`local-update`） | 議事録を、既存のチケットや ADR へ関連付けるコマンド（例：`update_frontmatter.py --file <議事録のパス> --add tickets=<チケットID>`）。 |
| 16 | `AGENTS.md`（`local-update`） | リモートだけにあるコミットの有無を確かめるコマンド（例：`git log <統合ブランチ>..origin/<統合ブランチ>`）。今は、有無によって進め方が変わることだけが書かれている。 |
| 17 | `aico-archive`（共通） | 別のブランチが、アーカイブした記録のフォルダに、新しい下位フォルダ（`artifacts/` など）のファイルを加えていた場合の直し方。統合しても競合にならず、ファイルが元の場所に取り残され、`doctor.py` も示さない。すでにある下位フォルダに加えたファイルは、Git が競合として移動先を示すため、対象にしない。 |
| 18 | `aico-ticket-cancel`（`pr-only`） | 統合ブランチの取り込みで記録の本文（`## 親子チケット・関連` 等）が競合した場合の解消方針、および取り込み前コミットの時点（流れ J）。 |
| 19 | `aico-ticket-close`（`pr-only`） | PR / MR 提出前の取り込みで成果物が競合したときに、解消前に仕様判断を人間に尋ねる手順・再承認までのチケット状態の扱い、および取り込みコミット前のリンク切れ扱いの読みやすさ（流れ I）。 |
| 20 | `aico-archive`・`aico-ticket-close`（共通） | 未統合ブランチのチケット自体が完了（`done`）しているかを確かめる具体方法（`git show` 等、流れ K）、およびリンク修正時に `updated` を更新するかどうかの明記（流れ L）。 |
| 21 | `aico-ticket-status`（`local-update`） | 作業ブランチで完了済みのチケットを統合ブランチ上から照会した際に古い記録から `aico-ticket-start` と表示される場合の読み替え（流れ L）。 |

## AC（受け入れ条件）

- [ ] 21 件のそれぞれについて、補う内容が、対象のスキル・`AGENTS.md`・ガイドのいずれかからわかること。行わないと決めたものは、理由を `plan.md` に記録すること。
- [ ] 仕様書（`docs/03.spec/`）とユーザーガイド（`docs/04.user-guide/`、および同期先の `template/management/01.manual/`）の関連箇所が、スキルと同じ内容であること。
- [ ] 補った手順のとおりに、模擬リポジトリで進められること。
- [ ] 補った内容が抜けたことを検出する自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）のスキルと `AGENTS.md`・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）・自動テスト（`tests/`）の調査・設計・実装・検証（スクリプトの動作は変えない）。同じスキルと仕様書を変更するため、[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) を統合した後に着手する。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - 4：統合ブランチにコミットした起票も、記録に残さず破棄してよいか
  - 10：途中のコミットを必須にするか、目安にとどめるか
  - 13：ブランチの片付けを案内するか、今のまま導入先の運用に任せるか
  - 17：スキルに直し方を書くか、`doctor.py` で検出するか（検出する場合は、スクリプトの改善のチケットへ移す）
- **着手合意**：未合意

## 現在地

- **状況**：起票完了
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

- **AC 検証結果と根拠**：
- **未検証項目と人の判断結果**：なし
- **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
- **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
- **関連記録への導線確認**：未確認

## 親子チケット・関連

- 関連チケット（発見元。先に統合する）：[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md)
- 関連チケット（同じく分けた、スクリプトの改善）：[20261229-115736-ticket-warn-stale-base-and-started-tickets](../20261229-115736-ticket-warn-stale-base-and-started-tickets/index.md)
