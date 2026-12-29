---
id: implementation-round1-003-broken-link-fix-missing-for-pr-only-and-cancel
title: pr-only での統合と、中止の反映では、切れたリンクや相互参照の確かめ方と直し方が案内されない
status: in-progress
created: 2026-12-29 20:46:06
updated: 2026-12-29 22:22:29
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

<!-- 実施した修正の概要と関連コミットを記録する -->

## 独立再確認結果

<!-- 独立コンテキストでの再確認結果、実行環境、未確認事項を記録する -->
