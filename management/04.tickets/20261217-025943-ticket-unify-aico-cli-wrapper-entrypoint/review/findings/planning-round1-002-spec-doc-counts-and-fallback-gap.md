---
id: planning-round1-002-spec-doc-counts-and-fallback-gap
title: 仕様書・doctor.py の更新箇所数・ランタイム解決仕様・残存検査に不整合がある
status: done
created: 2026-12-17 23:32:36
updated: 2026-12-18 00:53:25
severity: major
reviewer: Independent Plan Reviewer (worker-high)
---

# 仕様書・doctor.py の更新箇所数・ランタイム解決仕様・残存検査に不整合がある

## 対象

- レビュー対象：[plan.md](../../plan.md)（L28・L30・L69）
- 実物照合先：`template/management/scripts/doctor.py`、`docs/03.spec/07.scripts.md`、`docs/03.spec/08.adoption-and-migration.md`
- 比較基点：`cdc6165`（作業ツリー上の未コミット `plan.md` / `index.md` を含む）

## 指摘内容と根拠

`plan.md` L28・L30 に記載された既存ファイルの更新箇所数・仕様更新範囲と実物に乖離があり、L69 のテスト基準とも自己矛盾が生じている。

1. **実物における出現箇所数と `tools/aico.{sh,bat}` / `tools/aico.*` の差異**
   - `template/management/scripts/doctor.py`：`plan.md` L28 は「全 15 箇所」とするが、実物は 15 行（L179・181・189・191・195・270・289・301・331・345・371・382・468・603・879）に計 16 トークン（`tools/aico.sh` が L289 の 2 件を含む 15 件、加えて **L270 に `tools/aico.{sh,bat}` が 1 件**）存在する。  
     L270 の `tools/aico.{sh,bat}` を対象に含めることを明確にすべきである。
   - `docs/03.spec/07.scripts.md`：`plan.md` L30 は「17 箇所」とするが、実物は 11 行（L32・56・125・127・137・141・183・184・190・299・313）に計 20 トークン（`tools/aico.sh` 10 件、`tools/aico.bat` 8 件［うち L137 の自己更新仕様 2 件は維持］、`tools/aico.{sh,bat}` 1 件、`tools/aico.*` 1 件）存在する。
   - `docs/03.spec/08.adoption-and-migration.md`：`plan.md` L30 は「22 箇所」とするが、実物は 21 行（L33・66・79・84・96・115・116・119・122・124・126・128・154・156・165・190・199・203・210・234・262）に計 36 トークン（`tools/aico.sh` 21 件、`tools/aico.bat` 9 件、`tools/aico.{sh,bat}` 3 件、`tools/aico.*` 3 件）存在する。
2. **仕様書本文のランタイム解決順およびテキスト正規化仕様の更新漏れ**
   - `docs/03.spec/07.scripts.md` L129・L131 は現在「OS 別ラッパーには…」および「（Linux：`python3` → `python`、Windows：`py -3` → `python`）へフォールバックする」と規定している。`template/tools/aico` へ `python3` → `py -3` → `python`（`sys.version_info >= (3, 11)` 実行可能確認）を追加する計画（`plan.md` L9）に合わせて L129・L131 の仕様も更新対象へ明記する必要がある。
   - `docs/03.spec/08.adoption-and-migration.md` L96（`python3` / `py -3` フォールバック記述）、L122（LF 正規化対象の例示に拡張子なし `tools/aico` を含む旨）、および L264（`update.py` / `upgrade.py` の必須テスト項目表への `tools/aico.sh` 削除・独自ファイル保護追記）も更新対象として明記する必要がある。
