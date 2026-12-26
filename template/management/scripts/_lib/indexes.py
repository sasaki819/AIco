"""Idempotent dashboard, section index, and review findings table generation."""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from .cli import AicoError, to_posix_rel
from .fs import read_text_utf8, write_text_atomic
from .manifest import INTEGRATION_POLICIES, AicoContext, resolve_integration_policy
from .markers import replace_auto_block
from .naming import RUNBOOK_FINDING_ID_RE, TICKET_FINDING_ID_RE
from .validation import (
    PHASE_INDEX,
    SEVERITY_INDEX,
    RecordInfo,
    collect_records,
    collect_review_findings,
    is_active_status,
    is_closed_status,
    resolve_target,
)

EMPTY_MESSAGE = "該当する記録はない。"
VALID_DOCTOR_MODES: tuple[str, ...] = ("auto", "pr", "integration")

# Fixed notices for the 5 shared index files under pr-only (Spec 02 4.2). They never depend on
# records, so parallel PRs cannot conflict on them. The trailing two spaces are Markdown breaks.
PR_ONLY_DASHBOARD_SUMMARY = """\
PR 型運用（`integration_policy: pr-only`）のため、本ファイルでの自動集計は停止している。  
最新の一覧は各区分ディレクトリ配下の記録原本、またはダッシュボード出力（HTML / JSON）を参照すること。

| 区分 | 一覧 |
| :--- | :--- |
| 議事録 | [02.discussions/index.md](02.discussions/index.md) |
| ADR | [03.adr/index.md](03.adr/index.md) |
| チケット | [04.tickets/index.md](04.tickets/index.md) |
| Runbook | [05.runbooks/index.md](05.runbooks/index.md) |"""

PR_ONLY_DASHBOARD_ACTIVE_TICKETS = """\
PR 型運用（`integration_policy: pr-only`）のため、進行中チケットの自動集計は停止している。  
最新状況は `04.tickets/` 配下の記録原本、ダッシュボード出力（HTML / JSON）、または Git サーバーの PR / MR 一覧を参照すること。"""

PR_ONLY_SECTION_LIST = """\
PR 型運用（`integration_policy: pr-only`）のため、本ファイルでの自動集計は停止している。  
最新の一覧は本ディレクトリ配下の記録原本、またはダッシュボード出力（HTML / JSON）を参照すること。"""


@dataclass(frozen=True)
class DoctorModeResolution:
    mode: Literal["integration", "pr"]
    target_branch: str | None
    source: str
    is_ambiguous_detached: bool


