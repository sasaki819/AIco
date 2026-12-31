"""Skill mirroring, skill overlay injection, per-tool worker adapter generation, CLAUDE.md sync, and drift detection."""

from __future__ import annotations

import json
import os
import re
import shutil
import tomllib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from .cli import AicoError
from .frontmatter import dump_frontmatter, read_frontmatter
from .fs import UnreadableFileError, check_utf8_lf, read_text_utf8, write_text_atomic
from .manifest import ALLOWED_TOOLS, OPTIONAL_SKILLS, WORKER_LEVELS, AicoContext, resolve_optional_skills
from .markdown_links import FENCE_RE, HEADING_RE
from .markers import (
    append_managed_block_preserve_eol,
    find_forbidden_marker_lines,
    remove_managed_block_preserve_eol,
    remove_override_block,
    replace_managed_block_preserve_eol,
    split_lines_strict,
    trim_override_body,
    upsert_override_block,
    validate_markers,
)

CLAUDE_MD_INNER = "@AGENTS.md"
CLAUDE_MD_BEGIN = "<!-- AICO:BEGIN -->"
CLAUDE_MD_END = "<!-- AICO:END -->"
CLAUDE_MD_BLOCK = f"{CLAUDE_MD_BEGIN}\n{CLAUDE_MD_INNER}\n{CLAUDE_MD_END}\n"
_HANDWRITTEN_AGENTS_REF_RE = re.compile(r"^[ ]{0,3}@(?:\./)?AGENTS\.md[ \t]*$")
_INDENTED_CODE_LINE_RE = re.compile(r"^(?:[ ]{4}|\t)")
FORBIDDEN_SCRIPT_EXTS = frozenset({".py", ".sh", ".bat", ".ps1"})
BYTECODE_CACHE_EXTS = frozenset({".pyc", ".pyo", ".pyd"})
ANTIGRAVITY_WORKER_TOOLS: tuple[str, ...] = (
    "read_file",
    "edit_file",
    "write_file",
    "run_command",
    "manage_task",
    "search_web",
)


@dataclass
class SyncPlan:
    writes: list[tuple[Path, str]] = field(default_factory=list)
    deletes: list[Path] = field(default_factory=list)
    delete_dirs: list[Path] = field(default_factory=list)
    cleanup_dirs: list[Path] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    # Unreadable or marker-corrupted SKILL.md of aico-* skills: (repo-relative path, problems)
    skill_md_errors: list[tuple[str, list[str]]] = field(default_factory=list)
    # Type/encoding/BOM/marker errors on CLAUDE.md (kept separate for doctor.py Cat 3/5 separation)
    claude_md_errors: list[str] = field(default_factory=list)


def _logical_rel(path: Path, base: Path) -> str:
    """Return POSIX relative path without following symlinks."""
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            return path.as_posix()


def _remove_symlink(path: Path) -> None:
    """Remove a symlink safely across POSIX and Windows (including directory symlinks)."""
    try:
        path.unlink()
    except OSError:
        if os.name == "nt" and path.is_dir():
            path.rmdir()
        else:
            raise


def _check_entry_symlink(path: Path, repo_resolved: Path, repo_root: Path) -> str | None:
    """Validate that path (or its parent chain) does not escape repo_root or form a broken symlink."""
    rel = _logical_rel(path, repo_root)
    try:
        resolved = path.resolve()
    except OSError as exc:
        return f"{rel}: シンボリックリンクまたはパスの解決に失敗しました: {exc}"
    try:
        resolved.relative_to(repo_resolved)
    except ValueError:
        return f"{rel}: リポジトリ外を参照するシンボリックリンクは許可されていません"
    if path.is_symlink() and not resolved.exists():
        return f"{rel}: リンク先が存在しない破損シンボリックリンクです"
    return None


def validate_optional_skills_root(
    opt_tpl_dir: Path,
    repo_root: Path,
    known_skills: Iterable[str] = OPTIONAL_SKILLS,
) -> tuple[bool, list[str]]:
    """Validate optional-skills root directory itself and any direct stray entries.

    Returns (can_inspect_children, errors).
    If opt_tpl_dir does not exist at all, returns (True, []) so per-skill checks report missing originals.
    """
    errors: list[str] = []
    if not opt_tpl_dir.exists() and not opt_tpl_dir.is_symlink():
        return True, errors

    repo_resolved = repo_root.resolve()
    sym_err = _check_entry_symlink(opt_tpl_dir, repo_resolved, repo_root)
    if sym_err:
        return False, [sym_err]
    if not opt_tpl_dir.is_dir():
        return False, [f"{_logical_rel(opt_tpl_dir, repo_root)}: ディレクトリではなくファイルが存在します"]

    try:
        entries = sorted(opt_tpl_dir.iterdir(), key=lambda p: p.name)
    except OSError as exc:
        return False, [f"{_logical_rel(opt_tpl_dir, repo_root)}: ディレクトリの読み込みに失敗しました: {exc}"]

    known_entry_names = {s for s in known_skills} | {f"{s}.md" for s in known_skills}
    for entry in entries:
        if entry.name == "__pycache__" and not entry.is_symlink() and entry.is_dir():
            continue
        if entry.suffix.lower() in BYTECODE_CACHE_EXTS and not entry.is_symlink() and entry.is_file():
            continue
        rel_entry = _logical_rel(entry, repo_root)
        entry_sym_err = _check_entry_symlink(entry, repo_resolved, repo_root)
        if entry_sym_err:
            if entry.name not in known_entry_names:
                errors.append(entry_sym_err)
            continue
        if entry.is_dir() and entry.name == "scripts":
            errors.append(f"{rel_entry}: 退避原本ディレクトリ配下に scripts/ ディレクトリの混入は禁止されています")
        elif entry.is_file() and entry.suffix.lower() in FORBIDDEN_SCRIPT_EXTS:
            errors.append(
                f"{rel_entry}: 退避原本配下に禁止拡張子ファイル（{entry.suffix.lower()}）が混入しています"
            )

    return True, errors