3. **`plan.md` L30 と L69 の `tools/aico.sh` 残存ゼロ基準の矛盾**
   - `plan.md` L30 は `docs/03.spec/08.adoption-and-migration.md` へ「旧 `tools/aico.sh` 削除仕様」を記載するとする一方、L69 は「対象ドキュメントに `tools/aico.sh` 残存ゼロ」を検証条件としている。移行仕様として `tools/aico.sh` を記述する `08.adoption-and-migration.md` では文字列単体の残存ゼロは成立しないため、コマンド実行例としての残存ゼロ（例：`README.md`・`template/AGENTS.md`・`02.policy/07`・`03.spec/{01,07}`・`04.user-guide/`・`01.manual/` は `tools/aico.sh` 残存ゼロ、`08.adoption-and-migration.md` は `tools/aico.sh <機能名>` 残存ゼロ）へ対象範囲を明確に切り分ける必要がある。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`doctor.py` L270（`tools/aico.{sh,bat}`）および仕様書 `07`/`08` の実態箇所数・ランタイム解決順・テキスト正規化仕様を反映し、`tools/aico.sh` 残存ゼロ検証条件の対象切り分けを明確化して更新漏れとテスト矛盾を防ぐため。

## 修正内容

- **修正概要**：[plan.md](../../plan.md)（合意した仕様 3・ステップ一覧 Step 4/5・検証方針 1/3）を更新し、`doctor.py`（L270 の `tools/aico.{sh,bat}` を含む全 15 行・計 16 トークン）および `docs/03.spec/07.scripts.md`（11 行・20 トークン、L129・L131 のランタイム解決順更新含む）・`docs/03.spec/08.adoption-and-migration.md`（21 行・36 トークン、L96 フォールバック・L122 LF 正規化・L234 削除仕様・L264 テスト項目追記含む）の実物箇所数と更新範囲を明記するとともに、`tools/aico.sh` 残存ゼロ検証の対象をコマンド例・規約文書（`tools/aico.sh` 残存ゼロ）と `08` 章（`tools/aico.sh <機能名>` 残存ゼロ）へ切り分けた。
- **関連コミット**：作業ブランチ上の未コミット変更として反映済み（比較基点 `cdc6165`）

## 独立再確認結果

- **判定**：解消
- **照合根拠**：
  1. 実物出現箇所数とトークン内訳：[plan.md](../../plan.md) L28・L31・L32・L51・L52 で、`template/management/scripts/doctor.py`（L270 の `tools/aico.{sh,bat}` 1 件および L289 の 2 件を含む全 15 行・計 16 トークン）、`docs/03.spec/07.scripts.md`（11 行・計 20 トークン、L137 の `tools/aico.bat` 自己更新丸括弧ブロック仕様 2 件維持）、`docs/03.spec/08.adoption-and-migration.md`（21 行・計 36 トークン）が実物の行・トークン数と完全一致していることを確認した。
  2. 仕様書本文のランタイム解決順およびテキスト正規化仕様：[plan.md](../../plan.md) L31・L32・L52 で、`docs/03.spec/07.scripts.md` L129・L131 の `tools/aico`（POSIX `sh` 互換、`python3` → `py -3` → `python` の `sys.version_info >= (3, 11)` 実行可能確認による WindowsApps スタブ回避）および `tools/aico.bat` 仕様改訂と、`docs/03.spec/08.adoption-and-migration.md` L96（フォールバック）・L122（LF 正規化対象）・L234（旧 `tools/aico.sh` 安全削除仕様）・L264（必須検証ケース表）の更新範囲が漏れなく明記されたことを確認した。
  3. `tools/aico.sh` 残存ゼロ基準の切り分け：[plan.md](../../plan.md) L54・L73 で、`README.md`・`template/AGENTS.md`・`02.policy/07`・`03.spec/{01,07}`・`04.user-guide/`・`01.manual/` は `tools/aico.sh` 残存ゼロ、移行仕様を含む `08.adoption-and-migration.md` はコマンド実行例 `tools/aico.sh <機能名>` 残存ゼロへ明確に切り分けられ、矛盾が解消されたことを確認した。
- **実行環境**：Ubuntu Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：Windows 11（PowerShell・cmd.exe・Git Bash）・PowerShell 7・macOS 実機実行（計画再確認のためコード編集・テスト実行は未実施）
