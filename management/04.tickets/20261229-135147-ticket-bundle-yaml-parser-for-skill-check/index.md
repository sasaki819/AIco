---
id: 20261229-135147-ticket-bundle-yaml-parser-for-skill-check
title: スキルの frontmatter を正確に検査できるよう、PyYAML を同梱する
status: cancelled
created: 2026-12-29 13:51:47
updated: 2026-12-30 19:58:11
phase: drafting
phase_status: working
branch: feature/20261229-135147-ticket-bundle-yaml-parser-for-skill-check
parent: null
children: []
discussions: []
adrs: []
---

# スキルの frontmatter を正確に検査できるよう、PyYAML を同梱する

## 概要

`doctor.py` は、`SKILL.md` の frontmatter を、AIco の簡易パーサ（`_lib/frontmatter.py`）で読む。  
簡易パーサは AIco の記録のために作ったもので、YAML の一部の書き方だけに対応する。そのため、導入先が作った独自スキルを正しく検査できない。  
YAML パーサの PyYAML を配布スクリプトに同梱し、正確に検査できるようにする。

[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) の計画レビュー（指摘 `planning-round1-004-doctor-aborts-on-skill-frontmatter`）で見つけた。  
依存の方針を変えるため、別のチケットに分けた。

### 今の簡易パーサの問題

15 種類の書き方を、簡易パーサと PyYAML で比べた（2026-12-29、`54cfce6` の配布原本）。

| 問題 | 該当した書き方 |
| :--- | :--- |
| 正しい YAML を読めない（4 種類） | ・`description: >` と `description: \|` による複数行<br>・字下げして次の行へ続ける値<br>・`metadata:` の入れ子（[Agent Skills の仕様](https://agentskills.io/specification)にある項目） |
| 壊れた YAML を正常と判定する（8 種類） | ・値の途中にある「`: `」（例：`description: Use when: testing`）<br>・`@`・`` ` ``・`*`・`%` で始まる値<br>・閉じていない引用符と角括弧、閉じた引用符の後ろに続く文字 |
| 値を取り違える（1 種類） | 行末のコメント（`name: x # comment` を、コメントも含む値として読む） |

- 「正しい YAML を読めない」場合に診断全体が止まる動作は、[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) で直す。このチケットでは、判定そのものを正確にする。
- 配布するスキル 15 件を含む 19 件の `SKILL.md` では、2 つのパーサの判定に食い違いはなかった。

### 方法の比較

| 方法 | 正確さ | 弱点 |
| :--- | :--- | :--- |
| PyYAML を同梱する（採用する案） | 下の「同梱の確認結果」のとおり | ・配布するスクリプトが 213 KB 増える（今は 354 KB）<br>・PyYAML の更新に追従する必要がある<br>・「`doctor.py` は標準ライブラリのみ」という仕様の変更と、ADR が必要 |
| PyYAML を実行時に取得する別のスクリプトを作る | 同梱と同じ | `uv` と、初回のネットワーク接続が必要。仕様上、`doctor.py` には組み込めない |
| 公式の検証ツール [skills-ref](https://pypi.org/project/skills-ref/) を使う（0.1.1 で確認） | 試した構文の誤り 4 種類をすべて検出した | 正しい配列（`[a, b]`）と、Claude Code の独自項目（`argument-hint` など）もエラーにする |
| 簡易パーサを広げる | よくある書き方には対応できる | 正確さは保証できない |

### 同梱の確認結果

PyYAML 6.0.5（MIT ライセンス）の Python 部分（C 拡張を除く 17 ファイル・5,915 行）を写し、標準ライブラリだけの環境（`python3 -I -S`）で確かめた。

- 構文の誤り 9 種類をすべて検出し、正しい書き方 7 種類をすべて通した。
- 同じ項目の重複は、PyYAML だけでは検出できない。構文木を調べる処理を加えて検出した（上の 9 種類に含む）。
- 配布するスキル 15 件の読み取りは、約 5 ミリ秒で終わった。
- 確かめた環境は、Linux の Python 3.14.4 だけである。Python 3.11 と Windows 11 は未確認である。

## AC（受け入れ条件）

- [ ] 1：`SKILL.md` の frontmatter に構文の誤りがあるとき、`doctor.py` が、ファイル名・行番号・理由を示すこと。同じ項目の重複も、誤りとして示すこと。
- [ ] 2：正しい YAML（複数行の文字列・入れ子の `metadata`・配列など）で書いた `SKILL.md` を、`doctor.py` がエラーや警告にしないこと。
- [ ] 3：`doctor.py` と `_launcher.py` が、これまでどおり、追加のインストール・ネットワーク・`uv` のどれもなしで動くこと（最低の対応版である Python 3.11 を含む）。
- [ ] 4：議事録・ADR・チケット・Runbook の frontmatter の読み書きが変わらないこと。
- [ ] 5：同梱した PyYAML の版・ライセンス・更新の手順が、リポジトリからわかること。
- [ ] 「標準ライブラリのみ」とする規約（`docs/02.policy/07.script-policy.md`）と仕様書（`docs/03.spec/07.scripts.md`）を、確定した方針に合わせて更新し、理由を ADR に記録すること。
- [ ] 自動テストを追加し、Linux および Windows 11（管理者／通常権限）で全件通過し `tools/aico doctor --strict` が通ること。

## DoR（着手合意）

- **任せる範囲**：配布原本（`template/`）・インストーラー（`installer/`）・規約（`docs/02.policy/`）・仕様書（`docs/03.spec/`）・ユーザーガイド（`docs/04.user-guide/`）・自動テスト（`tests/`）の調査・設計・実装・検証。`doctor.py` の同じ箇所を変更するため、[20261227-010511-ticket-fix-guard-doctor-update-gaps](../20261227-010511-ticket-fix-guard-doctor-update-gaps/index.md) を統合した後に着手する。
- **未決事項**：次の点は `aico-ticket-plan` で確定する。
  - 同梱する範囲（17 ファイルをそのまま写すか、読み取りに使う 12 ファイル・147 KB に絞るか）
  - 構文の誤りを見つけたときの重要度（今は正常と判定しているため、`ERROR` にすると、該当する導入先では更新が最後の診断で失敗する）
  - `name` と `description` の有無のほかに、Agent Skills の仕様にある決まり（文字数や使える文字など）も検査するか
  - 記録の frontmatter の検査にも使うか
  - PyYAML の新しい版に、いつ、どの手順で追従するか
- **着手合意**：未合意

## 現在地

- **状況**：中止（`drafting` / `working` 時点で方針転換により中止）
- **中止理由**：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md) で `doctor.py` の `SKILL.md` 検査を `aico-*` 限定へ戻す方針を決定したため、PyYAML 同梱の主動機が消滅し、標準ライブラリのみ原則を維持することとした。
- **ブロッカー（確認待ち）**：なし
- **次に取る行動**：なし（新方針にもとづく後続チケットで対応する）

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
- 中止根拠 ADR：[20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence](../../03.adr/20261230-182025-adr-aico-non-interference-boundary-and-claude-md-coexistence.md)
- 関連議事録：[20261230-181842-discussion-aico-non-interference-boundary-cleanup](../../02.discussions/20261230-181842-discussion-aico-non-interference-boundary-cleanup.md)
