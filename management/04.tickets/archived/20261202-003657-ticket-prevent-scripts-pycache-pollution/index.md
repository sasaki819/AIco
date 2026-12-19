---
id: 20261202-003657-ticket-prevent-scripts-pycache-pollution
title: 導入先での management/scripts/_lib/__pycache__/ 生成・初回コミット混入の防止と診断対応
status: done
created: 2026-12-02 00:36:57
updated: 2026-12-03 02:13:44
phase: closing
phase_status: done
branch: feature/20261202-003657-ticket-prevent-scripts-pycache-pollution
parent: null
children: []
discussions: []
adrs: []
---

# 導入先での management/scripts/_lib/__pycache__/ 生成・初回コミット混入の防止と診断対応

## 概要

適用先プロジェクト（`aico_version: 0.2.0`、Ubuntu / `uv` 0.13.8 / CPython 3.13、`.gitignore` に `__pycache__/` 未設定の Vite + React + TypeScript プロジェクト）からの `aico-feedback` により、AIco スクリプト実行時に `<管理ルート>/scripts/_lib/__pycache__/*.pyc` が生成され、導入先の初回コミットや作業ツリーへ混入する事象が報告された。  
本チケットでは、除外設定・バイトコード生成抑止・`doctor` 診断対応および自動テスト・仕様書整合を実装し、あわせて **`v0.2.2`**（パッチバージョンアップ）としてリリースする。

### 発生事象と期待動作

* **実際の動作**：Getting Started の手順どおり `install.py` → `tools/aico.sh init` → 初回コミットを実施した際、`init` 実行で `management/scripts/_lib/__pycache__/*.cpython-313.pyc` が 12 件生成された。`git status` では `?? management/` とディレクトリ単位で表示されるため気付きにくく、`git add -A` で `.pyc` が初回コミットに混入した。その後も `create_ticket.py` 実行で `templates.cpython-313.pyc` が追加生成され未追跡ファイルとして残存したが、`doctor` では追跡済み `.pyc` を検出できなかった。
* **期待動作**：AIco スクリプトを実行しても導入先の作業ツリーにバイトコードキャッシュが未追跡ファイルとして残らず、Getting Started の初回コミット手順に従っても `.pyc` が混入しないこと。また、既に追跡済みのキャッシュがある場合は `doctor` で検知・修復案内できること。

### 再現手順

```bash
# .gitignore に __pycache__/ がない Git リポジトリのルートで実行する
uv run --refresh https://raw.githubusercontent.com/sasaki819/AIco/latest/installer/install.py
tools/aico.sh init --integration-branch main --tools claude
git status --short --untracked-files=all | grep __pycache__
```

### 改修提案（フィードバック起点）

* **配置時の除外設定**：AIco 管理ファイルとして `management/scripts/.gitignore`（`__pycache__/` 等）を配置し、導入先ルートの `.gitignore` へ手を入れずに除外する。
* **生成の抑止**：`_launcher.py` と各スクリプトの冒頭（`_lib` の import 前）で `sys.dont_write_bytecode = True` を設定する（スキルから `uv run <管理ルート>/scripts/*.py` を直接呼ぶ経路もカバーする）。
* **診断**：`doctor` で `<管理ルート>/scripts/` 配下の `__pycache__/` や `*.pyc` が Git で追跡されている場合に `WARN` と修復手順を出す。

## AC（受け入れ条件）

