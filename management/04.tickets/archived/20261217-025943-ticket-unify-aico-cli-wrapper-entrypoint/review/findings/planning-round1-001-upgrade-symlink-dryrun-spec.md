---
id: planning-round1-001-upgrade-symlink-dryrun-spec
title: upgrade.py Step 2d のシンボリックリンク置換と dry-run 計上に仕様漏れがある
status: done
created: 2026-12-17 23:32:35
updated: 2026-12-18 00:53:24
severity: major
reviewer: Independent Plan Reviewer (worker-high)
---

# upgrade.py Step 2d のシンボリックリンク置換と dry-run 計上に仕様漏れがある

## 対象

- レビュー対象：[plan.md](../../plan.md)（L15・L19・L21・L23）
- 実物照合先：`installer/upgrade.py`（L83-94・L423-451・L715-718・L1207-1217）、`installer/install.py`（L525-541）
- 比較基点：`cdc6165`（作業ツリー上の未コミット `plan.md` / `index.md` を含む）

## 指摘内容と根拠

`plan.md` L21 は既存シンボリックリンク置換および `--dry-run` 計上を定めているが、`installer/upgrade.py` の実物実装と照合すると 3 点の仕様漏れがある。

1. **`_to_posix_rel` によるシンボリックリンク先の誤記録と内容一致リンクの取りこぼし**
   - `installer/upgrade.py` L1215-1216 は以下の実装となっている。

   ```python
        if _write_text_atomic(dst_w, w_text, dry_run=dry_run, executable=is_exec, eol=eol):
            changed.append(_to_posix_rel(dst_w, repo_root))
   ```

   - `_to_posix_rel`（`installer/upgrade.py` L83-87）は `path.resolve()` を呼ぶため、`--dry-run` 時に `_remove_symlink` を行わないまま `dst_w` が既存シンボリックリンク（例：`tools/aico -> tools/aico.sh` や破損リンク `tools/aico -> missing`）であると、リンク先パス（`"tools/aico.sh"` 等）が `changed_files` へ記録される。  
     L22 の `legacy_sh` と同様に、`dst_w` 側も `_logical_rel(dst_w, repo_root)`（`_mirror_tree` L718 と同方式）を使用する仕様を明記する必要がある。
   - あわせて `_write_bytes_atomic`（`installer/upgrade.py` L424-429）は `path.exists()` かつ `path.read_bytes() == content` 時に `False` を返すため、既存シンボリックリンクのリンク先内容が偶発的に `w_text` と一致する場合、`--dry-run` では `_write_text_atomic(...) or (dry_run and was_symlink)`（`_mirror_tree` L715-717 と同方式）としなければ `changed` へ計上されず、本実行でも `_write_text_atomic` より先に `_remove_symlink` を実行しなければ実ファイルへ置換されない。
2. **配布元テンプレートファイルの種別検査（`is_file()`）の明記不足**
   - `plan.md` L15・L19 の「配布元 `template/tools/aico`・`template/tools/aico.bat` の存在」は、`installer/install.py` L526 が `tools_src` に対して `not req.exists() and not req.is_symlink()` のみ検査している現状を踏まえ、`tools_src.is_dir()` および各ラッパー原本の `is_file()`（外部／破損シンボリックリンク拒否を含む）を検査対象として明確化すべきである。
3. **`plan.md` L23 の `--dry-run` 計上条件の表現**
   - `plan.md` L23 は「`--dry-run` 時は実ファイルを作成・更新・削除せず、`changed_files` へ `"tools/aico"` および `"tools/aico.sh"` を計上する」と言い切っているが、L22・L65 の同版再実行冪等性（既に `tools/aico` が一致し `tools/aico.sh` が不在の場合は変更なし）と整合させるため、「作成・更新・置換または削除予定がある場合のみ」計上する旨を明記する必要がある。

## 採否判断（人間選別）

- **判断**：採用（`in-progress`）
- **理由**：`_mirror_tree` と同じ `_logical_rel`＋`was_symlink` パターンへ統一し、配布元種別検査（`is_dir()`/`is_file()`）および `--dry-run` 計上条件を計画へ明記して実装・テスト時の不整合を防ぐため。

## 修正内容

- **修正概要**：[plan.md](../../plan.md)（合意した仕様 2・ステップ一覧 Step 2/3・検証方針 2）を更新し、`installer/install.py`・`installer/upgrade.py` の配布元種別検査（`not tools_src.is_symlink() and tools_src.is_dir()` および各原本 `not src_w.is_symlink() and src_w.is_file()`）、`upgrade.py` Step 2d の `_logical_rel(dst_w, repo_root)`＋`was_symlink` 事前判定＋`_write_text_atomic(...) or (dry_run and was_symlink)` 方式による置換・`--dry-run` 計上仕様、および変更予定がある場合のみの計上条件（内容一致リンクや破損リンクのテスト観点含む）を明記した。
- **関連コミット**：作業ブランチ上の未コミット変更として反映済み（比較基点 `cdc6165`）

## 独立再確認結果

- **判定**：解消
- **照合根拠**：
  1. `_logical_rel` と `was_symlink` による置換・`--dry-run` 計上仕様：[plan.md](../../plan.md) L21・L50・L70 で、`installer/upgrade.py` L715-718（`_mirror_tree`）と同方式の事前 `was_symlink = dst_w.is_symlink()` 判定、本実行時の `_write_text_atomic` 前の `_remove_symlink(dst_w)` 実行、`_write_text_atomic(...) or (dry_run and was_symlink)` による計上条件、および `_to_posix_rel` ではなく `_logical_rel(dst_w, repo_root)` による論理パス記録が明記されており、内容一致リンクおよび破損リンクの検証観点も整備されていることを確認した。
  2. 配布元テンプレートファイルの種別検査（`is_dir()`/`is_file()`）：[plan.md](../../plan.md) L15・L19・L49・L50・L68 で、`installer/install.py` および `installer/upgrade.py` 双方に `not tools_src.is_symlink() and tools_src.is_dir()` と各原本 `not src_w.is_symlink() and src_w.is_file()`（外部／破損シンボリックリンク拒否）、および導入先 `tools/`・各ファイル衝突検査が事前 fail-closed 検証として明記されたことを確認した。
  3. `--dry-run` 計上条件の冪等性整合：[plan.md](../../plan.md) L23・L50・L69 で、作成・更新・置換または削除予定がある場合のみ該当論理パスを `_logical_rel` で計上し、移行済みかつ内容一致時は計上しない旨が明記され、矛盾がないことを確認した。
- **実行環境**：Ubuntu Linux 7.0.0-48-generic x86_64 / Python 3.14.4 / uv 0.13.8 / git 2.53.0
- **未確認事項**：Windows 11（PowerShell・cmd.exe・Git Bash）・PowerShell 7・macOS 実機実行（計画再確認のためコード編集・テスト実行は未実施）
