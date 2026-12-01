---
id: 20261202-003657-ticket-prevent-scripts-pycache-pollution
title: 導入先での management/scripts/_lib/__pycache__/ 生成・初回コミット混入の防止と診断対応
status: open
created: 2026-12-02 00:36:57
updated: 2026-12-02 00:36:57
phase: drafting
phase_status: working
branch: feature/20261202-003657-ticket-prevent-scripts-pycache-pollution
parent: null
children: []
discussions: []
adrs: []
---

# 導入先での management/scripts/_lib/__pycache__/ 生成・初回コミット混入の防止と診断対応

## 概要

適用先プロジェクト（`aico_version: 0.2.0`、Ubuntu / `uv` 0.13.8 / CPython 3.13、`.gitignore` に `__pycache__/` 未設定の Vite + React + TypeScript プロジェクト）からの `aico-feedback` により、AIco スクリプト実行時に `<管理ルート>/scripts/_lib/__pycache__/*.pyc` が生成され、導入先の初回コミットや作業ツリーへ混入する事象が報告された。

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

* [ ] 配布テンプレートおよびインストーラ／アップグレーダにより、導入先ルートの `.gitignore` を改変せず `<管理ルート>/scripts/` 配下の `__pycache__/`（および `*.pyc`）が Git 追跡対象から除外されること。
* [ ] `template/management/scripts/_launcher.py` および各スクリプトで `_lib` の import 前にバイトコード生成を抑止（`sys.dont_write_bytecode = True` 等）し、`tools/aico.sh` / `tools/aico.bat` 経由および `uv run <管理ルート>/scripts/*.py` 直接実行のいずれでも `__pycache__/`・`*.pyc` が生成されないこと。
* [ ] `doctor` が `<管理ルート>/scripts/` 配下の `__pycache__/` または `*.pyc` が Git で追跡されている状態を検出し、修復手順付きで `WARN` を報告すること。
* [ ] 除外設定・生成抑止・`doctor` 診断・アップグレード時の反映を自動テストで検証し、Linux・Windows 双方でテストおよび `doctor --strict` が通過すること。
* [ ] 関連仕様書（スクリプト・導入および移行仕様等）の更新要否を確認し、実装と整合していること。

## DoR（着手合意）

* **任せる範囲**：配布テンプレート（`template/management/scripts/`）・インストーラ／アップグレーダ（`installer/`）・自動テスト（`tests/`）・関連仕様書の設計および実装
* **未決事項**：
  * `management/scripts/.gitignore` の記述内容（`__pycache__/` のみか `*.py[cod]` も含めるか）と、既存導入先への `upgrade.py` 適用時の扱い
  * `tools/aico.sh` / `tools/aico.bat` 側でも `PYTHONDONTWRITEBYTECODE=1` を併用するか、Python スクリプト側のみとするか
  * 既に追跡済み `.pyc` が存在する導入先に対する `doctor` の具体的な修復手順（`git rm -r --cached` 案内等）とマイグレーション要否
  * どのリリース版数（例：`v0.2.2` 等）に含めるか
* **着手合意**：未合意

## 現在地

* **状況**：起票完了
* **ブロッカー（確認待ち）**：なし
* **次に取る行動**：DoR を確認し `aico-ticket-start` で作業ブランチを作成する

## 変更ファイル

<!-- AICO:AUTO:BEGIN:changed-files -->

変更されたプロジェクト資産はない。

<!-- AICO:AUTO:END:changed-files -->

## DoD（完了の定義）

* **AC 検証結果と根拠**：
* **未検証項目と人の判断結果**：なし
* **プロジェクト側設計書・仕様書の更新確認**：未確認（不要時は理由を記載する）
* **ADR の要否判断**：未確認（不要時は理由、作成時は相対リンクを記載する）
* **関連記録への導線確認**：未確認

## 親子チケット・関連

* [07.scripts.md](../../../docs/03.spec/07.scripts.md)
* [08.adoption-and-migration.md](../../../docs/03.spec/08.adoption-and-migration.md)
