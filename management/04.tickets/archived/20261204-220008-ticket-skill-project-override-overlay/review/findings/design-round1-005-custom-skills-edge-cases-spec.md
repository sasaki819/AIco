---
id: design-round1-005-custom-skills-edge-cases-spec
title: custom/skills配下の境界条件（非md/サブディレクトリ・検証優先順・空ファイル/CR・有効オプショナル既存マーカー）未定義
status: done
created: 2026-12-05 23:17:47
updated: 2026-12-06 00:03:14
severity: minor
reviewer: Independent Design Reviewer (research)
---

# custom/skills配下の境界条件（非md/サブディレクトリ・検証優先順・空ファイル/CR・有効オプショナル既存マーカー）未定義

## 対象

* ファイル：`docs/03.spec/06.skills.md` 1.6 節、`docs/03.spec/07.scripts.md` 4.4 節
* 比較基点：`edb91f6`

## 指摘内容と根拠

以下の境界条件が設計書上で未明文化であり、実装時の揺れが生じ得る。

1. **非 `.md` ファイル・サブディレクトリの扱い**：利用者が `.agents/skills/<skill-name>/SKILL.md` と混同して `custom/skills/<skill-name>/SKILL.md` のようにサブディレクトリを作成した場合や、`.gitkeep`・非 `.md` ファイルを置いた場合の扱い（無視か `WARN` か）が未定義。
2. **入力ガード（`ERROR`）と未対象スキル（`WARN`）の優先順位**：未知／無効化済みスキル向けオーバーレイにリポジトリ外シンボリックリンク・CRLF・禁止マーカーが混入していた場合、入力ガードを全 `custom/skills/*.md` へ先行適用（`ERROR`）するか、未対象のため `WARN` でスキップするかが未定義。
3. **0 バイト空ファイルと単独 CR（`\r`）**：既存 `_lib/fs.py` の `check_utf8_lf()` は単独 CR も拒否するため、「空または空白のみ」「CR / CRLF 改行」と表現を揃えるとテスト観点が一致する。
4. **有効なオプショナルスキルの既存 `SKILL.md` マーカー検証**：有効オプショナルスキルは `templates/optional-skills/<name>.md` をベースとしつつ、既存の `.agents/skills/<name>/SKILL.md` が存在する場合に破損マーカー検査を行うか否かを明記しておくと見落としを防げる。

### 推奨修正案

* `docs/03.spec/06.skills.md` 1.6 節および `docs/03.spec/07.scripts.md` 4.4 節へ上記 4 点の境界仕様（①直下の `*.md` のみ対象とし、`.gitkeep` は無視、サブディレクトリやその他非 `.md` エントリは誤配置防止のため `WARN`、②入力ガードは `custom/skills/*.md` 全件へ先行適用、③「空または空白のみ」「CR / CRLF 改行」、④有効オプショナルスキルも既存 `SKILL.md` がある場合はマーカー検証を実施）を簡潔に追記する。

## 採否判断（人間選別）

* **判断**：採用（`in-progress`、2026-12-05 人間選別）
* **理由**：実装着手前に設計仕様の曖昧さ・診断漏れ・エッジケースを仕様書へ明文化しておくことで、実装品質と安全性を担保するため。

## 修正内容

* **修正概要**：`docs/03.spec/06.skills.md` 1.6 節、`docs/03.spec/07.scripts.md` 4.4 / 5 節、および `plan.md` を更新し、境界条件 4 点を明文化した。
  * ① `custom/skills/` 直下の `*.md` のみ対象、`.gitkeep` は無視、サブディレクトリ・その他非 `.md` はスキップ＋`WARN`。
  * ② 入力ガード（`ERROR`）は対象スキル判定（`WARN`）より先に `custom/skills/*.md` 全件へ適用。
  * ③ 「空または空白のみ」「CR / CRLF 改行」へ表現統一。
  * ④ 有効オプショナルスキルも既存 `SKILL.md` が存在する場合は `AICO:OVERRIDE` マーカー破損検査を実施。
* **関連コミット**：未コミット（作業ブランチ上の未コミット差分）

## 独立再確認結果

* **判定**：解消（`done`）
* **確認根拠**：`docs/03.spec/06.skills.md` 1.6 節、`07.scripts.md` 4.4 / 5 節、`plan.md` 1〜2 節の実物を照合し、`.gitkeep` 無視・サブディレクトリ／非 `.md` の `WARN`・入力ガード先行適用・「空または空白のみ」「CR / CRLF」表現統一・有効オプショナルスキル既存 `SKILL.md` 検証の 4 点が反映済みであることを確認。
* **実行環境**：独立再確認ワーカー（`view_file` 静的精読）＋親セッション側 Linux / Python 3.14.4
* **未確認事項**：ワーカー環境でのコマンド直接実行不可（サンドボックス制約）、実装・Windows 実機検証（次フェーズ）