* [x] **除外設定の配置**：配布テンプレートおよびインストーラ／アップグレーダにより、導入先ルートの `.gitignore` を改変せず `<管理ルート>/scripts/` 配下の `__pycache__/`（および `*.pyc`）が Git 追跡対象から除外されること。
* [x] **バイトコード生成の抑止**：`template/management/scripts/_launcher.py` および各スクリプトで `_lib` の import 前にバイトコード生成を抑止（`sys.dont_write_bytecode = True` 等）し、`tools/aico.sh` / `tools/aico.bat` 経由および `uv run <管理ルート>/scripts/*.py` 直接実行のいずれでも `__pycache__/`・`*.pyc` が生成されないこと。
* [x] **`doctor` 診断対応**：`doctor` が `<管理ルート>/scripts/` 配下の `__pycache__/` または `*.pyc` が Git で追跡されている状態を検出し、修復手順付きで `WARN` を報告すること。
* [x] **自動テストと仕様整合**：除外設定・生成抑止・`doctor` 診断・アップグレード時の反映を自動テストで検証し、関連仕様書（[07.scripts.md](../../../../docs/03.spec/07.scripts.md)・[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md) 等）と実装が整合していること。
* [x] **`v0.2.2` バージョン・CHANGELOG 整備**：`template/management/aico-manifest.json`（`aico_version`）・`installer/install.py`・`installer/upgrade.py`（`AICO_VERSION`）が `0.2.2` へ統一され、`installer/migrations/README.md` および [CHANGELOG.md](../../../../CHANGELOG.md) に [08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md) 4.2 節の必須項目を満たす `v0.2.2` エントリが記録されていること。
* [x] **ドッグフーディング自己適用・クロスプラットフォーム検証・公開確認**：統合ブランチ（`main`）上で `tools/aico.sh update --source .` による自己適用が完了し、`tools/aico.sh doctor --strict`（`ERROR=0 / WARN=0`）および Linux・Windows 11 VM（`core.autocrlf=true`・フレッシュクローン検証、管理者権限＋`gsudo -i Medium` 一般権限）で全自動テストが通過したうえで、注釈付きタグ `v0.2.2` と `latest` ブランチ（fast-forward 専用・同名タグなし）を `origin` へ push し、公開ミラー（GitHub）への反映が確認されていること。

## DoR（着手合意）

* **任せる範囲**：配布テンプレート（`template/management/scripts/`・`template/tools/` 等）・インストーラ／アップグレーダ（`installer/`）・自動テスト（`tests/`）・関連仕様書・`CHANGELOG.md` の調査・設計・実装・テスト検証、および人間承認後の自己適用・`v0.2.2` タグ発行・`latest` 更新・push
* **未決事項（計画フェーズで調査・合意）**：
  * `management/scripts/.gitignore` の記述内容（`__pycache__/` のみか `*.py[cod]` も含めるか）と、既存導入先への `upgrade.py` 適用時の扱い
  * `tools/aico.sh` / `tools/aico.bat` 側でも `PYTHONDONTWRITEBYTECODE=1` を併用するか、Python スクリプト側のみとするか
  * 既に追跡済み `.pyc` が存在する導入先に対する `doctor` の具体的な修復手順（`git rm -r --cached` 案内等）とマイグレーション要否
* **着手合意**：合意済み（2026-12-03、`v0.2.2` パッチリリースまで含む範囲で合意）

## 現在地

* **状況**：完了（`done / closing / done`）。`v0.2.2` 自己適用（`f31ef8e`）・Linux / Windows 11 VM 最終検証・注釈付きタグ `v0.2.2` および `latest` ブランチ公開・GitHub ミラー反映確認まで完了
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：なし（クローズ済み）

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

