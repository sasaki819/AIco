---
id: planning-round1-003-adr-move-to-mgmt-branch-order-and-side-effects
title: 作成済み ADR の先行統合手順（#11）の退避順序・本文リンク除去・置換戻し漏れ
status: done
created: 2027-01-01 22:09:38
updated: 2027-01-01 22:22:39
severity: major
reviewer: worker-high
---

# 作成済み ADR の先行統合手順（#11）の退避順序・本文リンク除去・置換戻し漏れ

## 対象

- **対象ファイル**：[plan.md](../../plan.md) §2（`aico-create-adr` `#11`）、[001-gap-analysis.md](../../notes/001-gap-analysis.md) §1（`#11`）
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`#11`（`pr-only` で作業ブランチに作成済みの ADR を後から管理用ブランチへ移して先行統合する手順）に、以下の順序不備と副作用漏れがある。

- **削除と配置の順序が逆**：`plan.md` は「作業ブランチから除去・`plan.md` へ後追いステップ追加→管理用ブランチへ配置」と記載しているが、先に作業ブランチから消すと管理用ブランチへ移す元の ADR（ID・本文）が失われる。  
  作業ブランチで一時コミットしてから管理用ブランチで `git checkout <作業ブランチ> -- <ADRパス>` で配置するか、退避後に除去・コミットする順序が必要である。
- **本文相対リンクの除去漏れ**：「未マージチケット参照を外して」は frontmatter の `tickets`（`update_frontmatter.py --remove tickets=<ID>`）だけでなく、本文 `## 関連` の未マージチケットへの相対リンク除去も含めないと、管理用ブランチの `doctor.py` がリンク切れ `ERROR` を出す。  
  未マージの議事録や同ブランチ作成の別 ADR への参照も同様である。
- **`--supersedes` 済み旧 ADR の扱い漏れ**：作業ブランチですでに `accepted --supersedes <旧ADR>` を実行していた場合、旧 ADR の `status: deprecated`・`superseded_by` 更新も作業ブランチに残る。  
  作業ブランチ側で旧 ADR の変更を戻し、管理用ブランチ側で `--supersedes` をやり直す手順が必要である。
- **作業ブランチ側の参照と競合防止の欠落**：除去前の ADR が `index.md`（`adrs`・本文リンク）・`plan.md`・`notes/` に書かれていた場合、先行統合を取り込むまで作業ブランチの `doctor.py` がエラーとなる。  
  また作業ブランチに ADR 本体が残ったままだと取り込み時に add/add 競合や古い内容の残存が起きるため、`git rm`（未追跡なら削除）してコミットする時点を明記すべきである。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `template/.agents/skills/aico-create-adr/SKILL.md:37-47` | 先行統合時の既存手順では未マージチケットを `--ticket` に指定せず、`plan.md` へ後追いステップ（件名・`aico-create-adr` 明記）を加えてから統合する |
| `docs/03.spec/04.branching.md` §3.2 | 管理用ブランチで作成し、未マージのチケットは参照できないため `--ticket` を指定しない |
| `docs/03.spec/07.scripts.md` §4.2 | `--supersedes` は旧 ADR を `deprecated`＋`superseded_by` へ同時更新する |

**推奨修正**：

- 手順を「① 作業ブランチで `plan.md` へ後追いステップ追記・ADR を含め一時コミット（または退避） → ② 最新統合ブランチから管理用ブランチを作成し `git checkout <作業ブランチ> -- <ADRパス>` で配置 → ③ frontmatter `tickets` と本文の未マージ参照を除去（必要時は旧 ADR への `--supersedes` をやり直す）し PR / MR 統合 → ④ 作業ブランチ側では ADR 本体（`git rm`）・旧 ADR 変更・未統合参照を除去してコミット → ⑤ 統合後に取り込み・`adrs` と本文リンク記録・ステップ完了化」のように実害なく ID を維持できる順序へ改訂する。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-01）
- **理由**：`#11` の作成済み ADR 先行統合で ID・本文を失わない退避／配置順序、本文相対リンク除去、`--supersedes` 済み旧 ADR 戻し、作業ブランチ側 `git rm` 時点を確定するため。

## 修正内容

- `plan.md` §2（`aico-create-adr` `#11`）および `notes/001-gap-analysis.md` §1（`#11`）・§4（`#11`）を、ID・本文を失わない 5 段階の安全順序へ改訂した。
- ①作業ブランチで `plan.md` に後追いステップ（件名・`aico-create-adr` 明記）を追記して ADR を含め一時コミット（または退避）し、②最新統合ブランチからの管理用ブランチへ `git checkout <作業ブランチ> -- <ADRパス>` で配置し、③frontmatter `tickets` に加え本文 `## 関連` の未マージチケット・未マージ議事録・同ブランチ作成別 ADR への相対リンクも除去し、作業ブランチで `--supersedes` 済みだった場合は旧 ADR への `--supersedes` を管理用ブランチ側でやり直して `doctor.py` 確認後に PR / MR 統合する流れを明記した。
- ④作業ブランチ側で ADR 本体（`git rm`、未追跡なら削除）・旧 ADR への `--supersedes` 変更・`index.md`／`plan.md`／`notes/` からの未統合 ADR 参照を除去してコミットし、⑤先行統合された最新統合ブランチを取り込んで `adrs` と本文リンクを記録し `plan.md` ステップを `[x]` 化する順序を確定した。
- 関連コミット：作業ブランチ未コミット（再確認後にコミット予定）

## 独立再確認結果

- **判定**：解消（`status: done`）
- **確認結果**：
  - [plan.md](../../plan.md) §2（`aico-create-adr` `#11`）および [001-gap-analysis.md](../../notes/001-gap-analysis.md) §1・§4 が 5 段階の安全順序へ改訂されたことを確認した。
  - ①`plan.md` 追記と一時コミット（または退避）を先行させ、②最新統合ブランチの管理用ブランチへ `git checkout <作業ブランチ> -- <ADRパス>` で配置する順序により、ID・本文が失われない。
  - ③frontmatter `tickets` に加え本文 `## 関連` の未マージチケット・未マージ議事録・同ブランチ作成別 ADR への相対リンク除去、および `--supersedes` の管理用ブランチ側やり直しが明記されている。
  - ④作業ブランチ側での ADR 本体（`git rm`、未追跡なら削除）・旧 ADR の `--supersedes` 変更戻し・`index.md`／`plan.md`／`notes/` の参照除去、⑤先行統合後の取り込みと `adrs`・リンク記録・`[x]` 化が `aico-create-adr/SKILL.md:37-47` および `07.scripts.md:277, 305` と整合している。
  - 補足（実装時の留意）：ADR の frontmatter `discussions` に未マージ議事録 ID が書かれている場合は、③で併せて除去する旨をスキル文面へ含めるとさらに安全である。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）は未確認、模擬リポジトリおよび自動テスト実行（planning 成果物の静的事前照合のため対象外）
