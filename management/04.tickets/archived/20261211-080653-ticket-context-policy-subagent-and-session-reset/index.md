---
id: 20261211-080653-ticket-context-policy-subagent-and-session-reset
title: スキル共通ポリシー（3層分担・委譲基準・案3-1）・セッションリセット導線・開始時確認の整備
status: done
created: 2026-12-11 08:06:53
updated: 2026-12-12 18:03:18
phase: closing
phase_status: done
branch: feature/20261211-080653-ticket-context-policy-subagent-and-session-reset
parent: null
children: []
discussions:
  - 20261208-135810-discussion-context-window-and-subagent-usage
adrs:
  - 20261211-080644-adr-context-optimization-and-subagent-policy
---

# スキル共通ポリシー（3層分担・委譲基準・案3-1）・セッションリセット導線・開始時確認の整備

## 概要

コンテキスト逼迫を軽減するため、`template/AGENTS.md`・全スキル定義・ワーカー定義を 3 層役割分担へ再編する。  
あわせて、レビュー編集委譲（案 3-1）・`/clear` セッションリセット導線（統一案 1）・開始時確認の整理を実装する。

## AC（受け入れ条件）

* [x] `template/AGENTS.md` に親セッションの委譲基準（途中経過の要否＋目安）が主語明記で定義されていること
* [x] `template/AGENTS.md` にスリム委譲規約（必須 3 語：ゴール・対象範囲・変更可否＋再委譲禁止）と入力解決規約が定義されていること
* [x] `template/AGENTS.md` にセッションリセット案内のルール本体と `aico-ticket-status` 起点の開始時確認が定義されていること
* [x] 全スキル（コア 15・オプショナル 6）から 5 項目規約および 3 段階入力解決の重複コピペが除去されていること
* [x] `worker-{high,middle,low}.md` に返却プロトコル（短文サマリ＋ファイル外出し）と共通停止条件が記載されていること
* [x] `aico-review` および `aico-review-recheck` で、`review/` 配下への編集を許可しワーカー側で指摘作成・一覧更新まで完結させる手順へ更新されていること
* [x] 該当 4 スキル（`plan`・`design`・`implement`・`review-fix`）の `## 報告形式` にセッションリセット参照トリガーが置かれ、`02.tutorial.md`・`04.user-guide.md` に `/clear` 活用例が追記されていること
* [x] 関連仕様書（`docs/02.policy/`・`docs/03.spec/`）が更新され、`python3 -m unittest discover -s tests -v` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：配布原本（`template/`・`docs/`・`tests/`）の仕様整合調査、計画策定、実装および検証
* **未決事項**：旧「5 項目規約」を参照している既存テスト・仕様書の洗い出し（`aico-ticket-plan` の現状調査で洗い出し・対処）
* **着手合意**：合意済み（2026-12-12）

## 現在地

* **状況**：クロージング完了（DoD 承認済み、`status: done` / `closing / done` 確定）
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：作業ブランチの変更をコミットし、`main` へマージして統合後の一覧再生成・ブランチ削除・`push` を行う

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `docs/02.policy/06.agent-and-skills.md` |
| `M` | `docs/03.spec/03.workflow.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/04.user-guide/02.tutorial.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `template/.agents/skills/aico-create-adr/SKILL.md` |
| `M` | `template/.agents/skills/aico-discuss/SKILL.md` |
| `M` | `template/.agents/skills/aico-doctor/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-fix/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-recheck/SKILL.md` |
| `M` | `template/.agents/skills/aico-review-triage/SKILL.md` |
| `M` | `template/.agents/skills/aico-review/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-cancel/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-close/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-design/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-implement/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-plan/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-start/SKILL.md` |
| `M` | `template/.agents/skills/aico-ticket-status/SKILL.md` |
| `M` | `template/AGENTS.md` |
| `M` | `template/management/01.manual/02.tutorial.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/templates/optional-skills/aico-archive.md` |
| `M` | `template/management/templates/optional-skills/aico-create-runbook.md` |
| `M` | `template/management/templates/optional-skills/aico-feedback.md` |
| `M` | `template/management/templates/optional-skills/aico-runbook-run.md` |
| `M` | `template/management/templates/optional-skills/aico-ticket-pr.md` |
| `M` | `template/management/templates/workers/worker-high.md` |
| `M` | `template/management/templates/workers/worker-low.md` |
| `M` | `template/management/templates/workers/worker-middle.md` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：全 8 件達成を確認済み（`template/AGENTS.md`・`worker-{high,middle,low}.md`・全 21 スキル・`aico-review` / `aico-review-recheck`・4 スキルトリガー・`02.tutorial.md` / `04.user-guide.md`・関連ポリシー／仕様書・`tests/test_user_guide.py` 追加回帰テストを含む `python3 -m unittest discover -s tests -v` 全 53 件 OK、独立レビューおよび独立再確認で未解決指摘 0 件）。
* **未検証項目と人の判断結果**：4 AI ツール実ランタイム応答・Windows 環境およびリリース前の `tools/aico.sh update --source .` 自己適用は未検証（本体規約に従い自己適用はリリース前フェーズで実施）。人間承認により受け入れ済み（2026-12-12）。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/02.policy/06.agent-and-skills.md`、`docs/03.spec/03.workflow.md`・`05.agent-config.md`・`06.skills.md`、`docs/04.user-guide/02.tutorial.md`・`04.user-guide.md`）。
* **ADR の要否判断**：新規作成不要（既存 ADR [20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md) の決定事項に沿った実装であり、追加のアーキテクチャ変更なし）。
* **関連記録への導線確認**：議事録・ADR・関連チケット 2 件への相対リンクおよび frontmatter 参照が整合していることを確認済み。

## 親子チケット・関連

* 議事録：[20261208-135810-discussion-context-window-and-subagent-usage.md](../../../02.discussions/20261208-135810-discussion-context-window-and-subagent-usage.md)
* ADR：[20261211-080644-adr-context-optimization-and-subagent-policy.md](../../../03.adr/20261211-080644-adr-context-optimization-and-subagent-policy.md)
* 関連チケット（並列・後続）：[20261211-080653-ticket-write-markdown-references-and-dir-optional-skills](../20261211-080653-ticket-write-markdown-references-and-dir-optional-skills/index.md) / [20261211-080653-ticket-compact-script-json-and-dedup-output](../20261211-080653-ticket-compact-script-json-and-dedup-output/index.md)
