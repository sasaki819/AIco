---
id: 20261215-214813-ticket-unify-markdown-bullets-to-hyphen
title: Markdown 箇条書き記号をハイフン（- ）へ全面統一する
status: done
created: 2026-12-15 21:48:13
updated: 2026-12-15 23:57:35
phase: closing
phase_status: done
branch: feature/20261215-214813-ticket-unify-markdown-bullets-to-hyphen
parent: null
children: []
discussions: []
adrs: []
---

# Markdown 箇条書き記号をハイフン（- ）へ全面統一する

## 概要

配布原本（`template/`・`installer/`）・公開および仕様ドキュメント（`docs/`）・自動テスト（`tests/`）・ルート文書（`README.md`・`AGENTS.md` マーカー外）における Markdown 箇条書き記号を `* ` から `- ` へ全面統一する。  
ルート直下の運営領域（`.agents/`・`management/01.manual/`・`management/templates/`・`management/scripts/` 等）は配布原本分離規約に従い手作業で改造せずリリース前自己適用（`tools/aico.sh update --source .`）へ委ね、既存の過去管理記録（`management/02.discussions/`・`03.adr/`・`04.tickets/`・`05.runbooks/`）は対象外とする。

## AC（受け入れ条件）

* [x] `template/`（`AGENTS.md`・`.agents/skills/`・`management/01.manual/`・`management/templates/`）・`docs/`（`01.tips/`〜`04.user-guide/`）・`installer/migrations/README.md`・ルート文書（`README.md`・`AGENTS.md` マーカー外）の Markdown 箇条書き記号が `- ` へ統一されていること（コードブロックや強調・斜体・水平線等の非箇条書き記法を破損しないこと）
* [x] `aico-write-markdown`（`template/management/templates/optional-skills/aico-write-markdown/`）および `docs/01.tips/write-markdown.md` 等の文書作成規約・例示で箇条書き記号が `- ` に統一されていること
* [x] `docs/04.user-guide/` と `template/management/01.manual/` の完全一致が維持され、関連テスト（`tests/`）の更新後に `python3 -m unittest discover -s tests -v`（Linux・Windows 11 検証 VM）および `doctor.py --strict` が全件通過すること

## DoR（着手合意）

* **任せる範囲**：対象ファイルの `* ` → `- ` 一括変換（誤変換防止検証含む）、文書作成スキル規約の整備、テスト更新、Linux および Windows 11 検証 VM での自動テスト検証
* **未決事項**：解消済み（`CHANGELOG.md` は過去リリース履歴保持のため対象外、文書作成規約は「`- ` を標準とし、同一ファイル内で記号を統一する」方針で確定）
* **着手合意**：合意済み（2026-12-15）

## 現在地

