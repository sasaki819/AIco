#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""AIco initial asset installer (standalone, stdlib-only).

Must be executed from the target project's Git repository root.
Places AIco template assets safely without overwriting project-owned files,
then guides the user to run `tools/aico init` (Windows `cmd.exe`: `tools\\aico init`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse
from urllib.request import url2pathname

sys.dont_write_bytecode = True

AICO_VERSION = "0.5.1"
DEFAULT_SOURCE_REPO = "https://github.com/sasaki819/AIco.git"
# Kept in step with _lib/manifest.py, which this standalone script cannot import
INTEGRATION_POLICIES = ("local-update", "pr-only")
DEFAULT_INTEGRATION_POLICY = "local-update"
MANAGED_BEGIN = "<!-- AICO:BEGIN -->"
MANAGED_END = "<!-- AICO:END -->"
MANAGED_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:BEGIN -->[ \t]*$")
MANAGED_END_RE = re.compile(r"^[ \t]*<!-- AICO:END -->[ \t]*$")
AUTO_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:AUTO:BEGIN:([^>\s]+) -->[ \t]*$")
AUTO_END_RE = re.compile(r"^[ \t]*<!-- AICO:AUTO:END:([^>\s]+) -->[ \t]*$")
OVERRIDE_BEGIN_RE = re.compile(r"^[ \t]*<!-- AICO:OVERRIDE:BEGIN -->[ \t]*$")
OVERRIDE_END_RE = re.compile(r"^[ \t]*<!-- AICO:OVERRIDE:END -->[ \t]*$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HASH_MANAGED_BEGIN_RE = re.compile(r"^[ \t]*# AICO:BEGIN[ \t]*$")
HASH_MANAGED_END_RE = re.compile(r"^[ \t]*# AICO:END[ \t]*$")
STRICT_EOL_RE = re.compile(r"\r\n|\n|\r")
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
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


class InstallError(Exception):
    pass


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _resolve_integration_policy(manifest: dict[str, Any], owner: str) -> str:
    """Return integration_policy (a missing key means the default), rejecting any invalid value."""
    value = manifest.get("integration_policy", DEFAULT_INTEGRATION_POLICY)
    if not isinstance(value, str) or value not in INTEGRATION_POLICIES:
        raise InstallError(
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


def _check_entry_symlink(path: Path, boundary_resolved: Path, boundary_root: Path) -> str | None:
    rel = _logical_rel(path, boundary_root)
    try:
        resolved = path.resolve()
    except OSError as exc:
        return f"{rel}: シンボリックリンクまたはパスの解決に失敗しました: {exc}"
    try:
        resolved.relative_to(boundary_resolved)
    except ValueError:
        return f"{rel}: 配布元ルート外を参照するシンボリックリンクは許可されていません"
    if path.is_symlink() and not resolved.exists():
        return f"{rel}: リンク先が存在しない破損シンボリックリンクです"
    return None


def _validate_utf8_no_bom(file_path: Path, boundary_root: Path) -> str | None:
    rel = _logical_rel(file_path, boundary_root)
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        return f"{rel}: ファイルを読み込めません: {exc}"
    if raw.startswith(b"\xef\xbb\xbf"):
        return f"{rel}: UTF-8 BOM が含まれています"
    try:
        raw.decode("utf-8")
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
    source_root: Path,
    source_resolved: Path,
    errors: list[str],
    files_map: dict[str, Path],
) -> None:
    """Recursively validate an optional-skills directory (including non-aico subdirs) and collect files."""
    visited_dirs: set[Path] = {opt_root_resolved, dir_path.resolve()}

    def _walk(cur_dir: Path, rel_prefix: PurePosixPath | None) -> None:
        try:
            entries = sorted(cur_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            errors.append(f"{_logical_rel(cur_dir, source_root)}: ディレクトリの読み込みに失敗しました: {exc}")
            return
        for entry in entries:
            if entry.name == "__pycache__" and not entry.is_symlink() and entry.is_dir():
                continue
            if entry.suffix.lower() in BYTECODE_CACHE_EXTS and not entry.is_symlink() and entry.is_file():
                continue
            rel_obj = PurePosixPath(entry.name) if rel_prefix is None else rel_prefix / entry.name
            rel_key = rel_obj.as_posix()
            rel_entry = _logical_rel(entry, source_root)
            entry_sym_err = _check_entry_symlink(entry, source_resolved, source_root)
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
                enc_err = _validate_utf8_no_bom(entry, source_root)
                if enc_err:
                    errors.append(enc_err)
                    continue
                files_map[rel_key] = entry
            else:
                errors.append(f"{rel_entry}: 不正なファイル種別です")

    _walk(dir_path, None)


def _resolve_optional_skill_sources(
    opt_tpl_dir: Path,
    source_root: Path,
    skill_names: list[str],
) -> tuple[dict[str, dict[str, Path]], dict[str, Path]]:
    """Resolve and validate all optional-skills entries (skills and stray files/dirs) fail-closed."""
    source_resolved = source_root.resolve()
    root_sym_err = _check_entry_symlink(opt_tpl_dir, source_resolved, source_root)
    if root_sym_err:
        raise InstallError(root_sym_err)
    if not opt_tpl_dir.is_dir():
        raise InstallError(f"配布元の optional-skills がディレクトリではありません: {_logical_rel(opt_tpl_dir, source_root)}")

    opt_root_resolved = opt_tpl_dir.resolve()
    errors: list[str] = []
    discovered_names: set[str] = set(skill_names)
    known_entry_names = {s for s in skill_names} | {f"{s}.md" for s in skill_names}
    all_copy_files: dict[str, Path] = {}

    try:
        top_entries = sorted(opt_tpl_dir.iterdir(), key=lambda p: p.name)
    except OSError as exc:
        raise InstallError(f"optional-skills の読み込みに失敗しました: {exc}") from exc

    for entry in top_entries:
        if entry.name == "__pycache__" and not entry.is_symlink() and entry.is_dir():
            continue
        if entry.suffix.lower() in BYTECODE_CACHE_EXTS and not entry.is_symlink() and entry.is_file():
            continue
        rel_entry = _logical_rel(entry, source_root)
        sym_err = _check_entry_symlink(entry, source_resolved, source_root)
        if sym_err:
            is_skill_candidate = (
                entry.name in known_entry_names
                or (entry.name.startswith("aico-") and entry.suffix.lower() not in FORBIDDEN_SCRIPT_EXTS)
            )
            if not is_skill_candidate:
                errors.append(sym_err)
                continue
            if entry.name.endswith(".md") and entry.stem.startswith("aico-"):
                discovered_names.add(entry.stem)
            elif entry.name.startswith("aico-"):
                discovered_names.add(entry.name)
            continue

        if entry.is_dir() and entry.name == "scripts":
            errors.append(f"{rel_entry}: 退避原本ディレクトリ配下に scripts/ ディレクトリの混入は禁止されています")
            continue
        if entry.is_file() and entry.suffix.lower() in FORBIDDEN_SCRIPT_EXTS:
            errors.append(f"{rel_entry}: 退避原本配下に禁止拡張子ファイル（{entry.suffix.lower()}）が混入しています")
            continue

        if entry.name.endswith(".md") and entry.stem.startswith("aico-"):
            discovered_names.add(entry.stem)
        elif entry.name.startswith("aico-"):
            discovered_names.add(entry.name)
        elif entry.is_dir():
            if _is_same_or_ancestor(entry.resolve(), opt_root_resolved):
                errors.append(f"{rel_entry}: 循環参照ディレクトリを検出しました")
                continue
            non_skill_files: dict[str, Path] = {}
            _walk_optional_dir(
                entry,
                opt_root_resolved=opt_root_resolved,
                source_root=source_root,
                source_resolved=source_resolved,
                errors=errors,
                files_map=non_skill_files,
            )
            for sub_rel, sub_path in non_skill_files.items():
                all_copy_files[f"{entry.name}/{sub_rel}"] = sub_path
        elif entry.is_file():
            enc_err = _validate_utf8_no_bom(entry, source_root)
            if enc_err:
                errors.append(enc_err)
                continue
            all_copy_files[entry.name] = entry
        else:
            errors.append(f"{rel_entry}: 不正なファイル種別です")

    resolved_map: dict[str, dict[str, Path]] = {}
    for skill_name in sorted(discovered_names):
        md_path = opt_tpl_dir / f"{skill_name}.md"
        dir_path = opt_tpl_dir / skill_name
        md_present = md_path.exists() or md_path.is_symlink()
        dir_present = dir_path.exists() or dir_path.is_symlink()
        rel_md = _logical_rel(md_path, source_root)
        rel_dir = _logical_rel(dir_path, source_root)

        if md_present and dir_present:
            errors.append(
                f"オプショナルスキルの退避原本が競合しています（単一ファイルとディレクトリが両存）: {rel_md}, {rel_dir}"
            )
            continue
        if not md_present and not dir_present:
            errors.append(f"オプショナルスキルの退避原本が存在しません: {rel_md} または {rel_dir}/")
            continue

        if md_present:
            sym_err = _check_entry_symlink(md_path, source_resolved, source_root)
            if sym_err:
                errors.append(sym_err)
                continue
            if not md_path.is_file():
                errors.append(f"オプショナルスキルの退避原本種別が不正です（ファイルではありません）: {rel_md}")
                continue
            enc_err = _validate_utf8_no_bom(md_path, source_root)
            if enc_err:
                errors.append(enc_err)
                continue
            resolved_map[skill_name] = {"SKILL.md": md_path}
            all_copy_files[f"{skill_name}.md"] = md_path
            continue

        # Directory layout
        sym_err = _check_entry_symlink(dir_path, source_resolved, source_root)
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
            source_root=source_root,
            source_resolved=source_resolved,
            errors=dir_errors,
            files_map=files_map,
        )
        skill_md_path = dir_path / "SKILL.md"
        if not skill_md_path.exists() and not skill_md_path.is_symlink():
            dir_errors.append(f"{rel_dir}: ディレクトリ型オプショナルスキルに SKILL.md が存在しません")
        elif skill_md_path.is_dir():
            dir_errors.append(
                f"{_logical_rel(skill_md_path, source_root)}: SKILL.md はディレクトリではなくファイルである必要があります"
            )
        elif not skill_md_path.is_symlink() and not skill_md_path.is_file():
            dir_errors.append(f"{_logical_rel(skill_md_path, source_root)}: SKILL.md が通常ファイルではありません")

        if dir_errors:
            errors.extend(dir_errors)
        else:
            resolved_map[skill_name] = files_map
            for rel_in_skill, src_path in files_map.items():
                all_copy_files[f"{skill_name}/{rel_in_skill}"] = src_path

    if errors:
        raise InstallError("\n".join(errors))
    return resolved_map, all_copy_files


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


def _validate_management_root(raw: str) -> str:
    norm = raw.strip().replace("\\", "/").strip("/")
    if not norm:
        raise InstallError("--management-root は空にできません")
    p = Path(norm)
    if p.is_absolute() or ".." in p.parts:
        raise InstallError(f"--management-root はリポジトリ内の安全な相対パスを指定してください: {raw!r}")
    return norm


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


def _extract_managed_block_lines(agents_template_text: str) -> list[str]:
    lines = _split_lines_strict(agents_template_text)
    blocks, errors = _validate_html_markers(agents_template_text, check_override_trailing=False)
    managed_blocks = [b for b in blocks if b[0] == "managed"]
    if errors or len(managed_blocks) != 1:
        raise InstallError("template/AGENTS.md に AICO:BEGIN〜AICO:END ブロックがありません")
    _, _, begin_idx, end_idx = managed_blocks[0]
    return [lines[i][0] for i in range(begin_idx, end_idx + 1)]


def _extract_managed_block(agents_template_text: str) -> str:
    return "\n".join(_extract_managed_block_lines(agents_template_text))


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
        raise InstallError("template/.gitattributes に # AICO:BEGIN〜# AICO:END ブロックがありません")
    begin_idx, end_idx = blocks[0]
    return [lines[i][0] for i in range(begin_idx, end_idx + 1)]


def _extract_hash_managed_block(template_text: str) -> str:
    return "\n".join(_extract_hash_managed_block_lines(template_text))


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


def _perform_install(
    *,
    repo_root: Path,
    source_root: Path,
    management_root: str,
    recorded_source_repo: str,
    dry_run: bool,
) -> tuple[list[str], dict[str, Any]]:
    template_dir = source_root / "template"
    if not template_dir.is_dir():
        raise InstallError(f"配布元に template/ ディレクトリが見つかりません: {source_root}")

    mgmt_src = template_dir / "management"
    skills_src = template_dir / ".agents" / "skills"
    opt_skills_src = mgmt_src / "templates" / "optional-skills"
    tools_src = template_dir / "tools"
    agents_src = template_dir / "AGENTS.md"
    gitattributes_src = template_dir / ".gitattributes"

    for req in (mgmt_src, skills_src, opt_skills_src, tools_src, agents_src, gitattributes_src):
        if not req.exists() and not req.is_symlink():
            raise InstallError(f"配布元の必須テンプレートが欠損しています: {req}")

    if gitattributes_src.is_symlink() or not gitattributes_src.is_file():
        raise InstallError(f"配布元の .gitattributes 原本が通常ファイルではありません: {gitattributes_src}")
    ga_src_err = _validate_utf8_no_bom(gitattributes_src, source_root)
    if ga_src_err:
        raise InstallError(ga_src_err)
    ga_tpl_text = gitattributes_src.read_bytes().decode("utf-8")
    ga_block_lines = _extract_hash_managed_block_lines(ga_tpl_text)

    if tools_src.is_symlink() or not tools_src.is_dir():
        raise InstallError(f"配布元の tools/ がディレクトリではないかシンボリックリンクです: {tools_src}")
    for wrapper_name in ("aico", "aico.bat"):
        src_w = tools_src / wrapper_name
        if src_w.is_symlink() or not src_w.is_file():
            raise InstallError(f"配布元のラッパー原本が欠損または不正です: {src_w}")

    # Conflict checks BEFORE any write
    mgmt_dst = repo_root / management_root
    if mgmt_dst.exists():
        raise InstallError(
            f"管理ルート '{management_root}' がすでに存在します。--management-root で別名を指定するか、既存ディレクトリを退避してください"
        )

    tools_dst = repo_root / "tools"
    if tools_dst.is_symlink() or (tools_dst.exists() and not tools_dst.is_dir()):
        raise InstallError(
            f"導入先 tools/ がシンボリックリンクまたはディレクトリ以外のファイルです: {tools_dst}"
        )

    for wrapper_name in ("aico", "aico.bat"):
        w_dst = tools_dst / wrapper_name
        if w_dst.exists() or w_dst.is_symlink():
            raise InstallError(
                f"既存ファイルと衝突しました: tools/{wrapper_name}。既存ファイルを退避してから再実行してください"
            )

    skills_dst_root = repo_root / ".agents" / "skills"
    if skills_dst_root.is_dir():
        existing_aico_skills = sorted(
            p.name for p in skills_dst_root.iterdir() if p.name.startswith("aico-")
        )
        if existing_aico_skills:
            raise InstallError(
                f".agents/skills/ に既存の aico-* スキルが存在します（{', '.join(existing_aico_skills[:5])}）。既存導入済みの場合は tools/aico update を使用してください"
            )

    agents_dst = repo_root / "AGENTS.md"
    if agents_dst.is_symlink() or (agents_dst.exists() and not agents_dst.is_file()):
        raise InstallError(
            f"導入先の AGENTS.md がシンボリックリンクまたは通常ファイル以外です: {agents_dst} -> "
            "シンボリックリンクやディレクトリを解消し、通常の UTF-8（BOM なし）ファイルとして配置してから再実行してください"
        )
    agents_exists = agents_dst.is_file()
    if agents_exists:
        try:
            existing_agents_text = agents_dst.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InstallError(
                f"AGENTS.md: UTF-8 として読み込めません: {exc} -> "
                "UTF-8（BOM なし）・LF で保存し直してから再実行してください"
            ) from exc
        # A BOM would keep the marker on the first line from matching
        marker_text = existing_agents_text.removeprefix("\ufeff")
        if any(MANAGED_BEGIN_RE.match(body) for body, _ in _split_lines_strict(marker_text)):
            raise InstallError(
                "AGENTS.md にすでに <!-- AICO:BEGIN --> が含まれています。既存導入済みの場合は tools/aico update を使用してください"
            )
    else:
        existing_agents_text = ""

    claude_dst = repo_root / "CLAUDE.md"
    if claude_dst.is_symlink() or (claude_dst.exists() and not claude_dst.is_file()):
        raise InstallError(
            f"導入先の CLAUDE.md がシンボリックリンクまたは通常ファイル以外です: {claude_dst} -> "
            "シンボリックリンクやディレクトリを解消し、通常の UTF-8（BOM なし）ファイルにするか不要なら削除してから再実行してください"
        )
    if claude_dst.is_file():
        claude_err = _validate_utf8_no_bom(claude_dst, repo_root)
        if claude_err:
            raise InstallError(
                f"{claude_err} -> UTF-8（BOM なし）で保存し直してから再実行してください"
            )
        claude_text = claude_dst.read_bytes().decode("utf-8")
        claude_blocks, claude_marker_errs = _validate_html_markers(
            claude_text, check_override_trailing=False
        )
        if claude_marker_errs:
            raise InstallError(
                f"CLAUDE.md の AIco マーカーが破損しています: {'; '.join(claude_marker_errs)} -> "
                "CLAUDE.md の AIco マーカーを修復するか、不要なマーカー行を削除してから再実行してください"
            )
        if any(b[0] == "managed" for b in claude_blocks):
            raise InstallError(
                "CLAUDE.md にすでに <!-- AICO:BEGIN --> が含まれています。既存導入済みの場合は tools/aico update を使用してください"
            )

    ga_dst = repo_root / ".gitattributes"
    if ga_dst.is_symlink() or (ga_dst.exists() and not ga_dst.is_file()):
        raise InstallError(
            f"導入先の .gitattributes がシンボリックリンクまたは通常ファイル以外です: {ga_dst}"
        )
    ga_exists = ga_dst.is_file()
    if ga_exists:
        ga_dst_err = _validate_utf8_no_bom(ga_dst, repo_root)
        if ga_dst_err:
            raise InstallError(ga_dst_err)
        existing_ga_text = ga_dst.read_bytes().decode("utf-8")
        ga_blocks, ga_marker_errs = _validate_hash_managed_markers(existing_ga_text)
        if ga_marker_errs:
            raise InstallError(f".gitattributes の AIco マーカーが破損しています: {'; '.join(ga_marker_errs)}")
        if ga_blocks:
            raise InstallError(
                ".gitattributes にすでに # AICO:BEGIN が含まれています。既存導入済みの場合は tools/aico update を使用してください"
            )
    else:
        existing_ga_text = ""

    # Pre-validate the template manifest and optional-skills templates BEFORE any write (fail-closed)
    tpl_manifest = json.loads((mgmt_src / "aico-manifest.json").read_text(encoding="utf-8"))
    _resolve_integration_policy(tpl_manifest, "テンプレート")
    tpl_opt_skills = tpl_manifest.get("optional_skills")
    if tpl_opt_skills is None:
        manifest_opt_names: list[str] = []
    elif isinstance(tpl_opt_skills, dict):
        for k, v in tpl_opt_skills.items():
            if not isinstance(k, str) or not k.startswith("aico-") or not isinstance(v, bool):
                raise InstallError(f"テンプレートの optional_skills 設定が不正です: {k!r}={v!r}")
        manifest_opt_names = sorted(tpl_opt_skills.keys())
    else:
        raise InstallError("テンプレートの optional_skills はオブジェクトである必要があります")

    resolved_opt_map, opt_copy_files = _resolve_optional_skill_sources(
        opt_skills_src, source_root, manifest_opt_names
    )
    if isinstance(tpl_opt_skills, dict):
        enabled_opt_names = sorted(k for k, v in tpl_opt_skills.items() if v is True)
    else:
        enabled_opt_names = sorted(resolved_opt_map.keys())

    changed: list[str] = []

    # 1. Copy template/management/ -> <repo_root>/<management_root>/
    for src_file in sorted(mgmt_src.rglob("*")):
        if not src_file.is_file() or "__pycache__" in src_file.parts or src_file.suffix.lower() in BYTECODE_CACHE_EXTS:
            continue
        rel = src_file.relative_to(mgmt_src)
        if len(rel.parts) >= 2 and rel.parts[0] == "templates" and rel.parts[1] == "optional-skills":
            continue
        dst_file = mgmt_dst / rel
        if rel.as_posix() == "aico-manifest.json":
            manifest_data = _fill_integration_policy(json.loads(src_file.read_text(encoding="utf-8")))
            manifest_data["management_root"] = management_root
            manifest_data["source_repository"] = recorded_source_repo
            content = json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n"
            if _write_text_atomic(dst_file, content, dry_run=dry_run):
                changed.append(_to_posix_rel(dst_file, repo_root))
        else:
            is_exec = rel.parts[0] == "scripts" and src_file.suffix == ".py" and len(rel.parts) == 2
            if _copy_template_file(src_file, dst_file, dry_run=dry_run, executable=is_exec):
                changed.append(_to_posix_rel(dst_file, repo_root))

    # 1b. Copy pre-validated optional-skills/ using resolved traversal (matches Step 2b & symlink rules)
    opt_dst_root = mgmt_dst / "templates" / "optional-skills"
    if not dry_run:
        opt_dst_root.mkdir(parents=True, exist_ok=True)
    for rel_posix, src_opt in sorted(opt_copy_files.items()):
        dst_opt = opt_dst_root / rel_posix
        opt_text = src_opt.read_bytes().decode("utf-8")
        if _write_text_atomic(dst_opt, opt_text, dry_run=dry_run, eol="\n"):
            changed.append(_logical_rel(dst_opt, repo_root))

    # 2. Copy template/.agents/skills/aico-* (core skills) -> <repo_root>/.agents/skills/
    for skill_dir in sorted(p for p in skills_src.iterdir() if p.is_dir() and p.name.startswith("aico-")):
        for src_file in sorted(skill_dir.rglob("*")):
            if not src_file.is_file() or "__pycache__" in src_file.parts or src_file.suffix.lower() in BYTECODE_CACHE_EXTS:
                continue
            rel = src_file.relative_to(skills_src)
            dst_file = skills_dst_root / rel
            if _copy_template_file(src_file, dst_file, dry_run=dry_run):
                changed.append(_to_posix_rel(dst_file, repo_root))

    # 2b. Deploy enabled optional skills (single .md or dir) -> .agents/skills/<name>/
    for skill_name in enabled_opt_names:
        opt_files = resolved_opt_map[skill_name]
        for rel_posix, src_opt in sorted(opt_files.items()):
            dst_opt = skills_dst_root / skill_name / rel_posix
            opt_text = src_opt.read_bytes().decode("utf-8")
            if _write_text_atomic(dst_opt, opt_text, dry_run=dry_run, eol="\n"):
                changed.append(_logical_rel(dst_opt, repo_root))

    # 3. Copy tools/aico & tools/aico.bat (with custom management_root rewrite)
    for wrapper_name, is_bat, is_exec, eol in (
        ("aico", False, True, "\n"),
        ("aico.bat", True, False, "\r\n"),
    ):
        src_w = tools_src / wrapper_name
        dst_w = tools_dst / wrapper_name
        w_text = src_w.read_text(encoding="utf-8")
        w_text = _rewrite_wrapper_root(w_text, management_root, is_bat=is_bat)
        if _write_text_atomic(dst_w, w_text, dry_run=dry_run, executable=is_exec, eol=eol):
            changed.append(_logical_rel(dst_w, repo_root))

    # 4. AGENTS.md (append managed block if exists, else create new; do NOT create CLAUDE.md)
    agents_tpl_text = agents_src.read_bytes().decode("utf-8")
    if agents_exists:
        agents_block_lines = _extract_managed_block_lines(agents_tpl_text)
        new_agents = _append_managed_block(existing_agents_text, agents_block_lines)
        agents_mode = "appended"
        if _write_text_atomic(agents_dst, new_agents, dry_run=dry_run, preserve_eol=True):
            changed.append("AGENTS.md")
    else:
        new_agents = agents_tpl_text
        agents_mode = "created"
        if _write_text_atomic(agents_dst, new_agents, dry_run=dry_run, eol="\n"):
            changed.append("AGENTS.md")

    # 5. Root .gitattributes (append managed block if exists, else create new)
    if ga_exists:
        new_ga = _append_managed_block(existing_ga_text, ga_block_lines)
        gitattributes_mode = "appended"
        if _write_text_atomic(ga_dst, new_ga, dry_run=dry_run, preserve_eol=True):
            changed.append(".gitattributes")
    else:
        new_ga = ga_tpl_text
        gitattributes_mode = "created"
        if _write_text_atomic(ga_dst, new_ga, dry_run=dry_run, eol="\n"):
            changed.append(".gitattributes")

    meta = {
        "aico_version": tpl_manifest.get("aico_version", AICO_VERSION),
        "management_root": management_root,
        "source_repository": recorded_source_repo,
        "agents_md_mode": agents_mode,
        "gitattributes_mode": gitattributes_mode,
        "dry_run": dry_run,
    }
    return changed, meta


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(
        description="AIco の初期資材を導入先プロジェクト（カレントの Git ルート）へ安全に配置する"
    )
    parser.add_argument("--source", default=None, help="配布元のローカルディレクトリまたはリモート Git URL")
    parser.add_argument("--ref", default=f"v{AICO_VERSION}", help=f"リモート取得時のタグ/ブランチ（既定: v{AICO_VERSION}）")
    parser.add_argument("--management-root", default="management", help="管理ルート名（既定: management）")
    parser.add_argument("--dry-run", action="store_true", help="実ファイルを変更せず配置予定のみ表示")
    parser.add_argument("--allow-dirty", action="store_true", help="未コミット変更がある作業ツリーでの実行を許可")
    parser.add_argument(
        "--init",
        dest="run_init",
        action="store_true",
        help="配置完了後に続けて初期設定（init.py）を起動する（慣れた利用者向けの任意ショートカット）",
    )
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
            raise InstallError("カレントディレクトリが Git リポジトリではありません。導入先プロジェクトのルートで実行してください")
        git_root = Path(top.stdout.strip()).resolve()
        if git_root != cwd:
            raise InstallError(
                f"カレントディレクトリが Git リポジトリルートではありません（ルート: {git_root}）。リポジトリルートで実行してください"
            )

        if not args.allow_dirty:
            st = _run_git(["status", "--porcelain"], cwd)
            if st.returncode != 0:
                raise InstallError(f"git status の取得に失敗しました: {st.stderr.strip()}")
            if st.stdout.strip():
                raise InstallError(
                    "作業ツリーに未コミット変更があるため停止します。"
                    "先に git commit または git stash で整理してから再実行してください（確認用の一時実行は --allow-dirty も指定可）。"
                )

        mgmt_root = _validate_management_root(args.management_root)

        # Resolve source (Spec 08 1.2 & 2.1)
        local_dir: Path | None = None
        remote_url: str | None = None
        recorded_source_repo = ""

        if args.source is None:
            adjacent = Path(__file__).resolve().parent.parent
            if (adjacent / "template").is_dir():
                local_dir = adjacent
                recorded_source_repo = ""
            else:
                remote_url = DEFAULT_SOURCE_REPO
                recorded_source_repo = DEFAULT_SOURCE_REPO
        else:
            local_dir = _try_local_dir(args.source)
            if local_dir is not None:
                recorded_source_repo = ""
            else:
                remote_url = args.source.strip()
                recorded_source_repo = remote_url

        if local_dir is not None:
            changed, meta = _perform_install(
                repo_root=cwd,
                source_root=local_dir,
                management_root=mgmt_root,
                recorded_source_repo=recorded_source_repo,
                dry_run=args.dry_run,
            )
        else:
            assert remote_url is not None
            with tempfile.TemporaryDirectory(prefix="aico-install-") as tmp:
                clone_dir = Path(tmp) / "aico-src"
                proc = _run_git(
                    ["clone", "--depth", "1", "--branch", args.ref, remote_url, str(clone_dir)],
                    cwd,
                )
                if proc.returncode != 0:
                    raise InstallError(
                        f"配布元 ({remote_url}, ref={args.ref}) の取得に失敗しました: {proc.stderr.strip()}"
                    )
                changed, meta = _perform_install(
                    repo_root=cwd,
                    source_root=clone_dir,
                    management_root=mgmt_root,
                    recorded_source_repo=recorded_source_repo,
                    dry_run=args.dry_run,
                )

        if args.dry_run:
            if args.run_init:
                meta["init_planned"] = True
            suffix = "（配置後に init.py を続けて実行予定）" if args.run_init else ""
            msg = (
                f"[DRY-RUN] AIco v{meta['aico_version']} 配置予定: {len(changed)} ファイル "
                f"(management_root={mgmt_root}, AGENTS.md={meta['agents_md_mode']}){suffix}"
            )
            return _emit(
                as_json=args.as_json,
                pretty=args.pretty,
                status="ok",
                text=msg,
                changed_files=changed,
                data=meta,
                exit_code=EXIT_OK,
            )

        if args.run_init:
            init_script = cwd / mgmt_root / "scripts" / "init.py"
            if not init_script.is_file():
                raise InstallError(f"初期設定スクリプトが見つかりません: {init_script}")
            if args.as_json or args.pretty:
                init_proc = subprocess.run(
                    [sys.executable, str(init_script), "--root", mgmt_root, "--json"],
                    cwd=str(cwd),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
                init_payload: dict[str, Any] | None = None
                try:
                    init_payload = json.loads(init_proc.stdout)
                except json.JSONDecodeError:
                    init_payload = None
                if init_payload is None:
                    raise InstallError(
                        f"init.py の実行結果の解析に失敗しました (exit={init_proc.returncode}): "
                        f"{(init_proc.stdout + init_proc.stderr).strip()}"
                    )
                for rel in init_payload.get("changed_files", []):
                    if rel not in changed:
                        changed.append(rel)
                init_warnings = list(init_payload.get("warnings", []))
                init_errors = list(init_payload.get("errors", []))
                meta["init"] = init_payload
                status_out = "error" if init_proc.returncode != 0 or init_errors else (
                    "warn" if init_warnings else "ok"
                )
                return _emit(
                    as_json=True,
                    pretty=args.pretty,
                    status=status_out,
                    text="",
                    changed_files=changed,
                    warnings=init_warnings,
                    errors=init_errors,
                    data=meta,
                    exit_code=init_proc.returncode,
                )

            print(
                f"AIco v{meta['aico_version']} の資材配置が完了しました（{len(changed)} ファイル）。\n"
                f"続けて初期設定（init.py）を起動します...\n",
                flush=True,
            )
            init_proc = subprocess.run(
                [sys.executable, str(init_script), "--root", mgmt_root],
                cwd=str(cwd),
                check=False,
            )
            return init_proc.returncode

        msg = (
            f"AIco v{meta['aico_version']} の資材配置が完了しました（{len(changed)} ファイル）。\n"
            f"次のステップ: 初期設定を実行してください。\n"
            f"  実行コマンド: tools/aico init（Windows コマンドプロンプトでは tools\\aico init）\n"
            f"詳しい導入手順: {mgmt_root}/01.manual/01.getting-started.md"
        )
        return _emit(
            as_json=args.as_json,
            pretty=args.pretty,
            status="ok",
            text=msg,
            changed_files=changed,
            data=meta,
            exit_code=EXIT_OK,
        )

    except InstallError as exc:
        return _emit(
            as_json=args.as_json,
            pretty=args.pretty,
            status="error",
            text=f"ERROR: {exc}",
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
