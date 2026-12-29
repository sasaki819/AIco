# レビュー記録

## レビュー実施記録

| フェーズ | ラウンド | 種別 | 日時 | 比較基点 | 実施者 | 実行環境 | 未確認事項 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| planning | round1 | 初回レビュー | 2026-12-29 13:13:48 | 54cfce6 (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での PR / MR 操作（squash・rebase はローカルで模擬）、スキルの文面だけを読んだ通し確認、不具合 4 の直し方の試作（コードの照合のみ） |
| planning | round1 | 再レビュー | 2026-12-29 14:02:16 | d02ac5b (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作（PowerShell 5.1 でのコマンドの確認を含む）、実際の GitHub / GitLab での PR / MR 操作（squash・rebase はローカルで模擬）、不具合 4 の直し方の試作（コードの照合と現状の再現のみ）、全自動テスト（計画の文書だけの修正のため） |
| planning | round2 | 再レビュー | 2026-12-29 15:51:57 | d02ac5b (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での動作（リモートはローカルで模擬）、全自動テスト（計画の文書だけの修正のため） |
| implementation | round1 | 初回レビュー | 2026-12-29 20:47:09 | ecf430d | worker-high（スキルと文書） | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での PR / MR 操作（ローカルの bare リポジトリで代用）、スキルだけを渡した別の AI による通し確認、notes/ の退避原本 23 通りの結果の再現、全自動テスト（tests.test_user_guide だけを実行） |
| implementation | round1 | 初回レビュー | 2026-12-29 20:53:55 | ecf430d | worker-high（スクリプトとインストーラー） | Linux 7.0・Python 3.14.4・Git 2.53.0。対象 2dd5463 と比較基点 ecf430d の写しで、変更前後の動作の比較・Markdown 72 ファイルの破損試験 462 通り・関連する自動テスト 178 件・実装を壊したテストの確認 13 通りを実施 | Windows での動作、ファイルの書き込み自体が OS のエラーで失敗した場合の途中状態、管理ルートの名前に空白がある場合の修復案内 |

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
| [implementation-round1-001-archive-runs-on-stale-admin-branch](findings/implementation-round1-001-archive-runs-on-stale-admin-branch.md) | アーカイブの手順に、実行するブランチを最新にする手順がなく、手順どおりに進めてもリンクが切れる | major | in-progress | 2026-12-29 22:22:29 |
| [implementation-round1-007-list-write-breaks-record-with-indented-comment](findings/implementation-round1-007-list-write-breaks-record-with-indented-comment.md) | 字下げしたコメントの上にある空の配列へ参照を加えると、記録が読み込めなくなる | major | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-002-archive-precheck-misses-edits-to-target-record](findings/implementation-round1-002-archive-precheck-misses-edits-to-target-record.md) | アーカイブ前の確認が、アーカイブする記録そのものを変えたブランチを見つけられない | minor | in-progress | 2026-12-29 22:22:29 |
| [implementation-round1-003-broken-link-fix-missing-for-pr-only-and-cancel](findings/implementation-round1-003-broken-link-fix-missing-for-pr-only-and-cancel.md) | pr-only での統合と、中止の反映では、切れたリンクや相互参照の確かめ方と直し方が案内されない | minor | in-progress | 2026-12-29 22:22:29 |
| [implementation-round1-004-ticket-close-precondition-excludes-conflict-step](findings/implementation-round1-004-ticket-close-precondition-excludes-conflict-step.md) | aico-ticket-close の統合ブランチ側の前提条件が、加えた「統合するときの競合の解消」と合わない | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-005-doc-tests-miss-removed-steps](findings/implementation-round1-005-doc-tests-miss-removed-steps.md) | 文書の検査が、子を探す前の git fetch や、ガイドの起票の順序などの抜けを検出しない | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-006-ticket-title-and-summary-still-say-14](findings/implementation-round1-006-ticket-title-and-summary-still-say-14.md) | チケットの件名と概要が「14 件」のままで、実際に直した 19 件と合わない | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-008-remove-by-path-is-silently-ignored](findings/implementation-round1-008-remove-by-path-is-silently-ignored.md) | --remove に記録のパスを渡すと、外されないまま正常終了する | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-009-write-back-splits-scalar-list-into-characters](findings/implementation-round1-009-write-back-splits-scalar-list-into-characters.md) | 配列でない参照の値が、書き戻しと --followup-from で 1 文字ずつに分かれる | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-010-claude-md-bom-fix-missing-outside-doctor](findings/implementation-round1-010-claude-md-bom-fix-missing-outside-doctor.md) | CLAUDE.md の BOM で止まったとき、sync_agents.py と upgrade.py が直し方を示さず、更新が途中で残る | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-011-sync-check-passes-with-unreadable-own-skill](findings/implementation-round1-011-sync-check-passes-with-unreadable-own-skill.md) | 読み込めない独自スキルがあっても、sync_agents.py が最新と表示して正常終了する | minor | in-progress | 2026-12-29 22:22:30 |
| [implementation-round1-012-precheck-before-write-not-covered-by-tests](findings/implementation-round1-012-precheck-before-write-not-covered-by-tests.md) | 書き込む前の検証を外しても、自動テストが失敗しない | minor | in-progress | 2026-12-29 22:22:30 |

<!-- AICO:AUTO:END:findings -->
