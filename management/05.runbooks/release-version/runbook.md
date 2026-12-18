---
id: release-version
title: 新バージョンリリース手順
created: 2026-12-04 20:44:10
updated: 2026-12-18 09:59:38
---

# 新バージョンリリース手順

## 概要

本手順書は、AIco 本体の新バージョンリリース（PATCH・MINOR・MAJOR のすべて）を統合ブランチ（`main`）上で安全かつ再現可能に実施するための標準手順である。
[08.adoption-and-migration.md](../../../docs/03.spec/08.adoption-and-migration.md) の 4.2 節および [ADR: 新バージョンリリース運用の Runbook 統一](../../03.adr/20261204-203914-adr-release-via-runbook.md) に基づき、リリース準備・自己適用・クロスプラットフォーム検証・タグ発行・公開確認までを一貫して行う。

## 前提条件

* **ブランチと作業ツリー**：現在の Git ブランチが `main` であり、作業ツリーがクリーンであること。
* **実行環境**：`uv`（または Python 3.11 以上）および `git` が利用可能であること。
* **Windows 検証環境**：評価版 Windows 11 検証 VM（`ssh win11`、通常ユーザー確認時は `gsudo -i Medium`）の検証用リポジトリ（`C:\Users\sasaki\data\aico`）を利用できること（利用不可の場合は未確認環境として人間判断を仰ぐこと）。
* **コード改修の完了**：本リリースに含める機能変更・マイグレーションスクリプト実装・テスト改修がすべて別チケットで完了し、`main` へマージ済みであること。
* **公開境界の遵守**：手順書・実施記録・`CHANGELOG.md` へ非公開リポジトリ URL や機密情報を記載しないこと。

## 入力

実施前に以下の情報を確認すること。

* **対象バージョンと種別**：リリースする SemVer（`X.Y.Z`、タグ `vX.Y.Z`）および種別（PATCH / MINOR / MAJOR）。
* **リリース日**：`CHANGELOG.md` へ記載する日付（`YYYY-MM-DD`）。
* **差分範囲**：前回リリースタグ（`v<prev>`）から `HEAD` までのコミットおよび変更ファイル一覧。
* **移行要否**：構造変更・マイグレーションスクリプト有無の根拠。

## 手順

### 1. 実施記録の作成とリリース内容の棚卸し

1. `aico-runbook-run` に従い、`create_runbook_record.py` を実行して実施記録フォルダを作成する（初期状態は `status: in-progress`）。

```bash
uv run management/scripts/create_runbook_record.py --runbook release-version --slug release-vX-Y-Z --title "AIco vX.Y.Z リリース実施" --json
```

2. 前回タグからのコミット履歴および変更ファイルを確認し、[08.adoption-and-migration.md](../../../docs/03.spec/08.adoption-and-migration.md) 4.1 節の SemVer 基準に沿って `X.Y.Z` とマイグレーション要否を整理する。

```bash
git describe --tags --abbrev=0
git log <前回タグ>..HEAD --oneline
```

3. 決定したバージョン番号とマイグレーション要否の根拠を人間へ提示し、着手合意を得る。
   なお、この時点で新規マイグレーション実装やコード・テスト改修が必要と判明した場合は、本手順書内で直接コード変更を行わず「異常時の対応」に従って別チケットへ引き継ぐこと。

### 2. リリース準備ファイルの更新（段階 2 相当）

配布原本のバージョン定数・マイグレーション説明書・変更履歴を下表のとおり更新する。
なお、AIco 本体ルート側の `management/aico-manifest.json` や運営領域はこの段階では手動編集してはならない。

| 対象ファイル | 更新内容 | 注意事項 |
| :--- | :--- | :--- |
| `template/management/aico-manifest.json` | `aico_version` を `X.Y.Z` へ更新する | ルート側 `management/aico-manifest.json` は編集しない |
| `installer/install.py` | `AICO_VERSION` を `"X.Y.Z"` へ更新する | 定義箇所を 1 箇所のみ保つ |
| `installer/upgrade.py` | `AICO_VERSION` を `"X.Y.Z"` へ更新する | 定義箇所を 1 箇所のみ保つ |
| `installer/migrations/README.md` | 冒頭のバージョン表記とマイグレーション有無の実態を `vX.Y.Z` 時点へ更新する | 記載が実態と一致していること |
| `CHANGELOG.md` | 先頭へ `## [vX.Y.Z] - YYYY-MM-DD` エントリを追記する | 必須 5 項目（日付とタグ・変更内容・変更意図・移行要否と手順・検証済み／未確認環境）をすべて記載する |

