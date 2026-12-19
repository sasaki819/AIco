---
id: 20261204-225256-ticket-progress-choice-presentation
title: 進行案内の選択肢提示にクライアント指定形式を許可する
status: done
created: 2026-12-04 22:52:56
updated: 2026-12-05 00:28:16
phase: closing
phase_status: done
branch: feature/20261204-225256-ticket-progress-choice-presentation
parent: null
children: []
discussions:
  - 20261204-225211-discussion-progress-choice-presentation
adrs: []
---

# 進行案内の選択肢提示にクライアント指定形式を許可する

## 概要

進行案内の選択肢を通常の番号付き Markdown で提示する既定を保ち、クライアントが選択 UI 用の形式を明示する単一選択で、その形式を使用できるようにする。
選択肢に連番を付けることで、対応画面でのタップ送信と、番号に条件を添えた通常の返信を両立する。

## AC（受け入れ条件）

* [x] `template/AGENTS.md` に、推奨案を先頭にした 2〜4 件の連番付き選択肢、通常の番号付き Markdown の既定、クライアントが形式を明示したときの単一選択の例外が簡潔に記載されていること。
* [x] 選択肢の全文を提示し、番号のみと番号に条件を添えた回答を扱えること。複数項目のまとめ判断とクライアント指示のない場合は通常の番号付き Markdown で提示すること。
* [x] `docs/03.spec/05.agent-config.md`・`06.skills.md` と、`template/.agents/skills/` 内で提示方式を指定する該当箇所が共通規約と整合すること。質問ツール利用や製品別の判定は共通規約で要求せず、DoR・DoD・採否判断は人間が明示した回答で確定すること。
* [x] Markdown の既定とクライアント指定形式の例外を確認し、対応画面での連番付き候補の表示と条件付き返信の検証結果を記録すること。既存の自動テストを通過すること。

## DoR（着手合意）

* **任せる範囲**：配布用 `template/AGENTS.md`、提示形式に関係する配布スキルおよび仕様書の調査・改訂と検証。ルート直下の運営領域への自己適用はリリース工程で扱う。
* **未決事項**：着手を妨げる未決事項はない。修正箇所の確定と検証手順は計画工程で扱う。
* **着手合意**：合意済み（2026-12-04）。議事録の方針に沿った起票と着手について、人間の承認を得た。

## 現在地

* **状況**：人間が DoD を承認し、作業ブランチで完了を確定した。
* **ブロッカー（確認待ち）**：なし。
* **次に取る行動**：作業ブランチのコミットと統合ブランチへの反映を進める。統合後に `main` で一覧を再生成する。

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `template/.agents/skills/aico-create-ticket/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-fix/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-recheck/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-triage/SKILL.md` |
| `M` | `template/.agents/skills/aico-review/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-close/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-implement/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-plan/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-status/SKILL.md` |
| `M` | `template/AGENTS.md` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：全4件を確認した。
  * AC 1 は、候補数・連番・提示方式の既定と例外を [配布規約](../../../../template/AGENTS.md) で確認した。
  * AC 2 は、一括判断が Markdown の対象となることを [独立再確認](review/index.md) で確認した。候補全文と条件付き返信は [実画面検証](plan.md#happier-の実画面検証) で確認した。
  * AC 3 は、配布スキル9件が共通規約を参照し、人間の明示回答による承認が [エージェント設定仕様](../../../../docs/03.spec/05.agent-config.md) と [スキル仕様](../../../../docs/03.spec/06.skills.md) に反映されていることを確認した。
  * AC 4 は、Happier での連番付き表示・タップ送信・条件付き返信を確認し、既存の自動テスト40件が通過した。[検証結果](plan.md#検証結果)
* **未検証項目と人の判断結果**：チケットの検証範囲内ではなし。
* **プロジェクト側設計書・仕様書の更新確認**：`docs/03.spec/05.agent-config.md` と `06.skills.md` を更新済み。
* **ADR の要否判断**：不要。変更は既存の進行案内規約への提示形式の追加であり、判断理由は関連議事録、適用条件は既存仕様書に記録した。
* **関連記録への導線確認**：議事録とチケットの相互参照、および計画から検証結果とレビュー記録をたどれることを確認した。
* **完了承認**：2026年12月5日、人間が DoD を承認した。

## 親子チケット・関連

* [進行案内における選択肢の提示方式](../../../02.discussions/20261204-225211-discussion-progress-choice-presentation.md)