* **状況**：完了確定済み（`done / closing / done`、作業ブランチでのコミット・`main` マージ待ち）
* **ブロッカー（確認待ち）**：なし（コミット・マージ方法の選択待ち）
* **次に取る行動**：作業ブランチの変更をコミットし、`main` へマージしてローカルブランチ削除・一覧再生成・`origin/main` へプッシュする

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `AGENTS.md` |
| `M` | `README.md` |
| `M` | `docs/01.tips/ai-agent-tips.md` |
| `M` | `docs/01.tips/recommended-agents-md.md` |
| `M` | `docs/01.tips/write-markdown.md` |
| `M` | `docs/02.policy/01.core-concepts.md` |
| `M` | `docs/02.policy/02.glossary-and-overview.md` |
| `M` | `docs/02.policy/03.information-management.md` |
| `M` | `docs/02.policy/04.process-definition.md` |
| `M` | `docs/02.policy/05.branching.md` |
| `M` | `docs/02.policy/06.agent-and-skills.md` |
| `M` | `docs/02.policy/07.script-policy.md` |
| `M` | `docs/02.policy/08.adoption-and-updates.md` |
| `M` | `docs/02.policy/index.md` |
| `M` | `docs/03.spec/01.directory-and-naming.md` |
| `M` | `docs/03.spec/02.records-and-templates.md` |
| `M` | `docs/03.spec/03.workflow.md` |
| `M` | `docs/03.spec/04.branching.md` |
| `M` | `docs/03.spec/05.agent-config.md` |
| `M` | `docs/03.spec/06.skills.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `docs/03.spec/index.md` |
| `M` | `docs/04.user-guide/01.getting-started.md` |
| `M` | `docs/04.user-guide/02.tutorial.md` |
| `M` | `docs/04.user-guide/04.user-guide.md` |
| `M` | `docs/04.user-guide/05.worker-models.md` |
| `M` | `installer/migrations/README.md` |
| `M` | `template/.agents/skills/aico-create-adr/SKILL.md` |
| `M` | `template/.agents/skills/aico-create-ticket/SKILL.md` |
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
| `M` | `template/management/01.manual/01.getting-started.md` |
| `M` | `template/management/01.manual/02.tutorial.md` |
| `M` | `template/management/01.manual/04.user-guide.md` |
| `M` | `template/management/01.manual/05.worker-models.md` |
| `M` | `template/management/templates/discussion.md` |
| `M` | `template/management/templates/optional-skills/aico-archive.md` |
| `M` | `template/management/templates/optional-skills/aico-create-runbook.md` |
| `M` | `template/management/templates/optional-skills/aico-feedback.md` |
| `M` | `template/management/templates/optional-skills/aico-runbook-run.md` |
| `M` | `template/management/templates/optional-skills/aico-ticket-pr.md` |
| `M` | `template/management/templates/optional-skills/aico-write-markdown/SKILL.md` |
| `M` | `template/management/templates/optional-skills/aico-write-markdown/references/writing-guide.md` |
| `M` | `template/management/templates/pr-template.md` |
| `M` | `template/management/templates/runbook-record.md` |
| `M` | `template/management/templates/ticket-index.md` |
| `M` | `template/management/templates/ticket-plan.md` |
| `M` | `template/management/templates/workers/worker-high.md` |
| `M` | `template/management/templates/workers/worker-low.md` |
| `M` | `template/management/templates/workers/worker-middle.md` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lifecycle.py` |
| `M` | `tests/test_user_guide.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：全 3 項目の AC を実装・自動テスト・独立実装レビュー（round1 指摘 0 件）で確認済み。
  * AC 1（`- ` 統一と非破壊）：対象 63 Markdown ファイルの `* ` 箇条書き（通常行・引用ブロック内・`markdown` フェンス内）を `- ` へ変換し、スコープ全 78 Markdown の残存 `* ` 0 件および非箇条書き記法・`AGENTS.md` マーカー内・運営領域・`CHANGELOG.md` の非変更を `git diff` 全行検査と `tests/test_user_guide.py`（`test_markdown_bullets_unified_to_hyphen_in_scope`）で検証済み。
  * AC 2（文書作成規約・例示）：`aico-write-markdown/SKILL.md`（73 行・65〜75 行予算内）・`references/writing-guide.md`（97 行）・`docs/01.tips/write-markdown.md`・`docs/03.spec/06.skills.md` へ「`- ` を標準とし、同一ファイル内で統一」を反映済み。`doctor.py` / `ticket_status.py` の `[-*]` 後方互換も維持し `tests/test_daily_scripts.py` で検証済み。
  * AC 3（完全一致・全件テスト・診断）：`diff -ru docs/04.user-guide template/management/01.manual` で全 6 ファイルの完全一致を確認。`python3 -m unittest discover -s tests -v`（Linux：81/81 OK）、Windows 11 検証 VM 管理者権限（`uv run -m unittest discover -s tests -v`：81/81 OK）、同通常ユーザー権限（`gsudo -i Medium uv run -m unittest discover -s tests -v`：81 tests OK / skipped=19［すべて既知の `WinError 1314` シンボリックリンク作成権限不足］）、および `doctor.py --strict`（OK=9 / WARN=0 / ERROR=0）の全件通過を確認済み。
* **未検証項目と人の判断結果**：なし（Windows 11 一般権限でのシンボリックリンクテスト 19 件スキップは同環境管理者権限にて全件通過確認済み。DoD について完了確定を人間が承認済み（2026-12-15））。
* **プロジェクト側設計書・仕様書の更新確認**：更新済み（`docs/01.tips/`・`docs/02.policy/`・`docs/03.spec/`・`docs/04.user-guide/` 全 25 ファイルを `- ` へ統一し、[06.skills.md](../../../../docs/03.spec/06.skills.md) 4.3 節へ `- ` 標準規約を反映。`docs/04.user-guide/` と `template/management/01.manual/` の完全一致を確認済み）。
* **ADR の要否判断**：新規 ADR 不要（アーキテクチャ・CLI 仕様変更を伴わない表記およびテンプレート記号の統一のため）。
* **関連記録への導線確認**：確認済み（[plan.md](plan.md)・[review/index.md](review/index.md) と整合、未解決レビュー指摘 0 件。関連議事録・ADR・親子チケットなし）。

## 親子チケット・関連

<!-- 親・子チケット、議事録、ADR への相対リンクを記載する -->
