---
id: implementation-round1-004-skills-markdown-priority-wording-explicitness
title: 各スキル内の Markdown 優先順位文言に独自スキル優先・二重適用禁止の明示が省略されている
status: done
created: 2026-12-05 01:21:19
updated: 2026-12-05 11:02:09
severity: minor
reviewer: worker-middle (inherit/research)
---

# 各スキル内の Markdown 優先順位文言に独自スキル優先・二重適用禁止の明示が省略されている

## 対象

* **ファイル**：
  * `template/.agents/skills/aico-create-ticket/SKILL.md`（L29）
  * `template/.agents/skills/aico-discuss/SKILL.md`（L34）
  * `template/.agents/skills/aico-review-fix/SKILL.md`（L35）
  * `template/.agents/skills/aico-ticket-plan/SKILL.md`（L38）
  * `template/.agents/skills/aico-review/SKILL.md`（L39, L58）
  * `template/.agents/skills/aico-create-adr/SKILL.md`（L35）
  * `template/management/templates/optional-skills/aico-feedback.md`（L31）
  * `template/management/templates/optional-skills/aico-runbook-run.md`（L36）
  * `template/management/templates/optional-skills/aico-create-runbook.md`（L33）
  * `template/management/templates/optional-skills/aico-ticket-pr.md`（L41）
* **比較基点**：`655550f`

## 指摘内容と根拠

旧 `aico-markdown-write` を参照していた全 10 スキルは「プロジェクト固有の Markdown 規約（未定義かつ有効時は `aico-write-markdown`）に従って〜」（`aico-feedback.md` は「プロジェクト固有の Markdown 規約を優先し、未定義かつ有効時は `aico-write-markdown` に準拠」）へ更新されているが、「独自スキル優先」および「二重適用しない」の明示表現が各スキル手順文では省略されている。  
`template/AGENTS.md` および `aico-write-markdown.md` の前提条件側には明記されているものの、各スキル単体で読まれた場合でも誤適用を防ぐため、各スキル側にも「プロジェクト固有の Markdown 規約・スキル優先」「二重適用しない」を明示するか検討の余地がある。

**推奨修正案**：全 10 スキルの該当文言を「プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）」等へ統一する（または `AGENTS.md` 側への集約方針として見送る場合は理由を記録する）。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`・2026-12-05 人間承認）
* **理由**：各スキル単体で読まれた場合でも誤適用を防ぐため、全 10 スキルの参照文言に「プロジェクト固有の Markdown 規約・スキル優先」「二重適用しない」を明示統一する。

## 修正内容

* **修正概要**：`aico-write-markdown` を参照する全 10 スキル（コア 6 スキル：`aico-create-adr` / `aico-create-ticket` / `aico-discuss` / `aico-review` / `aico-review-fix` / `aico-ticket-plan`、オプショナル 4 スキル：`aico-create-runbook` / `aico-feedback` / `aico-runbook-run` / `aico-ticket-pr`）の該当文言を「プロジェクト固有の Markdown 規約・スキル（未定義かつ有効時のみ `aico-write-markdown` を適用、二重適用しない）」へ統一した。  
* **変更ファイル**：`template/.agents/skills/{aico-create-adr,aico-create-ticket,aico-discuss,aico-review,aico-review-fix,aico-ticket-plan}/SKILL.md`、`template/management/templates/optional-skills/{aico-create-runbook,aico-feedback,aico-runbook-run,aico-ticket-pr}.md`、`tests/test_user_guide.py`  
* **検証結果**：Linux（Python 3.14.4）にて `tests/test_user_guide.py::TestUserGuideSyncAndQuality::test_optional_skills_single_source_and_rename_consistency` に全 10 スキルの文言検査（`aico-write-markdown` 記載・旧名 `aico-markdown-write` 不存在・「二重適用しない」明示）を追加し通過を確認した（全 46 テスト OK）。  
* **関連コミット**：作業ブランチ `feature/20261204-220008-ticket-optional-skills-and-write-markdown` 上の未コミット差分（比較基点 `655550f`）

## 独立再確認結果

* **判定**：解消（`done`・2026-12-05 独立コンテキストワーカー実物照合）  
* **確認根拠**：対象全 10 スキル（計 11 箇所、`aico-review/SKILL.md` の 2 箇所含む）すべてに「プロジェクト固有の Markdown 規約・スキル優先」「二重適用しない」が明記され、残り 11 スキルおよび `template/AGENTS.md` を含めて旧名 `aico-markdown-write` 残存・禁止語混入がないこと、および `tests/test_user_guide.py` の自動検証を確認した。  
* **実行環境**：独立ワーカー静的実物照合（`view_file`）＋親セッション Linux / Python 3.14.4（全 46 テスト OK・`doctor.py` OK=9/WARN=0/ERROR=0）  
* **未確認事項**：サブエージェント環境でのシェル直接実行不可（動的検証は親セッション結果に依拠）、Windows 実機検証未実施
