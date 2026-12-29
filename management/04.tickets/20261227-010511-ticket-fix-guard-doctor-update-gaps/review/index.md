# レビュー記録

## レビュー実施記録

| フェーズ | ラウンド | 種別 | 日時 | 比較基点 | 実施者 | 実行環境 | 未確認事項 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| planning | round1 | 初回レビュー | 2026-12-29 13:13:48 | 54cfce6 (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での PR / MR 操作（squash・rebase はローカルで模擬）、スキルの文面だけを読んだ通し確認、不具合 4 の直し方の試作（コードの照合のみ） |
| planning | round1 | 再レビュー | 2026-12-29 14:02:16 | d02ac5b (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作（PowerShell 5.1 でのコマンドの確認を含む）、実際の GitHub / GitLab での PR / MR 操作（squash・rebase はローカルで模擬）、不具合 4 の直し方の試作（コードの照合と現状の再現のみ）、全自動テスト（計画の文書だけの修正のため） |
| planning | round2 | 再レビュー | 2026-12-29 15:51:57 | d02ac5b (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での動作（リモートはローカルで模擬）、全自動テスト（計画の文書だけの修正のため） |

## 指摘一覧

<!-- AICO:AUTO:BEGIN:findings -->

| 指摘ID | タイトル | 重要度 | 状態 | 更新日時 |
| :--- | :--- | :--- | :--- | :--- |
| [planning-round1-001-archive-precheck-flags-merged-branches](findings/planning-round1-001-archive-precheck-flags-merged-branches.md) | アーカイブ前の確認が、統合済みのブランチまで「参照を加えたブランチ」と示す | major | done | 2026-12-29 14:01:57 |
| [planning-round1-002-child-search-misses-unmerged-children](findings/planning-round1-002-child-search-misses-unmerged-children.md) | 統合済みの親を中止するとき、未統合の子が見つからない | major | done | 2026-12-29 14:01:57 |
| [planning-round1-003-self-superseded-adr-breaks-upgrade](findings/planning-round1-003-self-superseded-adr-breaks-upgrade.md) | `superseded_by` の自己参照は今のスクリプトで書けるため、`ERROR` にすると更新が最後に失敗する | major | done | 2026-12-29 14:01:57 |
| [planning-round1-004-doctor-aborts-on-skill-frontmatter](findings/planning-round1-004-doctor-aborts-on-skill-frontmatter.md) | `SKILL.md` の frontmatter を読み込めないと、直した後も `doctor.py` が診断を中止する | major | done | 2026-12-29 14:01:57 |
| [planning-round1-005-remaining-conflicts-understated](findings/planning-round1-005-remaining-conflicts-understated.md) | 書き戻しで残る競合の範囲と直し方が、実際より狭く書かれている | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-006-crlf-contradicts-lf-rule](findings/planning-round1-006-crlf-contradicts-lf-rule.md) | CRLF の記録でほかの行を変えないという検証が、LF に統一する仕様と両立しない | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-007-stop-scope-is-ambiguous](findings/planning-round1-007-stop-scope-is-ambiguous.md) | 不正な `integration_branch` で停止する範囲に、`init.py`・`ticket_status.py`・`--base` の扱いがない | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-008-followups-kinds-defined-in-references](findings/planning-round1-008-followups-kinds-defined-in-references.md) | `followups` の種別の共有先に、`_lib/references.py` が入っていない | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-009-commit-timing-for-runbook-findings](findings/planning-round1-009-commit-timing-for-runbook-findings.md) | Runbook 実施記録の指摘を修正したとき、いつコミットするかがわからない | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-010-worktree-example-needs-committed-ticket](findings/planning-round1-010-worktree-example-needs-committed-ticket.md) | `git worktree add -b` は、起票をコミットする前だと、チケットのない作業フォルダを作る | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-011-manifest-spec-missing-from-doc-list](findings/planning-round1-011-manifest-spec-missing-from-doc-list.md) | 更新する文書に、`integration_branch` を定義する `01.directory-and-naming.md` がない | minor | done | 2026-12-29 14:01:57 |
| [planning-round1-012-related-commit-count-is-wrong](findings/planning-round1-012-related-commit-count-is-wrong.md) | 「関連コミット」がすべて「未コミット」という判断の根拠が、実際の記録と合わない | minor | done | 2026-12-29 15:51:56 |
| [planning-round2-001-archive-precheck-omits-fetch](findings/planning-round2-001-archive-precheck-omits-fetch.md) | アーカイブ前の確認に `git fetch` がなく、別の作業フォルダから push されたブランチを見逃す | minor | done | 2026-12-29 15:51:56 |
| [planning-round2-002-stop-scope-conflicts-with-ac5](findings/planning-round2-002-stop-scope-conflicts-with-ac5.md) | 不正な `integration_branch` で停止する範囲が、AC 5 と合わない | minor | done | 2026-12-29 15:51:57 |

<!-- AICO:AUTO:END:findings -->