### 3. 事前検証・レビュー・リリース準備コミット

1. Linux 環境で自動テストスイートを実行し、バージョン一致検証を含む全件が通過することを確認する。

```bash
uv run -m unittest discover -s tests -v
```

2. リリース種別に応じてレビューを実施する。

| リリース種別 | 独立レビュー（`aico-review`）の要否 | 実施内容 |
| :--- | :--- | :--- |
| **MINOR / MAJOR**<br>（または移行判断を伴うリリース） | **必須** | `aico-review` で独立コンテキストワーカーへ委譲し、指摘があれば `aico-review-triage`・修正・`aico-review-recheck` を完了する |
| **PATCH** | **任意**（人間確認または必要時実施） | 変更内容・`CHANGELOG.md`・テスト結果を人間へ提示して確認を得る |

3. 次段階の `tools/aico update --source .` がクリーンな作業ツリーを要求するため、一覧再生成を実行したうえでリリース準備コミットを作成する。
   ※実施記録（`status: in-progress`）および一覧更新も準備コミットに含めて作業ツリーをクリーンにし、まだ `vX.Y.Z` タグは発行しないこと。

```bash
uv run management/scripts/rebuild_indexes.py --json
git status -sb
```

4. 人間の承認を得てリリース準備コミットを作成する（例：`chore: prepare release vX.Y.Z`）。

### 4. ドッグフーディング自己適用とクロスプラットフォーム検証（段階 3 相当）

1. `main` 上かつ作業ツリーがクリーンな状態で自己適用を実行し、AIco 本体運営領域を旧版から `vX.Y.Z` へ移行する。

```bash
tools/aico update --source . --json
```

2. 厳格診断を実行し、`ERROR=0` および `WARN=0` で通過することを確認する。

```bash
tools/aico doctor --strict --json
```

3. Linux 環境で自己適用後の自動テストスイートを実行し、全件通過することを確認する。

```bash
uv run -m unittest discover -s tests -v
```

4. Windows 11 検証環境（`ssh win11`）へ自己適用後の状態を送り、管理者権限および通常ユーザー権限（`gsudo -i Medium`）の双方で自動テストを実行する。
   検証後は Windows 11 側の検証用リポジトリを元の状態・クリーンな作業ツリーへ戻すこと（一時ファイルも削除する）。

```bash
# 例：未プッシュの HEAD を git bundle で Windows 11 側へ一時転送してテストする場合
git bundle create /tmp/aico-release-check.bundle HEAD
scp /tmp/aico-release-check.bundle win11:C:/Users/sasaki/AppData/Local/Temp/aico-release-check.bundle
rm -f /tmp/aico-release-check.bundle
```

```powershell
# Windows 11 側（C:\Users\sasaki\data\aico）での検証例
git fetch C:\Users\sasaki\AppData\Local\Temp\aico-release-check.bundle HEAD
git checkout --detach FETCH_HEAD
uv run -m unittest discover -s tests -v
gsudo -i Medium uv run -m unittest discover -s tests -v
# 検証後は元のブランチへ戻して作業ツリーと一時ファイルをクリーン化する
git checkout main
Remove-Item C:\Users\sasaki\AppData\Local\Temp\aico-release-check.bundle
```

5. 実測結果（テスト件数・`doctor --strict` 結果・各環境ランタイムバージョン・通常ユーザーでの既知スキップ有無等）が `CHANGELOG.md` の「検証済み環境」記載と完全に一致することを確認する。
   もし差異や異常があれば `CHANGELOG.md` や手順を見直し、必要に応じて自己適用差分をロールバックすること。
6. 人間の承認を得て自己適用差分を `main` へコミットする（例：`chore: self-apply AIco vX.Y.Z`）。

### 5. タグ発行・`latest` ブランチ更新・公開確認（段階 4 相当）

1. 人間の承認を得て、自己適用コミットに対し注釈付きタグ `vX.Y.Z` を発行する。

```bash
git tag -a vX.Y.Z -m "Release vX.Y.Z"
```

2. 最新安定版を指す fast-forward 専用ブランチ `latest` を同一コミットへ進める。
   なお、同名の `latest` タグは作成してはならない。

```bash
git branch -f latest HEAD
```

3. 人間の承認を得て、開発元リポジトリ（`origin`）へ `main`・`latest`・`vX.Y.Z` タグをプッシュする。

