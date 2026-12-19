---
id: planning-round1-003-windows-test-perm-and-bash-resolution
title: Windows 検証環境で 0o755 権限検査と bash 解決が失敗する恐れがある
status: done
created: 2026-12-17 23:32:36
updated: 2026-12-18 00:53:25
severity: major
reviewer: Independent Plan Reviewer (worker-high)
---

# Windows 検証環境で 0o755 権限検査と bash 解決が失敗する恐れがある

## 対象

- レビュー対象：[plan.md](../../plan.md)（L52・L61・L64・L65・L68・L74）
- 実物照合先：`installer/install.py`（L401-402）、`installer/upgrade.py`（L442-443）、`tests/helpers.py`（L125-136）、`tests/test_daily_scripts.py`（L738-817）、`tests/test_user_guide.py`
- 比較基点：`cdc6165`（作業ツリー上の未コミット `plan.md` / `index.md` を含む）

## 指摘内容と根拠

`plan.md` は Windows 11 検証環境（管理者権限・通常ユーザー権限）での自動テスト全件通過を必須としているが（L53・L74）、計画された新規テスト項目に Windows 環境固有の失敗要因が考慮されていない。

1. **Windows（`os.name == "nt"`）における `0o755` 実行権限検査の失敗リスク**
   - `plan.md` L52・L64・L68 は `template/tools/aico` および導入・更新先 `tools/aico` の `0o755` / 実行権限をテストで検証するとしている。
   - しかし `installer/install.py` L401 および `installer/upgrade.py` L442 は `if executable and os.name != "nt": os.chmod(tmp_path, 0o755)` と実装されており、Windows 上では POSIX の実行ビット（`st_mode & 0o111`）が拡張子なしファイルへ付与されない（`stat().st_mode & 0o111` は常に `0` となる）。
   - `plan.md` に「POSIX（`os.name != "nt"`）では `st_mode & 0o111` を検証し、Windows を含む全環境では `template/tools/aico` の Git インデックスモード（`git ls-files --stage` の `100755`）で検証する」方針を明記しなければ、Windows 11 での自動テストが失敗する。
2. **Windows 自動テスト内での `bash` 起動による WSL 誤検出リスク**
   - `plan.md` L65 は `tests/test_lifecycle.py` で「実行中自己削除（`tools/aico.sh update`）」を検証し、L61 は `_can_run_py3` のフォールバックを検証するとしている。
   - 現行 `tests/helpers.py` L131-135 の `run_wrapper` は Windows 上で `tools/aico.bat` のみを起動する仕様であり、`bash` をテストから呼ぶ際に単純に `["bash", ...]` や `shutil.which("bash")` を用いると、Windows 環境では `C:\Windows\System32\bash.exe`（WSL ランチャー）が Git Bash（`C:\Program Files\Git\bin\bash.exe` 等）より優先されて失敗する恐れがある。
   - Windows 上の自動テストで `tools/aico` / `tools/aico.sh` を起動する場合は、`tests/test_daily_scripts.py` L742-780 の `_find_git_exe_dir_without_uv` と同様に `git --exec-path` 等から Git Bash を明示解決する（未検出時のみスキップし、`System32\bash.exe` を掴まない）方針を検証計画へ明記すべきである。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：Windows 11 実機検証（管理者・通常権限）で自動テストを確実に通すため、POSIX 実行権限検査と Git インデックスモード（`100755`）の併用および `git --exec-path` 等による Git Bash 明示解決方針を計画へ明記するため。

## 修正内容

- **修正概要**：[plan.md](../../plan.md)（ステップ一覧 Step 7・検証方針 1/2/3・判断ログ）を更新し、NTFS 上の `st_mode & 0o111` 実行ビット検査を POSIX（`os.name != "nt"`）限定とし `template/tools/aico` の権限は全 OS 共通で Git インデックスモード（`git ls-files --stage` の `100755`）で検証する方針、および Windows テストから POSIX ラッパーを起動する際は `git --exec-path` 等から Git Bash を明示解決して `C:\Windows\System32\bash.exe`（WSL）の誤検出を防ぐ方針を明記した。
- **関連コミット**：作業ブランチ上の未コミット変更として反映済み（比較基点 `cdc6165`）

## 独立再確認結果

- **判定**：解消
- **照合根拠**：
  1. Windows（`os.name == "nt"`）における `0o755` 権限検査方針：[plan.md](../../plan.md) L54・L68・L69・L72・L88 で、`installer/install.py` L401 および `installer/upgrade.py` L442 の `os.name != "nt"` 分岐を踏まえ、導入・更新先 `tools/aico` の `st_mode & 0o111` 検査を POSIX（`os.name != "nt"`）限定とし、配布原本 `template/tools/aico` の実行権限は全 OS 共通の Git インデックスモード（`git ls-files --stage template/tools/aico` の `100755`）で検証する方針が明記されたことを確認した。
  2. Windows 自動テストでの Git Bash 明示解決：[plan.md](../../plan.md) L54・L65・L69・L88 で、Windows 上のテストから POSIX ラッパーおよび実行中自己削除（`tools/aico.sh update`）を起動する際は、`tests/test_daily_scripts.py` L742-780 の `_find_git_exe_dir_without_uv` と同様に `git --exec-path` 等から Git Bash を明示解決し、`C:\Windows\System32\bash.exe`（WSL）を掴まない方針（未検出環境のみ理由付きスキップ）が明記されたことを確認した。
- **実行環境**：Ubuntu Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：Windows 11（PowerShell・cmd.exe・Git Bash）・PowerShell 7・macOS 実機実行（計画再確認のためコード編集・テスト実行は未実施）
