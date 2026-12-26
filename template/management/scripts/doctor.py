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
    CLAUDE_MD_EXPECTED,
    FORBIDDEN_SCRIPT_EXTS,
    diagnose_sync,
    resolve_all_optional_skills_originals,
)
from _lib.cli import EXIT_ERROR, EXIT_OK, AicoError, add_common_args, emit_result, run_cli, to_posix_rel
from _lib.frontmatter import parse_frontmatter
from _lib.fs import check_utf8_lf, read_text_utf8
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
    INTEGRATION_POLICY_REMEDIATION,
    OPTIONAL_SKILLS,
    resolve_context,
    resolve_integration_policy,
    validate_integration_policy,
    validate_manifest,
    validate_pr_template_path,
)
from _lib.markdown_links import check_links_in_file, check_markdown_structure
from _lib.markers import validate_hash_managed_markers, validate_markers
from _lib.validation import (
    RecordInfo,
    collect_records,
    collect_review_findings,
    count_unresolved_findings,
    is_active_status,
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


def _format_git_rm_target(path: str) -> str:
    return f'"{path}"' if any(ch.isspace() for ch in path) else path


def _is_under_logical_dir(path: Path, directory: Path) -> bool:
    """Return True if path is logically under directory WITHOUT calling resolve()."""
    try:
        path.relative_to(directory)
        return True
    except ValueError:
        return False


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


def _sync_error_remediation(error: str, mgmt_rel: str) -> str:
    if f"{mgmt_rel}/custom/skills" in error or "custom/skills/" in error or error.startswith(f"{mgmt_rel}/custom:"):
        return f"{mgmt_rel}/custom/skills/ の該当ファイル（シンボリックリンク・UTF-8/LF・禁止マーカー行）を修正してください"
    if (
        f"{mgmt_rel}/templates/optional-skills" in error
        or "templates/optional-skills" in error
        or "退避原本" in error
        or "オプショナルスキル" in error
    ):
        return "tools/aico update でテンプレートを復元するか、配布元の template/management/templates/optional-skills/ を確認してください"
    if error.startswith("CLAUDE.md "):
        return "独自内容を AGENTS.md マーカー外へ退避してから tools/aico sync_agents を実行してください"
    return "aico-manifest.json やテンプレートを確認してください"


def _sync_warn_remediation(warning: str, mgmt_rel: str) -> str:
    if warning.startswith("CLAUDE.md "):
        return "CLAUDE.md の内容を確認してください"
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
    for err in m_errors:
        cat2_issue = True
        rem = (
            INTEGRATION_POLICY_REMEDIATION
            if err in policy_errors
            else "management/aico-manifest.json を修正してください"
        )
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

    integ = str(ctx.manifest.get("integration_branch", ""))
    if integ and is_git_available():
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

    opt_tpl_dir = ctx.management_root / "templates" / "optional-skills"
    _, opt_tpl_errors = resolve_all_optional_skills_originals(
        opt_tpl_dir, ctx.repo_root, OPTIONAL_SKILLS, check_encoding=True
    )
    for opt_err in opt_tpl_errors:
        cat2_issue = True
        _add_item(
            checks,
            cat,
            "ERROR",
            opt_err,
            "tools/aico update でテンプレートを復元するか、配布元の template/management/templates/optional-skills/ を確認してください",
        )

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
    claude_md = ctx.repo_root / "CLAUDE.md"
    if isinstance(tools, list) and "claude" in tools:
        if not claude_md.is_file():
            cat3_issue = True
            _add_item(
                checks,
                cat,
                "ERROR",
                "tools に claude が有効ですが CLAUDE.md が存在しません",
                "tools/aico sync_agents を実行してください",
            )
        else:
            try:
                if read_text_utf8(claude_md) != CLAUDE_MD_EXPECTED:
                    cat3_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        "CLAUDE.md の内容が '@AGENTS.md' 1行のみと一致しません",
                        "独自記述を AGENTS.md マーカー外へ移設し tools/aico sync_agents を実行してください",
                    )
            except Exception as exc:
                cat3_issue = True
                _add_item(checks, cat, "ERROR", f"CLAUDE.md の読み込みに失敗しました: {exc}")

    for forbidden_ctx in (ctx.repo_root / "GEMINI.md", ctx.repo_root / ".github" / "copilot-instructions.md"):
        if forbidden_ctx.exists():
            cat3_issue = True
            _add_item(
                checks,
                cat,
                "WARN",
                f"重複禁止コンテキストファイルが存在します: {to_posix_rel(forbidden_ctx, ctx.repo_root)}",
                "方針を AGENTS.md へ集約し、重複ファイルの整理を検討してください",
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
    if skills_root.is_dir():
        for p in sorted(skills_root.rglob("*")):
            if p.is_dir() and p.name == "scripts":
                cat3_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f".agents/skills/ 配下に scripts/ ディレクトリが混入しています: {to_posix_rel(p, ctx.repo_root)}",
                    "スクリプトは management/scripts/ へ一元配置してください",
                )
            elif p.is_file() and p.suffix.lower() in FORBIDDEN_SCRIPT_EXTS:
                cat3_issue = True
                _add_item(
                    checks,
                    cat,
                    "ERROR",
                    f".agents/skills/ 配下にスクリプトファイルが混入しています: {to_posix_rel(p, ctx.repo_root)}",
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
        target_args = " ".join(_format_git_rm_target(t) for t in targets)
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
    mgmt_rel = to_posix_rel(ctx.management_root, ctx.repo_root)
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

    if skills_root.is_dir():
        for sd in sorted(p for p in skills_root.iterdir() if p.is_dir()):
            skill_md = sd / "SKILL.md"
            try:
                rel_skill = skill_md.relative_to(ctx.repo_root).as_posix()
            except ValueError:
                rel_skill = to_posix_rel(skill_md, ctx.repo_root)
            if not skill_md.is_file():
                cat4_issue = True
                _add_item(checks, cat, "ERROR", f"SKILL.md が存在しません: {rel_skill}")
                continue
            enc_errs = check_utf8_lf(skill_md)
            for ee in enc_errs:
                cat4_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_skill}: {ee}")
            if not enc_errs:
                text = read_text_utf8(skill_md)
                sdata, _ = parse_frontmatter(text)
                if sdata is None:
                    cat4_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_skill}: YAML frontmatter がありません")
                else:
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
    if agents_md.is_file():
        m_blocks, m_errs = validate_markers(read_text_utf8(agents_md))
        for e in m_errs:
            cat5_issue = True
            _add_item(checks, cat, "ERROR", f"AGENTS.md: {e}")
        if not any(b.kind == "managed" for b in m_blocks):
            cat5_issue = True
            _add_item(checks, cat, "ERROR", "AGENTS.md に AICO:BEGIN〜AICO:END ブロックがありません")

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
        if not idx_path.is_file():
            cat5_issue = True
            _add_item(checks, cat, "ERROR", f"必須一覧ファイルが存在しません: {rel_idx}")
            continue
        blocks, errs = validate_markers(read_text_utf8(idx_path))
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
    record_load_failed = False
    try:
        all_records = collect_records(ctx.management_root, include_archived=True)
    except Exception as exc:
        record_load_failed = True
        _add_item(checks, "記録・frontmatter・状態・相互参照", "ERROR", f"記録の読み込みに失敗しました: {exc}")

    for rec in all_records:
        if rec.kind == "ticket":
            rel_t = to_posix_rel(rec.path, ctx.repo_root)
            blocks, errs = validate_markers(read_text_utf8(rec.path))
            for e in errs:
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_t}: {e}")
            if not any(b.kind == "auto" and b.label == "changed-files" for b in blocks):
                cat5_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_t}: changed-files マーカーがありません")

        if rec.kind in ("ticket", "runbook_record"):
            rev_idx = rec.container_path / "review" / "index.md"
            if rev_idx.is_file():
                rel_r = to_posix_rel(rev_idx, ctx.repo_root)
                blocks, errs = validate_markers(read_text_utf8(rev_idx))
                for e in errs:
                    cat5_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_r}: {e}")
                if not any(b.kind == "auto" and b.label == "findings" for b in blocks):
                    cat5_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_r}: findings マーカーがありません")

    if skills_root.is_dir():
        for sd in sorted(p for p in skills_root.iterdir() if p.is_dir()):
            skill_md = sd / "SKILL.md"
            if not skill_md.is_file():
                continue
            rel_skill = to_posix_rel(skill_md, ctx.repo_root)
            try:
                skill_text = read_text_utf8(skill_md)
            except AicoError:
                continue
            _, sm_errs = validate_markers(skill_text)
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
        _add_item(checks, cat, "OK", "すべての管理マーカー・自動生成マーカー・オーバーレイマーカーは正常です")

    # =========================================================================
    # Category 6: 記録・frontmatter・状態・相互参照
    # =========================================================================
    cat = "記録・frontmatter・状態・相互参照"
    cat6_issue = record_load_failed

    custom_skills_dir = ctx.management_root / "custom" / "skills"
    all_md_files = sorted(
        p
        for p in ctx.management_root.rglob("*.md")
        if not _is_under_logical_dir(p, custom_skills_dir)
        and p.is_file()
        and "__pycache__" not in p.parts
    )
    for md in all_md_files:
        for ee in check_utf8_lf(md):
            cat6_issue = True
            _add_item(checks, cat, "ERROR", f"{to_posix_rel(md, ctx.repo_root)}: {ee}")

    # Validate primary records, notes, findings
    by_id: dict[str, RecordInfo] = {}
    active_branches: dict[str, list[str]] = {}

    for rec in all_records:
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

            # Ticket notes
            notes_dir = rec.container_path / "notes"
            if notes_dir.is_dir():
                for np in sorted(notes_dir.glob("*.md")):
                    rel_n = to_posix_rel(np, ctx.repo_root)
                    ndata, _ = parse_frontmatter(read_text_utf8(np))
                    for e in validate_record_frontmatter("ticket_note", ndata, np):
                        cat6_issue = True
                        _add_item(checks, cat, "ERROR", f"{rel_n}: {e}")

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

            # Ticket findings & done unresolved guard
            try:
                open_f, inprog_f, all_f = count_unresolved_findings(rec.container_path, is_ticket=True)
                for f in all_f:
                    rel_f = to_posix_rel(f.path, ctx.repo_root)
                    for e in validate_record_frontmatter("review_finding_ticket", f.data, f.path):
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
                if rec.data.get("status") == "done" and (open_f or inprog_f):
                    cat6_issue = True
                    ids = ", ".join(f.record_id for f in (open_f + inprog_f))
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: status: done ですが未解決指摘が残っています ({ids})",
                    )
            except Exception as exc:
                cat6_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_p}: レビュー指摘検査エラー: {exc}")

        if rec.kind == "runbook_record":
            try:
                all_rf = collect_review_findings(rec.container_path, is_ticket=False)
                for f in all_rf:
                    rel_f = to_posix_rel(f.path, ctx.repo_root)
                    for e in validate_record_frontmatter("review_finding_runbook", f.data, f.path):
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
            except Exception as exc:
                cat6_issue = True
                _add_item(checks, cat, "ERROR", f"{rel_p}: Runbook レビュー指摘検査エラー: {exc}")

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
    # pr-only records references on one side by design)
    check_bidirectional = policy == "local-update"
    listed_by: dict[str, set[str]] = {}  # child ticket ID -> tickets whose children contain it
    for rec in all_records:
        if rec.kind == "ticket":
            for cid in (rec.data.get("children") or []):
                listed_by.setdefault(cid, set()).add(rec.record_id)

    for rec in all_records:
        rel_p = to_posix_rel(rec.path, ctx.repo_root)
        d = rec.data
        if rec.kind == "ticket":
            parent_id = d.get("parent")
            if isinstance(parent_id, str) and parent_id:
                target = by_id.get(parent_id)
                if target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: parent '{parent_id}' が実在するチケットではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("children") or []):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: parent '{parent_id}' の children に '{rec.record_id}' が含まれていません",
                        _PARENT_CONFLICT_REMEDIATION if listed_by.get(rec.record_id) else _MISSING_REF_REMEDIATION,
                    )
            for cid in (d.get("children") or []):
                target = by_id.get(cid)
                if target is None or target.kind != "ticket":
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
            for did in (d.get("discussions") or []):
                target = by_id.get(did)
                if target is None or target.kind != "discussion":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: discussions '{did}' が実在する議事録ではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("tickets") or []):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: 議事録 '{did}' の tickets に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )
            for aid in (d.get("adrs") or []):
                target = by_id.get(aid)
                if target is None or target.kind != "adr":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: adrs '{aid}' が実在する ADR ではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("tickets") or []):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: ADR '{aid}' の tickets に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )

        elif rec.kind == "discussion":
            for tid in (d.get("tickets") or []):
                target = by_id.get(tid)
                if target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: tickets '{tid}' が実在するチケットではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("discussions") or []):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: チケット '{tid}' の discussions に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )
            for aid in (d.get("adrs") or []):
                target = by_id.get(aid)
                if target is None or target.kind != "adr":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: adrs '{aid}' が実在する ADR ではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("discussions") or []):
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
                if target is None or target.kind != "adr":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: superseded_by '{sup}' が実在する ADR ではありません")
            for did in (d.get("discussions") or []):
                target = by_id.get(did)
                if target is None or target.kind != "discussion":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: discussions '{did}' が実在する議事録ではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("adrs") or []):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: 議事録 '{did}' の adrs に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )
            for tid in (d.get("tickets") or []):
                target = by_id.get(tid)
                if target is None or target.kind != "ticket":
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: tickets '{tid}' が実在するチケットではありません")
                elif check_bidirectional and rec.record_id not in (target.data.get("adrs") or []):
                    cat6_issue = True
                    _add_item(
                        checks,
                        cat,
                        "ERROR",
                        f"{rel_p}: チケット '{tid}' の adrs に '{rec.record_id}' が含まれていません",
                        _MISSING_REF_REMEDIATION,
                    )

        elif rec.kind == "runbook_record":
            for fid in (d.get("followups") or []):
                if fid not in by_id:
                    cat6_issue = True
                    _add_item(checks, cat, "ERROR", f"{rel_p}: followups '{fid}' が実在する記録ではありません")

    if policy is None:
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
    if not record_load_failed and policy is not None:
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

    templates_logical_dir = ctx.management_root / "templates"
    templates_dir = templates_logical_dir.resolve()
    for md in all_md_files:
        if _is_under_logical_dir(md, templates_logical_dir):
            continue
        rel_md = to_posix_rel(md, ctx.repo_root)
        # Skip templates for link/structure checks (they contain template placeholders)
        try:
            md.resolve().relative_to(templates_dir)
            continue
        except ValueError:
            pass

        for brk in check_links_in_file(md):
            cat7_issue = True
            _add_item(checks, cat, "ERROR", f"{rel_md}: {brk}", "相対リンク先を修正してください")
        for mw in check_markdown_structure(read_text_utf8(md)):
            cat7_issue = True
            _add_item(checks, cat, "WARN", f"{rel_md}: {mw}", "Markdown 構造（見出し・コードブロック言語指定）を修正してください")

    if policy is None:
        _add_item(
            checks,
            cat,
            "OK",
            "一覧鮮度検査は integration_policy 不正のためスキップしました"
            if cat7_issue
            else "相対リンク・Markdown構造は正常です（integration_policy 不正のため一覧鮮度検査をスキップ）",
        )
    elif freshness_skipped:
        _add_item(
            checks,
            cat,
            "OK",
            "一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップしました"
            if cat7_issue
            else "相対リンク・Markdown構造は正常です（一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップ）",
        )
    elif review_freshness_skipped:
        _add_item(
            checks,
            cat,
            "OK",
            "review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップしました"
            if cat7_issue
            else "一覧 5 ファイル（静的案内文）・相対リンク・Markdown構造は正常です"
            "（review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップ）",
        )
    elif not cat7_issue:
        _add_item(checks, cat, "OK", "一覧鮮度・相対リンク・Markdown構造は正常です")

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
