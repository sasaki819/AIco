---
id: implementation-round1-003-broken-link-fix-missing-for-pr-only-and-cancel
title: pr-only での統合と、中止の反映では、切れたリンクや相互参照の確かめ方と直し方が案内されない
status: done
created: 2026-12-29 20:46:06
updated: 2026-12-29 23:10:52
severity: minor
reviewer: worker-high
---

# pr-only での統合と、中止の反映では、切れたリンクや相互参照の確かめ方と直し方が案内されない

## 対象

- `template/management/templates/optional-skills/aico-archive.md`：46 行
- `template/.agents/skills/aico-ticket-close/SKILL.md`：52 行（手順 5）、54〜65 行（`local-update` のみの手順）
- `template/.agents/skills/aico-ticket-cancel/SKILL.md`：53〜63 行（中止の反映）
- `docs/03.spec/06.skills.md`：221 行、`aico-ticket-close`・`aico-ticket-cancel` の統合ブランチ側の手順
- 比較基点：`ecf430d`

## 指摘内容と根拠

統合した後の確認と直し方は、`aico-ticket-close` の「2. 統合ブランチ側」（`local-update` のみ）だけに書かれている。  
次の 2 つの場面でも同じ問題が起きるが、案内がない。

### `pr-only` で作業ブランチを統合する場合

先にアーカイブが統合され、その後で、参照を加えた作業ブランチを PR で統合する流れを実行した。

- 統合する前の作業ブランチでは、`doctor.py` は正常だった。統合した後の統合ブランチでは、リンク切れの `ERROR` になった。
- `aico-ticket-close` の `pr-only` の手順には、統合ブランチを取り込んでリンクを確かめることが書かれていない。統合だけを行う担当者は気づかない。
- `aico-archive` には「リンク先を `archived/` のパスに直す」とだけあり、どのブランチで直すかがない。`pr-only` の統合ブランチは直接変更できず、`docs/02.policy/05.branching.md` 3.1 節の表にも、統合済みのチケットのリンクを直すブランチは挙がっていない。

### `local-update` で、着手済みのチケットの中止を反映する場合

作業中に、統合ブランチでそのチケットを参照する ADR を作り、チケットがリンクする議事録をアーカイブした。その後、作業ブランチで中止した。

| 反映の方法 | 統合ブランチの `doctor.py` |
| :--- | :--- |
| merge | リンク切れの `ERROR` |
| 記録のみ取り込む（チケットのフォルダを `git checkout <作業ブランチ> -- <パス>` で取り出した） | リンク切れと、「チケットの `adrs` に ADR が含まれていません」の `ERROR` |

- 「記録のみ取り込む」では、統合ブランチ側で書き戻された `adrs` が、作業ブランチ側の内容で上書きされて消える。取り込み方はスキルに書かれていないため、上のコマンドはレビュー担当者が選んだものである。
- `aico-ticket-cancel` の「2. 統合ブランチ側」は一覧の再生成だけで終わり、`doctor.py` での確認も、`aico-ticket-close` の直し方への案内もない。

### 根拠

計画 3.5 節は、`aico-ticket-close` に直し方を書く理由を「統合だけを行う担当者は、`aico-archive` を読まないため」としている。この理由は、上の 2 つの場面にも当てはまる。  
どちらも `doctor.py` を実行すれば気づけ、後から直せる。

### 直す案

- **案 1（推奨）**：次の 2 点を加える。
  - `pr-only`：PR / MR を出す前に、最新の統合ブランチを作業ブランチへ取り込み、`doctor.py` で確かめてリンクを直す。統合した後に気づいた場合は、管理用ブランチで直す。
  - `aico-ticket-cancel` の統合ブランチ側：`doctor.py` で確かめ、`aico-ticket-close` の「2. 統合ブランチ側」の手順 1・3 と同じ方法で直す。
- **案 2**：`aico-archive` に、`pr-only` で直すブランチだけを加える。変更は小さいが、統合や中止を行う担当者が気づけない点は残る。

