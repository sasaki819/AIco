# レビュー記録

## レビュー実施記録

| フェーズ | ラウンド | 種別 | 日時 | 比較基点 | 実施者 | 実行環境 | 未確認事項 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| planning | round1 | 初回レビュー | 2026-12-29 13:13:48 | 54cfce6 (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での PR / MR 操作（squash・rebase はローカルで模擬）、スキルの文面だけを読んだ通し確認、不具合 4 の直し方の試作（コードの照合のみ） |
| planning | round1 | 再レビュー | 2026-12-29 14:02:16 | d02ac5b (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作（PowerShell 5.1 でのコマンドの確認を含む）、実際の GitHub / GitLab での PR / MR 操作（squash・rebase はローカルで模擬）、不具合 4 の直し方の試作（コードの照合と現状の再現のみ）、全自動テスト（計画の文書だけの修正のため） |
| planning | round2 | 再レビュー | 2026-12-29 15:51:57 | d02ac5b (+uncommitted) | worker-high | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での動作（リモートはローカルで模擬）、全自動テスト（計画の文書だけの修正のため） |
| implementation | round1 | 初回レビュー | 2026-12-29 20:47:09 | ecf430d | worker-high（スキルと文書） | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0 | Windows 11 での動作、実際の GitHub / GitLab での PR / MR 操作（ローカルの bare リポジトリで代用）、スキルだけを渡した別の AI による通し確認、notes/ の退避原本 23 通りの結果の再現、全自動テスト（tests.test_user_guide だけを実行） |
| implementation | round1 | 初回レビュー | 2026-12-29 20:53:55 | ecf430d | worker-high（スクリプトとインストーラー） | Linux 7.0・Python 3.14.4・Git 2.53.0。対象 2dd5463 と比較基点 ecf430d の写しで、変更前後の動作の比較・Markdown 72 ファイルの破損試験 462 通り・関連する自動テスト 178 件・実装を壊したテストの確認 13 通りを実施 | Windows での動作、ファイルの書き込み自体が OS のエラーで失敗した場合の途中状態、管理ルートの名前に空白がある場合の修復案内 |
| implementation | round1 | 再レビュー | 2026-12-29 23:11:00 | 2b93cad | worker-high（スキルと文書） | Linux 7.0.0-48-generic / Python 3.14.4（tools/aico は 3.13.18）/ uv 0.13.8 / Git 2.53.0（対象 cda7b80） | 実際の GitHub / GitLab での PR / MR の統合（手元の bare リポジトリで代えた）、Windows での実行、壊して確かめた数（48 通りと 52 通り）の違いの理由 |
| implementation | round1 | 再レビュー | 2026-12-29 23:17:40 | 2b93cad | worker-high（スクリプトとインストーラー） | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 cda7b80） | Windows での動作、読み取りの権限がない CLAUDE.md での更新、新しい指摘の直す案の試作 |
| implementation | round2 | 再レビュー | 2026-12-30 00:19:11 | 2ff4a9f | worker-high（担当者 B：指摘 001〜006、スキル・仕様書・ガイド・計画） | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 3d94173） | Windows 11 での動作（別に確認）、Git サーバーの画面上での競合の解消、判断ログにある壊し方の数 |
| implementation | round2 | 再レビュー | 2026-12-30 00:22:37 | 2ff4a9f | worker-high（担当者 A：スクリプト・インストーラー・自動テスト。007〜011） | Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 3d94173 の写し） | Windows での動作（別に確認）、全自動テストの再実行（対応するテストだけを実行） |
| implementation | round3 | 再レビュー | 2026-12-30 14:31:33 | 0e79007 | worker-high | Linux 7.0.0-56-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 a7cacf2、修正 81c9501） | Windows 11 での動作、001 修正記録の 2,980 通り全網羅再実行、003 修正記録のツール 3 通り×スキル配置 5 通り全網羅比較、他テストファイル（test_lifecycle・test_installer 等） |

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
| [implementation-round1-001-archive-runs-on-stale-admin-branch](findings/implementation-round1-001-archive-runs-on-stale-admin-branch.md) | アーカイブの手順に、実行するブランチを最新にする手順がなく、手順どおりに進めてもリンクが切れる | major | done | 2026-12-29 23:10:52 |
| [implementation-round1-007-list-write-breaks-record-with-indented-comment](findings/implementation-round1-007-list-write-breaks-record-with-indented-comment.md) | 字下げしたコメントの上にある空の配列へ参照を加えると、記録が読み込めなくなる | major | done | 2026-12-29 23:17:40 |
| [implementation-round1-002-archive-precheck-misses-edits-to-target-record](findings/implementation-round1-002-archive-precheck-misses-edits-to-target-record.md) | アーカイブ前の確認が、アーカイブする記録そのものを変えたブランチを見つけられない | minor | done | 2026-12-29 23:10:52 |
| [implementation-round1-003-broken-link-fix-missing-for-pr-only-and-cancel](findings/implementation-round1-003-broken-link-fix-missing-for-pr-only-and-cancel.md) | pr-only での統合と、中止の反映では、切れたリンクや相互参照の確かめ方と直し方が案内されない | minor | done | 2026-12-29 23:10:52 |
| [implementation-round1-004-ticket-close-precondition-excludes-conflict-step](findings/implementation-round1-004-ticket-close-precondition-excludes-conflict-step.md) | aico-ticket-close の統合ブランチ側の前提条件が、加えた「統合するときの競合の解消」と合わない | minor | done | 2026-12-29 23:10:52 |
| [implementation-round1-005-doc-tests-miss-removed-steps](findings/implementation-round1-005-doc-tests-miss-removed-steps.md) | 文書の検査が、子を探す前の git fetch や、ガイドの起票の順序などの抜けを検出しない | minor | done | 2026-12-29 23:10:52 |
| [implementation-round1-006-ticket-title-and-summary-still-say-14](findings/implementation-round1-006-ticket-title-and-summary-still-say-14.md) | チケットの件名と概要が「14 件」のままで、実際に直した 19 件と合わない | minor | done | 2026-12-29 23:10:52 |
| [implementation-round1-008-remove-by-path-is-silently-ignored](findings/implementation-round1-008-remove-by-path-is-silently-ignored.md) | --remove に記録のパスを渡すと、外されないまま正常終了する | minor | done | 2026-12-29 23:17:40 |
| [implementation-round1-009-write-back-splits-scalar-list-into-characters](findings/implementation-round1-009-write-back-splits-scalar-list-into-characters.md) | 配列でない参照の値が、書き戻しと --followup-from で 1 文字ずつに分かれる | minor | done | 2026-12-29 23:17:40 |
| [implementation-round1-010-claude-md-bom-fix-missing-outside-doctor](findings/implementation-round1-010-claude-md-bom-fix-missing-outside-doctor.md) | CLAUDE.md の BOM で止まったとき、sync_agents.py と upgrade.py が直し方を示さず、更新が途中で残る | minor | done | 2026-12-29 23:17:40 |
| [implementation-round1-011-sync-check-passes-with-unreadable-own-skill](findings/implementation-round1-011-sync-check-passes-with-unreadable-own-skill.md) | 読み込めない独自スキルがあっても、sync_agents.py が最新と表示して正常終了する | minor | done | 2026-12-29 23:17:40 |
| [implementation-round1-012-precheck-before-write-not-covered-by-tests](findings/implementation-round1-012-precheck-before-write-not-covered-by-tests.md) | 書き込む前の検証を外しても、自動テストが失敗しない | minor | done | 2026-12-29 23:17:40 |
| [implementation-round2-001-cancel-fix-misses-parent-and-deliverable-links](findings/implementation-round2-001-cancel-fix-misses-parent-and-deliverable-links.md) | 中止を反映した後の直し方が、消えた親の参照と、残さない成果物へのリンクに当てはまらない | minor | done | 2026-12-30 00:19:11 |
| [implementation-round2-002-pr-only-take-in-conflict-has-no-guidance](findings/implementation-round2-002-pr-only-take-in-conflict-has-no-guidance.md) | pr-only で PR / MR を出す前に取り込んで競合した場合の、解消の方法と、変更ファイルの更新し直しが書かれていない | minor | done | 2026-12-30 00:19:11 |
| [implementation-round2-003-admin-branch-pr-has-no-link-check](findings/implementation-round2-003-admin-branch-pr-has-no-link-check.md) | pr-only の管理用ブランチには、PR / MR を出す前のリンクの確認がなく、アーカイブの PR / MR の統合でもリンクが切れる | minor | done | 2026-12-30 00:19:11 |
| [implementation-round2-004-admin-branch-role-differs-between-policy-and-spec](findings/implementation-round2-004-admin-branch-role-differs-between-policy-and-spec.md) | 管理用ブランチの役割に加えた「リンク切れの修正」が、仕様書とガイドの同じ表にない | minor | done | 2026-12-30 00:19:11 |
| [implementation-round2-005-guide-step3-pushes-after-doctor-error](findings/implementation-round2-005-guide-step3-pushes-after-doctor-error.md) | ガイドの Step 3 のコマンド例を続けて実行すると、リンク切れが表示されても push される | minor | done | 2026-12-30 00:19:11 |
| [implementation-round2-006-ac20-narrowed-without-decision-record](findings/implementation-round2-006-ac20-narrowed-without-decision-record.md) | AC 20 に加えた「導入済みの場合を除き」の判断が、判断ログに記録されていない | minor | done | 2026-12-30 00:19:11 |
| [implementation-round2-007-written-path-not-matched-by-id](findings/implementation-round2-007-written-path-not-matched-by-id.md) | パスのまま書かれた参照は、ID で指定すると外れず、--add では ID が重ねて加わる | minor | done | 2026-12-30 00:22:37 |
| [implementation-round2-008-doctor-splits-single-value-into-characters](findings/implementation-round2-008-doctor-splits-single-value-into-characters.md) | doctor.py が、配列の項目にある単一の値を 1 文字ずつ検査し、同じ原因の ERROR を大量に出す | minor | done | 2026-12-30 00:22:37 |
| [implementation-round2-009-doctor-ok-with-unreadable-nested-skill-md](findings/implementation-round2-009-doctor-ok-with-unreadable-nested-skill-md.md) | スキルの下位のフォルダにある SKILL.md を読み込めないと、同期できていないのに doctor.py が正常と表示する | minor | done | 2026-12-30 00:22:37 |
| [implementation-round2-010-tests-miss-late-claude-md-check](findings/implementation-round2-010-tests-miss-late-claude-md-check.md) | CLAUDE.md の確認を書き込みの後へ移すなど、4 通りの壊し方を自動テストが検出しない | minor | done | 2026-12-30 00:22:37 |
| [implementation-round2-011-install-rejects-claude-md-without-final-newline](findings/implementation-round2-011-install-rejects-claude-md-without-final-newline.md) | install.py が、末尾に改行のない CLAUDE.md を「独自記述が含まれている」として止める | minor | done | 2026-12-30 00:22:37 |
| [implementation-round3-001-unspecified-path-refs-treated-as-added](findings/implementation-round3-001-unspecified-path-refs-treated-as-added.md) | 指定していない参照がパスで書かれていると、新しく加えた参照として扱われ、相手の親を書き換えるか、更新が止まる | minor | done | 2026-12-30 14:31:33 |
| [implementation-round3-002-tests-miss-ok-message-and-kept-paths](findings/implementation-round3-002-tests-miss-ok-message-and-kept-paths.md) | 読み込めない SKILL.md があるのに「正常」とも表示するなど、今回直した箇所の 4 通りの壊し方を自動テストが検出しない | minor | done | 2026-12-30 14:31:33 |
| [implementation-round3-003-doctor-checks-other-skill-md-than-sync](findings/implementation-round3-003-doctor-checks-other-skill-md-than-sync.md) | スキルの本文ではない SKILL.md について、doctor.py が確かめる範囲が、同期の処理と違う | minor | done | 2026-12-30 14:31:33 |

<!-- AICO:AUTO:END:findings -->