```bash
git push origin main latest refs/tags/vX.Y.Z
```

4. `git ls-remote` を実行し、`origin` および公開ミラー（`https://github.com/sasaki819/AIco.git`）の双方で `refs/tags/vX.Y.Z` と `refs/heads/latest` が自己適用コミットのハッシュと一致していることを確認する。

```bash
git ls-remote origin refs/heads/latest refs/tags/vX.Y.Z
git ls-remote https://github.com/sasaki819/AIco.git refs/heads/latest refs/tags/vX.Y.Z
```

### 6. 実施記録の完了確定と一覧再生成

1. 実施記録（`management/05.runbooks/release-version/records/<実施記録ID>/index.md`）へ、実施日・対象バージョン・検証環境ごとの実測結果・未確認事項・自己適用コミット ID・公開確認結果を記録する。
2. 人間の完了承認を得たうえで、`update_frontmatter.py` により実施記録の `status` を `done` へ更新する。

```bash
uv run management/scripts/update_frontmatter.py --file management/05.runbooks/release-version/records/<実施記録ID>/index.md --set status=done --json
```

3. 一覧とダッシュボードを再生成し、厳格診断が `ERROR=0 / WARN=0` であることを確認する。

```bash
uv run management/scripts/rebuild_indexes.py --json
tools/aico doctor --strict --json
```

4. 人間の承認を得て実施記録と一覧更新をコミットし、`origin` の `main` へプッシュする（`vX.Y.Z` タグおよび `latest` ブランチは移動しない）。

## 完了条件

* 配布原本 3 箇所（`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py`）および本体 `management/aico-manifest.json` のバージョンが `X.Y.Z` で一致していること。
* `CHANGELOG.md` に [08.adoption-and-migration.md](../../../docs/03.spec/08.adoption-and-migration.md) 4.2 節の必須 5 項目を満たす `vX.Y.Z` エントリが記録され、検証済み環境の実測値と一致していること。
* `tools/aico update --source .` による自己適用と `tools/aico doctor --strict`（`ERROR=0 / WARN=0`）が通過していること。
* Linux および Windows 11 検証環境（管理者権限・通常ユーザー権限）で自動テストが通過していること（未実施環境がある場合は人間承認済みであり、実施記録と `CHANGELOG.md` に明記されていること）。
* MINOR / MAJOR（または移行判断を伴うリリース）において `aico-review` が完了していること。
* `origin` および公開ミラー（`https://github.com/sasaki819/AIco.git`）に `refs/tags/vX.Y.Z` と `refs/heads/latest` が同一コミットで反映されていること。
* 実施記録が `status: done` に更新され、`rebuild_indexes.py` 実行後の `doctor --strict` が `ERROR=0 / WARN=0` であること。

## 異常時の対応

* **マイグレーション実装やコード・テスト改修が必要と判明した場合**：
  * 本手順書内で直接コードを改修してはならない。
  * 必要に応じ `aico-create-ticket`（`--followup-from <実施記録ID>` 指定）で事前・後続チケットを起票し、実施記録の `followups` へ記録して本手順を一時中断または見送ること（作業中の準備差分がある場合は破棄・切り戻しを人間と合意する）。
* **自己適用（`tools/aico update --source .`）または自己適用後検証が失敗した場合**：
  * タグを発行せず、自己適用差分を `git checkout` 等で作業前状態へロールバックする。
  * 原因の切り分けを行い、配布原本やインストーラの改修が必要な場合は `aico-create-ticket --followup-from <実施記録ID>` へ引き継ぐこと。
* **公開ミラーへの反映が確認できない場合**：
  * 開発元リポジトリ側のミラー設定・ジョブ状態の確認を人間へ依頼し、確認完了まで実施記録を `in-progress` のまま保持すること。
* **公開境界違反（非公開 URL・機密情報の混入）を検知した場合**：
  * コミット前であれば直ちに該当箇所を削除し、プッシュ済みであれば人間へ即時報告して対処を協議すること。

## 改訂履歴

| 日付 | 内容 |
| :--- | :--- |
| 2026-12-04 | 初版作成（[ADR: AIco 本体の新バージョンリリース運用を Runbook へ統一する](../../03.adr/20261204-203914-adr-release-via-runbook.md) に基づく） |
| 2026-12-18 | AIco v0.5.0 のラッパー統一に伴い `tools/aico.sh` 表記を `tools/aico` へ改訂 |