案 1 の弱点は、`pr-only` で PR / MR を出す前の手順が 1 つ増えることである。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2026-12-29、人間が承認）
- **理由・方針**：
  - 統合や中止だけを行う担当者が、切れたリンクや消えた相互参照に気づけないため、直す。
  - 案 1 を採る。`pr-only` では PR / MR を出す前に、`local-update` の中止では反映した後に、`doctor.py` で確かめて直す手順を加える。PR / MR を出す前の手順が 1 つ増えることは受け入れる。

## 修正内容

- **修正概要**：
  - **`pr-only` の完了と中止**：PR / MR を出す前に、最新の統合ブランチを取り込み、`doctor.py` でリンク切れがないことを確かめる手順を加えた（`aico-ticket-close`「1.」の手順 5、`aico-ticket-cancel`「1.」の手順 3）。統合した後に気づいた場合は、管理用ブランチで直す。
  - **`local-update` の中止**：`aico-ticket-cancel` の「2. 統合ブランチ側」に、リンク切れと、片側だけの相互参照を確かめて直す手順を加えた。直した後に一覧を再生成する順序とした。`--add` で直すと更新日時が変わり、先に再生成すると一覧が古くなるためである。競合の直し方の場所も示した。
  - **そのほかの文書**：仕様書（`04.branching.md` 3.2 節、`06.skills.md`）、方針（`05.branching.md` 3.1 節の、管理用ブランチの役割）、ガイド（`06.pr-only-workflow.md` の 4 章 Step 3 と 7 章）も揃えた。
- **確認**：
  - `local-update` の中止を、merge と、記録のみの取り込みの 2 通りで反映した。書いた手順で直すと、`doctor --strict` が通った（自動テストを加えた）。
  - `pr-only` で、PR / MR を出す前に取り込むとリンク切れがわかり、直してから統合すると切れないことを、001 と同じ自動テストで確かめた。
- **関連コミット**：`fa66866`

## 独立再確認結果

- **結果**：解消（2026-12-29）
- **確認した方法**：
  - 承認された案 1 の 2 点（`pr-only` の PR / MR を出す前と、`local-update` の中止を反映した後）が、スキル・仕様書・方針・ガイドにあることを確かめた。
  - `pr-only`：完了を確定してコミットした後に取り込むと、リンク切れがわかり、直してコミットしてから統合すると切れなかった。書かれた順序で実行できる。
  - `local-update` の中止：merge・記録のみ・統合ブランチで直接反映・着手前の 4 通りを実行した。merge・直接反映・着手前は、書かれた手順で `doctor.py --strict` が通った。記録のみでは、リンク切れ・`adrs`・`children` は書かれたとおりに直ったが、`parent` は直らなかった。
  - ガイド 4 章 Step 3 のコマンド例を、書かれたまま `bash` で実行した。`tools/aico doctor` がリンク切れを `ERROR` で示し、ほかのコマンドはすべて成功した。
  - 文書を壊した写し（`pr-only` の項目を消す、中止の `doctor.py` の手順を消す、ガイドの `git merge main` を消す、方針の表から役割を消す）では、どれも文書の検査が失敗した。
  - 指摘した抜けは解消している。加えた手順に残る問題は、別の指摘として登録した（[implementation-round2-001](implementation-round2-001-cancel-fix-misses-parent-and-deliverable-links.md)・[implementation-round2-002](implementation-round2-002-pr-only-take-in-conflict-has-no-guidance.md)・[implementation-round2-004](implementation-round2-004-admin-branch-role-differs-between-policy-and-spec.md)・[implementation-round2-005](implementation-round2-005-guide-step3-pushes-after-doctor-error.md)）。
  - 対象外の気づき：中止を統合ブランチで直接反映すると、統合ブランチの `phase` は `drafting` のままで、作業ブランチで中止した時点の値は写らない。スキルに写し方は書かれていないが、今回の修正の前からの動作のため、指摘にはしていない。
- **実行環境**：Linux 7.0.0-48-generic / Python 3.14.4 / uv 0.13.8 / Git 2.53.0（対象 `cda7b80`）
- **未確認事項**：実際の GitHub / GitLab での PR / MR の作成と統合