| 種別 | パス |
| :--- | :--- |
| `M` | `CHANGELOG.md` |
| `M` | `docs/03.spec/07.scripts.md` |
| `M` | `docs/03.spec/08.adoption-and-migration.md` |
| `M` | `installer/install.py` |
| `M` | `installer/migrations/README.md` |
| `M` | `installer/upgrade.py` |
| `M` | `template/management/aico-manifest.json` |
| `A` | `template/management/scripts/.gitignore` |
| `M` | `template/management/scripts/_launcher.py` |
| `M` | `template/management/scripts/archive_record.py` |
| `M` | `template/management/scripts/create_adr.py` |
| `M` | `template/management/scripts/create_discussion.py` |
| `M` | `template/management/scripts/create_review_finding.py` |
| `M` | `template/management/scripts/create_runbook.py` |
| `M` | `template/management/scripts/create_runbook_record.py` |
| `M` | `template/management/scripts/create_ticket.py` |
| `M` | `template/management/scripts/create_ticket_note.py` |
| `M` | `template/management/scripts/doctor.py` |
| `M` | `template/management/scripts/init.py` |
| `M` | `template/management/scripts/rebuild_indexes.py` |
| `M` | `template/management/scripts/record_review_run.py` |
| `M` | `template/management/scripts/sync_agents.py` |
| `M` | `template/management/scripts/ticket_status.py` |
| `M` | `template/management/scripts/update.py` |
| `M` | `template/management/scripts/update_changed_files.py` |
| `M` | `template/management/scripts/update_frontmatter.py` |
| `M` | `template/tools/aico.bat` |
| `M` | `template/tools/aico.sh` |
| `M` | `tests/test_daily_scripts.py` |
| `M` | `tests/test_lifecycle.py` |

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：全 6 件達成
  * AC 1（除外設定の配置）：`template/management/scripts/.gitignore`（UTF-8・LF）を新設し、カスタム `--management-root` 含む新規導入および `v0.2.1 -> v0.2.2` アップグレードでルート `.gitignore` を改変せず自動配備されることを `tests/test_lifecycle.py` で検証済み。
  * AC 2（バイトコード生成の抑制）：`template/management/scripts/` 配下の全 18 Python ファイルおよび `installer/{install,upgrade}.py` へ `sys.dont_write_bytecode = True`、`template/tools/aico.{sh,bat}` へ `PYTHONDONTWRITEBYTECODE=1` を設定し、ラッパー経由・直接実行いずれでもキャッシュ非生成を `tests/test_daily_scripts.py`・`tests/test_lifecycle.py` および自己適用後の実機で確認済み。
  * AC 3（`doctor` 診断対応）：`template/management/scripts/doctor.py` Category 3 に Git 追跡済み `__pycache__/`・`*.py[cod]` 検知（`WARN`＋`git rm -r --cached` 修復案内）を実装し、さらに独立レビュー指摘（`implementation-round1-001`、再確認済み `done`）を受けて `installer/upgrade.py` のテキスト出力モードでも `doctor` 診断サマリー・警告・修復案内を表示するよう改善し、自動テストで検証済み。
  * AC 4（自動テストと仕様整合）：`tests/test_daily_scripts.py`・`tests/test_lifecycle.py` へ回帰テストを追加（計 40 テスト）、[07.scripts.md](../../../../docs/03.spec/07.scripts.md) および [08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md) を更新済み。
  * AC 5（`v0.2.2` バージョン・CHANGELOG 整備）：`template/management/aico-manifest.json`・`installer/install.py`・`installer/upgrade.py` を `0.2.2` へ統一し、`installer/migrations/README.md`・[CHANGELOG.md](../../../../CHANGELOG.md) へ `v0.2.2` エントリを記録済み。
  * AC 6（自己適用・クロスプラットフォーム検証・公開確認）：`main` 上で `tools/aico.sh update --source .` による自己適用（`f31ef8e`）および `tools/aico.sh doctor --strict`（`OK=9 / WARN=0 / ERROR=0`）を完了。Linux（Python 3.14.4 / `uv` 0.13.8、40/40 OK）および Windows 11 VM（`core.autocrlf=true`・フレッシュクローン・Python 3.15.2 / `uv` 0.13.10、管理者権限 40/40 OK・`gsudo -i Medium` 一般権限 38 ok / 2 skipped `WinError 1314`）で通過を確認。注釈付きタグ `v0.2.2`（`3c6335d3` → `f31ef8e`）および `latest` ブランチ（`f31ef8e`、同名タグなし）を `origin` へ push し、GitHub 公開ミラー（`https://github.com/sasaki819/AIco.git`）への反映を確認済み。
* **未検証項目と人の判断結果**：macOS 実機での動作確認および全 AI ツール（Claude Code / Codex / Antigravity / GitHub Copilot）横断の実機検証は未実施（[CHANGELOG.md](../../../../CHANGELOG.md) の未確認環境欄へ明記済み）。人間承認のうえ受け入れて完了とした（2026-12-03）。
* **プロジェクト側設計書・仕様書の更新確認**：確認済み（[07.scripts.md](../../../../docs/03.spec/07.scripts.md)・[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)・`installer/migrations/README.md`・[CHANGELOG.md](../../../../CHANGELOG.md) を更新済み）。
* **ADR の要否判断**：不要（既存の AIco 配布境界・診断体系・PATCH リリース方針に沿った不具合防止および診断拡張であり、複数作業へ波及する新規アーキテクチャ判断を伴わないため）。
* **関連記録への導線確認**：確認済み（[07.scripts.md](../../../../docs/03.spec/07.scripts.md)・[08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)・[CHANGELOG.md](../../../../CHANGELOG.md)・[review/index.md](review/index.md) への相対リンクすべて有効、`doctor --strict` `OK=9 / WARN=0 / ERROR=0`）。

## 親子チケット・関連

* [07.scripts.md](../../../../docs/03.spec/07.scripts.md)
* [08.adoption-and-migration.md](../../../../docs/03.spec/08.adoption-and-migration.md)
* [CHANGELOG.md](../../../../CHANGELOG.md)
