---
id: implementation-round1-003-skills-spec-adr-move-omits-old-adr-and-doctor
title: 06.skills.md（#11）で作業ブランチ側旧 ADR 戻しと doctor.py 確認が省略されている
status: done
created: 2027-01-01 23:27:55
updated: 2027-01-02 01:45:54
severity: minor
reviewer: worker-high
---

# 06.skills.md（#11）で作業ブランチ側旧 ADR 戻しと doctor.py 確認が省略されている

## 対象

- **対象ファイル**：`docs/03.spec/06.skills.md:284`
- **比較基点**：`1eac0d5 (+uncommitted)`

## 指摘内容と根拠

`docs/03.spec/06.skills.md:284`（`#### \`aico-create-adr\`` の `pr-only` 前提条件）で、作成済み ADR を後から管理用ブランチへ移して先行統合する手順の要約から、以下の 2 点が省略されている。

- **作業ブランチ側における旧 ADR への `--supersedes` 変更の戻し**：`template/.agents/skills/aico-create-adr/SKILL.md:46`・`docs/03.spec/04.branching.md:156`・`docs/04.user-guide/06.pr-only-workflow.md:336` には明記されているが、`06.skills.md:284` は「作業ブランチ側の ADR 本体・参照除去」とだけ記している。  
  `06.skills.md` 単体を参照すると、取り込み後に作業ブランチ側の旧 ADR 変更が残る（または競合する）原因となる。
- **管理用ブランチでの `doctor.py` 確認**：配布原本 `aico-create-adr/SKILL.md:44`・`04.branching.md:155`・`06.pr-only-workflow.md:335` にある統合前の `doctor.py` 確認が省略されている。

| 根拠箇所 | 確認した事実 |
| :--- | :--- |
| `docs/03.spec/06.skills.md:284` | `doctor.py` 確認および作業ブランチ側での旧 ADR `--supersedes` 変更戻しが記述されていない |
| `template/.agents/skills/aico-create-adr/SKILL.md:44-46` | 手順 3 に `doctor.py` 確認、手順 4 に旧 ADR への `--supersedes` 変更除去が明記されている |
| `docs/03.spec/04.branching.md:155-156` | 手順 3 に `doctor.py` 確認、手順 4 に旧 ADR への `--supersedes` 変更除去が明記されている |

**推奨修正**：

- `docs/03.spec/06.skills.md:284` へ、管理用ブランチでの `doctor.py` 確認後に統合する旨と、作業ブランチ側の除去対象に「旧 ADR への `--supersedes` 変更戻し」を含める旨を追記する（必要なら `tests/test_user_guide.py` の `SHARED_RULES` / `test_procedure_gap_guidance_is_stated` へ同期追加する）。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`・2027-01-02）
- **理由**：`docs/03.spec/06.skills.md:284` へ管理用ブランチでの `doctor.py` 確認と作業ブランチ側の旧 ADR `--supersedes` 変更戻しを追記し、スキル・仕様書を完全整合させるため。

## 修正内容

- **変更対象**：`docs/03.spec/06.skills.md`、`tests/test_user_guide.py`
- **修正概要**：`06.skills.md` の `aico-create-adr`（`pr-only` 前提条件）へ、管理用ブランチでの `doctor.py` 確認後に統合する旨と、作業ブランチ側の除去対象へ旧 ADR への `--supersedes` 変更戻しを含める旨を追記した。
- **検査同期**：`tests/test_user_guide.py` の `SHARED_RULES` および `test_procedure_gap_guidance_is_stated`（`#11`）へ同文言の検査を同期反映した。
- **コミット状態**：作業ブランチ未コミット（独立再確認後にコミット予定）。

## 独立再確認結果

- **判定**：解消（`status: done`・2027-01-02）
- **確認内容**：
  - `docs/03.spec/06.skills.md:284` へ、管理用ブランチでの `doctor.py` 確認を経て統合する旨と、作業ブランチ側の除去対象に旧 ADR への `--supersedes` 変更戻しを含める旨が追記されていることを確認した。
  - `template/.agents/skills/aico-create-adr/SKILL.md:44-46` および `docs/03.spec/04.branching.md:155-156` との整合を確認した。
  - `python3 -m unittest tests/test_user_guide.py -v`（31 件）がすべて通過し、`test_procedure_gap_guidance_is_stated` の `#11` 検査に同文言が反映されていることを確認した。
- **実行環境**：Linux / Python 3.14.4 / uv 0.13.8 (x86_64-unknown-linux-gnu)
- **未確認事項**：Windows 11（管理者／通常権限）での検証・全件テストスイート再実行（親側で並列実施中）