def _clean_str(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned or None


def _env_get(env_map: Mapping[str, str], key: str) -> str | None:
    return _clean_str(env_map.get(key))


def _extract_github_head_branch(github_ref: str | None) -> str | None:
    if github_ref is None or not github_ref.startswith("refs/heads/"):
        return None
    branch = github_ref[len("refs/heads/"):].strip()
    return branch or None


def _pick_non_integration(
    candidates: Iterable[str | None],
    integration: str | None,
) -> str | None:
    for raw in candidates:
        cand = _clean_str(raw)
        if cand is not None and (integration is None or cand != integration):
            return cand
    return None


def resolve_doctor_mode(
    integration_branch: object,
    *,
    cli_mode: str = "auto",
    current_branch: str | None = None,
    env: Mapping[str, str] | None = None,
    in_git_worktree: bool = True,
) -> DoctorModeResolution:
    """Resolve doctor diagnostic branch context mode from CLI, Git branch, and CI env vars."""
    env_map = os.environ if env is None else env
    integ = _clean_str(integration_branch)
    cur = _clean_str(current_branch) if in_git_worktree else None
    gh_active = _env_get(env_map, "GITHUB_ACTIONS") == "true"
    gl_active = _env_get(env_map, "GITLAB_CI") == "true"

    # Priority 1: Explicit CLI mode
    if cli_mode == "integration":
        return DoctorModeResolution("integration", None, "cli", False)
    if cli_mode == "pr":
        candidates: list[str | None] = [cur]
        if gh_active:
            gh_ref_type = _env_get(env_map, "GITHUB_REF_TYPE")
            gh_ref_name = _env_get(env_map, "GITHUB_REF_NAME")
            candidates.extend(
                [
                    _env_get(env_map, "GITHUB_HEAD_REF"),
                    _extract_github_head_branch(_env_get(env_map, "GITHUB_REF")),
                    gh_ref_name if gh_ref_type == "branch" else None,
                ]
            )
        if gl_active:
            candidates.extend(
                [
                    _env_get(env_map, "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME"),
                    _env_get(env_map, "CI_COMMIT_BRANCH"),
                ]
            )
        return DoctorModeResolution("pr", _pick_non_integration(candidates, integ), "cli", False)
    if cli_mode != "auto":
        raise ValueError(f"Unsupported doctor mode: {cli_mode!r}")

    # Priority 2: Non-Git / invalid manifest / local Git branch
    if not in_git_worktree:
        return DoctorModeResolution("integration", None, "non_git_fallback", False)
    if integ is None:
        return DoctorModeResolution("integration", None, "invalid_manifest_fallback", False)
    if cur is not None and cur == integ:
        return DoctorModeResolution("integration", cur, "git_branch", False)
    if cur is not None:
        return DoctorModeResolution("pr", cur, "git_branch", False)

    # Priority 3: Detached HEAD CI environment detection
    if gh_active:
        gh_event = _env_get(env_map, "GITHUB_EVENT_NAME")
        gh_ref = _env_get(env_map, "GITHUB_REF")
        gh_ref_type = _env_get(env_map, "GITHUB_REF_TYPE")
        gh_ref_name = _env_get(env_map, "GITHUB_REF_NAME")
        gh_head_ref = _env_get(env_map, "GITHUB_HEAD_REF")
        gh_ref_branch = _extract_github_head_branch(gh_ref)

        # 3a: merge_group
        if gh_event == "merge_group":
            return DoctorModeResolution("pr", None, "github_actions", False)
        # 3b: pull_request
        if gh_event == "pull_request":
            return DoctorModeResolution(
                "pr",
                _pick_non_integration([gh_head_ref], integ),
                "github_actions",
                False,
            )
        # 3c: tag push
        if (gh_ref is not None and gh_ref.startswith("refs/tags/")) or gh_ref_type == "tag":
            return DoctorModeResolution("integration", None, "github_actions", False)
        # 3d: integration branch push / pull_request_target base
        if gh_ref == f"refs/heads/{integ}" or (gh_ref_type == "branch" and gh_ref_name == integ):
            return DoctorModeResolution("integration", None, "github_actions", False)
        # 3e: non-integration PR/branch ref
        is_pull_ref = gh_ref is not None and gh_ref.startswith("refs/pull/")
        is_non_integ_heads_ref = gh_ref_branch is not None and gh_ref_branch != integ
        is_non_integ_ref_name = (
            gh_ref_type == "branch" and gh_ref_name is not None and gh_ref_name != integ
        )
        is_unset_event_head_ref = (
            gh_event is None and gh_head_ref is not None and gh_head_ref != integ
        )
        if (
            is_pull_ref
            or is_non_integ_heads_ref
            or is_non_integ_ref_name
            or is_unset_event_head_ref
        ):
            target = _pick_non_integration(
                [
                    gh_head_ref,
                    gh_ref_branch,
                    gh_ref_name if gh_ref_type == "branch" else None,
                ],
                integ,
            )
            return DoctorModeResolution("pr", target, "github_actions", False)

    if gl_active:
        gl_source = _env_get(env_map, "CI_PIPELINE_SOURCE")
        gl_mr_iid = _env_get(env_map, "CI_MERGE_REQUEST_IID")
        gl_mr_src = _env_get(env_map, "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME")
        gl_tag = _env_get(env_map, "CI_COMMIT_TAG")
        gl_branch = _env_get(env_map, "CI_COMMIT_BRANCH")

        # 3f: merge request pipeline
        if gl_source == "merge_request_event" or gl_mr_iid is not None:
            return DoctorModeResolution(
                "pr",
                _pick_non_integration([gl_mr_src], integ),
                "gitlab_ci",
                False,
            )
        # 3g: tag pipeline
        if gl_tag is not None:
            return DoctorModeResolution("integration", None, "gitlab_ci", False)
        # 3h: integration branch pipeline
        if gl_branch == integ:
            return DoctorModeResolution("integration", None, "gitlab_ci", False)
        # 3i: non-integration branch pipeline
        if gl_branch is not None:
            return DoctorModeResolution("pr", gl_branch, "gitlab_ci", False)

    # Priority 4: Ambiguous detached HEAD fallback
    return DoctorModeResolution("integration", None, "detached_fallback", True)


def _esc_cell(value: Any) -> str:
    if value is None or value == "":
        return "-"
    return str(value).replace("|", "\\|").replace("\n", " ")


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return EMPTY_MESSAGE
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(":---" for _ in headers) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def _sort_by_created_desc(records: list[RecordInfo]) -> list[RecordInfo]:
    return sorted(
        records,
        key=lambda r: (str(r.data.get("created", "")), r.record_id),
        reverse=True,
    )


def render_dashboard_summary(records: list[RecordInfo]) -> str:
    discussions = [r for r in records if r.kind == "discussion"]
    adrs = [r for r in records if r.kind == "adr"]
    tickets = [r for r in records if r.kind == "ticket"]
    runbooks = [r for r in records if r.kind == "runbook"]

    disc_active = sum(1 for r in discussions if is_active_status(str(r.data.get("status"))))
    disc_closed = sum(1 for r in discussions if is_closed_status(str(r.data.get("status"))))

    adr_accepted = sum(1 for r in adrs if r.data.get("status") == "accepted")
    adr_open = sum(1 for r in adrs if r.data.get("status") == "open")
    adr_other = sum(1 for r in adrs if r.data.get("status") in ("deprecated", "cancelled"))

    tkt_active = sum(1 for r in tickets if is_active_status(str(r.data.get("status"))))
    tkt_closed = sum(1 for r in tickets if is_closed_status(str(r.data.get("status"))))

    rows = [
        ["議事録", f"active: {disc_active} / closed: {disc_closed}", "[02.discussions/index.md](02.discussions/index.md)"],
        ["ADR", f"accepted: {adr_accepted} / open: {adr_open} / その他: {adr_other}", "[03.adr/index.md](03.adr/index.md)"],
        ["チケット", f"active: {tkt_active} / closed: {tkt_closed}", "[04.tickets/index.md](04.tickets/index.md)"],
        ["Runbook", f"{len(runbooks)}件", "[05.runbooks/index.md](05.runbooks/index.md)"],
    ]
    return _md_table(["区分", "件数（状態内訳）", "一覧"], rows)


def render_active_tickets(records: list[RecordInfo]) -> str:
    tickets = [
        r
        for r in records
        if r.kind == "ticket" and is_active_status(str(r.data.get("status")))
    ]
    tickets = _sort_by_created_desc(tickets)
    rows: list[list[str]] = []
    for r in tickets:
        d = r.data
        link = f"[{r.record_id}](04.tickets/{r.record_id}/index.md)"
        phase_disp = f"{d.get('phase', '-')} / {d.get('phase_status', '-')}"
        rows.append(
            [
                link,
                _esc_cell(d.get("title")),
                _esc_cell(d.get("status")),
                _esc_cell(phase_disp),
                _esc_cell(d.get("branch")),
                _esc_cell(d.get("updated")),
            ]
        )
    return _md_table(["ID", "タイトル", "状態", "フェーズ", "作業ブランチ", "更新日時"], rows)


def render_discussions_list(records: list[RecordInfo]) -> str:
    discussions = _sort_by_created_desc([r for r in records if r.kind == "discussion"])
    rows: list[list[str]] = []
    for r in discussions:
        d = r.data
        link = f"[{r.record_id}]({r.path.name})"
        rows.append(
            [
                link,
                _esc_cell(d.get("title")),
                _esc_cell(d.get("status")),
                _esc_cell(d.get("updated")),
            ]
        )
    return _md_table(["ID", "タイトル", "状態", "更新日時"], rows)


def render_adrs_list(records: list[RecordInfo]) -> str:
    adrs = _sort_by_created_desc([r for r in records if r.kind == "adr"])
    rows: list[list[str]] = []
    for r in adrs:
        d = r.data
        link = f"[{r.record_id}]({r.path.name})"
        rows.append(
            [
                link,
                _esc_cell(d.get("title")),
                _esc_cell(d.get("status")),
                _esc_cell(d.get("superseded_by")),
                _esc_cell(d.get("updated")),
            ]
        )
    return _md_table(["ID", "タイトル", "状態", "後継ADR", "更新日時"], rows)


def render_tickets_list(records: list[RecordInfo]) -> str:
    tickets = [r for r in records if r.kind == "ticket"]
    active = _sort_by_created_desc(
        [r for r in tickets if is_active_status(str(r.data.get("status")))]
    )
    closed = _sort_by_created_desc(
        [r for r in tickets if is_closed_status(str(r.data.get("status")))]
    )
    headers = ["ID", "タイトル", "状態", "フェーズ", "作業ブランチ", "親チケット", "更新日時"]

    def _rows(items: list[RecordInfo]) -> list[list[str]]:
        out: list[list[str]] = []
        for r in items:
            d = r.data
            link = f"[{r.record_id}]({r.record_id}/index.md)"
            phase_disp = f"{d.get('phase', '-')} / {d.get('phase_status', '-')}"
            out.append(
                [
                    link,
                    _esc_cell(d.get("title")),
                    _esc_cell(d.get("status")),
                    _esc_cell(phase_disp),
                    _esc_cell(d.get("branch")),
                    _esc_cell(d.get("parent")),
                    _esc_cell(d.get("updated")),
                ]
            )
        return out

    active_section = "## 進行中（active）\n\n" + _md_table(headers, _rows(active))
    closed_section = "## 完了・中止（closed）\n\n" + _md_table(headers, _rows(closed))
    return active_section + "\n\n" + closed_section


def render_runbooks_list(records: list[RecordInfo]) -> str:
    runbooks = sorted([r for r in records if r.kind == "runbook"], key=lambda r: r.record_id)
    rb_records = [r for r in records if r.kind == "runbook_record"]
    rows: list[list[str]] = []
    for rb in runbooks:
        matching = [rec for rec in rb_records if rec.runbook_slug == rb.record_id]
        if matching:
            latest = max(matching, key=lambda rec: (str(rec.data.get("created", "")), rec.record_id))
            latest_dt = _esc_cell(latest.data.get("created"))
            latest_st = _esc_cell(latest.data.get("status"))
        else:
            latest_dt = "-"
            latest_st = "-"
        link = f"[{rb.record_id}]({rb.record_id}/runbook.md)"
        rows.append([link, _esc_cell(rb.data.get("title")), latest_dt, latest_st])
    return _md_table(["Runbook", "タイトル", "最新実施日時", "最新状態"], rows)


def _finding_sort_key(finding: RecordInfo, is_ticket: bool) -> tuple:
    fid = finding.record_id
    sev_idx = SEVERITY_INDEX.get(str(finding.data.get("severity")), 99)
    if is_ticket:
        m = TICKET_FINDING_ID_RE.match(fid)
        if m:
            phase_idx = PHASE_INDEX.get(m.group(1), 99)
            round_num = int(m.group(2))
            seq_num = int(m.group(3))
            return (phase_idx, round_num, sev_idx, seq_num, fid)
        return (99, 999999, sev_idx, 999999, fid)
    m = RUNBOOK_FINDING_ID_RE.match(fid)
    if m:
        round_num = int(m.group(1))
        seq_num = int(m.group(2))
        return (round_num, sev_idx, seq_num, fid)
    return (999999, sev_idx, 999999, fid)


def render_review_findings(target_dir: Path, is_ticket: bool) -> str:
    findings = collect_review_findings(target_dir, is_ticket=is_ticket)
    findings.sort(key=lambda f: _finding_sort_key(f, is_ticket))
    rows: list[list[str]] = []
    for f in findings:
        d = f.data
        link = f"[{f.record_id}](findings/{f.path.name})"
        rows.append(
            [
                link,
                _esc_cell(d.get("title")),
                _esc_cell(d.get("severity")),
                _esc_cell(d.get("status")),
                _esc_cell(d.get("updated")),
            ]
        )
    return _md_table(["指摘ID", "タイトル", "重要度", "状態", "更新日時"], rows)


def _update_index_file(
    file_path: Path,
    replacements: list[tuple[str, str]],
    *,
    dry_run: bool = False,
) -> bool:
    if not file_path.is_file():
        raise AicoError(f"一覧ファイルが見つかりません: {file_path}")
    text = read_text_utf8(file_path)
    updated = text
    for label, content in replacements:
        updated = replace_auto_block(updated, label, content)
    return write_text_atomic(file_path, updated, dry_run=dry_run)


# (scope, section directory, renderer used under local-update)
_SECTION_INDEXES = (
    ("discussions", "02.discussions", render_discussions_list),
    ("adr", "03.adr", render_adrs_list),
    ("tickets", "04.tickets", render_tickets_list),
    ("runbooks", "05.runbooks", render_runbooks_list),
)
# Scopes of the 5 index files shared by all records (everything except review/index.md)
SHARED_INDEX_SCOPES: tuple[str, ...] = ("dashboard", *(row[0] for row in _SECTION_INDEXES))


def _effective_policy(ctx: AicoContext, integration_policy: str | None) -> str:
    if integration_policy is None:
        return resolve_integration_policy(ctx.manifest)
    if integration_policy not in INTEGRATION_POLICIES:
        raise ValueError(f"Unsupported integration_policy: {integration_policy!r}")
    return integration_policy


def rebuild_indexes(
    ctx: AicoContext,
    *,
    scope: str = "all",
    target: str | None = None,
    dry_run: bool = False,
    integration_policy: str | None = None,
) -> list[str]:
    """Rebuild requested auto-generated index files. Returns list of changed repo-relative paths.

    Under pr-only the 5 shared index files get fixed notices; review/index.md stays dynamic.
    """
    pr_only = _effective_policy(ctx, integration_policy) == "pr-only"
    mgmt = ctx.management_root
    records = collect_records(mgmt, include_archived=False)
    changed: list[str] = []

    def _rec(p: Path, modified: bool) -> None:
        if modified:
            changed.append(to_posix_rel(p, ctx.repo_root))

    if scope in ("all", "dashboard"):
        dash = mgmt / "index.md"
        summary = PR_ONLY_DASHBOARD_SUMMARY if pr_only else render_dashboard_summary(records)
        active = PR_ONLY_DASHBOARD_ACTIVE_TICKETS if pr_only else render_active_tickets(records)
        _rec(
            dash,
            _update_index_file(
                dash,
                [("summary", summary), ("active-tickets", active)],
                dry_run=dry_run,
            ),
        )

    for section_scope, section_dir, render_list in _SECTION_INDEXES:
        if scope in ("all", section_scope):
            p = mgmt / section_dir / "index.md"
            listing = PR_ONLY_SECTION_LIST if pr_only else render_list(records)
            _rec(p, _update_index_file(p, [("list", listing)], dry_run=dry_run))

    if scope in ("all", "reviews"):
        if target:
            rec = resolve_target(ctx, target, allowed_kinds=("ticket", "runbook_record"))
            rev_idx = rec.container_path / "review" / "index.md"
            if rev_idx.is_file():
                _rec(
                    rev_idx,
                    _update_index_file(
                        rev_idx,
                        [
                            (
                                "findings",
                                render_review_findings(
                                    rec.container_path, is_ticket=(rec.kind == "ticket")
                                ),
                            )
                        ],
                        dry_run=dry_run,
                    ),
                )
        else:
            for rec in records:
                if rec.kind in ("ticket", "runbook_record"):
                    rev_idx = rec.container_path / "review" / "index.md"
                    if rev_idx.is_file():
                        _rec(
                            rev_idx,
                            _update_index_file(
                                rev_idx,
                                [
                                    (
                                        "findings",
                                        render_review_findings(
                                            rec.container_path, is_ticket=(rec.kind == "ticket")
                                        ),
                                    )
                                ],
                                dry_run=dry_run,
                            ),
                        )

    return changed


def check_index_freshness(
    ctx: AicoContext,
    *,
    current_branch: str | None,
    mode: str | None = None,
    target_branch: str | None = None,
    integration_policy: str | None = None,
) -> list[str]:
    """Return list of stale index files (Spec 07 5.3).

    Under pr-only the 5 shared index files are always checked against their fixed notices,
    even in pr mode; only the review/index.md check depends on target_branch.
    """
    policy = _effective_policy(ctx, integration_policy)
    if mode is None:
        resolution = resolve_doctor_mode(
            ctx.manifest.get("integration_branch"),
            cli_mode="auto",
            current_branch=current_branch,
            env={},
            in_git_worktree=True,
        )
        resolved_mode = resolution.mode
        resolved_target = resolution.target_branch
    else:
        if mode not in ("integration", "pr"):
            raise ValueError(f"Unsupported doctor mode: {mode!r}")
        resolved_mode = mode
        resolved_target = _clean_str(target_branch)

    if resolved_mode == "integration":
        return rebuild_indexes(ctx, scope="all", dry_run=True, integration_policy=policy)

    stale: list[str] = []
    if policy == "pr-only":
        for scope in SHARED_INDEX_SCOPES:
            stale.extend(
                rebuild_indexes(ctx, scope=scope, dry_run=True, integration_policy=policy)
            )
    if not resolved_target:
        return stale

    records = collect_records(ctx.management_root, include_archived=False)
    matching = [
        r for r in records if r.kind == "ticket" and r.data.get("branch") == resolved_target
    ]
    for t in matching:
        rev_idx = t.container_path / "review" / "index.md"
        if rev_idx.is_file():
            stale.extend(
                rebuild_indexes(
                    ctx,
                    scope="reviews",
                    target=t.record_id,
                    dry_run=True,
                    integration_policy=policy,
                )
            )
    return stale


def check_ticket_reflected_in_indexes(ctx: AicoContext, ticket: RecordInfo) -> bool:
    """Check if ticket's final status is already reflected in 04.tickets/index.md & management/index.md.

    Always True under pr-only, where the shared index files never list individual tickets.
    """
    if resolve_integration_policy(ctx.manifest) == "pr-only":
        return True
    stale_tkt = rebuild_indexes(ctx, scope="tickets", dry_run=True)
    stale_dash = rebuild_indexes(ctx, scope="dashboard", dry_run=True)
    return not stale_tkt and not stale_dash
