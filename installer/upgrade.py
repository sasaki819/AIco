#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""AIco upgrade and sequential migration engine (standalone, stdlib-only).

Invoked by target project's `management/scripts/update.py` or directly as emergency fallback
from the target project's Git repository root.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any
from urllib.parse import urlparse
from urllib.request import url2pathname

sys.dont_write_bytecode = True

AICO_VERSION = "0.5.1"
LAST_CUSTOM_SKILL_SYNC_VERSION = (0, 5, 1)
CUSTOM_SKILL_SYNC_TARGETS = (".claude/skills", ".github/skills")
DEFAULT_SOURCE_REPO = "https://github.com/sasaki819/AIco.git"
# Kept in step with _lib/manifest.py, which this standalone script cannot import
INTEGRATION_POLICIES = ("local-update", "pr-only")
DEFAULT_INTEGRATION_POLICY = "local-update"
MANAGED_BEGIN = "<!-- AICO:BEGIN -->"
MANAGED_END = "<!-- AICO:END -->"
MANAGED_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:BEGIN -->[ \t]*$")
MANAGED_END_RE = re.compile(r"^[ \t]*<!-- AICO:END -->[ \t]*$")
HASH_MANAGED_BEGIN_RE = re.compile(r"^[ \t]*# AICO:BEGIN[ \t]*$")
HASH_MANAGED_END_RE = re.compile(r"^[ \t]*# AICO:END[ \t]*$")
AUTO_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:AUTO:BEGIN:([^>\s]+) -->[ \t]*$")
AUTO_END_RE = re.compile(r"^[ \t]*<!-- AICO:AUTO:END:([^>\s]+) -->[ \t]*$")
OVERRIDE_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:OVERRIDE:BEGIN -->[ \t]*$")
OVERRIDE_END_RE = re.compile(r"^[ \t]*<!-- AICO:OVERRIDE:END -->[ \t]*$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STRICT_EOL_RE = re.compile(r"\r\n|\n|\r")
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
EXIT_OK = 0
EXIT_ERROR = 1
FORBIDDEN_SCRIPT_EXTS = frozenset({".py", ".sh", ".bat", ".ps1"})
BYTECODE_CACHE_EXTS = frozenset({".pyc", ".pyo", ".pyd"})
TEXT_LF_EXTENSIONS = frozenset({
    ".md",
    ".py",
    ".json",
    ".sh",
    ".toml",
    ".txt",
    ".yml",
    ".yaml",
    ".cfg",
    ".ini",
})
TEXT_LF_NAMES = frozenset({".gitignore", ".gitattributes"})
TEXT_CRLF_EXTENSIONS = frozenset({".bat", ".cmd"})
ENCODING_FIX = "UTF-8（BOM なし）・LF で保存し直すか、Git の履歴から正しい内容へ戻してください"


class UpgradeError(Exception):
    def __init__(self, *args: object, warnings: list[str] | None = None) -> None:
        super().__init__(*args)
        self.warnings: list[str] = list(warnings) if warnings else []


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _parse_semver(ver: str) -> tuple[int, int, int] | None:
    m = SEMVER_RE.match(ver.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def _to_posix_rel(path: Path, base: Path) -> str:
    try:
        return path.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _logical_rel(path: Path, base: Path) -> str:
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return _to_posix_rel(path, base)


def _remove_symlink(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        if os.name == "nt" and path.is_dir():
            path.rmdir()
        else:
            raise


def _check_entry_symlink(path: Path, boundary_resolved: Path, boundary_root: Path) -> str | None:
    rel = _logical_rel(path, boundary_root)
    try:
        resolved = path.resolve()
    except OSError as exc:
        return f"{rel}: シンボリックリンクまたはパスの解決に失敗しました: {exc}"
    try:
        resolved.relative_to(boundary_resolved)
    except ValueError:
        return f"{rel}: 許可されたルート外を参照するシンボリックリンクは許可されていません"
    if path.is_symlink() and not resolved.exists():
        return f"{rel}: リンク先が存在しない破損シンボリックリンクです"
    return None


def _validate_utf8_file(file_path: Path, boundary_root: Path, *, reject_bom: bool) -> str | None:
    rel = _logical_rel(file_path, boundary_root)
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        return f"{rel}: ファイルを読み込めません: {exc}"
    if reject_bom and raw.startswith(b"\xef\xbb\xbf"):
        return f"{rel}: UTF-8 BOM が含まれています"
    raw_to_decode = raw[3:] if (not reject_bom and raw.startswith(b"\xef\xbb\xbf")) else raw
    try:
        raw_to_decode.decode("utf-8")
    except UnicodeDecodeError as exc:
        return f"{rel}: UTF-8 として読み込めません: {exc}"
    return None


def _is_same_or_ancestor(candidate: Path, target: Path) -> bool:
    try:
        target.relative_to(candidate)
        return True
    except ValueError:
        return False


def _walk_optional_dir(
    dir_path: Path,
    *,
    opt_root_resolved: Path,
    boundary_root: Path,
    boundary_resolved: Path,
    reject_bom: bool,
    errors: list[str],
    files_map: dict[str, Path],
) -> None:
    """Recursively validate an optional-skills directory (including non-aico subdirs) and collect files."""
    visited_dirs: set[Path] = {opt_root_resolved, dir_path.resolve()}

    def _walk(cur_dir: Path, rel_prefix: PurePosixPath | None) -> None:
        try:
            entries = sorted(cur_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            errors.append(f"{_logical_rel(cur_dir, boundary_root)}: ディレクトリの読み込みに失敗しました: {exc}")
            return
        for entry in entries:
            if entry.name == "__pycache__" and not entry.is_symlink() and entry.is_dir():
                continue
            if entry.suffix.lower() in BYTECODE_CACHE_EXTS and not entry.is_symlink() and entry.is_file():
                continue
            rel_obj = PurePosixPath(entry.name) if rel_prefix is None else rel_prefix / entry.name
            rel_key = rel_obj.as_posix()
            rel_entry = _logical_rel(entry, boundary_root)
            entry_sym_err = _check_entry_symlink(entry, boundary_resolved, boundary_root)
            if entry_sym_err:
                errors.append(entry_sym_err)
                continue
            if entry.is_dir():
                if entry.name == "scripts":
                    errors.append(
                        f"{rel_entry}: 退避原本ディレクトリ配下に scripts/ ディレクトリの混入は禁止されています"
                    )
                    continue
                resolved_sub = entry.resolve()
                if resolved_sub in visited_dirs or _is_same_or_ancestor(resolved_sub, opt_root_resolved):
                    errors.append(f"{rel_entry}: 循環参照ディレクトリを検出しました")
                    continue
                visited_dirs.add(resolved_sub)
                _walk(entry, rel_obj)
            elif entry.is_file():
                if entry.suffix.lower() in FORBIDDEN_SCRIPT_EXTS:
                    errors.append(
                        f"{rel_entry}: 退避原本配下に禁止拡張子ファイル（{entry.suffix.lower()}）が混入しています"
                    )
                    continue
                enc_err = _validate_utf8_file(entry, boundary_root, reject_bom=reject_bom)
                if enc_err:
                    errors.append(enc_err)
                    continue
                files_map[rel_key] = entry
            else:
                errors.append(f"{rel_entry}: 不正なファイル種別です")

    _walk(dir_path, None)


def _validate_and_collect_optional_skills(
    opt_tpl_dir: Path,
    boundary_root: Path,
    *,
    declared_skills: set[str] | None = None,
    allow_missing_root: bool = False,
    allow_missing_skills: bool = False,
    reject_bom: bool = True,
) -> tuple[set[str], dict[str, Path]]:
    """Validate optional-skills directory (single .md, dir with SKILL.md, and stray entries) fail-closed."""
    if not opt_tpl_dir.exists() and not opt_tpl_dir.is_symlink():
        if allow_missing_root:
            return set(), {}
        raise UpgradeError(
            f"配布元に optional-skills ディレクトリが見つかりません: {_logical_rel(opt_tpl_dir, boundary_root)}"
        )

    boundary_resolved = boundary_root.resolve()
    root_sym_err = _check_entry_symlink(opt_tpl_dir, boundary_resolved, boundary_root)
    if root_sym_err:
        raise UpgradeError(root_sym_err)
    if not opt_tpl_dir.is_dir():
        raise UpgradeError(
            f"{_logical_rel(opt_tpl_dir, boundary_root)}: ディレクトリではなくファイルが存在します"
        )

    opt_root_resolved = opt_tpl_dir.resolve()
    errors: list[str] = []
    discovered: set[str] = set()
    declared = set(declared_skills or ())
    known_entry_names = declared | {f"{s}.md" for s in declared}
    all_copy_files: dict[str, Path] = {}

    try:
        top_entries = sorted(opt_tpl_dir.iterdir(), key=lambda p: p.name)
    except OSError as exc:
        raise UpgradeError(f"optional-skills の読み込みに失敗しました: {exc}") from exc

    for entry in top_entries:
        if entry.name == "__pycache__" and not entry.is_symlink() and entry.is_dir():
            continue
        if entry.suffix.lower() in BYTECODE_CACHE_EXTS and not entry.is_symlink() and entry.is_file():
            continue
        rel_entry = _logical_rel(entry, boundary_root)
        sym_err = _check_entry_symlink(entry, boundary_resolved, boundary_root)
        if sym_err:
            is_skill_candidate = (
                entry.name in known_entry_names
                or (entry.name.startswith("aico-") and entry.suffix.lower() not in FORBIDDEN_SCRIPT_EXTS)
            )
            if not is_skill_candidate:
                errors.append(sym_err)
                continue
            if entry.name.endswith(".md") and entry.stem.startswith("aico-"):
                discovered.add(entry.stem)
            elif entry.name.startswith("aico-"):
                discovered.add(entry.name)
            continue

        if entry.is_dir() and entry.name == "scripts":
            errors.append(f"{rel_entry}: 退避原本ディレクトリ配下に scripts/ ディレクトリの混入は禁止されています")
            continue
        if entry.is_file() and entry.suffix.lower() in FORBIDDEN_SCRIPT_EXTS:
            errors.append(f"{rel_entry}: 退避原本配下に禁止拡張子ファイル（{entry.suffix.lower()}）が混入しています")
            continue

        if entry.name.endswith(".md") and entry.stem.startswith("aico-"):
            discovered.add(entry.stem)
        elif entry.name.startswith("aico-"):
            discovered.add(entry.name)
        elif entry.is_dir():
            if _is_same_or_ancestor(entry.resolve(), opt_root_resolved):
                errors.append(f"{rel_entry}: 循環参照ディレクトリを検出しました")
                continue
            non_skill_files: dict[str, Path] = {}
            _walk_optional_dir(
                entry,
                opt_root_resolved=opt_root_resolved,
                boundary_root=boundary_root,
                boundary_resolved=boundary_resolved,
                reject_bom=reject_bom,
                errors=errors,
                files_map=non_skill_files,
            )
            for sub_rel, sub_path in non_skill_files.items():
                all_copy_files[f"{entry.name}/{sub_rel}"] = sub_path
        elif entry.is_file():
            enc_err = _validate_utf8_file(entry, boundary_root, reject_bom=reject_bom)
            if enc_err:
                errors.append(enc_err)
                continue
            all_copy_files[entry.name] = entry
        else:
            errors.append(f"{rel_entry}: 不正なファイル種別です")

    target_skills = sorted(discovered | declared)
    for skill_name in target_skills:
        md_path = opt_tpl_dir / f"{skill_name}.md"
        dir_path = opt_tpl_dir / skill_name
        md_present = md_path.exists() or md_path.is_symlink()
        dir_present = dir_path.exists() or dir_path.is_symlink()
        rel_md = _logical_rel(md_path, boundary_root)
        rel_dir = _logical_rel(dir_path, boundary_root)

        if md_present and dir_present:
            errors.append(
                f"オプショナルスキルの退避原本が競合しています（単一ファイルとディレクトリが両存）: {rel_md}, {rel_dir}"
            )
            continue
        if not md_present and not dir_present:
            if not allow_missing_skills:
                errors.append(f"オプショナルスキルの退避原本が存在しません: {rel_md} または {rel_dir}/")
            continue

        if md_present:
            sym_err = _check_entry_symlink(md_path, boundary_resolved, boundary_root)
            if sym_err:
                errors.append(sym_err)
                continue
            if not md_path.is_file():
                errors.append(f"オプショナルスキルの退避原本種別が不正です（ファイルではありません）: {rel_md}")
                continue
            enc_err = _validate_utf8_file(md_path, boundary_root, reject_bom=reject_bom)
            if enc_err:
                errors.append(enc_err)
                continue
            all_copy_files[f"{skill_name}.md"] = md_path
            continue

        sym_err = _check_entry_symlink(dir_path, boundary_resolved, boundary_root)
        if sym_err:
            errors.append(sym_err)
            continue
        if not dir_path.is_dir():
            errors.append(f"オプショナルスキルの退避原本種別が不正です（ディレクトリではありません）: {rel_dir}")
            continue
        if _is_same_or_ancestor(dir_path.resolve(), opt_root_resolved):
            errors.append(f"{rel_dir}: 循環参照ディレクトリを検出しました")
            continue

        files_map: dict[str, Path] = {}
        dir_errors: list[str] = []
        _walk_optional_dir(
            dir_path,
            opt_root_resolved=opt_root_resolved,
            boundary_root=boundary_root,
            boundary_resolved=boundary_resolved,
            reject_bom=reject_bom,
            errors=dir_errors,
            files_map=files_map,
        )
        skill_md_path = dir_path / "SKILL.md"
        if not skill_md_path.exists() and not skill_md_path.is_symlink():
            dir_errors.append(f"{rel_dir}: ディレクトリ型オプショナルスキルに SKILL.md が存在しません")
        elif skill_md_path.is_dir():
            dir_errors.append(
                f"{_logical_rel(skill_md_path, boundary_root)}: SKILL.md はディレクトリではなくファイルである必要があります"
            )
        elif not skill_md_path.is_symlink() and not skill_md_path.is_file():
            dir_errors.append(f"{_logical_rel(skill_md_path, boundary_root)}: SKILL.md が通常ファイルではありません")

        if dir_errors:
            errors.extend(dir_errors)
        else:
            for rel_in_skill, src_path in files_map.items():
                all_copy_files[f"{skill_name}/{rel_in_skill}"] = src_path

    if errors:
        raise UpgradeError("\n".join(errors))
    return discovered, all_copy_files


def _emit(
    *,
    as_json: bool,
    pretty: bool = False,
    status: str,
    text: str,
    changed_files: list[str] | None = None,
    warnings: list[str] | None = None,
    errors: list[str] | None = None,
    data: dict[str, Any] | None = None,
    exit_code: int = EXIT_OK,
) -> int:
    if as_json or pretty:
        payload = {
            "status": status,
            "id": None,
            "path": None,
            "changed_files": changed_files or [],
            "warnings": warnings or [],
            "errors": errors or [],
            "data": data or {},
        }
        if pretty:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    else:
        if text:
            stream = sys.stderr if status == "error" else sys.stdout
            print(text, file=stream)
    return exit_code


def _resolve_integration_policy(manifest: dict[str, Any], owner: str) -> str:
    """Return integration_policy (a missing key means the default), rejecting any invalid value."""
    value = manifest.get("integration_policy", DEFAULT_INTEGRATION_POLICY)
    if not isinstance(value, str) or value not in INTEGRATION_POLICIES:
        raise UpgradeError(
            f"{owner}の integration_policy は {' / '.join(INTEGRATION_POLICIES)} の"
            f"いずれかである必要があります: {value!r}"
        )
    return value


def _fill_integration_policy(manifest: dict[str, Any]) -> dict[str, Any]:
    """Add a missing integration_policy right after integration_branch (or at the end)."""
    if "integration_policy" in manifest:
        return manifest
    filled: dict[str, Any] = {}
    for key, value in manifest.items():
        filled[key] = value
        if key == "integration_branch":
            filled["integration_policy"] = DEFAULT_INTEGRATION_POLICY
    filled.setdefault("integration_policy", DEFAULT_INTEGRATION_POLICY)
    return filled


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _require_upgrade_branch(repo_root: Path, integration_branch: Any, policy: str) -> None:
    """Reject the wrong branch: local-update needs integration_branch, pr-only needs any other one."""
    if (
        not isinstance(integration_branch, str)
        or not integration_branch
        or integration_branch != integration_branch.strip()
    ):
        raise UpgradeError(
            f"導入先の integration_branch が未設定または不正なためブランチを判定できません: {integration_branch!r}"
            "（management/aico-manifest.json を修正するか、"
            "tools/aico init --integration-branch <ブランチ名> を実行してください）"
        )
    # symbolic-ref fails on a detached HEAD, whereas rev-parse --abbrev-ref returns the string "HEAD".
    proc = _run_git(["symbolic-ref", "--quiet", "--short", "HEAD"], repo_root)
    current = proc.stdout.strip() if proc.returncode == 0 else ""
    if policy == "pr-only":
        if current in ("", integration_branch):
            raise UpgradeError(
                f"PR 型運用（integration_policy: pr-only）では統合ブランチ '{integration_branch}' 上および "
                "detached HEAD（または非 Git 環境）での実行は禁止されています。"
                "作業ブランチまたは管理用ブランチへ切り替えてから実行してください"
            )
    elif current != integration_branch:
        raise UpgradeError(
            f"アップデートは統合ブランチ '{integration_branch}' 上でのみ実行できます"
            f"（現在: '{current or 'detached HEAD'}'）"
        )


def _write_bytes_atomic(path: Path, content: bytes, *, dry_run: bool, executable: bool = False) -> bool:
    if path.exists():
        try:
            if path.read_bytes() == content:
                if executable and not dry_run and os.name != "nt":
                    os.chmod(path, 0o755)
                return False
        except OSError:
            pass
    if dry_run:
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".aico-tmp-", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        if executable and os.name != "nt":
            os.chmod(tmp_path, 0o755)
        os.replace(str(tmp_path), str(path))
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return True


def _write_text_atomic(
    path: Path,
    text: str,
    *,
    dry_run: bool,
    executable: bool = False,
    eol: str = "\n",
    preserve_eol: bool = False,
) -> bool:
    if preserve_eol:
        return _write_bytes_atomic(path, text.encode("utf-8"), dry_run=dry_run, executable=executable)
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if eol != "\n":
        normalized = normalized.replace("\n", eol)
    return _write_bytes_atomic(path, normalized.encode("utf-8"), dry_run=dry_run, executable=executable)


def _copy_template_file(
    src_file: Path,
    dst_file: Path,
    *,
    dry_run: bool,
    executable: bool = False,
) -> bool:
    suffix = src_file.suffix.lower()
    if suffix in TEXT_LF_EXTENSIONS or src_file.name in TEXT_LF_NAMES:
        try:
            text = src_file.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            pass
        else:
            return _write_text_atomic(dst_file, text, dry_run=dry_run, executable=executable, eol="\n")
    elif suffix in TEXT_CRLF_EXTENSIONS:
        try:
            text = src_file.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            pass
        else:
            return _write_text_atomic(dst_file, text, dry_run=dry_run, executable=executable, eol="\r\n")
    return _write_bytes_atomic(dst_file, src_file.read_bytes(), dry_run=dry_run, executable=executable)


def _try_local_dir(raw_source: str) -> Path | None:
    cand: Path | None = None
    if raw_source.startswith("file://"):
        parsed = urlparse(raw_source)
        path_str = url2pathname(parsed.path)
        if parsed.netloc:
            path_str = f"//{parsed.netloc}{path_str}"
        cand = Path(path_str)
    else:
        p = Path(raw_source).expanduser()
        if p.exists():
            cand = p
    if cand is not None and cand.is_dir():
        resolved = cand.resolve()
        if (resolved / "template").is_dir():
            return resolved
    return None


def _find_target_manifest(repo_root: Path, mgmt_root_arg: str | None) -> Path:
    if mgmt_root_arg:
        p = (repo_root / mgmt_root_arg / "aico-manifest.json").resolve()
        if p.is_file():
            return p
        raise UpgradeError(f"aico-manifest.json が見つかりません: {p}")

    default_p = repo_root / "management" / "aico-manifest.json"
    if default_p.is_file():
        return default_p

    # Search direct or nested subdirectories (excluding template/ and .git/)
    found: list[Path] = []
    for cand in sorted(repo_root.rglob("aico-manifest.json")):
        rel_parts = cand.relative_to(repo_root).parts
        if any(p in (".git", "template", "tests") for p in rel_parts):
            continue
        found.append(cand)
    if len(found) == 1:
        return found[0]
    if len(found) > 1:
        raise UpgradeError(
            "複数の aico-manifest.json が見つかりました。--management-root を明示してください: "
            + ", ".join(_to_posix_rel(p, repo_root) for p in found)
        )
    raise UpgradeError("導入先の aico-manifest.json が見つかりません")


def _split_lines_strict(text: str) -> list[tuple[str, str]]:
    """Split text strictly on CRLF, LF, or CR, returning (line_body, eol) pairs."""
    if not text:
        return []
    lines: list[tuple[str, str]] = []
    pos = 0
    for m in STRICT_EOL_RE.finditer(text):
        lines.append((text[pos : m.start()], m.group(0)))
        pos = m.end()
    if pos < len(text):
        lines.append((text[pos:], ""))
    return lines


def _detect_insert_eol(lines: list[tuple[str, str]]) -> str:
    """Return '\\r\\n' only when outer lines use CRLF exclusively; otherwise '\\n'."""
    eols = {eol for _, eol in lines if eol}
    return "\r\n" if eols == {"\r\n"} else "\n"


def _append_managed_block(existing_text: str, block_lines: list[str]) -> str:
    """Append a managed block while preserving existing text, line endings, and trailing blank lines."""
    lines = _split_lines_strict(existing_text)
    insert_eol = _detect_insert_eol(lines)
    rendered_block = insert_eol.join(block_lines) + insert_eol

    if all(body.strip() == "" for body, _ in lines):
        return rendered_block

    last_body, last_eol = lines[-1]
    if last_eol == "":
        return existing_text + insert_eol + insert_eol + rendered_block
    if last_body == "":
        return existing_text + rendered_block
    sep_eol = "\r" if last_eol == "\r" and insert_eol == "\n" else insert_eol
    return existing_text + sep_eol + rendered_block


def _extract_managed_block_lines(text: str) -> list[str]:
    lines = _split_lines_strict(text)
    blocks, errors = _validate_html_markers(text, check_override_trailing=False)
    managed_blocks = [b for b in blocks if b[0] == "managed"]
    if errors or len(managed_blocks) != 1:
        raise UpgradeError("template/AGENTS.md に AICO:BEGIN〜AICO:END ブロックがありません")
    _, _, begin_idx, end_idx = managed_blocks[0]
    return [lines[i][0] for i in range(begin_idx, end_idx + 1)]


def _extract_managed_block(text: str) -> str:
    return "\n".join(_extract_managed_block_lines(text))


def _replace_managed_block(existing_text: str, new_block: list[str] | str) -> str:
    block_lines = (
        [body for body, _ in _split_lines_strict(new_block)]
        if isinstance(new_block, str)
        else list(new_block)
    )
    lines = _split_lines_strict(existing_text)
    # A BOM matters only when it hides the marker on the first line
    if lines and lines[0][0].startswith("\ufeff") and MANAGED_BEGIN_RE.match(lines[0][0].removeprefix("\ufeff")):
        raise UpgradeError(f"AGENTS.md: UTF-8 BOM が含まれています -> {ENCODING_FIX}")

    blocks, marker_errs = _validate_html_markers(existing_text, check_override_trailing=False)
    managed_blocks = [b for b in blocks if b[0] == "managed"]
    if marker_errs or len(managed_blocks) != 1:
        raise UpgradeError("AGENTS.md の AICO:BEGIN / AICO:END マーカーが不正または欠損しています")

    _, _, begin_idx, end_idx = managed_blocks[0]
    before_lines = lines[:begin_idx]
    after_lines = lines[end_idx + 1 :]
    before = "".join(body + eol for body, eol in before_lines)
    after = "".join(body + eol for body, eol in after_lines)
    outside_lines = before_lines + after_lines
    insert_eol = _detect_insert_eol(outside_lines if any(eol for _, eol in outside_lines) else lines)
    end_eol = insert_eol if lines[end_idx][1] else ""
    replaced_block = insert_eol.join(block_lines) + end_eol
    return before + replaced_block + after


def _validate_hash_managed_markers(text: str) -> tuple[list[tuple[int, int]], list[str]]:
    """Validate `# AICO:BEGIN` / `# AICO:END` blocks in line-comment files such as `.gitattributes`."""
    lines = [body for body, _ in _split_lines_strict(text)]
    blocks: list[tuple[int, int]] = []
    errors: list[str] = []
    open_begin: int | None = None
    seen_block = False

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if HASH_MANAGED_BEGIN_RE.match(line):
            if open_begin is not None:
                errors.append(f"L{lineno}: マーカーが入れ子になっています（# AICO:BEGIN）")
            elif seen_block:
                errors.append(f"L{lineno}: # AICO:BEGIN ブロックが重複しています")
                open_begin = idx
            else:
                seen_block = True
                open_begin = idx
        elif HASH_MANAGED_END_RE.match(line):
            if open_begin is None:
                errors.append(f"L{lineno}: 対応する # AICO:BEGIN がない # AICO:END を検出しました")
            else:
                blocks.append((open_begin, idx))
                open_begin = None

    if open_begin is not None:
        errors.append(f"L{open_begin + 1}: # AICO:BEGIN に対応する終了マーカーが欠落しています")
    return blocks, errors


def _extract_hash_managed_block_lines(template_text: str) -> list[str]:
    lines = _split_lines_strict(template_text)
    blocks, errs = _validate_hash_managed_markers(template_text)
    if errs or len(blocks) != 1:
        raise UpgradeError("template/.gitattributes に # AICO:BEGIN〜# AICO:END ブロックがありません")
    begin_idx, end_idx = blocks[0]
    return [lines[i][0] for i in range(begin_idx, end_idx + 1)]


def _extract_hash_managed_block(template_text: str) -> str:
    return "\n".join(_extract_hash_managed_block_lines(template_text))


def _upsert_hash_managed_block(existing_text: str | None, new_block: list[str] | str, tpl_text: str) -> str:
    if existing_text is None:
        norm_tpl = tpl_text.replace("\r\n", "\n").replace("\r", "\n")
        return norm_tpl if norm_tpl.endswith("\n") else (norm_tpl + "\n")

    block_lines = (
        [body for body, _ in _split_lines_strict(new_block)]
        if isinstance(new_block, str)
        else list(new_block)
    )
    lines = _split_lines_strict(existing_text)
    blocks, errs = _validate_hash_managed_markers(existing_text)
    if errs:
        raise UpgradeError(f".gitattributes の AIco マーカーが破損しています: {'; '.join(errs)}")
    if not blocks:
        return _append_managed_block(existing_text, block_lines)

    begin_idx, end_idx = blocks[0]
    before_lines = lines[:begin_idx]
    after_lines = lines[end_idx + 1 :]
    before = "".join(body + eol for body, eol in before_lines)
    after = "".join(body + eol for body, eol in after_lines)
    outside_lines = before_lines + after_lines
    insert_eol = _detect_insert_eol(outside_lines if any(eol for _, eol in outside_lines) else lines)
    end_eol = insert_eol if lines[end_idx][1] else ""
    replaced_block = insert_eol.join(block_lines) + end_eol
    return before + replaced_block + after


def _rewrite_wrapper_root(content: str, management_root: str, *, is_bat: bool) -> str:
    if management_root == "management":
        return content
    if is_bat:
        bat_root = management_root.replace("/", "\\")
        return content.replace(
            'set "AICO_DEFAULT_MANAGEMENT_ROOT=management"',
            f'set "AICO_DEFAULT_MANAGEMENT_ROOT={bat_root}"',
            1,
        )
    return content.replace(
        'AICO_DEFAULT_MANAGEMENT_ROOT="management"',
        f'AICO_DEFAULT_MANAGEMENT_ROOT="{management_root}"',
        1,
    )


def _cleanup_empty_dirs(paths: list[Path], stop_roots: set[Path]) -> None:
    dirs = sorted({p.parent for p in paths}, key=lambda x: len(x.parts), reverse=True)
    for d in dirs:
        cur = d
        while cur not in stop_roots and cur.exists() and cur.is_dir():
            try:
                next(cur.iterdir())
                break
            except StopIteration:
                try:
                    cur.rmdir()
                except OSError:
                    break
                cur = cur.parent


def _has_any_file_or_symlink(directory: Path) -> bool:
    try:
        entries = list(directory.iterdir())
    except OSError:
        return True
    for entry in entries:
        if entry.is_symlink() or entry.is_file():
            return True
        if entry.is_dir():
            if _has_any_file_or_symlink(entry):
                return True
        else:
            return True
    return False


def _mirror_tree(
    src_dir: Path,
    dst_dir: Path,
    repo_root: Path,
    *,
    dry_run: bool,
    executable_top_py: bool = False,
    optional_skills_files: dict[str, Path] | None = None,
) -> list[str]:
    changed: list[str] = []
    expected_rels: set[Path] = set()
    expected_rel_posix: set[str] = set()
    expected_dir_posix: set[str] = set()
    src_entries: list[tuple[Path, Path]] = []

    def _register_src_entry(src_file: Path, rel: Path) -> None:
        expected_rels.add(rel)
        rel_posix = rel.as_posix()
        expected_rel_posix.add(rel_posix)
        parent = PurePosixPath(rel_posix).parent
        while parent != PurePosixPath("."):
            expected_dir_posix.add(parent.as_posix())
            parent = parent.parent
        src_entries.append((src_file, rel))

    for src_file in sorted(src_dir.rglob("*")):
        if not src_file.is_file() or "__pycache__" in src_file.parts or src_file.suffix.lower() in BYTECODE_CACHE_EXTS:
            continue
        rel = src_file.relative_to(src_dir)
        if optional_skills_files is not None and len(rel.parts) >= 1 and rel.parts[0] == "optional-skills":
            continue
        _register_src_entry(src_file, rel)

    if optional_skills_files is not None:
        for opt_rel_posix, src_file in sorted(optional_skills_files.items()):
            _register_src_entry(src_file, Path("optional-skills") / opt_rel_posix)
        src_entries.sort(key=lambda item: item[1].as_posix())

    deleted_paths: list[Path] = []
    if dst_dir.is_symlink():
        if not dry_run:
            _remove_symlink(dst_dir)
        changed.append(_logical_rel(dst_dir, repo_root))
    elif dst_dir.is_file():
        if not dry_run:
            dst_dir.unlink()
        changed.append(_logical_rel(dst_dir, repo_root))
    elif dst_dir.is_dir():
        for dst_file in sorted(dst_dir.rglob("*")):
            if "__pycache__" in dst_file.parts or dst_file.suffix.lower() in BYTECODE_CACHE_EXTS:
                continue
            if dst_file.is_file() or dst_file.is_symlink():
                rel = dst_file.relative_to(dst_dir)
                if rel not in expected_rels:
                    if not dry_run:
                        if dst_file.is_symlink():
                            _remove_symlink(dst_file)
                        else:
                            dst_file.unlink()
                    deleted_paths.append(dst_file)
                    changed.append(_logical_rel(dst_file, repo_root))

        # Remove unexpected empty directories (e.g. leftover dir-type optional skill dirs)
        def _walk_empty(cur_dir: Path, rel_prefix: str) -> None:
            try:
                entries = sorted(cur_dir.iterdir(), key=lambda p: p.name)
            except OSError:
                return
            for entry in entries:
                if entry.is_symlink() or not entry.is_dir() or entry.name == "__pycache__":
                    continue
                rel_d = entry.name if not rel_prefix else f"{rel_prefix}/{entry.name}"
                if rel_d not in expected_dir_posix and not _has_any_file_or_symlink(entry):
                    if not dry_run:
                        shutil.rmtree(entry)
                    changed.append(_logical_rel(entry, repo_root))
                    continue
                _walk_empty(entry, rel_d)

        _walk_empty(dst_dir, "")

    if not dry_run and deleted_paths:
        _cleanup_empty_dirs(deleted_paths, stop_roots={dst_dir, dst_dir.resolve(), repo_root, repo_root.resolve()})

    for src_file, rel in src_entries:
        dst_file = dst_dir / rel
        was_symlink = dst_file.is_symlink()
        if not dry_run:
            # Guard against ancestor file or leaf directory collisions
            cur = dst_dir
            for part in rel.parts[:-1]:
                cur = cur / part
                if cur.is_symlink():
                    _remove_symlink(cur)
                elif cur.is_file():
                    cur.unlink()
            if was_symlink:
                _remove_symlink(dst_file)
            elif dst_file.is_dir():
                shutil.rmtree(dst_file)
        is_exec = executable_top_py and len(rel.parts) == 1 and src_file.suffix == ".py"
        if src_dir.name == "templates" and len(rel.parts) >= 1 and rel.parts[0] == "optional-skills":
            opt_text = src_file.read_bytes().decode("utf-8")
            if _write_text_atomic(dst_file, opt_text, dry_run=dry_run, executable=is_exec, eol="\n") or (
                dry_run and was_symlink
            ):
                changed.append(_logical_rel(dst_file, repo_root))
        else:
            if _copy_template_file(src_file, dst_file, dry_run=dry_run, executable=is_exec) or (
                dry_run and was_symlink
            ):
                changed.append(_logical_rel(dst_file, repo_root))

    return changed


def _format_marker_tag(kind: str, label: str | None) -> str:
    if kind == "managed":
        return "AICO:BEGIN"
    if kind == "override":
        return "AICO:OVERRIDE:BEGIN"
    return f"AICO:AUTO:BEGIN:{label}"


def _validate_html_markers(
    text: str,
    *,
    check_override_trailing: bool = True,
) -> tuple[list[tuple[str, str | None, int, int]], list[str]]:
    """Parse and validate AIco HTML comment markers."""
    lines = [body for body, _ in _split_lines_strict(text)]
    blocks: list[tuple[str, str | None, int, int]] = []
    errors: list[str] = []

    open_block: tuple[str, str | None, int] | None = None
    seen_managed = False
    seen_override = False
    seen_auto_labels: set[str] = set()

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if MANAGED_BEGIN_RE.match(line):
            if open_block is not None:
                errors.append(f"L{lineno}: マーカーが入れ子になっています（AICO:BEGIN）")
            elif seen_managed:
                errors.append(f"L{lineno}: AICO:BEGIN ブロックが重複しています")
                open_block = ("managed", None, idx)
            else:
                seen_managed = True
                open_block = ("managed", None, idx)
            continue

        if MANAGED_END_RE.match(line):
            if open_block is None:
                errors.append(f"L{lineno}: 対応する AICO:BEGIN がない AICO:END を検出しました")
            elif open_block[0] != "managed":
                tag = _format_marker_tag(open_block[0], open_block[1])
                errors.append(f"L{lineno}: {tag} に対して AICO:END が閉じられています")
                open_block = None
            else:
                blocks.append(("managed", None, open_block[2], idx))
                open_block = None
            continue

        if OVERRIDE_BEGIN_RE.match(line):
            if open_block is not None:
                errors.append(f"L{lineno}: マーカーが入れ子になっています（AICO:OVERRIDE:BEGIN）")
            elif seen_override:
                errors.append(f"L{lineno}: AICO:OVERRIDE:BEGIN ブロックが重複しています")
                open_block = ("override", None, idx)
            else:
                seen_override = True
                open_block = ("override", None, idx)
            continue

        if OVERRIDE_END_RE.match(line):
            if open_block is None:
                errors.append(f"L{lineno}: 対応する AICO:OVERRIDE:BEGIN がない AICO:OVERRIDE:END を検出しました")
            elif open_block[0] != "override":
                tag = _format_marker_tag(open_block[0], open_block[1])
                errors.append(f"L{lineno}: {tag} に対して AICO:OVERRIDE:END が閉じられています")
                open_block = None
            else:
                blocks.append(("override", None, open_block[2], idx))
                open_block = None
            continue

        m_begin = AUTO_BEGIN_RE.match(line)
        if m_begin:
            label = m_begin.group(1)
            if not SLUG_RE.match(label):
                errors.append(
                    f"L{lineno}: AICO:AUTO マーカーの <id> 書式が不正です: {label!r}"
                )
            if open_block is not None:
                errors.append(f"L{lineno}: マーカーが入れ子になっています（AICO:AUTO:BEGIN:{label}）")
            elif label in seen_auto_labels:
                errors.append(f"L{lineno}: 同一 <id> の AICO:AUTO ブロックが重複しています: {label}")
                open_block = ("auto", label, idx)
            else:
                seen_auto_labels.add(label)
                open_block = ("auto", label, idx)
            continue

        m_end = AUTO_END_RE.match(line)
        if m_end:
            label = m_end.group(1)
            if open_block is None:
                errors.append(f"L{lineno}: 対応する開始マーカーがない AICO:AUTO:END:{label} を検出しました")
            elif open_block[0] != "auto":
                tag = _format_marker_tag(open_block[0], open_block[1])
                errors.append(f"L{lineno}: {tag} に対して AICO:AUTO:END:{label} が閉じられています")
                open_block = None
            elif open_block[1] != label:
                errors.append(f"L{lineno}: マーカー <id> が不一致です（開始: {open_block[1]}, 終了: {label}）")
                open_block = None
            else:
                blocks.append(("auto", label, open_block[2], idx))
                open_block = None
            continue

    if open_block is not None:
        tag = _format_marker_tag(open_block[0], open_block[1])
        errors.append(f"L{open_block[2] + 1}: {tag} に対応する終了マーカーが欠落しています")

    if check_override_trailing:
        override_blocks = [b for b in blocks if b[0] == "override"]
        if override_blocks:
            last_end = override_blocks[-1][3]
            for trail_idx in range(last_end + 1, len(lines)):
                if lines[trail_idx].strip() != "":
                    errors.append(
                        f"L{trail_idx + 1}: AICO:OVERRIDE:END の後ろに空行以外のテキストが存在します"
                    )
                    break

    return blocks, errors


def _strip_override_block_for_upgrade(text: str, rel_path: str) -> str:
    """Validate AIco markers in a SKILL.md and return base text without AICO:OVERRIDE block.

    Raises UpgradeError (fail-closed) if any marker is malformed or trailing non-blank text
    appears after <!-- AICO:OVERRIDE:END -->.
    """
    lines = [body for body, _ in _split_lines_strict(text)]
    blocks, errors = _validate_html_markers(text, check_override_trailing=True)

    override_blocks = [b for b in blocks if b[0] == "override"]
    if errors:
        raise UpgradeError(f"{rel_path}: AICO:OVERRIDE マーカーが破損しています: " + "; ".join(errors))

    if not override_blocks:
        return text

    begin_line = override_blocks[0][2]
    before_lines = list(lines[:begin_line])
    while before_lines and before_lines[-1] == "":
        before_lines.pop()
    if not before_lines:
        return ""
    return "\n".join(before_lines) + "\n"


def _mirror_core_skill_dir(
    src_dir: Path,
    dst_dir: Path,
    repo_root: Path,
    *,
    dry_run: bool,
) -> list[str]:
    """Mirror a core skill directory, comparing SKILL.md base (without AICO:OVERRIDE) in UTF-8/LF raw bytes."""
    changed: list[str] = []
    expected_rels: set[Path] = set()

    for src_file in sorted(src_dir.rglob("*")):
        if not src_file.is_file() or "__pycache__" in src_file.parts or src_file.suffix.lower() in {".pyc", ".pyo", ".pyd"}:
            continue
        rel = src_file.relative_to(src_dir)
        expected_rels.add(rel)
        dst_file = dst_dir / rel

        if rel == Path("SKILL.md"):
            src_text = src_file.read_bytes().decode("utf-8")
            src_bytes = src_text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
            needs_write = True
            if dst_file.is_file():
                dst_raw = dst_file.read_bytes()
                has_bom = dst_raw.startswith(b"\xef\xbb\xbf")
                has_cr = b"\r" in dst_raw
                if not has_bom and not has_cr:
                    try:
                        dst_decoded = dst_raw.decode("utf-8")
                    except UnicodeDecodeError:
                        needs_write = True
                    else:
                        base_text = _strip_override_block_for_upgrade(
                            dst_decoded, _to_posix_rel(dst_file, repo_root)
                        )
                        if base_text.encode("utf-8") == src_bytes:
                            needs_write = False
            if needs_write:
                if _write_bytes_atomic(dst_file, src_bytes, dry_run=dry_run):
                    changed.append(_to_posix_rel(dst_file, repo_root))
        else:
            if _copy_template_file(src_file, dst_file, dry_run=dry_run, executable=False):
                changed.append(_to_posix_rel(dst_file, repo_root))

    deleted_paths: list[Path] = []
    if dst_dir.is_dir():
        for dst_file in sorted(dst_dir.rglob("*")):
            if not dst_file.is_file() or "__pycache__" in dst_file.parts or dst_file.suffix.lower() in {".pyc", ".pyo", ".pyd"}:
                continue
            rel = dst_file.relative_to(dst_dir)
            if rel not in expected_rels:
                if not dry_run:
                    dst_file.unlink()
                deleted_paths.append(dst_file)
                changed.append(_to_posix_rel(dst_file, repo_root))

    if not dry_run and deleted_paths:
        _cleanup_empty_dirs(deleted_paths, stop_roots={dst_dir.resolve(), repo_root.resolve()})

    return changed


def _load_migrations(migrations_dir: Path) -> list[tuple[str, str, str, ModuleType]]:
    """Return list of (name, from_ver, to_ver, module)."""
    loaded: list[tuple[str, str, str, ModuleType]] = []
    if not migrations_dir.is_dir():
        return loaded

    for p in sorted(migrations_dir.glob("*.py")):
        if p.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"aico_migration_{p.stem}", str(p))
        if spec is None or spec.loader is None:
            raise UpgradeError(f"マイグレーションモジュールの読み込みに失敗しました: {p.name}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        from_v = getattr(mod, "FROM_VERSION", None)
        to_v = getattr(mod, "TO_VERSION", None)
        if not isinstance(from_v, str) or not isinstance(to_v, str):
            raise UpgradeError(f"マイグレーション '{p.name}' に FROM_VERSION / TO_VERSION が定義されていません")
        fv_t, tv_t = _parse_semver(from_v), _parse_semver(to_v)
        if fv_t is None or tv_t is None or fv_t >= tv_t:
            raise UpgradeError(
                f"マイグレーション '{p.name}' のバージョン境界が不正です ({from_v} -> {to_v})"
            )
        for fn_name in ("check", "plan", "apply", "verify"):
            if not callable(getattr(mod, fn_name, None)):
                raise UpgradeError(f"マイグレーション '{p.name}' に必須関数 {fn_name}(ctx) がありません")
        loaded.append((p.stem, from_v, to_v, mod))
    return loaded


def _resolve_migration_chain(
    *,
    migrations_dir: Path,
    current_ver: str,
    target_ver: str,
    current_schema: int,
    target_schema: int,
) -> list[tuple[str, str, str, ModuleType]]:
    cur_t = _parse_semver(current_ver)
    tgt_t = _parse_semver(target_ver)
    assert cur_t is not None and tgt_t is not None

    if cur_t == tgt_t:
        return []

    all_migs = _load_migrations(migrations_dir)
    # Relevant migrations within [current_ver, target_ver]
    in_range = [
        m
        for m in all_migs
        if (_parse_semver(m[1]) or (0, 0, 0)) >= cur_t
        and (_parse_semver(m[2]) or (0, 0, 0)) <= tgt_t
    ]

    if not in_range:
        if target_schema != current_schema or tgt_t[0] != cur_t[0]:
            raise UpgradeError(
                f"v{current_ver} -> v{target_ver} の必須マイグレーション経路が見つかりません"
                f"（schema_version: {current_schema} -> {target_schema}）"
            )
        return []

    # Build directed graph and run BFS for exact path current_ver -> ... -> target_ver
    adj: dict[str, list[tuple[str, str, str, ModuleType]]] = {}
    for m in in_range:
        adj.setdefault(m[1], []).append(m)

    queue: deque[tuple[str, list[tuple[str, str, str, ModuleType]]]] = deque([(current_ver, [])])
    visited: set[str] = {current_ver}
    best_patch_chain: list[tuple[str, str, str, ModuleType]] | None = None

    while queue:
        ver, path = queue.popleft()
        if ver == target_ver:
            return path
        ver_t = _parse_semver(ver)
        assert ver_t is not None
        if (
            path
            and target_schema == current_schema
            and ver_t[0] == tgt_t[0]
            and ver_t[1] == tgt_t[1]
            and ver_t < tgt_t
        ):
            best_patch_chain = path
        for edge in sorted(adj.get(ver, []), key=lambda x: _parse_semver(x[2]) or (0, 0, 0)):
            nxt = edge[2]
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, path + [edge]))

    if best_patch_chain is not None:
        # Ensure no unexecuted migrations exist strictly after the patch chain's end
        last_t = _parse_semver(best_patch_chain[-1][2])
        assert last_t is not None
        leftover = [m for m in in_range if (_parse_semver(m[1]) or (0, 0, 0)) >= last_t]
        if not leftover:
            return best_patch_chain

    raise UpgradeError(
        f"v{current_ver} -> v{target_ver} のマイグレーション経路が途切れています。"
        f"検出されたマイグレーション: {', '.join(f'{m[1]}->{m[2]}' for m in in_range)}"
    )


def _eval_migration_hook(mig_name: str, hook_name: str, fn: Any, mctx: dict[str, Any]) -> Any:
    try:
        res = fn(mctx)
    except Exception as exc:
        raise UpgradeError(f"マイグレーション '{mig_name}' の {hook_name}() が失敗しました: {exc}") from exc

    if hook_name in ("check", "verify"):
        if res is False:
            raise UpgradeError(f"マイグレーション '{mig_name}' の {hook_name}() が False を返しました")
        if isinstance(res, tuple) and len(res) == 2 and res[0] is False:
            raise UpgradeError(f"マイグレーション '{mig_name}' の {hook_name}() が失敗しました: {res[1]}")
        if isinstance(res, list) and len(res) > 0:
            raise UpgradeError(
                f"マイグレーション '{mig_name}' の {hook_name}() でエラー検出: {'; '.join(str(x) for x in res)}"
            )
    return res


def _collect_custom_skill_copy_warnings(repo_root: Path) -> list[str]:
    """Detect pre-existing non-aico skill directory copies across .agents/skills and target skill roots."""
    src_root = repo_root / ".agents" / "skills"
    if not src_root.is_dir() or src_root.is_symlink():
        return []
    try:
        src_skills = {
            entry.name
            for entry in src_root.iterdir()
            if not entry.name.startswith("aico-") and entry.is_dir() and not entry.is_symlink()
        }
    except OSError:
        return []
    if not src_skills:
        return []

    copies_by_skill: dict[str, list[str]] = {}
    for target_rel in CUSTOM_SKILL_SYNC_TARGETS:
        target_root = repo_root / target_rel
        if not target_root.is_dir() or target_root.is_symlink():
            continue
        try:
            target_entries = sorted(target_root.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for entry in target_entries:
            if (
                entry.name in src_skills
                and not entry.name.startswith("aico-")
                and entry.is_dir()
                and not entry.is_symlink()
            ):
                copies_by_skill.setdefault(entry.name, []).append(f"{target_rel}/{entry.name}")

    warnings: list[str] = []
    for skill_name in sorted(copies_by_skill):
        copies = ", ".join(copies_by_skill[skill_name])
        warnings.append(
            f"独自スキル '{skill_name}' の既存コピーが残存しています（{copies}）。"
            "今後のアップデートでは非 aico-* スキルは自動同期されません。"
            "既存コピーは自動削除していないため、手動管理・不要コピーの削除・"
            ".agents/skills へのシンボリックリンク化など、各自の管理方針を決めて対応してください。"
        )
    return warnings


def _run_upgrade(
    *,
    repo_root: Path,
    source_root: Path,
    manifest_path: Path,
    dry_run: bool,
) -> tuple[list[str], list[str], dict[str, Any], dict[str, str]]:
    template_dir = source_root / "template"
    if not template_dir.is_dir():
        raise UpgradeError(f"配布元に template/ が見つかりません: {source_root}")

    cur_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    tpl_manifest = json.loads((template_dir / "management" / "aico-manifest.json").read_text(encoding="utf-8"))

    current_ver = str(cur_manifest.get("aico_version", "")).strip()
    target_ver = str(tpl_manifest.get("aico_version", AICO_VERSION)).strip()
    cur_t = _parse_semver(current_ver)
    tgt_t = _parse_semver(target_ver)
    if cur_t is None:
        raise UpgradeError(f"導入先の aico_version が不正です: {current_ver!r}")
    if tgt_t is None:
        raise UpgradeError(f"配布元の aico_version が不正です: {target_ver!r}")
    if cur_t > tgt_t:
        raise UpgradeError(f"ダウングレードは禁止されています（現在: v{current_ver}, 目標: v{target_ver}）")

    if "optional_skills" in cur_manifest:
        cur_opt_raw = cur_manifest["optional_skills"]
        if not isinstance(cur_opt_raw, dict):
            raise UpgradeError(
                f"導入先の optional_skills はオブジェクト（dict）である必要があります: {type(cur_opt_raw).__name__}"
            )
        for k, v in cur_opt_raw.items():
            if not isinstance(v, bool):
                raise UpgradeError(
                    f"導入先の optional_skills['{k}'] は真偽値（bool）である必要があります: {v!r}"
                )

    if "tools" in cur_manifest:
        cur_tools_raw = cur_manifest["tools"]
        if not isinstance(cur_tools_raw, list) or any(not isinstance(t, str) for t in cur_tools_raw):
            raise UpgradeError(
                f"導入先の tools は文字列の配列（list[str]）である必要があります: {cur_tools_raw!r}"
            )
        cur_tools: list[str] = cur_tools_raw
    else:
        cur_tools = []

    policy = _resolve_integration_policy(cur_manifest, "導入先")
    _resolve_integration_policy(tpl_manifest, "配布元")

    _require_upgrade_branch(repo_root, cur_manifest.get("integration_branch"), policy)

    mgmt_root_rel = str(cur_manifest.get("management_root", "management")).strip()
    mgmt_root = (repo_root / mgmt_root_rel).resolve()

    current_schema = int(cur_manifest.get("schema_version", 1))
    target_schema = int(tpl_manifest.get("schema_version", 1))

    # Step 1: Resolve migration path
    chain = _resolve_migration_chain(
        migrations_dir=source_root / "installer" / "migrations",
        current_ver=current_ver,
        target_ver=target_ver,
        current_schema=current_schema,
        target_schema=target_schema,
    )

    changed: list[str] = []
    warnings: list[str] = []

    # Pre-collect skill lists and validate optional-skills templates & existing AICO:OVERRIDE markers BEFORE writing any files (fail-closed)
    skills_src = template_dir / ".agents" / "skills"
    skills_dst = repo_root / ".agents" / "skills"
    template_core_skills = sorted(
        p.name for p in skills_src.iterdir() if p.is_dir() and p.name.startswith("aico-")
    )
    opt_tpl_dir = template_dir / "management" / "templates" / "optional-skills"
    tpl_opt_cfg = tpl_manifest.get("optional_skills")
    declared_tpl_opt: set[str] = set()
    if isinstance(tpl_opt_cfg, dict):
        for k, v in tpl_opt_cfg.items():
            if not isinstance(k, str) or not k.startswith("aico-") or not isinstance(v, bool):
                raise UpgradeError(f"配布元の optional_skills 設定が不正です: {k!r}={v!r}")
            declared_tpl_opt.add(k)
    elif tpl_opt_cfg is not None:
        raise UpgradeError("配布元の optional_skills はオブジェクトである必要があります")

    discovered_opt, src_opt_copy_files = _validate_and_collect_optional_skills(
        opt_tpl_dir,
        source_root,
        declared_skills=declared_tpl_opt,
        allow_missing_root=False,
        allow_missing_skills=False,
        reject_bom=True,
    )
    template_optional_skills = discovered_opt | declared_tpl_opt

    target_opt_tpl_dir = mgmt_root / "templates" / "optional-skills"
    try:
        _validate_and_collect_optional_skills(
            target_opt_tpl_dir,
            repo_root,
            declared_skills=None,
            allow_missing_root=True,
            allow_missing_skills=True,
            reject_bom=False,
        )
    except UpgradeError as exc:
        # Same fix as in doctor.py: whatever is wrong, the update creates the removed directory again
        raise UpgradeError(
            f"{exc}\n-> Git の履歴から正しい内容へ戻すか、{_logical_rel(target_opt_tpl_dir, repo_root)}/ を"
            "削除してコミットしてから tools/aico update を実行してください（配布元の内容で作り直します）"
        ) from exc

    cur_opt_cfg = cur_manifest.get("optional_skills") if isinstance(cur_manifest.get("optional_skills"), dict) else {}
    enabled_opt_skills = {
        s for s in template_optional_skills if cur_opt_cfg.get(s, True) is not False
    }
    for skill_name in sorted(set(template_core_skills) | enabled_opt_skills):
        existing_md = skills_dst / skill_name / "SKILL.md"
        if existing_md.is_file():
            raw_md = existing_md.read_bytes()
            raw_no_bom = raw_md[3:] if raw_md.startswith(b"\xef\xbb\xbf") else raw_md
            try:
                decoded_md = raw_no_bom.decode("utf-8")
            except UnicodeDecodeError as exc:
                if skill_name in enabled_opt_skills:
                    raise UpgradeError(
                        f"有効なオプショナルスキルが UTF-8 として読み込めません: {_to_posix_rel(existing_md, repo_root)}"
                    ) from exc
            else:
                _strip_override_block_for_upgrade(decoded_md, _to_posix_rel(existing_md, repo_root))

    # Pre-validate tools/ source and destination BEFORE writing any files (fail-closed)
    tools_src = template_dir / "tools"
    if tools_src.is_symlink() or not tools_src.is_dir():
        raise UpgradeError(f"配布元の tools/ がディレクトリではないかシンボリックリンクです: {tools_src}")
    for wrapper_name in ("aico", "aico.bat"):
        src_w = tools_src / wrapper_name
        if src_w.is_symlink() or not src_w.is_file():
            raise UpgradeError(f"配布元のラッパー原本が欠損または不正です: {src_w}")

    tools_dst = repo_root / "tools"
    if tools_dst.is_symlink() or (tools_dst.exists() and not tools_dst.is_dir()):
        raise UpgradeError(
            f"導入先 tools/ がシンボリックリンクまたはディレクトリ以外のファイルです: {tools_dst}"
        )
    for name in ("aico", "aico.bat", "aico.sh"):
        p_check = tools_dst / name
        if not p_check.is_symlink() and p_check.is_dir():
            raise UpgradeError(f"導入先 tools/{name} がディレクトリのため処理を続行できません: {p_check}")

    # Pre-validate template/.gitattributes and target .gitattributes BEFORE writing any files (fail-closed)
    ga_src = template_dir / ".gitattributes"
    if ga_src.is_symlink() or not ga_src.is_file():
        raise UpgradeError(f"配布元の .gitattributes 原本が欠損または不正です: {ga_src}")
    ga_src_err = _validate_utf8_file(ga_src, source_root, reject_bom=True)
    if ga_src_err:
        raise UpgradeError(ga_src_err)
    ga_tpl_text = ga_src.read_bytes().decode("utf-8")
    ga_block_lines = _extract_hash_managed_block_lines(ga_tpl_text)

    ga_dst = repo_root / ".gitattributes"
    if ga_dst.is_symlink() or (ga_dst.exists() and not ga_dst.is_file()):
        raise UpgradeError(
            f"導入先 .gitattributes がシンボリックリンクまたは通常ファイル以外です: {ga_dst}"
        )
    existing_ga_text: str | None = None
    if ga_dst.is_file():
        ga_dst_err = _validate_utf8_file(ga_dst, repo_root, reject_bom=True)
        if ga_dst_err:
            raise UpgradeError(ga_dst_err)
        existing_ga_text = ga_dst.read_bytes().decode("utf-8")
        _, ga_marker_errs = _validate_hash_managed_markers(existing_ga_text)
        if ga_marker_errs:
            raise UpgradeError(f".gitattributes の AIco マーカーが破損しています: {'; '.join(ga_marker_errs)}")

    # Pre-validate AGENTS.md and CLAUDE.md BEFORE writing any files (fail-closed)
    agents_dst = repo_root / "AGENTS.md"
    if agents_dst.is_symlink() or (agents_dst.exists() and not agents_dst.is_file()):
        raise UpgradeError(
            f"導入先の AGENTS.md がシンボリックリンクまたは通常ファイル以外です: {agents_dst} -> "
            f"シンボリックリンクやディレクトリを解消し、{ENCODING_FIX}"
        )
    if not agents_dst.is_file():
        raise UpgradeError("リポジトリルートに AGENTS.md が存在しません")
    agents_err = _validate_utf8_file(agents_dst, repo_root, reject_bom=False)
    if agents_err:
        raise UpgradeError(f"{agents_err} -> {ENCODING_FIX}")
    existing_agents_text = agents_dst.read_bytes().decode("utf-8")
    new_block_lines = _extract_managed_block_lines(
        (template_dir / "AGENTS.md").read_bytes().decode("utf-8")
    )
    new_agents = _replace_managed_block(existing_agents_text, new_block_lines)

    claude_dst = repo_root / "CLAUDE.md"
    claude_enabled = "claude" in cur_tools
    if claude_enabled:
        if claude_dst.is_symlink() or (claude_dst.exists() and not claude_dst.is_file()):
            raise UpgradeError(
                f"導入先の CLAUDE.md がシンボリックリンクまたは通常ファイル以外です: {claude_dst} -> "
                "シンボリックリンクやディレクトリを解消し、通常の UTF-8（BOM なし）ファイルにするか不要なら削除してコミットしてから "
                "tools/aico update を実行してください"
            )
        if claude_dst.is_file():
            claude_err = _validate_utf8_file(claude_dst, repo_root, reject_bom=True)
            if claude_err:
                raise UpgradeError(
                    f"{claude_err} -> UTF-8（BOM なし）で保存し直してコミットしてから "
                    "tools/aico update を実行してください"
                )
            claude_text = claude_dst.read_bytes().decode("utf-8")
            _, claude_marker_errs = _validate_html_markers(claude_text, check_override_trailing=False)
            if claude_marker_errs:
                raise UpgradeError(
                    f"CLAUDE.md の AIco マーカーが破損しています: {'; '.join(claude_marker_errs)} -> "
                    "CLAUDE.md の AIco マーカーを修復するか、不要なマーカー行を削除してコミットしてから "
                    "tools/aico update を実行してください"
                )
    else:
        # When claude is disabled, protect symlink/non-file/non-UTF-8/BOM (WARN later) and only stop on malformed markers
        if not claude_dst.is_symlink() and claude_dst.is_file():
            if _validate_utf8_file(claude_dst, repo_root, reject_bom=True) is None:
                claude_text = claude_dst.read_bytes().decode("utf-8")
                _, claude_marker_errs = _validate_html_markers(claude_text, check_override_trailing=False)
                if claude_marker_errs:
                    raise UpgradeError(
                        f"CLAUDE.md の AIco マーカーが破損しています: {'; '.join(claude_marker_errs)} -> "
                        "CLAUDE.md の AIco マーカーを修復するか、不要なマーカー行を削除してコミットしてから "
                        "tools/aico update を実行してください"
                    )

    if cur_t <= LAST_CUSTOM_SKILL_SYNC_VERSION < tgt_t:
        warnings.extend(_collect_custom_skill_copy_warnings(repo_root))

    # Step 2: Safely replace AIco-owned areas
    # 2a. AGENTS.md marker-only replacement
    if _write_text_atomic(agents_dst, new_agents, dry_run=dry_run, preserve_eol=True):
        changed.append("AGENTS.md")

    # 2b. .agents/skills/aico-* mirror (core skills only; SKILL.md compares base without AICO:OVERRIDE in UTF-8/LF bytes)
    for skill_name in template_core_skills:
        changed.extend(
            _mirror_core_skill_dir(
                skills_src / skill_name,
                skills_dst / skill_name,
                repo_root,
                dry_run=dry_run,
            )
        )
    if skills_dst.is_dir():
        known_aico_skills = set(template_core_skills) | template_optional_skills
        for existing in sorted(skills_dst.iterdir()):
            if existing.is_dir() and existing.name.startswith("aico-") and existing.name not in known_aico_skills:
                obsolete_files = sorted(p for p in existing.rglob("*") if p.is_file())
                for f in obsolete_files:
                    if not dry_run:
                        f.unlink()
                    changed.append(_to_posix_rel(f, repo_root))
                if not dry_run:
                    _cleanup_empty_dirs(obsolete_files, stop_roots={skills_dst.resolve(), repo_root.resolve()})
                    if existing.exists():
                        try:
                            existing.rmdir()
                        except OSError:
                            pass

    # 2c. management/{01.manual,templates,scripts} mirror
    for subdir, exec_py in (("01.manual", False), ("templates", False), ("scripts", True)):
        changed.extend(
            _mirror_tree(
                template_dir / "management" / subdir,
                mgmt_root / subdir,
                repo_root,
                dry_run=dry_run,
                executable_top_py=exec_py,
                optional_skills_files=src_opt_copy_files if subdir == "templates" else None,
            )
        )

    # 2d. tools/aico & tools/aico.bat (re-apply custom management_root, skip write if identical) and remove legacy tools/aico.sh
    for wrapper_name, is_bat, is_exec, eol in (
        ("aico", False, True, "\n"),
        ("aico.bat", True, False, "\r\n"),
    ):
        src_w = tools_src / wrapper_name
        dst_w = tools_dst / wrapper_name
        w_text = _rewrite_wrapper_root(src_w.read_text(encoding="utf-8"), mgmt_root_rel, is_bat=is_bat)
        was_symlink = dst_w.is_symlink()
        if not dry_run and was_symlink:
            _remove_symlink(dst_w)
        if _write_text_atomic(dst_w, w_text, dry_run=dry_run, executable=is_exec, eol=eol) or (
            dry_run and was_symlink
        ):
            changed.append(_logical_rel(dst_w, repo_root))

    legacy_sh = tools_dst / "aico.sh"
    if legacy_sh.is_symlink():
        if not dry_run:
            _remove_symlink(legacy_sh)
        changed.append(_logical_rel(legacy_sh, repo_root))
    elif legacy_sh.exists():
        if not dry_run:
            legacy_sh.unlink()
        changed.append(_logical_rel(legacy_sh, repo_root))

    # 2e. Root .gitattributes (# AICO:BEGIN〜# AICO:END managed block upsert)
    new_ga = _upsert_hash_managed_block(existing_ga_text, ga_block_lines, ga_tpl_text)
    if _write_text_atomic(
        ga_dst,
        new_ga,
        dry_run=dry_run,
        eol="\n",
        preserve_eol=(existing_ga_text is not None),
    ):
        changed.append(".gitattributes")

    # Step 3: Execute sequential migrations
    migration_plans: list[dict[str, Any]] = []
    mctx: dict[str, Any] = {
        "repo_root": repo_root,
        "management_root": mgmt_root,
        "manifest_path": manifest_path,
        "source_dir": source_root,
        "current_version": current_ver,
        "target_version": target_ver,
        "dry_run": dry_run,
    }
    for mig_name, fv, tv, mod in chain:
        plan_items = _eval_migration_hook(mig_name, "plan", mod.plan, mctx)
        migration_plans.append(
            {
                "name": mig_name,
                "from": fv,
                "to": tv,
                "plan": plan_items if isinstance(plan_items, list) else [str(plan_items)],
            }
        )
        if not dry_run:
            _eval_migration_hook(mig_name, "check", mod.check, mctx)
            applied = _eval_migration_hook(mig_name, "apply", mod.apply, mctx)
            if isinstance(applied, list):
                for item in applied:
                    rel = _to_posix_rel(Path(item), repo_root) if isinstance(item, (str, Path)) else str(item)
                    if rel not in changed:
                        changed.append(rel)
            _eval_migration_hook(mig_name, "verify", mod.verify, mctx)

    # Step 4: Update manifest version (preserving project-specific settings & filling missing integration_policy / optional_skills) + sync_agents + rebuild_indexes
    updated_manifest = _fill_integration_policy(json.loads(manifest_path.read_text(encoding="utf-8")))
    updated_manifest["aico_version"] = target_ver
    updated_manifest["schema_version"] = target_schema
    if isinstance(tpl_opt_cfg, dict):
        if "optional_skills" not in updated_manifest:
            updated_manifest["optional_skills"] = dict(tpl_opt_cfg)
        else:
            cur_opt = updated_manifest["optional_skills"]
            if not isinstance(cur_opt, dict):
                raise UpgradeError(
                    f"導入先の optional_skills はオブジェクト（dict）である必要があります: {type(cur_opt).__name__}",
                    warnings=warnings,
                )
            merged_opt: dict[str, Any] = {}
            for k, default_v in tpl_opt_cfg.items():
                merged_opt[k] = cur_opt[k] if k in cur_opt else default_v
            for k, v in cur_opt.items():
                if k not in merged_opt:
                    merged_opt[k] = v
            updated_manifest["optional_skills"] = merged_opt
    manifest_text = json.dumps(updated_manifest, ensure_ascii=False, indent=2) + "\n"
    if _write_text_atomic(manifest_path, manifest_text, dry_run=dry_run):
        rel_m = _to_posix_rel(manifest_path, repo_root)
        if rel_m not in changed:
            changed.append(rel_m)

    doctor_summary: dict[str, Any] | None = None
    remediations: dict[str, str] = {}
    if not dry_run:
        # Run latest sync_agents.py
        sync_proc = subprocess.run(
            [sys.executable, str(mgmt_root / "scripts" / "sync_agents.py"), "--json"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if sync_proc.returncode != 0:
            raise UpgradeError(
                f"ステップ4 (sync_agents.py) に失敗しました: {sync_proc.stdout}{sync_proc.stderr}",
                warnings=warnings,
            )
        try:
            sp = json.loads(sync_proc.stdout)
            for cf in sp.get("changed_files", []):
                if cf not in changed:
                    changed.append(cf)
            for w in sp.get("warnings", []):
                if w not in warnings:
                    warnings.append(w)
        except json.JSONDecodeError:
            pass

        # Run latest rebuild_indexes.py
        idx_proc = subprocess.run(
            [sys.executable, str(mgmt_root / "scripts" / "rebuild_indexes.py"), "--json"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if idx_proc.returncode != 0:
            raise UpgradeError(
                f"ステップ4 (rebuild_indexes.py) に失敗しました: {idx_proc.stdout}{idx_proc.stderr}",
                warnings=warnings,
            )
        try:
            ip = json.loads(idx_proc.stdout)
            for cf in ip.get("changed_files", []):
                if cf not in changed:
                    changed.append(cf)
        except json.JSONDecodeError:
            pass

        # Step 5: Run latest doctor.py
        doc_proc = subprocess.run(
            [sys.executable, str(mgmt_root / "scripts" / "doctor.py"), "--json"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        doc_payload = None
        try:
            doc_payload = json.loads(doc_proc.stdout)
        except json.JSONDecodeError:
            doc_payload = None

        doc_data = (doc_payload or {}).get("data") or {}
        doc_remediations = doc_data.get("remediations")
        if isinstance(doc_remediations, dict):
            for key, rem in doc_remediations.items():
                if isinstance(key, str) and rem:
                    remediations.setdefault(key, str(rem))
        for chk in doc_data.get("checks", []):
            if isinstance(chk, dict) and chk.get("remediation"):
                key = f"[{chk.get('category', '')}] {chk.get('message', '')}"
                remediations.setdefault(key, str(chk["remediation"]))

        if doc_proc.returncode != 0:
            doc_errs = [
                f"{e} -> {remediations[e]}" if e in remediations else e for e in (doc_payload or {}).get("errors", [])
            ]
            detail = "\n- ".join(doc_errs) if doc_errs else (doc_proc.stdout + doc_proc.stderr).strip()
            raise UpgradeError(f"ステップ5 (doctor.py) でエラーを検出しました:\n- {detail}", warnings=warnings)

        if doc_payload is not None:
            doctor_summary = doc_data.get("summary")
            for w in doc_payload.get("warnings", []):
                if w not in warnings:
                    warnings.append(w)

    # Deduplicate changed list preserving order
    changed = list(dict.fromkeys(changed))
    meta = {
        "from_version": current_ver,
        "to_version": target_ver,
        "migrations": migration_plans,
        "doctor": doctor_summary,
        "dry_run": dry_run,
    }
    return changed, warnings, meta, remediations


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="AIco のアップデートおよび段階的マイグレーションを実行する")
    parser.add_argument("--source", default=None, help="配布元のローカルディレクトリまたはリモート Git URL")
    parser.add_argument("--ref", default=f"v{AICO_VERSION}", help=f"リモート取得時のタグ（既定: v{AICO_VERSION}）")
    parser.add_argument("--management-root", default=None, help="導入先の管理ルート名（省略時は自動検出）")
    parser.add_argument("--dry-run", action="store_true", help="実ファイルを変更せず予定のみ表示")
    parser.add_argument("--json", dest="as_json", action="store_true", help="JSON 形式で出力")
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="人間向けに整形した JSON（indent=2）形式で出力（単独指定でも JSON 有効化）",
    )
    args = parser.parse_args()

    try:
        cwd = Path.cwd().resolve()
        top = _run_git(["rev-parse", "--show-toplevel"], cwd)
        if top.returncode != 0 or not top.stdout.strip():
            raise UpgradeError("カレントディレクトリが Git リポジトリではありません")
        if Path(top.stdout.strip()).resolve() != cwd:
            raise UpgradeError("カレントディレクトリが Git リポジトリルートではありません")

        st = _run_git(["status", "--porcelain"], cwd)
        if st.returncode != 0:
            raise UpgradeError(f"git status の取得に失敗しました: {st.stderr.strip()}")
        if st.stdout.strip():
            raise UpgradeError("作業ツリーに未コミット変更があるためアップデートを中止します")

        manifest_path = _find_target_manifest(cwd, args.management_root)

        local_dir: Path | None = None
        remote_url: str | None = None
        if args.source is None:
            adjacent = Path(__file__).resolve().parent.parent
            if (adjacent / "template").is_dir():
                local_dir = adjacent
            else:
                remote_url = DEFAULT_SOURCE_REPO
        else:
            local_dir = _try_local_dir(args.source)
            if local_dir is None:
                remote_url = args.source.strip()

        if local_dir is not None:
            changed, warnings, meta, warn_remediations = _run_upgrade(
                repo_root=cwd,
                source_root=local_dir,
                manifest_path=manifest_path,
                dry_run=args.dry_run,
            )
        else:
            assert remote_url is not None
            with tempfile.TemporaryDirectory(prefix="aico-upgrade-") as tmp:
                clone_dir = Path(tmp) / "aico-src"
                proc = _run_git(
                    ["clone", "--depth", "1", "--branch", args.ref, remote_url, str(clone_dir)],
                    cwd,
                )
                if proc.returncode != 0:
                    raise UpgradeError(
                        f"配布元 ({remote_url}, ref={args.ref}) の取得に失敗しました: {proc.stderr.strip()}"
                    )
                changed, warnings, meta, warn_remediations = _run_upgrade(
                    repo_root=cwd,
                    source_root=clone_dir,
                    manifest_path=manifest_path,
                    dry_run=args.dry_run,
                )

        if args.dry_run:
            msg = (
                f"[DRY-RUN] アップデート予定: v{meta['from_version']} -> v{meta['to_version']} "
                f"(変更予定: {len(changed)}件, マイグレーション: {len(meta['migrations'])}件)"
            )
        elif changed or meta["migrations"]:
            msg = (
                f"アップデート完了: v{meta['from_version']} -> v{meta['to_version']} "
                f"(変更: {len(changed)}件, マイグレーション: {len(meta['migrations'])}件)"
            )
        else:
            msg = f"最新状態です（変更なし）: v{meta['to_version']}"

        lines = [msg]
        doctor_summary = meta.get("doctor")
        if isinstance(doctor_summary, dict):
            lines.append(
                f"doctor 診断結果: OK={doctor_summary.get('ok', 0)}, "
                f"WARN={doctor_summary.get('warn', 0)}, ERROR={doctor_summary.get('error', 0)}"
            )
        if warnings:
            lines.append(f"警告（{len(warnings)}件）:")
            for w in warnings:
                rem = warn_remediations.get(w, "")
                lines.append(f"  - {w} -> {rem}" if rem else f"  - {w}")
        text = "\n".join(lines)

        return _emit(
            as_json=args.as_json,
            pretty=args.pretty,
            status="warn" if warnings else "ok",
            text=text,
            changed_files=changed,
            warnings=warnings,
            data=meta,
            exit_code=EXIT_OK,
        )

    except UpgradeError as exc:
        err_lines = [f"ERROR: {exc}"]
        if exc.warnings:
            err_lines.append(f"警告（{len(exc.warnings)}件）:")
            for w in exc.warnings:
                err_lines.append(f"  - {w}")
        return _emit(
            as_json=args.as_json,
            pretty=args.pretty,
            status="error",
            text="\n".join(err_lines),
            warnings=exc.warnings or None,
            errors=[str(exc)],
            exit_code=EXIT_ERROR,
        )
    except Exception as exc:
        return _emit(
            as_json=args.as_json,
            pretty=args.pretty,
            status="error",
            text=f"ERROR: 想定外のエラーが発生しました: {exc}",
            errors=[str(exc)],
            exit_code=EXIT_ERROR,
        )


if __name__ == "__main__":
    sys.exit(main())