def resolve_optional_skill_original(
    opt_tpl_dir: Path,
    skill_name: str,
    repo_root: Path,
    *,
    check_encoding: bool = True,
) -> tuple[dict[str, Path], list[str]]:
    """Resolve one optional skill backup original under optional-skills/.

    Supports single-file (<name>.md) and directory (<name>/ with required SKILL.md) layouts.
    Enforces conflict detection, symlink guards, forbidden scripts/extensions, and UTF-8/LF checks.
    Returns (dict[posix_rel_path, Path], errors).
    """
    repo_resolved = repo_root.resolve()
    md_path = opt_tpl_dir / f"{skill_name}.md"
    dir_path = opt_tpl_dir / skill_name
    md_present = md_path.exists() or md_path.is_symlink()
    dir_present = dir_path.exists() or dir_path.is_symlink()
    rel_md = _logical_rel(md_path, repo_root)
    rel_dir = _logical_rel(dir_path, repo_root)

    # Pattern 1: Both <name>.md and <name>/ exist -> conflict ERROR (fail-closed)
    if md_present and dir_present:
        return {}, [
            f"オプショナルスキルの退避原本が競合しています（単一ファイルとディレクトリが両存）: {rel_md}, {rel_dir}"
        ]

    # Pattern 4a: Neither exists
    if not md_present and not dir_present:
        return {}, [f"オプショナルスキルの退避原本が存在しません: {rel_md} または {rel_dir}/"]

    # Pattern 3: Single-file layout (<name>.md)
    if md_present:
        sym_err = _check_entry_symlink(md_path, repo_resolved, repo_root)
        if sym_err:
            return {}, [sym_err]
        if not md_path.is_file():
            return {}, [f"オプショナルスキルの退避原本種別が不正です（ファイルではありません）: {rel_md}"]
        if check_encoding:
            enc_errs = check_utf8_lf(md_path)
            if enc_errs:
                return {}, [f"{rel_md}: {ee}" for ee in enc_errs]
        return {"SKILL.md": md_path}, []

    # Pattern 2: Directory layout (<name>/)
    sym_err = _check_entry_symlink(dir_path, repo_resolved, repo_root)
    if sym_err:
        return {}, [sym_err]
    if not dir_path.is_dir():
        return {}, [f"オプショナルスキルの退避原本種別が不正です（ディレクトリではありません）: {rel_dir}"]

    files_map: dict[str, Path] = {}
    errors: list[str] = []
    visited_dirs: set[Path] = {dir_path.resolve()}

    def _walk(cur_dir: Path, rel_prefix: PurePosixPath | None) -> None:
        try:
            entries = sorted(cur_dir.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            errors.append(f"{_logical_rel(cur_dir, repo_root)}: ディレクトリの読み込みに失敗しました: {exc}")
            return

        for entry in entries:
            if entry.name == "__pycache__" and not entry.is_symlink() and entry.is_dir():
                continue
            if entry.suffix.lower() in BYTECODE_CACHE_EXTS and not entry.is_symlink() and entry.is_file():
                continue

            rel_obj = PurePosixPath(entry.name) if rel_prefix is None else rel_prefix / entry.name
            rel_key = rel_obj.as_posix()
            rel_entry = _logical_rel(entry, repo_root)

            entry_sym_err = _check_entry_symlink(entry, repo_resolved, repo_root)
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
                if resolved_sub in visited_dirs:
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
                if check_encoding:
                    enc_errs = check_utf8_lf(entry)
                    if enc_errs:
                        for ee in enc_errs:
                            errors.append(f"{rel_entry}: {ee}")
                        continue
                files_map[rel_key] = entry
            else:
                errors.append(f"{rel_entry}: 不正なファイル種別です")

    _walk(dir_path, None)

    skill_md_path = dir_path / "SKILL.md"
    if not skill_md_path.exists() and not skill_md_path.is_symlink():
        errors.append(f"{rel_dir}: ディレクトリ型オプショナルスキルに SKILL.md が存在しません")
    elif skill_md_path.is_dir():
        errors.append(
            f"{_logical_rel(skill_md_path, repo_root)}: SKILL.md はディレクトリではなくファイルである必要があります"
        )
    elif not skill_md_path.is_symlink() and not skill_md_path.is_file():
        errors.append(f"{_logical_rel(skill_md_path, repo_root)}: SKILL.md が通常ファイルではありません")

    if errors:
        return {}, errors
    return files_map, []


def resolve_all_optional_skills_originals(
    opt_tpl_dir: Path,
    repo_root: Path,
    skill_names: Iterable[str] = OPTIONAL_SKILLS,
    *,
    check_encoding: bool = True,
) -> tuple[dict[str, dict[str, Path]], list[str]]:
    """Resolve and validate all optional skill originals without aborting on first error."""
    can_inspect, root_errors = validate_optional_skills_root(opt_tpl_dir, repo_root)
    if not can_inspect:
        return {}, root_errors

    resolved_map: dict[str, dict[str, Path]] = {}
    all_errors: list[str] = list(root_errors)
    for skill_name in skill_names:
        files_map, errs = resolve_optional_skill_original(
            opt_tpl_dir, skill_name, repo_root, check_encoding=check_encoding
        )
        if errs:
            all_errors.extend(errs)
        else:
            resolved_map[skill_name] = files_map
    return resolved_map, all_errors


def _file_matches_text(path: Path, expected: str) -> bool:
    """Return True iff path exists as a non-symlink UTF-8 (no BOM) file whose raw content equals expected."""
    if path.is_symlink() or not path.is_file():
        return False
    try:
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            return False
        return raw.decode("utf-8") == expected
    except (OSError, UnicodeDecodeError):
        return False


def _find_h1_lines_outside_fences(text: str) -> list[int]:
    """Return 1-based line numbers of H1 headings ('# ...') outside fenced code blocks."""
    h1_lines: list[int] = []
    fence_char: str | None = None
    fence_len = 0
    for idx, (line, _) in enumerate(split_lines_strict(text)):
        m_fence = FENCE_RE.match(line)
        if fence_char is None:
            if m_fence:
                fence_char = m_fence.group(1)[0]
                fence_len = len(m_fence.group(1))
                continue
        else:
            if (
                m_fence
                and m_fence.group(1)[0] == fence_char
                and len(m_fence.group(1)) >= fence_len
                and m_fence.group(2).strip() == ""
            ):
                fence_char = None
                fence_len = 0
            continue
        m_head = HEADING_RE.match(line)
        if m_head and len(m_head.group(1)) == 1 and m_head.group(3).strip():
            h1_lines.append(idx + 1)
    return h1_lines


def _strip_html_comments_in_line(line: str, in_comment: bool) -> tuple[str, bool]:
    """Strip HTML comments (<!-- ... -->) across a line, carrying multi-line state."""
    out: list[str] = []
    pos = 0
    n = len(line)
    while pos < n:
        if in_comment:
            end = line.find("-->", pos)
            if end == -1:
                return "".join(out), True
            pos = end + 3
            in_comment = False
        else:
            start = line.find("<!--", pos)
            if start == -1:
                out.append(line[pos:])
                break
            out.append(line[pos:start])
            pos = start + 4
            in_comment = True
    return "".join(out), in_comment


def _has_handwritten_agents_ref(text: str) -> bool:
    """Detect standalone handwritten '@AGENTS.md' / '@./AGENTS.md' outside fences, indented code, and HTML comments."""
    fence_char: str | None = None
    fence_len = 0
    in_comment = False
    for body, _ in split_lines_strict(text):
        if fence_char is not None:
            m_fence = FENCE_RE.match(body)
            if (
                m_fence
                and m_fence.group(1)[0] == fence_char
                and len(m_fence.group(1)) >= fence_len
                and m_fence.group(2).strip() == ""
            ):
                fence_char = None
                fence_len = 0
            continue

        if not in_comment:
            m_fence = FENCE_RE.match(body)
            if m_fence:
                fence_char = m_fence.group(1)[0]
                fence_len = len(m_fence.group(1))
                continue
            if _INDENTED_CODE_LINE_RE.match(body):
                continue

        cleaned, in_comment = _strip_html_comments_in_line(body, in_comment)
        if _HANDWRITTEN_AGENTS_REF_RE.match(cleaned):
            return True
    return False


def _format_claude_md_error_with_remediation(error: str) -> str:
    if "シンボリックリンク" in error:
        return f"{error} -> CLAUDE.md のシンボリックリンクを解除し、通常ファイルへ置き換えるか削除してから再実行してください"
    if "ディレクトリ" in error or "通常ファイル" in error:
        return f"{error} -> CLAUDE.md の非ファイルを退避・削除してから再実行してください"
    if "BOM" in error or "UTF-8" in error or "読み込めません" in error:
        return f"{error} -> CLAUDE.md を UTF-8（BOM なし）で保存し直すか削除してから再実行してください"
    return f"{error} -> CLAUDE.md の AICO:BEGIN / AICO:END マーカーを修復するか、不要であればマーカー行を除去してから再実行してください"


def _toml_escape_basic(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _toml_multiline(value: str) -> str:
    # Escape triple double-quotes safely inside TOML multiline basic string
    norm = value.replace("\r\n", "\n").replace("\r", "\n")
    escaped = norm.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return f'"""\n{escaped}"""'


def _render_markdown_worker(
    name: str,
    description: str,
    body: str,
    model: str,
    effort: str,
    *,
    effort_key: str | None = "effort",
    extra_fields: dict[str, Any] | None = None,
) -> str:
    fm: dict[str, Any] = {"name": name, "description": description}
    if model.strip():
        fm["model"] = model.strip()
    if effort_key and effort.strip():
        fm[effort_key] = effort.strip()
    key_order = ["name", "description", "model"]
    if effort_key:
        key_order.append(effort_key)
    if extra_fields:
        for k, v in extra_fields.items():
            fm[k] = v
            if k not in key_order:
                key_order.append(k)
    return dump_frontmatter(fm, body, key_order=key_order)


def _render_codex_worker_toml(
    name: str,
    description: str,
    body: str,
    model: str,
    effort: str,
) -> str:
    lines = [
        f"name = {_toml_escape_basic(name)}",
        f"description = {_toml_escape_basic(description)}",
    ]
    if model.strip():
        lines.append(f"model = {_toml_escape_basic(model.strip())}")
    if effort.strip():
        lines.append(f"model_reasoning_effort = {_toml_escape_basic(effort.strip())}")
    lines.append(f"developer_instructions = {_toml_multiline(body.strip() + chr(10))}")
    rendered = "\n".join(lines) + "\n"
    try:
        tomllib.loads(rendered)
    except tomllib.TOMLDecodeError as exc:
        raise AicoError(f"Codex ワーカー TOML の生成検証に失敗しました ({name}): {exc}") from exc
    return rendered


def _worker_target_path(repo_root: Path, tool: str, level: str) -> Path:
    if tool == "claude":
        return repo_root / ".claude" / "agents" / f"worker-{level}.md"
    if tool == "codex":
        return repo_root / ".codex" / "agents" / f"worker-{level}.toml"
    if tool == "antigravity":
        return repo_root / ".agents" / "agents" / f"worker-{level}.md"
    if tool == "copilot":
        return repo_root / ".github" / "agents" / f"worker-{level}.agent.md"
    raise AicoError(f"未対応のツールです: {tool}")


def _load_skill_overlays(
    repo: Path,
    mgmt: Path,
    valid_target_skills: set[str],
    disabled_optional_skills: set[str],
) -> tuple[dict[str, str], set[str], list[str], list[str]]:
    """Load and validate project-specific skill overlays from <management_root>/custom/skills/.

    Returns (overlays_by_skill, errored_skill_names, errors, warnings).
    """
    overlays: dict[str, str] = {}
    errored_skills: set[str] = set()
    errors: list[str] = []
    warnings: list[str] = []

    custom_dir = mgmt / "custom"
    custom_skills_dir = custom_dir / "skills"
    repo_resolved = repo.resolve()
    rel_custom_dir = _logical_rel(custom_dir, repo)
    rel_dir = _logical_rel(custom_skills_dir, repo)

    if custom_dir.is_symlink():
        resolved_custom = custom_dir.resolve()
        try:
            resolved_custom.relative_to(repo_resolved)
        except ValueError:
            errors.append(f"{rel_custom_dir}: リポジトリ外を参照するシンボリックリンクは許可されていません")
            return overlays, set(valid_target_skills), errors, warnings
        if not resolved_custom.exists():
            errors.append(f"{rel_custom_dir}: リンク先が存在しない破損シンボリックリンクです")
            return overlays, set(valid_target_skills), errors, warnings

    if not custom_skills_dir.is_symlink() and not custom_skills_dir.exists():
        return overlays, errored_skills, errors, warnings

    resolved_dir = custom_skills_dir.resolve()
    try:
        resolved_dir.relative_to(repo_resolved)
    except ValueError:
        errors.append(f"{rel_dir}: リポジトリ外を参照するシンボリックリンクは許可されていません")
        return overlays, set(valid_target_skills), errors, warnings
    if custom_skills_dir.is_symlink() and not resolved_dir.exists():
        errors.append(f"{rel_dir}: リンク先が存在しない破損シンボリックリンクです")
        return overlays, set(valid_target_skills), errors, warnings

    if not custom_skills_dir.is_dir():
        errors.append(f"{rel_dir}: ディレクトリではなくファイルが存在します")
        return overlays, set(valid_target_skills), errors, warnings

    for entry in sorted(custom_skills_dir.iterdir(), key=lambda p: p.name):
        rel_entry = _logical_rel(entry, repo)

        if entry.name == ".gitkeep" and not entry.is_symlink() and entry.is_file():
            continue

        resolved = entry.resolve()
        try:
            resolved.relative_to(repo_resolved)
        except ValueError:
            errors.append(f"{rel_entry}: リポジトリ外を参照するシンボリックリンクは許可されていません")
            if entry.suffix == ".md":
                errored_skills.add(entry.stem)
            continue
        if entry.is_symlink() and not resolved.exists():
            errors.append(f"{rel_entry}: リンク先が存在しない破損シンボリックリンクです")
            if entry.suffix == ".md":
                errored_skills.add(entry.stem)
            continue

        if entry.is_dir():
            warnings.append(
                f"{rel_entry}: custom/skills/ 直下のサブディレクトリはオーバーレイ対象外です（<skill-name>.md 形式で直下へ配置してください）"
            )
            continue

        if entry.suffix != ".md":
            warnings.append(f"{rel_entry}: .md 以外のファイルはオーバーレイ対象外です")
            continue

        skill_name = entry.stem

        # Input guards apply to all custom/skills/*.md BEFORE target skill validation
        enc_errs = check_utf8_lf(entry)
        if enc_errs:
            for ee in enc_errs:
                errors.append(f"{rel_entry}: {ee}")
            errored_skills.add(skill_name)
            continue

        text = read_text_utf8(entry)
        forbidden_lines = find_forbidden_marker_lines(text)
        if forbidden_lines:
            line_refs = ", ".join(f"L{n}" for n in forbidden_lines)
            errors.append(
                f"{rel_entry}: オーバーレイ本文に禁止マーカー行（<!-- AICO:）が含まれています ({line_refs})"
            )
            errored_skills.add(skill_name)
            continue

        # Target skill checks (WARN + skip)
        if skill_name in disabled_optional_skills:
            warnings.append(
                f"{rel_entry}: optional_skills で無効化されているスキル '{skill_name}' 向けのオーバーレイのためスキップしました"
            )
            continue

        if skill_name not in valid_target_skills:
            if not skill_name.startswith("aico-"):
                warnings.append(
                    f"{rel_entry}: 非 aico-* スキル '{skill_name}' 向けのオーバーレイは対象外のためスキップしました"
                )
            else:
                warnings.append(
                    f"{rel_entry}: 存在しないまたは廃止済みのスキル '{skill_name}' 向けのオーバーレイのためスキップしました"
                )
            continue

        # Empty or whitespace-only overlay -> treat as removal + WARN
        trimmed = trim_override_body(text)
        if not trimmed:
            warnings.append(
                f"{rel_entry}: オーバーレイ本文が空または空白のみのため除去扱いとしました"
            )
            continue

        # H1 heading outside code fences -> WARN (still injected)
        h1_lines = _find_h1_lines_outside_fences(text)
        if h1_lines:
            line_refs = ", ".join(f"L{n}" for n in h1_lines)
            warnings.append(
                f"{rel_entry}: オーバーレイ本文にコードフェンス外の H1 見出し（# ）が含まれています ({line_refs})。H2（## ）以下を使用してください"
            )

        overlays[skill_name] = text

    return overlays, errored_skills, errors, warnings


def _add_delete(plan: SyncPlan, path: Path, seen_deletes: set[Path]) -> None:
    if path not in seen_deletes:
        seen_deletes.add(path)
        plan.deletes.append(path)


def _add_delete_dir(plan: SyncPlan, path: Path, seen_delete_dirs: set[Path]) -> None:
    if path not in seen_delete_dirs:
        seen_delete_dirs.add(path)
        plan.delete_dirs.append(path)


def _has_any_file_or_symlink(directory: Path) -> bool:
    """Return True if directory contains any file or symlink anywhere in its subtree."""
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


def _collect_files_and_symlinks(root_dir: Path) -> list[Path]:
    """Collect all files and symlinks under root_dir without descending into symlinked directories."""
    collected: list[Path] = []

    def _walk(cur_dir: Path) -> None:
        try:
            entries = sorted(cur_dir.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink() or entry.is_file():
                collected.append(entry)
            elif entry.is_dir():
                _walk(entry)

    _walk(root_dir)
    return collected


def _collect_unexpected_empty_dirs(
    base_dir: Path,
    expected_rel_dirs: set[str],
    plan: SyncPlan,
    *,
    seen_delete_dirs: set[Path],
    skip_top_names: set[str] | None = None,
    rel_prefix: str = "",
) -> None:
    """Detect directories outside expected_rel_dirs that contain no files or symlinks."""
    if not base_dir.is_dir() or base_dir.is_symlink():
        return

    def _walk(cur_dir: Path, cur_rel_prefix: str) -> None:
        try:
            entries = sorted(cur_dir.iterdir(), key=lambda p: p.name)
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink() or not entry.is_dir():
                continue
            if cur_rel_prefix == "" and skip_top_names and entry.name in skip_top_names:
                continue
            rel = entry.name if not cur_rel_prefix else f"{cur_rel_prefix}/{entry.name}"
            if rel not in expected_rel_dirs and not _has_any_file_or_symlink(entry):
                _add_delete_dir(plan, entry, seen_delete_dirs)
                continue
            _walk(entry, rel)

    _walk(base_dir, rel_prefix)


def _expected_dirs_for_rel_paths(rel_paths: Iterable[str]) -> set[str]:
    dirs: set[str] = set()
    for rel in rel_paths:
        parent = PurePosixPath(rel).parent
        while parent != PurePosixPath("."):
            dirs.add(parent.as_posix())
            parent = parent.parent
    return dirs


def _mark_ancestor_conflicts(
    root_dir: Path,
    rel_path: str,
    plan: SyncPlan,
    seen_deletes: set[Path],
    *,
    include_root: bool = False,
) -> bool:
    """Check intermediate path segments from root_dir down to parent of rel_path for file/symlink blockers."""
    blocked = False
    if include_root and (root_dir.exists() or root_dir.is_symlink()):
        if root_dir.is_symlink() or not root_dir.is_dir():
            _add_delete(plan, root_dir, seen_deletes)
            blocked = True

    cur = root_dir
    for part in PurePosixPath(rel_path).parent.parts:
        cur = cur / part
        if blocked:
            break
        if cur.exists() or cur.is_symlink():
            if cur.is_symlink() or not cur.is_dir():
                _add_delete(plan, cur, seen_deletes)
                blocked = True
    return blocked


def _read_normalized_lf_text(path: Path) -> str:
    raw = path.read_bytes()
    return raw.decode("utf-8").removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def iter_skill_files(src_skills: Path) -> Iterator[Path]:
    """Yield files under .agents/skills/aico-* real directories, excluding symlinks and bytecode caches."""
    if not src_skills.is_dir() or src_skills.is_symlink():
        return

    def _walk(cur_dir: Path) -> Iterator[Path]:
        for entry in sorted(cur_dir.iterdir(), key=lambda p: p.name):
            if entry.is_symlink():
                continue
            if entry.name == "__pycache__" and entry.is_dir():
                continue
            if entry.is_dir():
                yield from _walk(entry)
            elif entry.is_file() and entry.suffix.lower() not in BYTECODE_CACHE_EXTS:
                yield entry

    for sd in sorted(src_skills.iterdir(), key=lambda p: p.name):
        if sd.is_dir() and not sd.is_symlink() and sd.name.startswith("aico-"):
            yield from _walk(sd)


def _plan_skills_and_overlays(
    repo: Path,
    mgmt: Path,
    opt_map: dict[str, bool],
    plan: SyncPlan,
    *,
    seen_deletes: set[Path],
    seen_delete_dirs: set[Path],
) -> dict[str, str | UnreadableFileError]:
    """Plan optional skill deploy/removal and overlay injection/removal in a single pass.

    Returns effective skills file map for downstream tool mirroring. An UnreadableFileError sentinel
    marks an existing unreadable file so its mirrored copy is left untouched unless removed/replaced.
    """
    src_skills = repo / ".agents" / "skills"
    opt_tpl_dir = mgmt / "templates" / "optional-skills"
    optional_set = set(OPTIONAL_SKILLS)

    effective_skills: dict[str, str | UnreadableFileError] = {}
    for p in iter_skill_files(src_skills):
        rel = _logical_rel(p, src_skills)
        try:
            effective_skills[rel] = read_text_utf8(p).removeprefix("\ufeff")
        except UnreadableFileError as exc:
            effective_skills[rel] = exc

    reported_skill_md_rels: set[str] = set()

    core_aico_skills = (
        sorted(
            p.name
            for p in src_skills.iterdir()
            if p.is_dir() and not p.is_symlink() and p.name.startswith("aico-") and p.name not in optional_set
        )
        if src_skills.is_dir() and not src_skills.is_symlink()
        else []
    )
    enabled_optional = {s for s in OPTIONAL_SKILLS if opt_map[s]}
    disabled_optional = {s for s in OPTIONAL_SKILLS if not opt_map[s]}
    valid_target_skills = set(core_aico_skills) | enabled_optional

    overlays, errored_skills, ov_errors, ov_warnings = _load_skill_overlays(
        repo, mgmt, valid_target_skills, disabled_optional
    )
    plan.errors.extend(ov_errors)
    plan.warnings.extend(ov_warnings)

    opt_originals, opt_tpl_errors = resolve_all_optional_skills_originals(
        opt_tpl_dir, repo, OPTIONAL_SKILLS, check_encoding=True
    )
    plan.errors.extend(opt_tpl_errors)

    # 1. Optional skills (1-pass: base from templates/optional-skills + overlay -> compare once)
    for skill_name in OPTIONAL_SKILLS:
        skill_dir = src_skills / skill_name
        prefix = f"{skill_name}/"
        if opt_map[skill_name]:
            dst_md = skill_dir / "SKILL.md"

            marker_corrupted = False
            if skill_dir.is_dir() and not skill_dir.is_symlink() and dst_md.is_file() and not dst_md.is_symlink():
                try:
                    existing_text = read_text_utf8(dst_md).removeprefix("\ufeff")
                except UnreadableFileError as exc:
                    plan.skill_md_errors.append((_logical_rel(dst_md, repo), [exc.reason]))
                    reported_skill_md_rels.add(f"{skill_name}/SKILL.md")
                    marker_corrupted = True
                else:
                    _, m_errs = validate_markers(existing_text)
                    if m_errs:
                        plan.skill_md_errors.append((_logical_rel(dst_md, repo), m_errs))
                        marker_corrupted = True

            if skill_name not in opt_originals or marker_corrupted or skill_name in errored_skills:
                continue

            opt_files = opt_originals[skill_name]
            loaded_contents: dict[str, str] = {}
            read_failed = False
            for rel_in_skill, tpl_path in sorted(opt_files.items()):
                try:
                    base_content = _read_normalized_lf_text(tpl_path)
                except (OSError, UnicodeDecodeError) as exc:
                    plan.errors.append(f"{_logical_rel(tpl_path, repo)}: 原本の読み込みに失敗しました: {exc}")
                    read_failed = True
                    continue
                if rel_in_skill == "SKILL.md" and skill_name in overlays:
                    loaded_contents[rel_in_skill] = upsert_override_block(base_content, overlays[skill_name])
                else:
                    loaded_contents[rel_in_skill] = base_content
            if read_failed:
                continue

            expected_rel_files = set(loaded_contents.keys())
            expected_rel_dirs = _expected_dirs_for_rel_paths(expected_rel_files)

            for rel in [k for k in list(effective_skills.keys()) if k.startswith(prefix)]:
                del effective_skills[rel]

            for rel_in_skill, expected_content in sorted(loaded_contents.items()):
                dst_path = skill_dir / rel_in_skill
                blocked = _mark_ancestor_conflicts(
                    src_skills, f"{skill_name}/{rel_in_skill}", plan, seen_deletes, include_root=True
                )
                if dst_path.is_symlink():
                    _add_delete(plan, dst_path, seen_deletes)
                if blocked or dst_path.is_symlink() or not _file_matches_text(dst_path, expected_content):
                    plan.writes.append((dst_path, expected_content))
                effective_skills[f"{skill_name}/{rel_in_skill}"] = expected_content

            if skill_dir.is_dir() and not skill_dir.is_symlink():
                for extra in _collect_files_and_symlinks(skill_dir):
                    rel_extra = _logical_rel(extra, skill_dir)
                    if rel_extra not in expected_rel_files:
                        _add_delete(plan, extra, seen_deletes)
                _collect_unexpected_empty_dirs(
                    skill_dir,
                    expected_rel_dirs,
                    plan,
                    seen_delete_dirs=seen_delete_dirs,
                )
        else:
            for rel in [k for k in list(effective_skills.keys()) if k.startswith(prefix)]:
                del effective_skills[rel]
            if skill_dir.is_symlink():
                _add_delete(plan, skill_dir, seen_deletes)
            elif skill_dir.is_dir():
                existing_entries = _collect_files_and_symlinks(skill_dir)
                if existing_entries:
                    for entry in existing_entries:
                        _add_delete(plan, entry, seen_deletes)
                    plan.cleanup_dirs.append(skill_dir)
                else:
                    _add_delete_dir(plan, skill_dir, seen_delete_dirs)
            elif skill_dir.exists():
                _add_delete(plan, skill_dir, seen_deletes)

    # 2. Core aico-* skills (strip/apply overlay in 1 pass -> compare once)
    for skill_name in core_aico_skills:
        dst_md = src_skills / skill_name / "SKILL.md"
        rel_md = f"{skill_name}/SKILL.md"
        if dst_md.is_symlink():
            plan.skill_md_errors.append(
                (_logical_rel(dst_md, repo), ["シンボリックリンクは許可されていません"])
            )
            effective_skills[rel_md] = UnreadableFileError(
                dst_md, "シンボリックリンクは許可されていません"
            )
            reported_skill_md_rels.add(rel_md)
            continue
        if not dst_md.is_file() or skill_name in errored_skills:
            continue
        try:
            existing_text = read_text_utf8(dst_md).removeprefix("\ufeff")
        except UnreadableFileError as exc:
            plan.skill_md_errors.append((_logical_rel(dst_md, repo), [exc.reason]))
            reported_skill_md_rels.add(rel_md)
            continue

        _, m_errs = validate_markers(existing_text)
        if m_errs:
            plan.skill_md_errors.append((_logical_rel(dst_md, repo), m_errs))
            continue

        if skill_name in overlays:
            expected_content = upsert_override_block(existing_text, overlays[skill_name])
        else:
            expected_content = remove_override_block(existing_text)

        if not _file_matches_text(dst_md, expected_content):
            plan.writes.append((dst_md, expected_content))
        effective_skills[rel_md] = expected_content

    # Report unreadable files remaining in final effective_skills without double-reporting
    for rel, val in sorted(effective_skills.items()):
        if not isinstance(val, UnreadableFileError) or rel in reported_skill_md_rels:
            continue
        posix_rel = PurePosixPath(rel)
        if len(posix_rel.parts) == 2 and posix_rel.name == "SKILL.md":
            plan.skill_md_errors.append((_logical_rel(val.path, repo), [val.reason]))
        else:
            plan.errors.append(f"{_logical_rel(val.path, repo)}: {val.reason}")

    return effective_skills


def _plan_skills_mirror_from_map(
    repo: Path,
    effective_skills: dict[str, str | UnreadableFileError],
    dst_dir: Path,
    plan: SyncPlan,
    *,
    seen_deletes: set[Path],
    seen_delete_dirs: set[Path],
    disabled_optional_skills: set[str],
) -> None:
    if dst_dir.is_symlink() or (dst_dir.exists() and not dst_dir.is_dir()):
        plan.errors.append(
            f"{_logical_rel(dst_dir, repo)}: 同期先ルートが通常ディレクトリではありません（シンボリックリンクまたはファイル）"
        )
        return

    expected_rel_dirs = _expected_dirs_for_rel_paths(effective_skills.keys())

    for rel, content in sorted(effective_skills.items()):
        if isinstance(content, UnreadableFileError):
            continue
        dst_file = dst_dir / rel
        blocked = _mark_ancestor_conflicts(dst_dir, rel, plan, seen_deletes)
        if dst_file.is_symlink():
            _add_delete(plan, dst_file, seen_deletes)
        if blocked or dst_file.is_symlink() or not _file_matches_text(dst_file, content):
            plan.writes.append((dst_file, content))

    if dst_dir.is_dir() and not dst_dir.is_symlink():
        for entry in sorted(dst_dir.iterdir(), key=lambda p: p.name):
            if not entry.name.startswith("aico-"):
                continue
            if entry.is_symlink() or not entry.is_dir():
                rel = _logical_rel(entry, dst_dir)
                if rel not in effective_skills:
                    _add_delete(plan, entry, seen_deletes)
                continue
            for p in _collect_files_and_symlinks(entry):
                rel = _logical_rel(p, dst_dir)
                if rel not in effective_skills:
                    _add_delete(plan, p, seen_deletes)
            if entry.name in disabled_optional_skills:
                continue
            if entry.name not in expected_rel_dirs and not _has_any_file_or_symlink(entry):
                _add_delete_dir(plan, entry, seen_delete_dirs)
            else:
                _collect_unexpected_empty_dirs(
                    entry,
                    expected_rel_dirs,
                    plan,
                    seen_delete_dirs=seen_delete_dirs,
                    rel_prefix=entry.name,
                )


def _plan_remove_aico_skills(
    dst_dir: Path,
    plan: SyncPlan,
    *,
    seen_deletes: set[Path],
    seen_delete_dirs: set[Path],
) -> None:
    if dst_dir.is_symlink() or not dst_dir.is_dir():
        return
    for entry in sorted(dst_dir.iterdir(), key=lambda p: p.name):
        if not entry.name.startswith("aico-"):
            continue
        if entry.is_symlink() or not entry.is_dir():
            _add_delete(plan, entry, seen_deletes)
        else:
            existing_entries = _collect_files_and_symlinks(entry)
            if existing_entries:
                for p in existing_entries:
                    _add_delete(plan, p, seen_deletes)
                plan.cleanup_dirs.append(entry)
            else:
                _add_delete_dir(plan, entry, seen_delete_dirs)


def plan_sync(ctx: AicoContext, *, only: str = "all", collect_errors: bool = False) -> SyncPlan:
    """Compute exact file writes and deletes required to sync all tools."""
    plan = SyncPlan()
    repo = ctx.repo_root
    mgmt = ctx.management_root
    enabled = set(ctx.manifest.get("tools", []))
    worker_models = ctx.manifest.get("worker_models", {})
    seen_deletes: set[Path] = set()
    seen_delete_dirs: set[Path] = set()

    # 1. Optional skills deployment/removal, overlay injection/removal, & skills mirroring
    if only in ("all", "skills"):
        try:
            opt_map = resolve_optional_skills(ctx.manifest, strict=True)
        except AicoError as exc:
            if not collect_errors:
                raise
            plan.errors.append(str(exc))
            opt_map = resolve_optional_skills(ctx.manifest, strict=False)

        disabled_optional = {s for s in OPTIONAL_SKILLS if not opt_map[s]}
        effective_skills = _plan_skills_and_overlays(
            repo,
            mgmt,
            opt_map,
            plan,
            seen_deletes=seen_deletes,
            seen_delete_dirs=seen_delete_dirs,
        )
        for tool, dst in (
            ("claude", repo / ".claude" / "skills"),
            ("copilot", repo / ".github" / "skills"),
        ):
            if tool in enabled:
                _plan_skills_mirror_from_map(
                    repo,
                    effective_skills,
                    dst,
                    plan,
                    seen_deletes=seen_deletes,
                    seen_delete_dirs=seen_delete_dirs,
                    disabled_optional_skills=disabled_optional,
                )
                if dst.is_dir() and not dst.is_symlink():
                    for skill_name in OPTIONAL_SKILLS:
                        if not opt_map[skill_name]:
                            dst_skill_dir = dst / skill_name
                            if dst_skill_dir.is_dir() and not dst_skill_dir.is_symlink():
                                if _has_any_file_or_symlink(dst_skill_dir):
                                    plan.cleanup_dirs.append(dst_skill_dir)
                                else:
                                    _add_delete_dir(plan, dst_skill_dir, seen_delete_dirs)
            else:
                _plan_remove_aico_skills(
                    dst,
                    plan,
                    seen_deletes=seen_deletes,
                    seen_delete_dirs=seen_delete_dirs,
                )

    # 2. Workers generation & cleanup
    if only in ("all", "workers"):
        tpl_dir = mgmt / "templates" / "workers"
        worker_templates: dict[str, tuple[str, str, str]] = {}
        for level in WORKER_LEVELS:
            tpl_path = tpl_dir / f"worker-{level}.md"
            if not tpl_path.is_file():
                msg = f"ワーカーテンプレートが見つかりません: {tpl_path}"
                if not collect_errors:
                    raise AicoError(msg)
                plan.errors.append(msg)
                continue
            try:
                fm, body = read_frontmatter(tpl_path)
            except UnreadableFileError as exc:
                msg = f"{_logical_rel(tpl_path, repo)}: {exc.reason}"
                if not collect_errors:
                    raise AicoError(msg) from exc
                plan.errors.append(msg)
                continue
            name = str(fm.get("name") or f"worker-{level}")
            desc = str(fm.get("description") or "")
            worker_templates[level] = (name, desc, body)

        for tool in ALLOWED_TOOLS:
            for level in WORKER_LEVELS:
                target = _worker_target_path(repo, tool, level)
                if tool in enabled:
                    if level not in worker_templates:
                        continue
                    name, desc, body = worker_templates[level]
                    cfg = (worker_models.get(tool) or {}).get(level) or {}
                    model = str(cfg.get("model", ""))
                    effort = str(cfg.get("effort", ""))
                    try:
                        if tool == "codex":
                            rendered = _render_codex_worker_toml(name, desc, body, model, effort)
                        elif tool == "antigravity":
                            rendered = _render_markdown_worker(
                                name,
                                desc,
                                body,
                                model,
                                effort,
                                effort_key=None,
                                extra_fields={
                                    "subagent": True,
                                    "mainAgent": False,
                                    "tools": list(ANTIGRAVITY_WORKER_TOOLS),
                                },
                            )
                        elif tool == "copilot":
                            rendered = _render_markdown_worker(name, desc, body, model, effort, effort_key="reasoning-effort")
                        else:
                            rendered = _render_markdown_worker(name, desc, body, model, effort, effort_key="effort")
                    except AicoError as exc:
                        if not collect_errors:
                            raise
                        plan.errors.append(str(exc))
                        continue
                    if not _file_matches_text(target, rendered):
                        plan.writes.append((target, rendered))
                else:
                    if target.is_file() or target.is_symlink():
                        _add_delete(plan, target, seen_deletes)

    # 3. Context file (CLAUDE.md)
    if only in ("all", "context"):
        claude_md = repo / "CLAUDE.md"
        if claude_md.is_symlink():
            reason = "シンボリックリンクは許可されていません（通常ファイルである必要があります）"
            if "claude" in enabled:
                plan.claude_md_errors.append(f"CLAUDE.md: {reason}")
            else:
                plan.warnings.append(f"CLAUDE.md を削除せず保護しました（{reason}）")
        elif claude_md.exists() and not claude_md.is_file():
            reason = (
                "ファイルではなくディレクトリが存在します"
                if claude_md.is_dir()
                else "通常ファイルではありません"
            )
            if "claude" in enabled:
                plan.claude_md_errors.append(f"CLAUDE.md: {reason}")
            else:
                plan.warnings.append(f"CLAUDE.md を削除せず保護しました（{reason}）")
        elif claude_md.is_file():
            try:
                claude_text = read_text_utf8(claude_md, reject_bom=True, preserve_eol=True)
            except UnreadableFileError as exc:
                if "claude" in enabled:
                    plan.claude_md_errors.append(f"CLAUDE.md: {exc.reason}")
                else:
                    plan.warnings.append(f"CLAUDE.md を削除せず保護しました（{exc.reason}）")
            else:
                m_blocks, m_errs = validate_markers(claude_text, check_override_trailing=False)
                if m_errs:
                    for me in m_errs:
                        plan.claude_md_errors.append(f"CLAUDE.md: {me}")
                else:
                    has_managed = any(b.kind == "managed" for b in m_blocks)
                    if "claude" in enabled:
                        if has_managed:
                            expected = replace_managed_block_preserve_eol(claude_text, CLAUDE_MD_INNER)
                            if expected != claude_text:
                                plan.writes.append((claude_md, expected))
                        elif claude_text.strip() == CLAUDE_MD_INNER:
                            if claude_text != CLAUDE_MD_BLOCK:
                                plan.writes.append((claude_md, CLAUDE_MD_BLOCK))
                        elif _has_handwritten_agents_ref(claude_text):
                            plan.notices.append(
                                "CLAUDE.md に手書きの @AGENTS.md 参照が既にあるため、AIco 管理マーカーの自動追記をスキップしました"
                            )
                        else:
                            expected = append_managed_block_preserve_eol(claude_text, CLAUDE_MD_INNER)
                            if expected != claude_text:
                                plan.writes.append((claude_md, expected))
                    else:
                        if has_managed:
                            removed = remove_managed_block_preserve_eol(claude_text)
                            if removed is None:
                                _add_delete(plan, claude_md, seen_deletes)
                            elif removed != claude_text:
                                plan.writes.append((claude_md, removed))
                        elif claude_text.strip() == CLAUDE_MD_INNER:
                            _add_delete(plan, claude_md, seen_deletes)
        else:
            if "claude" in enabled:
                plan.writes.append((claude_md, CLAUDE_MD_BLOCK))

    if not collect_errors and (plan.errors or plan.skill_md_errors or plan.claude_md_errors):
        all_errs = list(plan.errors)
        for rel_path, md_errs in plan.skill_md_errors:
            all_errs.append(f"{rel_path}: " + "; ".join(md_errs))
        for ce in plan.claude_md_errors:
            all_errs.append(_format_claude_md_error_with_remediation(ce))
        raise AicoError("\n".join(all_errs))

    return plan


def _cleanup_empty_dirs(paths: list[Path], stop_roots: set[Path]) -> None:
    dirs: set[Path] = {p.parent for p in paths}
    for d in sorted(dirs, key=lambda x: len(x.parts), reverse=True):
        cur = d
        while cur not in stop_roots and not cur.is_symlink() and cur.exists() and cur.is_dir():
            try:
                next(cur.iterdir())
                break
            except StopIteration:
                try:
                    cur.rmdir()
                except OSError:
                    break
                cur = cur.parent


def _cleanup_empty_subtrees(roots: list[Path], stop_roots: set[Path]) -> None:
    for root_dir in roots:
        if root_dir.is_symlink() or not root_dir.exists() or not root_dir.is_dir():
            continue
        subdirs = sorted(
            (p for p in root_dir.rglob("*") if p.is_dir() and not p.is_symlink()),
            key=lambda x: len(x.parts),
            reverse=True,
        )
        for d in subdirs:
            try:
                d.rmdir()
            except OSError:
                pass
        cur = root_dir
        while cur not in stop_roots and not cur.is_symlink() and cur.exists() and cur.is_dir():
            try:
                cur.rmdir()
            except OSError:
                break
            cur = cur.parent


def apply_sync(
    ctx: AicoContext,
    *,
    only: str = "all",
    dry_run: bool = False,
    plan: SyncPlan | None = None,
) -> tuple[list[str], list[str], list[str]]:
    """Apply agent synchronization. Returns (changed_files, deleted_files, warnings)."""
    if plan is None:
        plan = plan_sync(ctx, only=only)
    changed: list[str] = []
    deleted: list[str] = []
    stop_roots = {ctx.repo_root, ctx.repo_root.resolve()}

    # 1. Remove obsolete files, symlinks, and blocking file/dir conflicts BEFORE writes
    deleted_paths: list[Path] = []
    for path in plan.deletes:
        if path.is_symlink():
            if not dry_run:
                _remove_symlink(path)
            deleted_paths.append(path)
            deleted.append(_logical_rel(path, ctx.repo_root))
        elif path.exists():
            if not dry_run:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            deleted_paths.append(path)
            deleted.append(_logical_rel(path, ctx.repo_root))

    deleted_dir_paths: list[Path] = []
    for d in plan.delete_dirs:
        if d.is_symlink():
            if not dry_run:
                _remove_symlink(d)
            deleted_dir_paths.append(d)
            deleted.append(_logical_rel(d, ctx.repo_root))
        elif d.is_dir():
            if not dry_run:
                shutil.rmtree(d)
            deleted_dir_paths.append(d)
            deleted.append(_logical_rel(d, ctx.repo_root))

    if not dry_run and (deleted_paths or deleted_dir_paths):
        _cleanup_empty_dirs(deleted_paths + deleted_dir_paths, stop_roots=stop_roots)

    if not dry_run and plan.cleanup_dirs:
        _cleanup_empty_subtrees(plan.cleanup_dirs, stop_roots=stop_roots)

    # 2. Apply writes after removals/cleanup to prevent file<->directory collisions
    claude_md_path = ctx.repo_root / "CLAUDE.md"
    for path, content in plan.writes:
        if not dry_run:
            if path.is_symlink():
                _remove_symlink(path)
            elif path.is_dir():
                shutil.rmtree(path)
        if write_text_atomic(path, content, dry_run=dry_run, preserve_eol=(path == claude_md_path)):
            changed.append(_logical_rel(path, ctx.repo_root))

    return changed, deleted, plan.warnings


def _plan_to_drifts(ctx: AicoContext, plan: SyncPlan) -> list[str]:
    drifts: list[str] = []
    for path, _ in plan.writes:
        drifts.append(f"要作成／更新: {_logical_rel(path, ctx.repo_root)}")
    for path in plan.deletes:
        drifts.append(f"要削除: {_logical_rel(path, ctx.repo_root)}")
    for d in plan.delete_dirs:
        drifts.append(f"要削除: {_logical_rel(d, ctx.repo_root)}")
    return drifts


def check_sync_drift(ctx: AicoContext, *, only: str = "all") -> tuple[list[str], list[str]]:
    """Check synchronization drift without modifying files (fail-closed). Returns (drift_items, warnings)."""
    plan = plan_sync(ctx, only=only, collect_errors=False)
    return _plan_to_drifts(ctx, plan), plan.warnings


def diagnose_sync(ctx: AicoContext, *, only: str = "all") -> tuple[list[str], list[str], list[str]]:
    """Diagnose synchronization drift and overlay errors without aborting on individual failures.

    Returns (drift_items, errors, warnings).
    Unreadable SKILL.md (Category 4), AICO:OVERRIDE marker errors (Category 5),
    and CLAUDE.md missing/type/encoding/BOM/marker errors (Category 3/5)
    are excluded so doctor.py reports each cause once.
    """
    plan = plan_sync(ctx, only=only, collect_errors=True)
    claude_md = ctx.repo_root / "CLAUDE.md"
    enabled = set(ctx.manifest.get("tools", []))
    if "claude" in enabled and not claude_md.exists() and not claude_md.is_symlink():
        plan = SyncPlan(
            writes=[(p, c) for p, c in plan.writes if p != claude_md],
            deletes=plan.deletes,
            delete_dirs=plan.delete_dirs,
            cleanup_dirs=plan.cleanup_dirs,
            notices=plan.notices,
            warnings=plan.warnings,
            errors=plan.errors,
            skill_md_errors=plan.skill_md_errors,
            claude_md_errors=plan.claude_md_errors,
        )
    return _plan_to_drifts(ctx, plan), plan.errors, plan.warnings
