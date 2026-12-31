#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Read-only comprehensive diagnostics for an AIco-managed repository (all 7 categories)."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path, PurePosixPath
from typing import Any

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _lib.agents_sync import (
    BYTECODE_CACHE_EXTS,
    FORBIDDEN_SCRIPT_EXTS,
    diagnose_sync,
    resolve_all_optional_skills_originals,
)
from _lib.cli import EXIT_ERROR, EXIT_OK, AicoError, add_common_args, emit_result, run_cli, to_posix_rel
from _lib.frontmatter import read_frontmatter
from _lib.fs import BOM_ISSUE, UnreadableFileError, check_utf8_lf, read_text_utf8
from _lib.git_utils import (
    branch_exists,
    get_current_branch,
    is_git_available,
    is_inside_git_worktree,
    run_git,
)
from _lib.indexes import (
    VALID_DOCTOR_MODES,
    DoctorModeResolution,
    check_index_freshness,
    resolve_doctor_mode,
)
from _lib.manifest import (
    INTEGRATION_BRANCH_REMEDIATION,
    INTEGRATION_POLICY_REMEDIATION,
    OPTIONAL_SKILLS,
    resolve_context,
    resolve_integration_policy,
    validate_integration_branch,
    validate_integration_policy,
    validate_manifest,
    validate_pr_template_path,
)
from _lib.markdown_links import check_links_in_file, check_markdown_structure
from _lib.markers import validate_hash_managed_markers, validate_markers
from _lib.validation import (
    FOLLOWUP_KINDS,
    RecordInfo,
    classify_managed_markdown,
    collect_records,
    count_unresolved_findings,
    is_active_status,
    is_managed_markdown,
    ref_ids,
    validate_record_frontmatter,
)

H2_RE = re.compile(r"^##\s+(.*?)\s*$")
UNCHECKED_AC_RE = re.compile(r"^\s*[-*]\s+\[\s\]\s*(.*)$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")

_MISSING_REF_REMEDIATION = (
    "tools/aico init --sync-refs を実行するか、対象記録の frontmatter を修正してください"
)
_PARENT_CONFLICT_REMEDIATION = (
    "親子関係が競合しているため、対象チケットの parent / children を手動または update_frontmatter.py で"
    "整合させてください（init --sync-refs では複数親競合を自動解消しません）"
)
_ENCODING_REMEDIATION = "UTF-8（BOM なし）・LF で保存し直すか、Git の履歴から正しい内容へ戻してください"
_FRONTMATTER_REMEDIATION = (
    "ファイル先頭の '---' で囲んだ YAML frontmatter を修正してください"
    "（値は 1 行の文字列・null・文字列の配列で書く）"
)
_EXCEPT_UNREADABLE = "読み込めないファイルを除き、"


def _extract_h2_section(body: str, heading_prefix: str) -> str | None:
    """Extract lines under an H2 section matching heading_prefix (up to next H2 or EOF)."""
    lines = body.replace("\r\n", "\n").splitlines()
    in_section = False
    in_fence = False
    fence_char = ""
    fence_len = 0
    collected: list[str] = []

    for line in lines:
        fm = FENCE_RE.match(line)
        if fm:
            marker = fm.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and not line[fm.end():].strip():
                in_fence = False
            if in_section:
                collected.append(line)
            continue

        if not in_fence:
            hm = H2_RE.match(line)
            if hm:
                if in_section:
                    break
                if hm.group(1).strip().startswith(heading_prefix):
                    in_section = True
                    continue

        if in_section:
            collected.append(line)

    if not in_section:
        return None
    return "\n".join(collected)


def _logical_rel(path: Path, base: Path) -> str:
    """Return POSIX relative path without resolving symlinks on path."""
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return to_posix_rel(path, base)


def _find_unchecked_acs(body: str) -> list[str]:
    """Return unchecked checkbox lines inside ## AC（受け入れ条件） section."""
    section = _extract_h2_section(body, "AC（受け入れ条件）")
    if section is None:
        return []
    unchecked: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in section.splitlines():
        fm = FENCE_RE.match(line)
        if fm:
            marker = fm.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len and not line[fm.end():].strip():
                in_fence = False
            continue
        if not in_fence and UNCHECKED_AC_RE.match(line):
            unchecked.append(line.strip())
    return unchecked


def _has_cancelled_decision_reason(body: str) -> bool:
    """Return True if ## 採否判断（人間選別） contains substantive text beyond comments/whitespace."""
    section = _extract_h2_section(body, "採否判断（人間選別）")
    if section is None:
        return False
    stripped = re.sub(r"<!--.*?-->", "", section, flags=re.DOTALL).strip()
    return bool(stripped)


