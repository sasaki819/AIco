---
id: implementation-round1-002-discard-leaves-runbook-followups
title: 未統合のチケットを破棄する手順に、Runbook 実施記録の `followups` を元に戻す操作がない
status: done
created: 2026-12-28 01:33:08
updated: 2026-12-28 01:49:46
severity: minor
reviewer: worker-high
---

# 未統合のチケットを破棄する手順に、Runbook 実施記録の `followups` を元に戻す操作がない

## 対象

- `template/.agents/skills/aico-ticket-cancel/SKILL.md` 33〜34 行目（破棄の手順）と、完了条件
- `docs/03.spec/04.branching.md` 3.2 節「中止」（132 行目）
- `docs/04.user-guide/06.pr-only-workflow.md` 7 章（305 行目。`template/management/01.manual/` の写しも同じ）
- 比較基点：`2d5abaa`（未コミットの変更を含む）

## 指摘内容と根拠

- 破棄の手順は、チケットフォルダとブランチの削除だけを求めている。
- `create_ticket.py --followup-from` で起票した場合は、統合済みの Runbook 実施記録の `followups` にもチケット ID が書き込まれる。`04.branching.md` 2.2 節は、作業ブランチでのこの追記を認めている。
- 模擬リポジトリで、統合済みの実施記録を `--followup-from` に指定して 1 PR 完結で起票し、コミットせずに手順どおり破棄した（フォルダを削除し、`main` へ切り替えて、ブランチを削除）。
  - 実施記録の変更が、統合ブランチの作業ツリーに残った（`M management/05.runbooks/ops/records/…/index.md`）。
  - `doctor.py` が「`followups '…-ticket-fix' が実在する記録ではありません`」の `ERROR` を出し、終了コード 1 になった。
- コミット済みの場合は、ブランチの削除で元に戻るため、問題は起きない。
- 「ブランチに他の記録や成果物がないことを確認し」という条件はあるが、起票によって既存の記録が変わることには触れていない。完了条件も、フォルダとブランチが残っていないことだけのため、気づかないまま終えられる。

### 推奨する直し方

- 破棄の手順に、`--followup-from` で起票した場合は、コミットしていない Runbook 実施記録の変更（`followups`）も元に戻すことを加える。
- 完了条件に、起票による変更が作業ツリーに残っていないこと（`git status` で確認）を加える。
- `04.branching.md` とユーザーガイドも揃える。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-28、人間が承認）
- **理由・方針**：手順どおりに破棄すると、統合ブランチの作業ツリーに変更が残り、診断でエラーになる。`followups` を元に戻す操作と、変更が残っていないことの確認を加え、仕様書とユーザーガイドも揃える。

## 修正内容

- **`template/.agents/skills/aico-ticket-cancel/SKILL.md`**：破棄するときに残さないものを一覧にし、`--followup-from` で起票した場合に Runbook 実施記録へ加わった `followups` を、起票前の内容に戻すことを加えた。完了条件に、起票による変更が作業ツリーに残っていないこと（`git status` で確認）を加えた。
- **`docs/03.spec/04.branching.md` 3.2 節「中止」**と**ユーザーガイド `06.pr-only-workflow.md` 7 章**（配布原本の写しを含む）：同じ内容に揃えた。
- **テスト**：`TestPolicyProcedures` に、実施記録から引き継いだ起票をコミットせずに破棄する流れを加えた。`followups` を戻す前は `doctor.py` が `ERROR` を出し、戻した後は `--strict` で通過することを固定した。
- **関連コミット**：未コミット（作業ブランチ `feature/20261227-010511-ticket-pr-only-skills-and-docs` 上、比較基点 `2d5abaa` からの差分）

## 独立再確認結果

- **結果**：解消
- **確認内容**：
  - **記述**：スキル・`04.branching.md` 3.2 節・ユーザーガイド 7 章（写しと一致）は、同じ内容になっている。`create_ticket.py` が `pr-only` で書き換える既存の記録は、`--followup-from` の実施記録だけであり、破棄するものの一覧に漏れはない。
  - **模擬リポジトリ**：`--followup-from` で起票し、直した手順で破棄した。コミット前・コミット後・push 後のどれでも、作業ツリーに変更が残らず、統合ブランチの内容は起票前と一致し、`doctor.py` の `ERROR` は 0 件だった。`followups` を戻さない場合は、指摘のとおり `ERROR` が出た。
  - **完了条件**：`followups` だけを `update_frontmatter.py` で外すと、`updated` の変更が残る。この場合も、`git status` の確認で気づける。
  - **テスト**：写しで `followups` の行を消す、完了条件を元に戻す、のどちらでも `TestIntegrationPolicyDocs` が失敗した。結合テストから `followups` を戻す操作を除くと、`TestPolicyProcedures` が失敗した。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4（自動テスト）・3.13.18（uv run） / uv 0.13.8
- **未確認事項**：Windows 11 での動作と、実際の GitHub / GitLab での PR / MR 操作は未確認（ローカルのリモートと squash マージで模擬した）。