def _find_tracked_script_bytecode_caches(repo_root: Path, scripts_dir: Path) -> list[str]:
    """Return sorted POSIX paths of Git-tracked __pycache__ / *.py[cod] under scripts_dir."""
    if not is_git_available():
        return []
    rel_scripts = to_posix_rel(scripts_dir, repo_root)
    proc = run_git(["ls-files", "-z", "--", rel_scripts], cwd=repo_root, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return []
    tracked: list[str] = []
    for raw_path in proc.stdout.split("\0"):
        if not raw_path:
            continue
        norm = raw_path.replace("\\", "/")
        posix_p = PurePosixPath(norm)
        if "__pycache__" in posix_p.parts or posix_p.suffix.lower() in BYTECODE_CACHE_EXTS:
            tracked.append(norm)
    return sorted(set(tracked))


def _build_cache_untrack_targets(tracked_paths: list[str]) -> list[str]:
    """Collapse tracked cache files into minimal __pycache__ dir or file targets for git rm --cached."""
    targets: set[str] = set()
    for p in tracked_paths:
        parts = PurePosixPath(p).parts
        if "__pycache__" in parts:
            idx = parts.index("__pycache__")
            targets.add("/".join(parts[: idx + 1]))
        else:
            targets.add(p)
    return sorted(targets)


def _quote_path(path: str) -> str:
    return f'"{path}"' if any(ch.isspace() for ch in path) else path


def _unlink_remediation(rel_path: str, option: str) -> str:
    """Return the command that removes a reference written in a record."""
    return f"tools/aico update_frontmatter --file {_quote_path(rel_path)} {option} を実行してください"


def _read_or_skip(path: Path, skipped: list[Path]) -> str | None:
    """Read a file to check, or add it to skipped if it is not UTF-8 (Category 4 or 6 reports it)."""
    try:
        return read_text_utf8(path)
    except UnreadableFileError:
        skipped.append(path)
        return None


def _iter_aico_skill_entries(skill_dir: Path):
    """Yield all entries under an aico-* skill directory without descending into symlinked dirs."""
    for entry in sorted(skill_dir.iterdir(), key=lambda p: p.name):
        yield entry
        if entry.is_dir() and not entry.is_symlink():
            yield from _iter_aico_skill_entries(entry)


def _find_managed_symlink_dirs(management_root: Path) -> list[tuple[str, Path]]:
    """Return (category, path) pairs for symlinks at AIco-managed directory paths.

    Category is one of:
    - 'record_dir': primary-record section or container directory (affects refs and index freshness)
    - 'review_dir': review/ or review/findings/ directory (affects index freshness)
    - 'other_dir': 01.manual/, templates/, or notes/ directory
    """
    found: list[tuple[str, Path]] = []

    def _is_dir_or_non_md_symlink(p: Path) -> bool:
        return p.is_symlink() and (p.is_dir() or (not p.exists() and not p.name.endswith(".md")))

    def _walk_subdirs(
        root_dir: Path, category: str, *, exclude_names: set[str] | None = None
    ) -> None:
        if root_dir.is_symlink():
            found.append((category, root_dir))
            return
        if not root_dir.is_dir():
            return
        for entry in sorted(root_dir.iterdir(), key=lambda p: p.name):
            if exclude_names and entry.name in exclude_names:
                continue
            if _is_dir_or_non_md_symlink(entry):
                found.append((category, entry))
            elif not entry.is_symlink() and entry.is_dir():
                _walk_subdirs(entry, category)

    def _check_review_dirs(container: Path) -> None:
        rev_dir = container / "review"
        if rev_dir.is_symlink():
            found.append(("review_dir", rev_dir))
        elif rev_dir.is_dir():
            findings_dir = rev_dir / "findings"
            if findings_dir.is_symlink():
                found.append(("review_dir", findings_dir))

    _walk_subdirs(management_root / "01.manual", "other_dir")
    _walk_subdirs(management_root / "templates", "other_dir", exclude_names={"optional-skills"})

    for sec_name in ("02.discussions", "03.adr"):
        sec_dir = management_root / sec_name
        if sec_dir.is_symlink():
            found.append(("record_dir", sec_dir))
        elif sec_dir.is_dir():
            arch_dir = sec_dir / "archived"
            if arch_dir.is_symlink():
                found.append(("record_dir", arch_dir))

    tkt_root = management_root / "04.tickets"
    if tkt_root.is_symlink():
        found.append(("record_dir", tkt_root))
    elif tkt_root.is_dir():
        tkt_arch = tkt_root / "archived"
        if tkt_arch.is_symlink():
            found.append(("record_dir", tkt_arch))
        tkt_parents = [tkt_root] + ([tkt_arch] if tkt_arch.is_dir() and not tkt_arch.is_symlink() else [])
        for parent in tkt_parents:
            for entry in sorted(parent.iterdir(), key=lambda p: p.name):
                if entry.name == ".gitkeep" or (parent == tkt_root and entry.name in ("index.md", "archived")):
                    continue
                if _is_dir_or_non_md_symlink(entry):
                    found.append(("record_dir", entry))
                elif not entry.is_symlink() and entry.is_dir():
                    notes_dir = entry / "notes"
                    if notes_dir.is_symlink():
                        found.append(("other_dir", notes_dir))
                    _check_review_dirs(entry)

    rb_root = management_root / "05.runbooks"
    if rb_root.is_symlink():
        found.append(("record_dir", rb_root))
    elif rb_root.is_dir():
        rb_arch = rb_root / "archived"
        if rb_arch.is_symlink():
            found.append(("record_dir", rb_arch))
        rb_parents = [rb_root] + ([rb_arch] if rb_arch.is_dir() and not rb_arch.is_symlink() else [])
        for parent in rb_parents:
            for rb_entry in sorted(parent.iterdir(), key=lambda p: p.name):
                if rb_entry.name == ".gitkeep" or (parent == rb_root and rb_entry.name in ("index.md", "archived")):
                    continue
                if _is_dir_or_non_md_symlink(rb_entry):
                    found.append(("record_dir", rb_entry))
                elif not rb_entry.is_symlink() and rb_entry.is_dir():
                    rec_root = rb_entry / "records"
                    if rec_root.is_symlink():
                        found.append(("record_dir", rec_root))
                    elif rec_root.is_dir():
                        rec_arch = rec_root / "archived"
                        if rec_arch.is_symlink():
                            found.append(("record_dir", rec_arch))
                        rec_parents = [rec_root] + (
                            [rec_arch] if rec_arch.is_dir() and not rec_arch.is_symlink() else []
                        )
                        for r_parent in rec_parents:
                            for rec_entry in sorted(r_parent.iterdir(), key=lambda p: p.name):
                                if rec_entry.name == ".gitkeep" or (
                                    r_parent == rec_root and rec_entry.name == "archived"
                                ):
                                    continue
                                if _is_dir_or_non_md_symlink(rec_entry):
                                    found.append(("record_dir", rec_entry))
                                elif not rec_entry.is_symlink() and rec_entry.is_dir():
                                    _check_review_dirs(rec_entry)

    return found


def _extract_review_target_from_path(stale_path: str) -> str | None:
    """Return the rebuild_indexes --target ID for a review/index.md path, or None if not recognized.

    '<mgmt>/04.tickets/<ticket-id>/review/index.md' -> '<ticket-id>'
    '<mgmt>/05.runbooks/<runbook>/records/<record-id>/review/index.md' -> '<runbook>/<record-id>'
    """
    parts = PurePosixPath(stale_path.replace("\\", "/")).parts
    if parts[-2:] != ("review", "index.md"):
        return None
    if len(parts) >= 4 and parts[-4] == "04.tickets":
        return parts[-3]
    if len(parts) >= 6 and parts[-6] == "05.runbooks" and parts[-4] == "records":
        return f"{parts[-5]}/{parts[-3]}"
    return None


def _stale_index_remediation(
    stale_path: str,
    *,
    policy: str,
    mode_res: DoctorModeResolution,
    needs_branch_switch: bool,
) -> str:
    """Return the command that refreshes a stale index file in the current branch context."""
    is_review = stale_path.endswith("/review/index.md")
    review_target = _extract_review_target_from_path(stale_path) or "<対象ID>"
    rebuild_review = f"tools/aico rebuild_indexes --scope reviews --target {review_target} を実行してください"
    mode_hint = (
        "（PR / 非統合ブランチでの実行時は tools/aico doctor --mode pr を指定してください）"
        if mode_res.is_ambiguous_detached
        else ""
    )
    if policy == "pr-only":
        # rebuild_indexes refuses to run on the integration branch or a detached HEAD.
        switch = "作業ブランチまたは管理用ブランチへ切り替えてから " if needs_branch_switch else ""
        if is_review:
            return f"{switch}{rebuild_review}{mode_hint}"
        reason = "統合ブランチ上での直接実行は禁止されており、" if needs_branch_switch else ""
        return (
            f"{switch}tools/aico rebuild_indexes を実行してください"
            f"（pr-only では{reason}一覧 5 ファイルを静的案内文へ揃えます）"
        )
    if mode_res.mode == "pr":
        return rebuild_review
    return f"tools/aico rebuild_indexes を実行してください{mode_hint}"


def _originals_remediation(mgmt_rel: str) -> str:
    """Return the fix for any broken original of the optional skills (upgrade.py gives the same one)."""
    return (
        f"Git の履歴から正しい内容へ戻すか、{mgmt_rel}/templates/optional-skills/ を削除してコミットしてから "
        "tools/aico update を実行してください（配布元の内容で作り直します）"
    )


def _sync_error_remediation(error: str, mgmt_rel: str) -> str:
    if f"{mgmt_rel}/custom/skills" in error or "custom/skills/" in error or error.startswith(f"{mgmt_rel}/custom:"):
        return f"{mgmt_rel}/custom/skills/ の該当ファイル（シンボリックリンク・UTF-8/LF・禁止マーカー行）を修正してください"
    if (
        f"{mgmt_rel}/templates/optional-skills" in error
        or "templates/optional-skills" in error
        or "退避原本" in error
        or "オプショナルスキル" in error
    ):
        return _originals_remediation(mgmt_rel)
    if error.startswith(f"{mgmt_rel}/templates/workers/"):
        return "tools/aico update で復元してください"
    if error.startswith(".agents/skills/aico-"):
        return f"{_ENCODING_REMEDIATION}、または AIco 配布スキルを tools/aico update で復元してください"
    if "同期先ルートが通常ディレクトリではありません" in error:
        return "該当パスのシンボリックリンクまたはファイルを退避・削除してから tools/aico sync_agents を実行してください"
    if error.startswith("CLAUDE.md:") or error.startswith("CLAUDE.md "):
        if "シンボリックリンク" in error:
            return "CLAUDE.md のシンボリックリンクを解除し、通常ファイルへ置き換えるか削除してから tools/aico sync_agents を実行してください"
        if "ディレクトリ" in error or "通常ファイル" in error:
            return "CLAUDE.md の非ファイルを退避・削除してから tools/aico sync_agents を実行してください"
        if "BOM" in error or "UTF-8" in error or "読み込めません" in error:
            return "CLAUDE.md を UTF-8（BOM なし）で保存し直すか削除してから tools/aico sync_agents を実行してください"
        return "CLAUDE.md のマーカーまたは内容を確認し、tools/aico sync_agents を実行してください"
    return "aico-manifest.json やテンプレートを確認してください"


def _sync_warn_remediation(warning: str, mgmt_rel: str) -> str:
    if warning.startswith("CLAUDE.md "):
        if "シンボリックリンク" in warning or "ディレクトリ" in warning or "通常ファイル" in warning:
            return "CLAUDE.md のシンボリックリンクや非ファイルを解消し、通常ファイルへ置き換えるか不要であれば削除してください"
        if "BOM" in warning or "UTF-8" in warning or "読み込めません" in warning:
            return "CLAUDE.md を UTF-8（BOM なし）で保存し直すか、不要であれば削除してください"
        return "CLAUDE.md の状態を確認し、不要であれば削除してください"
    if "H1 見出し" in warning:
        return "オーバーレイ本文の見出しを H2（## ）以下へ変更し、tools/aico sync_agents を実行してください"
    if "空または空白のみ" in warning:
        return "不要な場合はファイルを削除するか本文を記述し、tools/aico sync_agents を実行してください"
    if "サブディレクトリ" in warning or ".md 以外" in warning:
        return f"{mgmt_rel}/custom/skills/ 直下の不要なディレクトリ・非 .md ファイルを整理してください"
    if "無効化されているスキル" in warning:
        return "不要なオーバーレイを削除するか、tools/aico init --enable-skills <skill> でスキルを有効化してください"
    if "非 aico-*" in warning or "存在しないまたは廃止済み" in warning:
        return f"{mgmt_rel}/custom/skills/ の対象スキル名を確認し、不要なオーバーレイを削除してください"
    return "設定および対象ファイルを確認してください"


def _add_item(
    checks: list[dict[str, Any]],
    category: str,
    level: str,
    message: str,
    remediation: str = "",
) -> None:
    checks.append(
        {
            "category": category,
            "level": level,
            "message": message,
            "remediation": remediation,
        }
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="AIco 導入環境の総合診断（7カテゴリ）を実行する")
    parser.add_argument(
        "--mode",
        choices=VALID_DOCTOR_MODES,
        default="auto",
        help="診断時のブランチ文脈判定モード（auto: 自動判別 / pr: PR・非統合ブランチ / integration: 統合ブランチ、既定: auto）",
    )
    parser.add_argument("--strict", action="store_true", help="WARN が1件以上ある場合も終了コード 1 とする")
    parser.add_argument(
        "--all-checks",
        action="store_true",
        help="--json 出力へ OK 項目を含む全検査項目配列 data.checks を含める",
    )
    add_common_args(parser, dry_run=False, root=True, allow_non_integration=False)
    args = parser.parse_args()

    ctx = resolve_context(__file__, args.root)
    checks: list[dict[str, Any]] = []

    # =========================================================================
    # Category 1: 実行環境
    # =========================================================================
    cat = "実行環境"
    if sys.version_info < (3, 11):
        _add_item(
            checks,
            cat,
            "ERROR",
            f"Python 3.11 以上が必要です（現在: {sys.version.split()[0]}）",
            "Python 3.11 以上を導入してください",
        )
    else:
        _add_item(checks, cat, "OK", f"Python {sys.version.split()[0]}")

    git_ok = is_git_available()
    if not git_ok:
        _add_item(checks, cat, "ERROR", "git コマンドが見つかりません", "Git を導入してください")
    else:
        _add_item(checks, cat, "OK", "git 利用可能")

    if shutil.which("uv") is None:
        _add_item(
            checks,
            cat,
            "WARN",
            "uv コマンドが見つかりません（Python 直接実行は可能）",
            "uv の導入を推奨します",
        )
    else:
        _add_item(checks, cat, "OK", "uv 利用可能")

    stdout_enc = (getattr(sys.stdout, "encoding", "") or "").lower()
    if "utf" not in stdout_enc:
        _add_item(
            checks,
            cat,
            "WARN",
            f"標準出力エンコーディングが UTF-8 ではありません（現在: {stdout_enc or 'unknown'}）",
            "PYTHONUTF8=1 または tools/aico 経由で実行してください",
        )

    in_git_worktree = is_inside_git_worktree(ctx.repo_root) if git_ok else False
    current_branch = get_current_branch(ctx.repo_root) if in_git_worktree else None
    mode_res = resolve_doctor_mode(
        ctx.manifest.get("integration_branch"),
        cli_mode=args.mode,
        current_branch=current_branch,
        in_git_worktree=in_git_worktree,
    )

    # None = invalid value: Category 2 reports it, and Categories 6 and 7 skip only the checks
    # whose expected result depends on the policy.
    try:
        policy: str | None = resolve_integration_policy(ctx.manifest)
    except AicoError:
        policy = None

    # =========================================================================
    # Category 2: マニフェスト・ワーカー設定
    # =========================================================================
    cat = "マニフェスト・ワーカー設定"
    cat2_issue = False
    m_errors, m_warnings = validate_manifest(ctx.manifest)
    policy_errors = validate_integration_policy(ctx.manifest["integration_policy"]) if policy is None else []
    branch_errors = validate_integration_branch(ctx.manifest.get("integration_branch"))
    for err in m_errors:
        cat2_issue = True
        if err in policy_errors:
            rem = INTEGRATION_POLICY_REMEDIATION
        elif err in branch_errors:
            rem = INTEGRATION_BRANCH_REMEDIATION
        else:
            rem = "management/aico-manifest.json を修正してください"
        _add_item(checks, cat, "ERROR", err, rem)
    for warn in m_warnings:
        cat2_issue = True
        _add_item(
            checks,
            cat,
            "WARN",
            warn,
            "tools/aico init または aico-manifest.json 編集後に tools/aico sync_agents を実行してください",
        )

    integ: str | None = None if branch_errors else ctx.manifest["integration_branch"]
    if integ is not None and is_git_available():
        if not branch_exists(ctx.repo_root, integ):
            cat2_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                f"integration_branch '{integ}' が Git リポジトリに存在しません",
                "tools/aico init --integration-branch <存在するブランチ> で設定してください",
            )

    raw_pr_tpl = ctx.manifest.get("pr_template")
    if isinstance(raw_pr_tpl, str) and raw_pr_tpl.strip():
        try:
            pr_tpl_norm = validate_pr_template_path(raw_pr_tpl)
        except Exception:
            pr_tpl_norm = ""
        if pr_tpl_norm:
            pr_dst = (ctx.repo_root / pr_tpl_norm).resolve()
            try:
                pr_dst.relative_to(ctx.repo_root.resolve())
            except ValueError:
                cat2_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"pr_template がリポジトリ外を参照しています: {pr_tpl_norm}",
                    "リポジトリ内の相対パスを aico-manifest.json の pr_template に指定してください",
                )
            else:
                if not pr_dst.is_file():
                    cat2_issue = True
                    _add_item(
                        checks,
                        cat,
                        "WARN",
                        f"pr_template で指定されたファイルが存在しません: {pr_tpl_norm}",
                        "tools/aico init --pr-template <パス> で雛形を配置するか、aico-manifest.json の pr_template を確認してください",
                    )

    mgmt_rel = to_posix_rel(ctx.management_root, ctx.repo_root)
    opt_tpl_dir = ctx.management_root / "templates" / "optional-skills"
    _, opt_tpl_errors = resolve_all_optional_skills_originals(
        opt_tpl_dir, ctx.repo_root, OPTIONAL_SKILLS, check_encoding=True
    )
    for opt_err in opt_tpl_errors:
        cat2_issue = True
        _add_item(checks, cat, "ERROR", opt_err, _originals_remediation(mgmt_rel))

    if not cat2_issue:
        _add_item(checks, cat, "OK", "aico-manifest.json・worker_models および optional_skills は妥当です")

    # =========================================================================
    # Category 3: コンテキスト・配置構造
    # =========================================================================
    cat = "コンテキスト・配置構造"
    cat3_issue = False
    agents_md = ctx.repo_root / "AGENTS.md"
    if not agents_md.is_file():
        cat3_issue = True
        _add_item(checks, cat, "ERROR", "リポジトリルートに AGENTS.md が存在しません", "AGENTS.md を配置してください")

    tools = ctx.manifest.get("tools", [])
    claude_enabled = isinstance(tools, list) and "claude" in tools
    claude_md = ctx.repo_root / "CLAUDE.md"
    claude_text: str | None = None
    if claude_md.is_symlink():
        if claude_enabled:
            cat3_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                "CLAUDE.md がシンボリックリンクです（通常ファイルである必要があります）",
                "CLAUDE.md のシンボリックリンクを解除し、通常ファイルへ置き換えるか削除してから tools/aico sync_agents を実行してください",
            )
    elif claude_md.exists() and not claude_md.is_file():
        if claude_enabled:
            cat3_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                "CLAUDE.md が通常ファイルではありません（ディレクトリ等が存在します）",
                "CLAUDE.md の非ファイルを退避・削除してから tools/aico sync_agents を実行してください",
            )
    elif claude_md.is_file():
        try:
            claude_text = read_text_utf8(claude_md, reject_bom=True, preserve_eol=True)
        except UnreadableFileError as exc:
            if claude_enabled:
                cat3_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"CLAUDE.md: {exc.reason}",
                    "CLAUDE.md を UTF-8（BOM なし）で保存し直すか削除してから tools/aico sync_agents を実行してください",
                )
    elif claude_enabled:
        cat3_issue = True
        _add_item(
            checks,
            cat,
            "ERROR",
            "tools に claude が有効ですが CLAUDE.md が存在しません",
            "tools/aico sync_agents を実行してください",
        )

    root_archived = ctx.management_root / "archived"
    if root_archived.exists():
        cat3_issue = True
        _add_item(
            checks,
            cat,
            "ERROR",
            f"管理ルート直下の archived/ 配置は禁止されています: {to_posix_rel(root_archived, ctx.repo_root)}",
            "各区分ディレクトリ配下の archived/ へ移設してください",
        )

    skills_root = ctx.repo_root / ".agents" / "skills"
    if skills_root.is_dir() and not skills_root.is_symlink():
        for sd in sorted(
            p for p in skills_root.iterdir() if p.is_dir() and not p.is_symlink() and p.name.startswith("aico-")
        ):
            for p in _iter_aico_skill_entries(sd):
                if (p.is_dir() or p.is_symlink()) and p.name == "scripts":
                    cat3_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f".agents/skills/ 配下に scripts/ ディレクトリが混入しています: {_logical_rel(p, ctx.repo_root)}",
                        "スクリプトは management/scripts/ へ一元配置してください",
                    )
                elif (p.is_file() or p.is_symlink()) and p.suffix.lower() in FORBIDDEN_SCRIPT_EXTS:
                    cat3_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f".agents/skills/ 配下にスクリプトファイルが混入しています: {_logical_rel(p, ctx.repo_root)}",
                        "スクリプトは management/scripts/ へ一元配置してください",
                    )
    tracked_caches = _find_tracked_script_bytecode_caches(ctx.repo_root, ctx.management_root / "scripts")
    if tracked_caches:
        cat3_issue = True
        rel_scripts = to_posix_rel(ctx.management_root / "scripts", ctx.repo_root)
        preview = ", ".join(tracked_caches[:3])
        if len(tracked_caches) > 3:
            preview += f" ほか {len(tracked_caches) - 3} 件"
        targets = _build_cache_untrack_targets(tracked_caches)
        target_args = " ".join(_quote_path(t) for t in targets)
        _add_item(
            checks,
            cat,
            "WARN",
            f"{rel_scripts}/ 配下の Python バイトコードキャッシュが Git で追跡されています（{len(tracked_caches)} 件: {preview}）",
            f"git rm -r --cached {target_args} を実行して追跡を解除し、変更をコミットしてください",
        )

    # Check root .gitattributes type / UTF-8 (no BOM) and wrapper line endings / Git attributes
    ga_path = ctx.repo_root / ".gitattributes"
    ga_text: str | None = None
    if ga_path.is_symlink() or (ga_path.exists() and not ga_path.is_file()):
        cat3_issue = True
        _add_item(
            checks,
            cat,
            "ERROR",
            ".gitattributes が通常ファイルではありません（シンボリックリンクまたはディレクトリ）",
            ".gitattributes を通常ファイルへ置き換え、tools/aico update を実行してください",
        )
    elif ga_path.is_file():
        try:
            raw_ga = ga_path.read_bytes()
        except OSError as exc:
            cat3_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                f".gitattributes の読み込みに失敗しました: {exc}",
                ".gitattributes のアクセス権限や破損を確認してください",
            )
        else:
            if raw_ga.startswith(b"\xef\xbb\xbf"):
                cat3_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    ".gitattributes に UTF-8 BOM が含まれています",
                    "BOM を除去して UTF-8（BOM なし）・LF で保存し、tools/aico update を実行してください",
                )
            else:
                try:
                    ga_text = raw_ga.decode("utf-8")
                except UnicodeDecodeError as exc:
                    cat3_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f".gitattributes を UTF-8 として読み込めません: {exc}",
                        "UTF-8（BOM なし）・LF へ変換してください",
                    )

    aico_wrapper = ctx.repo_root / "tools" / "aico"
    aico_bat_wrapper = ctx.repo_root / "tools" / "aico.bat"
    has_aico_file = aico_wrapper.is_file() and not aico_wrapper.is_symlink()
    has_bat_file = aico_bat_wrapper.is_file() and not aico_bat_wrapper.is_symlink()

    if has_aico_file:
        try:
            raw_aico = aico_wrapper.read_bytes()
        except OSError as exc:
            cat3_issue = True
            _add_item(checks, cat, "ERROR", f"tools/aico の読み込みに失敗しました: {exc}")
        else:
            aico_issues: list[str] = []
            if raw_aico.startswith(b"\xef\xbb\xbf"):
                aico_issues.append("UTF-8 BOM")
            if b"\r" in raw_aico:
                aico_issues.append("CR/CRLF 改行")
            if aico_issues:
                cat3_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"tools/aico に {'・'.join(aico_issues)} が混入しており、POSIX sh で起動できないおそれがあります",
                    "UTF-8（BOM なし）・LF へ変換して git add --renormalize tools/aico を実行するか、Windows cmd.exe 等では tools\\aico.bat update（POSIX sh 環境では BOM/CRLF 混入中に tools/aico 自体を起動できない場合があります）で復旧してください（Windows の core.autocrlf=true 等によるチェックアウト変換が原因の場合があります）",
                )

    if has_bat_file:
        try:
            raw_bat = aico_bat_wrapper.read_bytes()
        except OSError as exc:
            cat3_issue = True
            _add_item(checks, cat, "WARN", f"tools/aico.bat の読み込みに失敗しました: {exc}")
        else:
            bat_has_bom = raw_bat.startswith(b"\xef\xbb\xbf")
            bat_body = raw_bat[3:] if bat_has_bom else raw_bat
            bat_stripped = bat_body.replace(b"\r\n", b"")
            bat_bad_eol = b"\n" in bat_stripped or b"\r" in bat_stripped
            if bat_has_bom or bat_bad_eol:
                bat_issues: list[str] = []
                if bat_has_bom:
                    bat_issues.append("UTF-8 BOM")
                if bat_bad_eol:
                    bat_issues.append("CRLF 以外の改行")
                cat3_issue = True
                _add_item(
                    checks,
                    cat,
                    "WARN",
                    f"tools/aico.bat の文字コード・改行形式が不正です（{'・'.join(bat_issues)}）",
                    "tools/aico update を実行するか、UTF-8（BOM なし）・CRLF へ変換して git add --renormalize tools/aico.bat を実行してください",
                )

    if git_ok:
        attr_targets: list[str] = []
        if has_aico_file:
            attr_targets.append("tools/aico")
        if has_bat_file:
            attr_targets.append("tools/aico.bat")
        if attr_targets:
            attr_proc = run_git(["check-attr", "-z", "text", "eol", "--", *attr_targets], cwd=ctx.repo_root, check=False)
            if attr_proc.returncode == 0 and attr_proc.stdout:
                tokens = attr_proc.stdout.split("\0")
                file_attrs: dict[str, dict[str, str]] = {}
                i = 0
                while i + 2 < len(tokens):
                    p_tok = tokens[i].replace("\\", "/")
                    attr_tok = tokens[i + 1]
                    val_tok = tokens[i + 2]
                    file_attrs.setdefault(p_tok, {})[attr_tok] = val_tok
                    i += 3
                expected_wrappers = (
                    (has_aico_file, "tools/aico", "lf", "'/tools/aico text eol=lf'"),
                    (has_bat_file, "tools/aico.bat", "crlf", "'/tools/aico.bat text eol=crlf'"),
                )
                for is_present, rel_wrapper, want_eol, attr_rule in expected_wrappers:
                    if not is_present:
                        continue
                    attrs = file_attrs.get(rel_wrapper, {})
                    actual_text = attrs.get("text", "unspecified")
                    actual_eol = attrs.get("eol", "unspecified")
                    if actual_eol != want_eol or actual_text == "unset":
                        cat3_issue = True
                        _add_item(
                            checks,
                            cat,
                            "WARN",
                            f"{rel_wrapper} の Git eol 属性が有効な '{want_eol}' ではありません（text={actual_text}, eol={actual_eol}）",
                            f"tools/aico update でルート .gitattributes の # AICO:BEGIN〜# AICO:END を配置・更新するか、.gitattributes に {attr_rule} を設定してください（# AICO:END 以降のほか tools/.gitattributes 等のサブディレクトリ .gitattributes・.git/info/attributes・core.attributesfile で binary / -text / 他ルールにより上書きされていないかも確認してください）",
                        )

        if has_aico_file:
            eol_proc = run_git(["ls-files", "--eol", "--", "tools/aico"], cwd=ctx.repo_root, check=False)
            if eol_proc.returncode == 0 and eol_proc.stdout:
                for line in eol_proc.stdout.splitlines():
                    info, sep, rel_file = line.partition("\t")
                    if not sep or rel_file.strip().replace("\\", "/") != "tools/aico":
                        continue
                    idx_tok = info.split()[0] if info.split() else ""
                    if idx_tok in ("i/crlf", "i/mixed"):
                        cat3_issue = True
                        _add_item(
                            checks,
                            cat,
                            "WARN",
                            f"Git インデックス上の tools/aico に CRLF が含まれています（{idx_tok}）",
                            "git add --renormalize tools/aico を実行してインデックス上の改行コードを LF へ再正規化し、変更をコミットしてください",
                        )

    if not cat3_issue:
        _add_item(checks, cat, "OK", "コンテキスト・配置構造は正常です")

    # =========================================================================
    # Category 4: スキル・ワーカー同期
    # =========================================================================
    cat = "スキル・ワーカー同期"
    cat4_issue = False
    try:
        drifts, sync_errors, sync_warns = diagnose_sync(ctx, only="all")
    except AicoError as exc:
        cat4_issue = True
        _add_item(checks, cat, "ERROR", f"同期状態の確認に失敗しました: {exc}", "aico-manifest.json やテンプレートを確認してください")
    else:
        for err in sync_errors:
            cat4_issue = True
            _add_item(checks, cat, "ERROR", err, _sync_error_remediation(err, mgmt_rel))
        for d in drifts:
            cat4_issue = True
            _add_item(checks, cat, "ERROR", f"同期ドリフト: {d}", "tools/aico sync_agents を実行してください")
        for w in sync_warns:
            cat4_issue = True
            _add_item(checks, cat, "WARN", w, _sync_warn_remediation(w, mgmt_rel))

    if skills_root.is_dir() and not skills_root.is_symlink():
        for sd in sorted(
            p for p in skills_root.iterdir() if p.is_dir() and not p.is_symlink() and p.name.startswith("aico-")
        ):
            skill_md = sd / "SKILL.md"
            try:
                rel_skill = skill_md.relative_to(ctx.repo_root).as_posix()
            except ValueError:
                rel_skill = to_posix_rel(skill_md, ctx.repo_root)
            if skill_md.is_symlink():
                cat4_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"{rel_skill}: SKILL.md にシンボリックリンクは許可されていません",
                    "tools/aico update で復元してください",
                )
                continue
            if not skill_md.is_file():
                cat4_issue = True
                _add_item(checks, cat, "ERROR", f"SKILL.md が存在しません: {rel_skill}")
                continue
            enc_errs = check_utf8_lf(skill_md)
            for ee in enc_errs:
                cat4_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_skill}: {ee}", _ENCODING_REMEDIATION)
            try:
                sdata, _ = read_frontmatter(skill_md)
            except UnreadableFileError as exc:
                if exc.reason in enc_errs:
                    continue
                cat4_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_skill}: {exc.reason}", "tools/aico update で復元してください")
                continue
            if sdata.get("name") != sd.name:
                cat4_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"{rel_skill}: frontmatter の name ({sdata.get('name')!r}) がフォルダ名 ({sd.name!r}) と一致しません",
                )
            desc = sdata.get("description")
            if not isinstance(desc, str) or not desc.strip():
                cat4_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_skill}: frontmatter の description が必須です")
    if not cat4_issue:
        _add_item(checks, cat, "OK", "スキル・ワーカー同期および SKILL.md 規約は正常です")

    # =========================================================================
    # Category 5: マーカー整合
    # =========================================================================
    cat = "マーカー整合"
    cat5_issue = False
    unread_marked: list[Path] = []
    if agents_md.is_file():
        try:
            agents_text = read_text_utf8(agents_md)
        except UnreadableFileError as exc:
            cat5_issue = True
            _add_item(checks, cat, "ERROR", f"AGENTS.md: {exc.reason}", _ENCODING_REMEDIATION)
        else:
            m_blocks, m_errs = validate_markers(
                agents_text.removeprefix("\ufeff"), check_override_trailing=False
            )
            if (m_blocks, m_errs) != validate_markers(agents_text, check_override_trailing=False):
                # A BOM matters only when it hides a marker on the first line
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"AGENTS.md: {BOM_ISSUE}", _ENCODING_REMEDIATION)
            for e in m_errs:
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"AGENTS.md: {e}")
            if not any(b.kind == "managed" for b in m_blocks):
                cat5_issue = True
                _add_item(checks, cat, "ERROR", "AGENTS.md に AICO:BEGIN〜AICO:END ブロックがありません")

    if claude_text is not None:
        _, claude_m_errs = validate_markers(claude_text, check_override_trailing=False)
        for e in claude_m_errs:
            cat5_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                f"CLAUDE.md: {e}",
                "CLAUDE.md の AICO:BEGIN / AICO:END マーカーを修復するか、不要であればマーカー行を除去してから tools/aico sync_agents を実行してください",
            )

    if ga_text is not None:
        _, ga_m_errs = validate_hash_managed_markers(ga_text)
        for e in ga_m_errs:
            cat5_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                f".gitattributes: {e}",
                "ルート .gitattributes の # AICO:BEGIN / # AICO:END マーカーを修復し、tools/aico update を実行してください",
            )

    marker_expectations: list[tuple[Path, list[str]]] = [
        (ctx.management_root / "index.md", ["summary", "active-tickets"]),
        (ctx.management_root / "02.discussions" / "index.md", ["list"]),
        (ctx.management_root / "03.adr" / "index.md", ["list"]),
        (ctx.management_root / "04.tickets" / "index.md", ["list"]),
        (ctx.management_root / "05.runbooks" / "index.md", ["list"]),
    ]

    for idx_path, expected_labels in marker_expectations:
        rel_idx = to_posix_rel(idx_path, ctx.repo_root)
        if idx_path.is_symlink():
            unread_marked.append(idx_path)
            continue
        if not idx_path.is_file():
            cat5_issue = True
            _add_item(checks, cat, "ERROR", f"必須一覧ファイルが存在しません: {rel_idx}")
            continue
        text = _read_or_skip(idx_path, unread_marked)
        if text is None:
            continue
        blocks, errs = validate_markers(text)
        for e in errs:
            cat5_issue = True
            _add_item(checks, cat, "ERROR", f"{rel_idx}: {e}")
        found_labels = {b.label for b in blocks if b.kind == "auto"}
        for lbl in expected_labels:
            if lbl not in found_labels:
                cat5_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"{rel_idx}: 必須自動生成マーカー 'AICO:AUTO:BEGIN:{lbl}' がありません",
                )

    # Check ticket changed-files and review/index.md findings markers
    all_records: list[RecordInfo] = []
    unread_records: list[UnreadableFileError] = []
    record_load_failed = False
    try:
        all_records = collect_records(ctx.management_root, include_archived=True, unreadable=unread_records)
    except Exception as exc:
        record_load_failed = True
        _add_item(checks, "記録・frontmatter・状態・相互参照", "ERROR", f"記録の読み込みに失敗しました: {exc}")

    all_md_files = sorted(
        p
        for p in ctx.management_root.rglob("*.md")
        if (p.is_file() or p.is_symlink())
        and "__pycache__" not in p.parts
        and is_managed_markdown(p, ctx.management_root, include_templates=True)
    )

    # (kind, folder, record) of tickets and Runbook records. The record is None if its frontmatter
    # cannot be read (or its entry index.md is a symlink), which does not keep the other files of
    # its folder from being checked.
    record_folders: list[tuple[str, Path, RecordInfo | None]] = [
        *((rec.kind, rec.container_path, rec) for rec in all_records),
        *((classify_managed_markdown(exc.path, ctx.management_root), exc.path.parent, None) for exc in unread_records),
    ]
    record_folders = [item for item in record_folders if item[0] in ("ticket", "runbook_record")]
    seen_folders: set[tuple[str, Path]] = {(kind, folder.resolve()) for kind, folder, _ in record_folders}
    for md in all_md_files:
        if not md.is_symlink():
            continue
        kind = classify_managed_markdown(md, ctx.management_root)
        if kind in ("ticket", "runbook_record") and not md.parent.is_symlink():
            key = (kind, md.parent.resolve())
            if key not in seen_folders:
                seen_folders.add(key)
                record_folders.append((kind, md.parent, None))

    for kind, folder, _ in record_folders:
        t_idx = folder / "index.md"
        if kind == "ticket" and t_idx.is_symlink():
            unread_marked.append(t_idx)
            text = None
        else:
            text = _read_or_skip(t_idx, unread_marked) if kind == "ticket" else None
        if text is not None:
            rel_t = to_posix_rel(t_idx, ctx.repo_root)
            blocks, errs = validate_markers(text)
            for e in errs:
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_t}: {e}")
            if not any(b.kind == "auto" and b.label == "changed-files" for b in blocks):
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_t}: changed-files マーカーがありません")

        rev_dir = folder / "review"
        rev_idx = rev_dir / "index.md"
        if rev_dir.is_symlink() or rev_idx.is_symlink():
            unread_marked.append(rev_idx)
            text = None
        else:
            text = _read_or_skip(rev_idx, unread_marked) if rev_idx.is_file() else None
        if text is not None:
            rel_r = to_posix_rel(rev_idx, ctx.repo_root)
            blocks, errs = validate_markers(text)
            for e in errs:
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_r}: {e}")
            if not any(b.kind == "auto" and b.label == "findings" for b in blocks):
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_r}: findings マーカーがありません")

    if skills_root.is_dir() and not skills_root.is_symlink():
        for sd in sorted(
            p for p in skills_root.iterdir() if p.is_dir() and not p.is_symlink() and p.name.startswith("aico-")
        ):
            skill_md = sd / "SKILL.md"
            if skill_md.is_symlink() or not skill_md.is_file():
                continue
            rel_skill = to_posix_rel(skill_md, ctx.repo_root)
            text = _read_or_skip(skill_md, unread_marked)
            if text is None:
                continue
            _, sm_errs = validate_markers(text)
            for e in sm_errs:
                cat5_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"{rel_skill}: {e}",
                    "SKILL.md の AICO:OVERRIDE マーカーを修復し、tools/aico sync_agents を実行してください",
                )

    if not cat5_issue:
        _add_item(
            checks,
            cat,
            "OK",
            f"{_EXCEPT_UNREADABLE if unread_marked else ''}"
            "すべての管理マーカー・自動生成マーカー・オーバーレイマーカーは正常です",
        )

    # =========================================================================
    # Category 6: 記録・frontmatter・状態・相互参照
    # =========================================================================
    cat = "記録・frontmatter・状態・相互参照"
    cat6_issue = record_load_failed

    symlink_md_rels: set[str] = set()
    symlink_kinds: set[str] = set()
    encoding_errors: dict[str, list[str]] = {}
    for md in all_md_files:
        rel_md = _logical_rel(md, ctx.repo_root)
        if md.is_symlink():
            cat6_issue = True
            symlink_md_rels.add(rel_md)
            symlink_kinds.add(classify_managed_markdown(md, ctx.management_root))
            _add_item(
                checks,
                cat,
                "ERROR",
                f"{rel_md}: 管理対象ファイルにシンボリックリンクは許可されていません（通常ファイルである必要があります）",
                "シンボリックリンクを削除し、UTF-8（BOM なし）・LF の通常ファイルへ置き換えてください",
            )
            continue
        encoding_errors[rel_md] = check_utf8_lf(md)
        for ee in encoding_errors[rel_md]:
            cat6_issue = True
            _add_item(checks, cat, "ERROR", f"{rel_md}: {ee}", _ENCODING_REMEDIATION)

    managed_symlink_dirs = _find_managed_symlink_dirs(ctx.management_root)
    has_symlink_record_dir = any(kind == "record_dir" for kind, _ in managed_symlink_dirs)
    has_symlink_review_dir = any(kind == "review_dir" for kind, _ in managed_symlink_dirs)
    for _, sym_dir in managed_symlink_dirs:
        cat6_issue = True
        rel_dir = _logical_rel(sym_dir, ctx.repo_root)
        _add_item(
            checks,
            cat,
            "ERROR",
            f"{rel_dir}: 管理対象ディレクトリにシンボリックリンクは許可されていません（通常ディレクトリである必要があります）",
            "シンボリックリンクを削除し、通常のディレクトリへ置き換えてください",
        )

    # Validate primary records
    mgmt_resolved = ctx.management_root.resolve()
    by_id: dict[str, RecordInfo] = {}
    active_branches: dict[str, list[str]] = {}

    for rec in all_records:
        try:
            rec.path.relative_to(mgmt_resolved)
        except ValueError:
            continue
        rel_p = to_posix_rel(rec.path, ctx.repo_root)
        for e in validate_record_frontmatter(rec.kind, rec.data, rec.path):
            cat6_issue = True
            _add_item(checks, cat, "ERROR", f"{rel_p}: {e}")

        # Track IDs for cross-ref check (primary records)
        if rec.record_id:
            by_id[rec.record_id] = rec

        if rec.kind == "ticket":
            # Active branch uniqueness
            if not rec.archived and is_active_status(str(rec.data.get("status", ""))):
                br = str(rec.data.get("branch", ""))
                if br:
                    active_branches.setdefault(br, []).append(rec.record_id)

            # Ticket done unchecked AC guard
            if rec.data.get("status") == "done":
                unchecked_acs = _find_unchecked_acs(rec.body)
                if unchecked_acs:
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: status: done ですが ## AC（受け入れ条件）に未チェック項目が {len(unchecked_acs)} 件残っています",
                        "未完了の AC を確認し、達成済みなら [x] へ更新（人間受け入れ事項がある場合は根拠を添えて完了確定）してください",
                    )

    # Validate notes and findings
    unread_notes: list[UnreadableFileError] = []
    unread_findings: list[UnreadableFileError] = []
    for kind, folder, rec in record_folders:
        notes_dir = folder / "notes"
        if kind == "ticket" and notes_dir.is_dir() and not notes_dir.is_symlink():
            for np in sorted(notes_dir.glob("*.md")):
                if np.is_symlink():
                    continue
                try:
                    ndata, _ = read_frontmatter(np)
                except UnreadableFileError as exc:
                    unread_notes.append(exc)
                    continue
                rel_n = to_posix_rel(np, ctx.repo_root)
                for e in validate_record_frontmatter("ticket_note", ndata, np):
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_n}: {e}")

        open_f, inprog_f, all_f = count_unresolved_findings(
            folder, is_ticket=kind == "ticket", unreadable=unread_findings
        )
        for f in all_f:
            try:
                f.path.relative_to(mgmt_resolved)
            except ValueError:
                continue
            rel_f = to_posix_rel(f.path, ctx.repo_root)
            for e in validate_record_frontmatter(f.kind, f.data, f.path):
                cat6_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_f}: {e}")
            if f.data.get("status") == "cancelled" and not _has_cancelled_decision_reason(f.body):
                cat6_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f"{rel_f}: status: cancelled ですが ## 採否判断（人間選別）に理由が記載されていません",
                    "見送り（cancelled）とした判断理由を ## 採否判断（人間選別）へ記載してください",
                )

        # Unresolved findings left in a completed record
        if rec is not None and rec.data.get("status") == "done" and (open_f or inprog_f):
            cat6_issue = True
            ids = ", ".join(f.record_id for f in (open_f + inprog_f))
            _add_item(
                checks,
                cat,
                "ERROR",
                f"{to_posix_rel(rec.path, ctx.repo_root)}: status: done ですが未解決指摘が残っています ({ids})",
                "指摘の対応を終えて status を done にするか、見送る理由を書いて cancelled にしてください",
            )

    for exc in (*unread_records, *unread_notes, *unread_findings):
        rel_p = _logical_rel(exc.path, ctx.repo_root)
        if rel_p in symlink_md_rels:
            continue
        cat6_issue = True
        if exc.reason not in encoding_errors.get(rel_p, ()):
            _add_item(checks, cat, "ERROR", f"{rel_p}: {exc.reason}", _FRONTMATTER_REMEDIATION)

    for br, tids in active_branches.items():
        if len(tids) > 1:
            cat6_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                f"進行中（active）チケット間で branch '{br}' が重複しています: {', '.join(tids)}",
            )

    # Cross-reference existence (always) & bidirectional consistency (local-update only:
    # pr-only records references on one side by design). An unreadable or symlinked primary record
    # may be the target of any reference, or may hold its other side, so none can be judged.
    has_symlink_record = has_symlink_record_dir or bool(
        symlink_kinds & {"discussion", "adr", "ticket", "runbook", "runbook_record"}
    )
    has_symlink_finding = bool(symlink_kinds & {"review_finding_ticket", "review_finding_runbook"})
    has_symlink_index = bool(symlink_kinds & {"index", "review_index"})
    refs_skipped = record_load_failed or bool(unread_records) or has_symlink_record
    linked_records = [] if refs_skipped else all_records
    check_bidirectional = policy == "local-update"
    listed_by: dict[str, set[str]] = {}  # child ticket ID -> other tickets whose children contain it
    for rec in linked_records:
        if rec.kind == "ticket":
            for cid in ref_ids(rec.data.get("children")):
                if cid != rec.record_id:
                    listed_by.setdefault(cid, set()).add(rec.record_id)

    for rec in linked_records:
        rel_p = to_posix_rel(rec.path, ctx.repo_root)
        d = rec.data
        if rec.kind == "ticket":
            parent_id = d.get("parent")
            if isinstance(parent_id, str) and parent_id:
                target = by_id.get(parent_id)
                if parent_id == rec.record_id:
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: parent が自分自身を参照しています: {parent_id}",
                        _unlink_remediation(rel_p, "--set-null parent"),
                    )
                elif target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: parent '{parent_id}' が実在するチケットではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("children")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: parent '{parent_id}' の children に '{rec.record_id}' が含まれていません",
                        _PARENT_CONFLICT_REMEDIATION if listed_by.get(rec.record_id) else _MISSING_REF_REMEDIATION,
                    )
            for cid in ref_ids(d.get("children")):
                target = by_id.get(cid)
                if cid == rec.record_id:
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: children が自分自身を参照しています: {cid}",
                        _unlink_remediation(rel_p, f"--remove children={cid}"),
                    )
                elif target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: children '{cid}' が実在するチケットではありません")
                elif check_bidirectional and target.data.get("parent") != rec.record_id:
                    cat6_issue = True
                    has_other_parent = bool(target.data.get("parent")) or listed_by[cid] != {rec.record_id}
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: children '{cid}' の parent が '{rec.record_id}' と一致しません",
                        _PARENT_CONFLICT_REMEDIATION if has_other_parent else _MISSING_REF_REMEDIATION,
                    )
            for did in ref_ids(d.get("discussions")):
                target = by_id.get(did)
                if target is None or target.kind != "discussion":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: discussions '{did}' が実在する議事録ではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("tickets")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: 議事録 '{did}' の tickets に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )
            for aid in ref_ids(d.get("adrs")):
                target = by_id.get(aid)
                if target is None or target.kind != "adr":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: adrs '{aid}' が実在する ADR ではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("tickets")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: ADR '{aid}' の tickets に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )

        elif rec.kind == "discussion":
            for tid in ref_ids(d.get("tickets")):
                target = by_id.get(tid)
                if target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: tickets '{tid}' が実在するチケットではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("discussions")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: チケット '{tid}' の discussions に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )
            for aid in ref_ids(d.get("adrs")):
                target = by_id.get(aid)
                if target is None or target.kind != "adr":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: adrs '{aid}' が実在する ADR ではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("discussions")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: ADR '{aid}' の discussions に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )

        elif rec.kind == "adr":
            sup = d.get("superseded_by")
            if isinstance(sup, str) and sup:
                target = by_id.get(sup)
                if sup == rec.record_id:
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: superseded_by が自分自身を参照しています: {sup}",
                        _unlink_remediation(rel_p, "--set-null superseded_by"),
                    )
                elif target is None or target.kind != "adr":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: superseded_by '{sup}' が実在する ADR ではありません")
            for did in ref_ids(d.get("discussions")):
                target = by_id.get(did)
                if target is None or target.kind != "discussion":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: discussions '{did}' が実在する議事録ではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("adrs")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: 議事録 '{did}' の adrs に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )
            for tid in ref_ids(d.get("tickets")):
                target = by_id.get(tid)
                if target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: tickets '{tid}' が実在するチケットではありません")
                elif check_bidirectional and rec.record_id not in ref_ids(target.data.get("adrs")):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: チケット '{tid}' の adrs に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )

        elif rec.kind == "runbook_record":
            for fid in ref_ids(d.get("followups")):
                target = by_id.get(fid)
                if target is None:
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: followups '{fid}' が実在する記録ではありません")
                elif target.kind not in FOLLOWUP_KINDS:
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "WARN",
                        f"{rel_p}: followups '{fid}' が議事録・チケットではありません",
                        _unlink_remediation(rel_p, f"--remove followups={fid}"),
                    )

    if refs_skipped:
        _add_item(checks, cat, "OK", "相互参照検査は読み込めない記録があるためスキップしました")
    elif policy is None:
        _add_item(
            checks,
            cat,
            "OK",
            "双方向一致検査は integration_policy 不正のためスキップしました"
            if cat6_issue
            else "記録・frontmatter・3軸状態・参照実在は正常です（integration_policy 不正のため双方向一致検査をスキップ）",
        )
    elif not cat6_issue:
        _add_item(
            checks,
            cat,
            "OK",
            "すべての記録・frontmatter・3軸状態・参照実在は正常です（pr-only のため双方向一致検査は免除）"
            if policy == "pr-only"
            else "すべての記録・frontmatter・3軸状態・相互参照は正常です",
        )

    # =========================================================================
    # Category 7: 一覧鮮度・リンク・Markdown構造
    # =========================================================================
    cat = "一覧鮮度・リンク・Markdown構造"
    cat7_issue = False
    freshness_skipped = False
    review_freshness_skipped = False  # pr-only still checks the 5 shared index files
    # The lists are compared with what the records and findings say, so all of them must be readable
    index_inputs_unreadable = (
        refs_skipped
        or bool(unread_findings)
        or has_symlink_finding
        or has_symlink_index
        or has_symlink_review_dir
        or any(classify_managed_markdown(p, ctx.management_root) in ("index", "review_index") for p in unread_marked)
    )
    if policy is not None and not index_inputs_unreadable:
        if mode_res.mode == "pr" and mode_res.target_branch is None:
            freshness_skipped = policy == "local-update"
            review_freshness_skipped = policy == "pr-only"
        if not freshness_skipped:
            needs_branch_switch = current_branch is None or current_branch == integ
            try:
                stale = check_index_freshness(
                    ctx,
                    current_branch=current_branch,
                    mode=mode_res.mode,
                    target_branch=mode_res.target_branch,
                    integration_policy=policy,
                )
                for s in stale:
                    cat7_issue = True
                    _add_item(
                        checks,
                        cat,
                        "WARN",
                        f"一覧の鮮度ドリフト: {s}",
                        _stale_index_remediation(
                            s,
                            policy=policy,
                            mode_res=mode_res,
                            needs_branch_switch=needs_branch_switch,
                        ),
                    )
            except Exception as exc:
                cat7_issue = True
                _add_item(checks, cat, "ERROR", f"一覧鮮度チェックに失敗しました: {exc}")

    unread_md: list[Path] = []
    for md in all_md_files:
        # Skip templates for link/structure checks (they contain template placeholders)
        if not is_managed_markdown(md, ctx.management_root, include_templates=False):
            continue
        if md.is_symlink():
            unread_md.append(md)
            continue
        rel_md = _logical_rel(md, ctx.repo_root)
        text = _read_or_skip(md, unread_md)
        if text is None:
            continue
        for brk in check_links_in_file(md):
            cat7_issue = True
            _add_item(checks, cat, "ERROR", f"{rel_md}: {brk}", "相対リンク先を修正してください")
        for mw in check_markdown_structure(text):
            cat7_issue = True
            _add_item(checks, cat, "WARN", f"{rel_md}: {mw}", "Markdown 構造（見出し・コードブロック言語指定）を修正してください")

    if policy is None:
        skip_note = "一覧鮮度検査は integration_policy 不正のためスキップしました"
        ok_message = "相対リンク・Markdown構造は正常です（integration_policy 不正のため一覧鮮度検査をスキップ）"
    elif index_inputs_unreadable:
        skip_note = "一覧鮮度検査は読み込めないファイルがあるためスキップしました"
        ok_message = "相対リンク・Markdown構造は正常です（読み込めないファイルがあるため一覧鮮度検査をスキップ）"
    elif freshness_skipped:
        skip_note = "一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップしました"
        ok_message = "相対リンク・Markdown構造は正常です（一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップ）"
    elif review_freshness_skipped:
        skip_note = "review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップしました"
        ok_message = (
            "一覧 5 ファイル（静的案内文）・相対リンク・Markdown構造は正常です"
            "（review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップ）"
        )
    else:
        skip_note = ""
        ok_message = "一覧鮮度・相対リンク・Markdown構造は正常です"
    if not cat7_issue:
        _add_item(checks, cat, "OK", f"{_EXCEPT_UNREADABLE if unread_md else ''}{ok_message}")
    elif skip_note:
        _add_item(checks, cat, "OK", skip_note)

    # Summarize
    error_msgs = [f"[{c['category']}] {c['message']}" for c in checks if c["level"] == "ERROR"]
    warn_msgs = [f"[{c['category']}] {c['message']}" for c in checks if c["level"] == "WARN"]
    ok_count = sum(1 for c in checks if c["level"] == "OK")

    lines = [
        f"AIco Doctor 診断結果: OK={ok_count}, WARN={len(warn_msgs)}, ERROR={len(error_msgs)}",
        f"診断モード: {mode_res.mode}",
        f"統合ポリシー: {policy or 'invalid'}",
    ]
    for c in checks:
        line = f"[{c['level']}] ({c['category']}) {c['message']}"
        if c["remediation"] and c["level"] != "OK":
            line += f" -> {c['remediation']}"
        lines.append(line)

    if error_msgs:
        overall_status = "error"
        exit_code = EXIT_ERROR
    elif warn_msgs:
        overall_status = "warn"
        exit_code = EXIT_ERROR if args.strict else EXIT_OK
    else:
        overall_status = "ok"
        exit_code = EXIT_OK

    remediations: dict[str, str] = {}
    for c in checks:
        if c["level"] in ("WARN", "ERROR"):
            rem = str(c.get("remediation", "")).strip()
            if rem:
                key = f"[{c['category']}] {c['message']}"
                remediations.setdefault(key, rem)

    data: dict[str, Any] = {
        "mode": mode_res.mode,
        "integration_policy": policy or "invalid",
        "strict": args.strict,
        "summary": {"ok": ok_count, "warn": len(warn_msgs), "error": len(error_msgs)},
    }
    if remediations:
        data["remediations"] = remediations
    if args.all_checks:
        data["checks"] = checks

    return emit_result(
        as_json=args.as_json,
        pretty=args.pretty,
        status=overall_status,
        text="\n".join(lines),
        warnings=warn_msgs,
        errors=error_msgs,
        data=data,
        exit_code=exit_code,
    )


if __name__ == "__main__":
    run_cli(main)
