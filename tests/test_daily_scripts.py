"""CLI / E2E integration tests for all 15 daily scripts, _launcher.py, and tools/aico / tools/aico.bat."""

from __future__ import annotations

import functools
import json
import os
import re
import shlex
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.helpers import (
    INSTALLER_DIR,
    SCRIPTS_LIB_ROOT,
    TEMPLATE_DIR,
    create_symlink_or_skip,
    find_git_bash,
    git,
    parse_json_output,
    run_cmd,
    run_script,
    run_wrapper,
    setup_installed_repo,
    snapshot_tree,
)


def _dir_has_uv(d: Path) -> bool:
    return any((d / name).is_file() for name in ("uv.exe", "uv.cmd", "uv.bat", "uv"))


def _find_git_exe_dir_without_uv(git_exe_str: str, cwd: Path) -> Path | None:
    def _is_valid(cand: Path) -> bool:
        return (cand / "git.exe").is_file() and not _dir_has_uv(cand)

    git_path = Path(git_exe_str)
    if _is_valid(git_path.parent):
        return git_path.parent

    candidates: list[Path] = []
    try:
        candidates.append(git_path.resolve().parent)
    except OSError:
        pass

    exec_cmd = (
        ["cmd", "/d", "/c", "call", git_exe_str, "--exec-path"]
        if git_path.suffix.lower() in {".cmd", ".bat"}
        else [git_exe_str, "--exec-path"]
    )
    p_exec = run_cmd(exec_cmd, cwd=cwd)
    if p_exec.returncode == 0 and p_exec.stdout.strip():
        exec_dir = Path(p_exec.stdout.strip())
        candidates.append(exec_dir)
        for anc in list(exec_dir.parents)[:4]:
            candidates.extend([anc / "cmd", anc / "bin", anc / "mingw64" / "bin", anc])

    for env_dir in os.environ.get("PATH", "").split(os.pathsep):
        if env_dir:
            candidates.append(Path(env_dir))

    seen: set[str] = set()
    for cand in candidates:
        norm = os.path.normcase(str(cand))
        if norm in seen:
            continue
        seen.add(norm)
        if _is_valid(cand):
            return cand
    return None


class TestDailyScriptsEndToEnd(unittest.TestCase):
    def test_full_ticket_discussion_adr_review_archive_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "proj", integration_branch="develop")

            # 1. --dry-run creates zero changes
            snap_before = snapshot_tree(repo)
            p_dry = run_script(
                repo,
                "create_discussion.py",
                "--slug",
                "kickoff",
                "--title",
                "キックオフ議事録",
                "--dry-run",
                "--json",
            )
            self.assertEqual(p_dry.returncode, 0, p_dry.stderr)
            d_dry = parse_json_output(p_dry)
            self.assertEqual(d_dry["status"], "ok")
            self.assertEqual(snapshot_tree(repo), snap_before)

            # 2. Invalid slug -> exit 2
            p_bad = run_script(repo, "create_discussion.py", "--slug", "Bad_Slug", "--title", "x")
            self.assertEqual(p_bad.returncode, 2)

            # 3. Create discussion
            p_disc = run_script(
                repo,
                "create_discussion.py",
                "--slug",
                "kickoff",
                "--title",
                "キックオフ議事録",
                "--json",
            )
            self.assertEqual(p_disc.returncode, 0, p_disc.stdout + p_disc.stderr)
            disc = parse_json_output(p_disc)
            disc_id = disc["id"]
            disc_path = repo / disc["path"]
            self.assertTrue(disc_path.is_file())

            # 4. Create ADR #1 (accepted) linked to discussion
            p_adr1 = run_script(
                repo,
                "create_adr.py",
                "--slug",
                "auth-v1",
                "--title",
                "認証方式v1",
                "--status",
                "accepted",
                "--discussion",
                disc_id,
                "--json",
            )
            self.assertEqual(p_adr1.returncode, 0, p_adr1.stdout + p_adr1.stderr)
            adr1 = parse_json_output(p_adr1)
            adr1_id = adr1["id"]
            self.assertIn(adr1_id, disc_path.read_text(encoding="utf-8"))

            # 5. ADR --supersedes with --status open must fail (exit 1)
            p_adr_fail = run_script(
                repo,
                "create_adr.py",
                "--slug",
                "auth-v2-draft",
                "--title",
                "認証方式v2ドラフト",
                "--status",
                "open",
                "--supersedes",
                adr1_id,
                "--json",
            )
            self.assertEqual(p_adr_fail.returncode, 1)

            # 6. Create ADR #2 (accepted) superseding ADR #1
            p_adr2 = run_script(
                repo,
                "create_adr.py",
                "--slug",
                "auth-v2",
                "--title",
                "認証方式v2",
                "--status",
                "accepted",
                "--supersedes",
                adr1_id,
                "--json",
            )
            self.assertEqual(p_adr2.returncode, 0, p_adr2.stdout + p_adr2.stderr)
            adr2 = parse_json_output(p_adr2)
            adr2_id = adr2["id"]
            adr1_text = (repo / adr1["path"]).read_text(encoding="utf-8")
            self.assertIn("status: deprecated", adr1_text)
            self.assertIn(f"superseded_by: {adr2_id}", adr1_text)

            # 7. Create parent ticket & child ticket with bidirectional sync + discussion & ADR link
            p_parent = run_script(
                repo,
                "create_ticket.py",
                "--slug",
                "epic-auth",
                "--title",
                "認証基盤整備",
                "--discussion",
                disc_id,
                "--adr",
                adr2_id,
                "--json",
            )
            self.assertEqual(p_parent.returncode, 0, p_parent.stdout + p_parent.stderr)
            parent_t = parse_json_output(p_parent)
            parent_id = parent_t["id"]

            p_child = run_script(
                repo,
                "create_ticket.py",
                "--slug",
                "oauth-login",
                "--title",
                "OAuth ログイン実装",
                "--parent",
                parent_id,
                "--branch",
                "feat/{id}",
                "--json",
            )
            self.assertEqual(p_child.returncode, 0, p_child.stdout + p_child.stderr)
            child_t = parse_json_output(p_child)
            child_id = child_t["id"]
            child_index = repo / child_t["path"]
            child_dir = child_index.parent
            self.assertIn(f"branch: feat/{child_id}", child_index.read_text(encoding="utf-8"))
            self.assertIn(child_id, (repo / parent_t["path"]).read_text(encoding="utf-8"))

            # Add cross-links in markdown body to test bidirectional link rewrite on archive later
            disc_path.write_text(
                disc_path.read_text(encoding="utf-8")
                + f"\n参照: [子チケット](../04.tickets/{child_id}/index.md)\n",
                encoding="utf-8",
                newline="\n",
            )
            child_index.write_text(
                child_index.read_text(encoding="utf-8")
                + f"\n関連議事録: [キックオフ](../../02.discussions/{disc_id}.md)\n",
                encoding="utf-8",
                newline="\n",
            )

            # 8. Rebuild indexes on integration branch + verify idempotency
            p_idx1 = run_script(repo, "rebuild_indexes.py", "--json")
            self.assertEqual(p_idx1.returncode, 0, p_idx1.stdout + p_idx1.stderr)
            p_idx2 = run_script(repo, "rebuild_indexes.py", "--json")
            self.assertEqual(p_idx2.returncode, 0)
            self.assertEqual(parse_json_output(p_idx2)["changed_files"], [])

            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: add records")

            # 9. Switch to feature branch for child ticket
            feat_branch = f"feat/{child_id}"
            git(repo, "checkout", "-b", feat_branch)

            # Integration-only script rejected on feature branch, allowed with --allow-non-integration
            p_guard = run_script(repo, "create_discussion.py", "--slug", "blocked", "--title", "Blocked")
            self.assertEqual(p_guard.returncode, 1)
            p_idx_guard = run_script(repo, "rebuild_indexes.py", "--scope", "all")
            self.assertEqual(p_idx_guard.returncode, 1)
            p_idx_allow = run_script(repo, "rebuild_indexes.py", "--scope", "all", "--allow-non-integration", "--dry-run")
            self.assertEqual(p_idx_allow.returncode, 0)

            # 10. Create ticket notes (auto numbering 001, 002)
            p_n1 = run_script(repo, "create_ticket_note.py", "--ticket", child_id, "--slug", "research", "--title", "調査メモ", "--json")
            self.assertEqual(p_n1.returncode, 0, p_n1.stdout + p_n1.stderr)
            self.assertTrue(parse_json_output(p_n1)["path"].endswith("/notes/001-research.md"))
            p_n2 = run_script(repo, "create_ticket_note.py", "--ticket", child_id, "--slug", "design", "--title", "設計メモ", "--json")
            self.assertEqual(p_n2.returncode, 0)
            self.assertTrue(parse_json_output(p_n2)["path"].endswith("/notes/002-design.md"))

            # 11. Progress ticket via update_frontmatter.py
            # Immutable key rejected even with --force
            p_imm = run_script(repo, "update_frontmatter.py", "--file", child_t["path"], "--set", "id=hacked", "--force")
            self.assertEqual(p_imm.returncode, 1)
            # Invalid 3-axis rejected even with --force
            p_3ax = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                child_t["path"],
                "--set",
                "status=done",
                "--set",
                "phase=planning",
                "--set",
                "phase_status=done",
                "--force",
            )
            self.assertEqual(p_3ax.returncode, 1)
            # Normal transition: open -> in-progress/planning/working -> implementation/reviewing
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    child_t["path"],
                    "--set",
                    "status=in-progress",
                    "--set",
                    "phase=planning",
                    "--set",
                    "phase_status=working",
                ).returncode,
                0,
            )
            # Design skip (planning -> implementation/working) then -> reviewing allowed without --force
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    child_t["path"],
                    "--set",
                    "phase=implementation",
                    "--set",
                    "phase_status=working",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    child_t["path"],
                    "--set",
                    "phase_status=reviewing",
                ).returncode,
                0,
            )

            # 12. Review findings + record_review_run + scoped rebuild_indexes on feature branch
            p_f1 = run_script(
                repo,
                "create_review_finding.py",
                "--target",
                child_id,
                "--slug",
                "token-expiry",
                "--title",
                "トークン期限検証漏れ",
                "--severity",
                "major",
                "--reviewer",
                "worker-high",
                "--json",
            )
            self.assertEqual(p_f1.returncode, 0, p_f1.stdout + p_f1.stderr)
            f1 = parse_json_output(p_f1)
            self.assertIn("implementation-round1-001-token-expiry.md", f1["path"])

            p_rr1 = run_script(
                repo,
                "record_review_run.py",
                "--target",
                child_id,
                "--kind",
                "initial",
                "--reviewer",
                "worker-high",
                "--base-commit",
                "develop",
                "--env",
                "Linux / Python 3.14",
                "--json",
            )
            self.assertEqual(p_rr1.returncode, 0, p_rr1.stdout + p_rr1.stderr)

            # Next round finding (--next-round -> round2)
            p_f2 = run_script(
                repo,
                "create_review_finding.py",
                "--target",
                child_id,
                "--slug",
                "edge-case",
                "--title",
                "境界値テスト不足",
                "--severity",
                "minor",
                "--reviewer",
                "worker-high",
                "--next-round",
                "--json",
            )
            self.assertEqual(p_f2.returncode, 0, p_f2.stdout + p_f2.stderr)
            f2 = parse_json_output(p_f2)
            self.assertIn("implementation-round2-001-edge-case.md", f2["path"])

            # Scoped rebuild_indexes for reviews IS allowed on feature branch
            p_rev_idx = run_script(
                repo, "rebuild_indexes.py", "--scope", "reviews", "--target", child_id, "--json"
            )
            self.assertEqual(p_rev_idx.returncode, 0, p_rev_idx.stdout + p_rev_idx.stderr)

            # Update plan.md with checklist for ticket_status check (and legacy * [ ] compatibility)
            (child_dir / "plan.md").write_text(
                "# 計画\n\n- [x] タスク1\n- [ ] タスク2\n", encoding="utf-8", newline="\n"
            )

            # 13. ticket_status.py auto-detects ticket from current branch
            p_st = run_script(repo, "ticket_status.py", "--json")
            self.assertEqual(p_st.returncode, 0, p_st.stdout + p_st.stderr)
            st_data = parse_json_output(p_st)["data"]
            self.assertEqual(st_data["ticket"]["id"], child_id)
            self.assertEqual(st_data["plan_progress"], {"done": 1, "total": 2})
            self.assertEqual(st_data["findings"]["counts"]["open"], 2)
            self.assertEqual(st_data["recommended_next_skill"], "aico-review")

            (child_dir / "plan.md").write_text(
                "# 計画\n\n- [x] タスク1\n* [ ] タスク2\n", encoding="utf-8", newline="\n"
            )
            p_st_compat = run_script(repo, "ticket_status.py", "--json")
            self.assertEqual(p_st_compat.returncode, 0, p_st_compat.stdout + p_st_compat.stderr)
            self.assertEqual(parse_json_output(p_st_compat)["data"]["plan_progress"], {"done": 1, "total": 2})

            # Cannot close ticket while unresolved findings exist (EVEN with --force!)
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    child_t["path"],
                    "--set",
                    "phase=closing",
                    "--set",
                    "phase_status=working",
                ).returncode,
                0,
            )
            p_done_blocked = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                child_t["path"],
                "--set",
                "status=done",
                "--set",
                "phase=closing",
                "--set",
                "phase_status=done",
                "--force",
            )
            self.assertEqual(p_done_blocked.returncode, 1)

            # Resolve both findings (open -> in-progress -> done, and open -> cancelled)
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", f1["path"], "--set", "status=in-progress").returncode,
                0,
            )
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", f1["path"], "--set", "status=done").returncode,
                0,
            )
            # Record cancellation reason for f2 so doctor.py quality gate passes
            f2_full = repo / f2["path"]
            f2_full.write_text(
                f2_full.read_text(encoding="utf-8").replace(
                    "<!-- 採用（in-progress）または見送り（cancelled）の判断と理由を記録する -->",
                    "見送り：本チケットのスコープ外のため別チケットで扱う。",
                ),
                encoding="utf-8",
                newline="\n",
            )
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", f2["path"], "--set", "status=cancelled").returncode,
                0,
            )
            run_script(repo, "rebuild_indexes.py", "--scope", "reviews", "--target", child_id)

            # 14. Project code changes + update_changed_files.py (including rename + dirty warn + idempotency)
            src_dir = repo / "src"
            src_dir.mkdir()
            (src_dir / "app.py").write_text("print('hello')\n", encoding="utf-8", newline="\n")
            git(repo, "add", "src/app.py")
            git(repo, "commit", "-m", "feat: add app.py")

            # Default update_changed_files.py includes uncommitted/untracked files with status ok
            (repo / "temp_dirty.txt").write_text("dirty\n", encoding="utf-8", newline="\n")
            p_cf_def = run_script(repo, "update_changed_files.py", "--json")
            self.assertEqual(p_cf_def.returncode, 0, p_cf_def.stdout + p_cf_def.stderr)
            cf_def = parse_json_output(p_cf_def)
            self.assertEqual(cf_def["status"], "ok")
            self.assertTrue(cf_def["data"]["includes_uncommitted"])
            self.assertNotIn("entries", cf_def["data"])
            self.assertEqual(cf_def["data"]["count"], 2)
            self.assertEqual(cf_def["data"]["counts"], {"A": 2, "M": 0, "D": 0, "R": 0})
            child_idx_text = (repo / child_t["path"]).read_text(encoding="utf-8")
            self.assertIn("src/app.py", child_idx_text)
            self.assertIn("temp_dirty.txt", child_idx_text)

            # --committed-only triggers WARN on dirty tree and excludes untracked files
            p_cf1 = run_script(repo, "update_changed_files.py", "--committed-only", "--json")
            self.assertEqual(p_cf1.returncode, 0, p_cf1.stdout + p_cf1.stderr)
            cf1 = parse_json_output(p_cf1)
            self.assertEqual(cf1["status"], "warn")
            self.assertFalse(cf1["data"]["includes_uncommitted"])
            self.assertNotIn("entries", cf1["data"])
            self.assertEqual(cf1["data"]["count"], 1)
            self.assertEqual(cf1["data"]["counts"], {"A": 1, "M": 0, "D": 0, "R": 0})
            p_cf1_v = run_script(repo, "update_changed_files.py", "--committed-only", "--verbose", "--json")
            self.assertEqual(p_cf1_v.returncode, 0, p_cf1_v.stdout + p_cf1_v.stderr)
            cf1_v = parse_json_output(p_cf1_v)
            self.assertEqual(cf1_v["data"]["entries"], [{"status": "A", "path": "src/app.py"}])
            (repo / "temp_dirty.txt").unlink()

            # 2nd run is idempotent (0 changed files)
            p_cf2 = run_script(repo, "update_changed_files.py", "--json")
            self.assertEqual(p_cf2.returncode, 0)
            self.assertEqual(parse_json_output(p_cf2)["changed_files"], [])

            # Check all ACs before closing so doctor.py quality gate passes
            child_idx_full = repo / child_t["path"]
            child_idx_full.write_text(
                child_idx_full.read_text(encoding="utf-8").replace("- [ ] ", "- [x] "),
                encoding="utf-8",
                newline="\n",
            )

            # Now ticket can be closed
            p_done_ok = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                child_t["path"],
                "--set",
                "status=done",
                "--set",
                "phase=closing",
                "--set",
                "phase_status=done",
                "--json",
            )
            self.assertEqual(p_done_ok.returncode, 0, p_done_ok.stdout + p_done_ok.stderr)

            # On feature branch, done ticket recommends aico-ticket-pr
            p_st_pr = run_script(repo, "ticket_status.py", "--json")
            self.assertEqual(parse_json_output(p_st_pr)["data"]["recommended_next_skill"], "aico-ticket-close")

            git(repo, "add", ".")
            git(repo, "commit", "-m", "feat: complete child ticket")

            # Merge back to develop
            git(repo, "checkout", "develop")
            git(repo, "merge", "--no-ff", feat_branch, "-m", "merge feat")

            # Before rebuild_indexes, ticket_status reports rebuild_indexes needed
            p_st_unref = run_script(repo, "ticket_status.py", "--ticket", child_id, "--json")
            self.assertEqual(parse_json_output(p_st_unref)["data"]["recommended_next_skill"], "aico-ticket-close")

            run_script(repo, "rebuild_indexes.py")
            p_st_ref = run_script(repo, "ticket_status.py", "--ticket", child_id, "--json")
            self.assertEqual(parse_json_output(p_st_ref)["data"]["recommended_next_skill"], "none")

            # 15. Archive tests
            # Accepted ADR cannot be archived
            self.assertEqual(run_script(repo, "archive_record.py", "--target", adr2_id).returncode, 1)
            # Active parent ticket cannot be archived
            self.assertEqual(run_script(repo, "archive_record.py", "--target", parent_id).returncode, 1)

            # Dry-run archive does not modify files
            snap_arch = snapshot_tree(repo)
            p_arch_dry = run_script(repo, "archive_record.py", "--target", child_id, "--dry-run", "--json")
            self.assertEqual(p_arch_dry.returncode, 0, p_arch_dry.stdout + p_arch_dry.stderr)
            adry = parse_json_output(p_arch_dry)["data"]
            self.assertGreaterEqual(adry["external_links_rewritten"], 1)
            self.assertGreaterEqual(adry["internal_links_rewritten"], 1)
            self.assertEqual(snapshot_tree(repo), snap_arch)

            # Real archive of done child ticket & deprecated ADR #1
            p_arch = run_script(repo, "archive_record.py", "--target", child_id, "--json")
            self.assertEqual(p_arch.returncode, 0, p_arch.stdout + p_arch.stderr)
            self.assertTrue((repo / "management" / "04.tickets" / "archived" / child_id / "index.md").is_file())
            self.assertIn(f"04.tickets/archived/{child_id}/index.md", disc_path.read_text(encoding="utf-8"))
            self.assertIn(
                f"../../../02.discussions/{disc_id}.md",
                (repo / "management" / "04.tickets" / "archived" / child_id / "index.md").read_text(encoding="utf-8"),
            )

            # Archiving already-archived record fails
            self.assertEqual(run_script(repo, "archive_record.py", "--target", child_id).returncode, 1)

            # Deprecated ADR can be archived
            self.assertEqual(run_script(repo, "archive_record.py", "--target", adr1_id).returncode, 0)

            # Doctor passes with 0 errors (all cross-refs & links valid after archive!)
            p_doc = run_script(repo, "doctor.py", "--json")
            doc_data = parse_json_output(p_doc)
            self.assertEqual(p_doc.returncode, 0, json.dumps(doc_data, ensure_ascii=False, indent=2))
            self.assertEqual(doc_data["errors"], [])

    def test_runbook_and_review_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "rbproj", integration_branch="main")

            p_rb = run_script(repo, "create_runbook.py", "--slug", "db-backup", "--title", "DB バックアップ手順", "--json")
            self.assertEqual(p_rb.returncode, 0, p_rb.stdout + p_rb.stderr)

            # Duplicate runbook fails (exit 1)
            self.assertEqual(
                run_script(repo, "create_runbook.py", "--slug", "db-backup", "--title", "重複").returncode,
                1,
            )

            p_rec = run_script(
                repo,
                "create_runbook_record.py",
                "--runbook",
                "db-backup",
                "--slug",
                "monthly",
                "--title",
                "月次バックアップ実施",
                "--json",
            )
            self.assertEqual(p_rec.returncode, 0, p_rec.stdout + p_rec.stderr)
            rec = parse_json_output(p_rec)
            rec_ref = f"db-backup/{rec['id']}"

            # Record review run with 0 findings initializes review/index.md cleanly
            p_rr = run_script(
                repo,
                "record_review_run.py",
                "--target",
                rec_ref,
                "--kind",
                "initial",
                "--reviewer",
                "worker-middle",
                "--base-commit",
                "HEAD",
                "--env",
                "Linux",
                "--json",
            )
            self.assertEqual(p_rr.returncode, 0, p_rr.stdout + p_rr.stderr)
            rev_idx = repo / "management" / "05.runbooks" / "db-backup" / "records" / rec["id"] / "review" / "index.md"
            self.assertTrue(rev_idx.is_file())
            self.assertIn("| - | round1 | 初回レビュー |", rev_idx.read_text(encoding="utf-8"))

            # --phase is rejected on runbook_record finding
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    rec_ref,
                    "--slug",
                    "bad",
                    "--title",
                    "Bad",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "w",
                    "--phase",
                    "planning",
                ).returncode,
                2,
            )

            # Finding on runbook_record succeeds without --phase
            p_rf = run_script(
                repo,
                "create_review_finding.py",
                "--target",
                rec_ref,
                "--slug",
                "log-check",
                "--title",
                "ログ確認追記",
                "--severity",
                "minor",
                "--reviewer",
                "worker-middle",
                "--json",
            )
            self.assertEqual(p_rf.returncode, 0, p_rf.stdout + p_rf.stderr)
            self.assertIn("round1-001-log-check.md", parse_json_output(p_rf)["path"])

            # Followup discussion linked from runbook_record
            p_fu = run_script(
                repo,
                "create_discussion.py",
                "--slug",
                "backup-improve",
                "--title",
                "バックアップ改善",
                "--followup-from",
                rec_ref,
                "--json",
            )
            self.assertEqual(p_fu.returncode, 0, p_fu.stdout + p_fu.stderr)
            fu_id = parse_json_output(p_fu)["id"]
            self.assertIn(fu_id, (repo / rec["path"]).read_text(encoding="utf-8"))

            # Cannot archive runbook while in-progress record exists
            self.assertEqual(run_script(repo, "archive_record.py", "--target", "db-backup").returncode, 1)

            # Resolve the finding -> complete runbook_record -> archive runbook_record -> archive runbook
            finding = parse_json_output(p_rf)["path"]
            for path, status, expected in (
                (rec["path"], "done", 1),
                (finding, "in-progress", 0),
                (rec["path"], "done", 1),
                (finding, "done", 0),
                (rec["path"], "done", 0),
            ):
                proc = run_script(repo, "update_frontmatter.py", "--file", path, "--set", f"status={status}")
                self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
            self.assertEqual(run_script(repo, "archive_record.py", "--target", rec_ref).returncode, 0)
            self.assertEqual(run_script(repo, "archive_record.py", "--target", "db-backup").returncode, 0)

            p_doc = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout)

    def test_sync_agents_and_doctor_all_categories(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "syncproj", integration_branch="main")

            # Add custom skill (ignored by AIco) and custom agent, plus drift on an aico-* skill
            custom_skill = repo / ".agents" / "skills" / "my-custom" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text(
                "---\nname: my-custom\ndescription: Custom skill\n---\n\n# my-custom\n",
                encoding="utf-8",
                newline="\n",
            )
            custom_agent = repo / ".claude" / "agents" / "my-reviewer.md"
            custom_agent.write_text("# Custom Agent\n", encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "aico-review" / "SKILL.md").unlink()

            # --check detects drift on aico-* without modifying files, and ignores my-custom
            p_chk = run_script(repo, "sync_agents.py", "--check", "--json")
            self.assertEqual(p_chk.returncode, 1)
            self.assertFalse((repo / ".claude" / "skills" / "my-custom" / "SKILL.md").exists())

            # Apply sync -> restores aico-* skill, keeps custom agent, and does not mirror my-custom
            p_sync1 = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync1.returncode, 0, p_sync1.stdout + p_sync1.stderr)
            self.assertTrue((repo / ".claude" / "skills" / "aico-review" / "SKILL.md").is_file())
            self.assertFalse((repo / ".claude" / "skills" / "my-custom").exists())
            self.assertFalse((repo / ".github" / "skills" / "my-custom").exists())
            self.assertTrue(custom_agent.is_file())
            ag_low_empty = (repo / ".agents" / "agents" / "worker-low.md").read_text(encoding="utf-8")
            self.assertNotIn("\nmodel:", ag_low_empty)
            self.assertIn("subagent: true", ag_low_empty)
            self.assertIn("mainAgent: false", ag_low_empty)
            self.assertIn("  - run_command", ag_low_empty)

            # Idempotent 2nd run + --check returns 0
            p_sync2 = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(parse_json_output(p_sync2)["changed_files"], [])
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)

            # Doctor --strict fails because worker_models are empty (WARN)
            p_strict1 = run_script(repo, "doctor.py", "--strict", "--json")
            self.assertEqual(p_strict1.returncode, 1)
            self.assertEqual(parse_json_output(p_strict1)["status"], "warn")

            # Populate worker_models + add GEMINI.md and non-aico bad.py -> sync -> doctor --strict passes!
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            for t in m["tools"]:
                for lvl in ("high", "middle", "low"):
                    m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                    m["worker_models"][t][lvl]["effort"] = lvl
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            (repo / "GEMINI.md").write_text("# Coexisting\n", encoding="utf-8", newline="\n")
            (repo / ".agents" / "skills" / "my-custom" / "bad.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
            run_script(repo, "sync_agents.py")

            p_strict_ok = run_script(repo, "doctor.py", "--strict", "--json")
            doc_ok = parse_json_output(p_strict_ok)
            if shutil.which("uv") is not None:
                self.assertEqual(p_strict_ok.returncode, 0, json.dumps(doc_ok, ensure_ascii=False, indent=2))

            # Introduce faults across categories (within AIco-managed scope) and verify doctor detects them
            (repo / "management" / "archived").mkdir()
            (repo / ".agents" / "skills" / "aico-review" / "bad.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
            (repo / "management" / "01.manual" / "01.getting-started.md").write_text(
                "# Title\n\n[broken](./does-not-exist.md)\n", encoding="utf-8", newline="\n"
            )
            p_bad_doc = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_bad_doc.returncode, 1)
            bad_d = parse_json_output(p_bad_doc)
            all_err = "\n".join(bad_d["errors"])
            all_warn = "\n".join(bad_d["warnings"])
            self.assertNotIn("GEMINI.md", all_warn)
            self.assertIn("archived/", all_err)
            self.assertIn("aico-review/bad.py", all_err)
            self.assertNotIn("my-custom/bad.py", all_err)
            self.assertIn("リンク先が存在しません", all_err)

    def test_wrapper_japanese_space_path_nontty_and_no_uv_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "テスト repo スペース", integration_branch="main")

            # Non-TTY no-args returns exit 0 with menu (no hang)
            p_menu = run_wrapper(repo, stdin_text="")
            self.assertEqual(p_menu.returncode, 0, p_menu.stderr)
            self.assertIn("doctor", p_menu.stdout)
            self.assertIn("使い方: tools/aico ", p_menu.stdout)
            self.assertNotIn("aico.sh", p_menu.stdout)

            # Unknown command returns exit 2
            p_unk = run_wrapper(repo, "unknown_cmd")
            self.assertEqual(p_unk.returncode, 2)

            # Run doctor via wrapper with Japanese/space path & without uv on PATH (Python fallback)
            no_uv_bin = Path(td) / "bin_no_uv"
            no_uv_bin.mkdir()
            if os.name == "nt":
                path_entries: list[str] = []
                py_exe = Path(sys.executable)
                if py_exe.name.lower() == "python.exe" and not _dir_has_uv(py_exe.parent):
                    path_entries.append(str(py_exe.parent))
                else:
                    (no_uv_bin / "python.cmd").write_text(
                        f'@echo off\r\nchcp 65001 >nul\r\n"{py_exe}" %*\r\n',
                        encoding="utf-8",
                        newline="",
                    )
                    path_entries.append(str(no_uv_bin))

                git_exe = shutil.which("git")
                self.assertIsNotNone(git_exe, "git must be available on PATH")
                assert git_exe is not None
                git_dir = _find_git_exe_dir_without_uv(git_exe, repo)
                if git_dir is None:
                    self.skipTest("uv と同居していない実体 git.exe ディレクトリを特定できないためスキップ")
                path_entries.append(str(git_dir))

                system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
                path_entries.append(str(system32))
                no_uv_path = os.pathsep.join(dict.fromkeys(path_entries))
                self.assertIsNone(shutil.which("uv", path=no_uv_path))
                p_fb = run_wrapper(repo, "doctor", "--json", env={"PATH": no_uv_path})
            else:
                for tool_name in ("python3", "git", "sh", "env", "bash", "dirname", "pwd"):
                    found = shutil.which(tool_name)
                    if found:
                        (no_uv_bin / tool_name).symlink_to(found)
                p_fb = run_wrapper(repo, "doctor", "--json", env={"PATH": str(no_uv_bin)})

                # Verify POSIX `sh` compatibility explicitly on non-Windows
                p_sh = run_cmd(["sh", str(repo / "tools" / "aico"), "doctor", "--json"], repo, env={"PATH": str(no_uv_bin)})
                self.assertEqual(p_sh.returncode, 0, p_sh.stdout + p_sh.stderr)
                d_sh = parse_json_output(p_sh)
                self.assertTrue(any("uv コマンドが見つかりません" in w for w in d_sh["warnings"]))

            self.assertEqual(p_fb.returncode, 0, p_fb.stdout + p_fb.stderr)
            d_fb = parse_json_output(p_fb)
            self.assertTrue(any("uv コマンドが見つかりません" in w for w in d_fb["warnings"]))

    def test_posix_wrapper_stub_fallback_and_error_message(self) -> None:
        def _write_sh_stub(directory: Path, name: str, body: str) -> None:
            stub = directory / name
            stub.write_text(f"#!/usr/bin/env sh\n{body}\n", encoding="utf-8", newline="\n")
            if os.name != "nt":
                os.chmod(stub, 0o755)

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(base / "stub_proj", integration_branch="main")
            wrapper = repo / "tools" / "aico"

            trailing_dirs: list[str] = []
            if os.name == "nt":
                git_bash = find_git_bash()
                if git_bash is None:
                    self.skipTest("Git Bash が検出できないため Windows 上の POSIX ラッパー検証をスキップ")
                assert git_bash is not None
                run_prefix = [str(git_bash), str(wrapper)]

                # Preserve Git Bash usr/bin (dirname, sh, env) and uv-free git.exe dir in trailing PATH
                for cand_dir in (git_bash.parent.parent / "usr" / "bin", git_bash.parent):
                    if cand_dir.is_dir() and not _dir_has_uv(cand_dir):
                        trailing_dirs.append(str(cand_dir))
                git_exe = shutil.which("git")
                if git_exe:
                    git_dir = _find_git_exe_dir_without_uv(git_exe, repo)
                    if git_dir is not None:
                        trailing_dirs.append(str(git_dir))
                trailing_path = os.pathsep.join(dict.fromkeys(trailing_dirs))
                if shutil.which("uv", path=trailing_path) is not None:
                    self.skipTest("Git Bash 配下に uv が同居しているため非 uv フォールバック検証をスキップ")
            else:
                run_prefix = [str(wrapper)]
                base_bin = base / "base_bin"
                base_bin.mkdir()
                for tool_name in ("sh", "env", "dirname", "pwd", "git"):
                    found = shutil.which(tool_name)
                    if found:
                        (base_bin / tool_name).symlink_to(found)
                trailing_dirs.append(str(base_bin))
                trailing_path = os.pathsep.join(trailing_dirs)

            sys_exe_posix = Path(sys.executable).as_posix()

            # Subcase 1: no uv, python3 stub exits 49 (WindowsApps stub), py -3 forwards to Python 3.11+
            mock1 = base / "mock_py3_stub_py_ok"
            mock1.mkdir()
            _write_sh_stub(mock1, "python3", "read -r _ || true\nexit 49")
            _write_sh_stub(
                mock1,
                "py",
                f'if [ "${{1:-}}" = "-3" ]; then\n    shift\n    exec "{sys_exe_posix}" "$@"\nfi\nexit 1',
            )
            sub1_path = os.pathsep.join([str(mock1), *trailing_dirs])
            self.assertIsNone(shutil.which("uv", path=sub1_path))

            p_menu = run_cmd(
                run_prefix,
                repo,
                env={"PATH": sub1_path, "PYTHONDONTWRITEBYTECODE": ""},
                stdin_text="",
            )
            self.assertEqual(p_menu.returncode, 0, p_menu.stdout + p_menu.stderr)
            self.assertIn("使い方: tools/aico ", p_menu.stdout)
            self.assertNotIn("aico.sh", p_menu.stdout)

            p_doc1 = run_cmd(
                [*run_prefix, "doctor", "--json"],
                repo,
                env={"PATH": sub1_path, "PYTHONDONTWRITEBYTECODE": ""},
                stdin_text="",
            )
            self.assertEqual(p_doc1.returncode, 0, p_doc1.stdout + p_doc1.stderr)
            d_doc1 = parse_json_output(p_doc1)
            self.assertTrue(any("uv コマンドが見つかりません" in w for w in d_doc1["warnings"]))
            cache_leaked = [
                p
                for p in (repo / "management" / "scripts").rglob("*")
                if "__pycache__" in p.parts or p.suffix.lower() in {".pyc", ".pyo", ".pyd"}
            ]
            self.assertEqual(cache_leaked, [], f"Bytecode cache leaked: {cache_leaked}")

            # Subcase 2: no uv, python3 exits 49, py exits 1 -> falls back to python
            mock2 = base / "mock_python_fallback"
            mock2.mkdir()
            _write_sh_stub(mock2, "python3", "exit 49")
            _write_sh_stub(mock2, "py", "exit 1")
            _write_sh_stub(mock2, "python", f'exec "{sys_exe_posix}" "$@"')
            sub2_path = os.pathsep.join([str(mock2), *trailing_dirs])

            p_doc2 = run_cmd([*run_prefix, "doctor", "--json"], repo, env={"PATH": sub2_path}, stdin_text="")
            self.assertEqual(p_doc2.returncode, 0, p_doc2.stdout + p_doc2.stderr)
            d_doc2 = parse_json_output(p_doc2)
            self.assertTrue(any("uv コマンドが見つかりません" in w for w in d_doc2["warnings"]))

            # Subcase 3: all runtimes unavailable/failing -> RC=1 and error guidance on stderr
            mock3 = base / "mock_all_fail"
            mock3.mkdir()
            _write_sh_stub(mock3, "python3", "exit 49")
            _write_sh_stub(mock3, "py", "exit 1")
            _write_sh_stub(mock3, "python", "exit 1")
            sub3_path = os.pathsep.join([str(mock3), *trailing_dirs])

            p_fail = run_cmd([*run_prefix, "doctor", "--json"], repo, env={"PATH": sub3_path}, stdin_text="")
            self.assertEqual(p_fail.returncode, 1, p_fail.stdout + p_fail.stderr)
            self.assertIn("'python3'/'py -3'/'python'", p_fail.stderr)

            if not any(shutil.which(cmd, path=trailing_path) for cmd in ("uv", "python3", "py", "python")):
                p_absent = run_cmd([*run_prefix, "doctor", "--json"], repo, env={"PATH": trailing_path}, stdin_text="")
                self.assertEqual(p_absent.returncode, 1, p_absent.stdout + p_absent.stderr)
                self.assertIn("'python3'/'py -3'/'python'", p_absent.stderr)

            # Verify update.py and doctor.py messages have no legacy tools/aico.sh or tools/aico.{sh,bat}
            p_upd_nosrc = run_script(repo, "update.py", "--json")
            self.assertEqual(p_upd_nosrc.returncode, 1)
            d_upd = parse_json_output(p_upd_nosrc)
            upd_err = "\n".join(d_upd["errors"])
            self.assertIn("tools/aico init --source", upd_err)
            self.assertNotIn("tools/aico.sh", upd_err)
            self.assertNotIn("tools/aico.{sh,bat}", upd_err)

            for script_name in ("_launcher.py", "doctor.py", "update.py"):
                script_src = (TEMPLATE_DIR / "management" / "scripts" / script_name).read_text(encoding="utf-8")
                self.assertNotIn("tools/aico.sh", script_src, f"Legacy tools/aico.sh in {script_name}")
                self.assertNotIn("tools/aico.{sh,bat}", script_src, f"Legacy tools/aico.{{sh,bat}} in {script_name}")


    def test_human_review_status_and_doctor_quality_gates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "gateproj", integration_branch="main")

            # Create ticket and start on feature branch
            p_t = run_script(repo, "create_ticket.py", "--slug", "gate-check", "--title", "品質ゲート確認", "--json")
            self.assertEqual(p_t.returncode, 0, p_t.stdout + p_t.stderr)
            t_info = parse_json_output(p_t)
            tid = t_info["id"]
            t_path = t_info["path"]
            t_branch = t_info["data"]["branch"]
            run_script(repo, "rebuild_indexes.py")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: create ticket")

            git(repo, "checkout", "-b", t_branch)
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    t_path,
                    "--set",
                    "status=in-progress",
                    "--set",
                    "phase=planning",
                    "--set",
                    "phase_status=working",
                ).returncode,
                0,
            )

            # Create human finding directly in in-progress status and move working -> fixing -> re-reviewing -> reviewing
            p_hf = run_script(
                repo,
                "create_review_finding.py",
                "--target",
                tid,
                "--slug",
                "human-note",
                "--title",
                "人間指摘の即採用テスト",
                "--severity",
                "major",
                "--reviewer",
                "human",
                "--status",
                "in-progress",
                "--json",
            )
            self.assertEqual(p_hf.returncode, 0, p_hf.stdout + p_hf.stderr)
            hf = parse_json_output(p_hf)
            self.assertEqual(hf["data"]["status"], "in-progress")
            self.assertIn("status: in-progress", (repo / hf["path"]).read_text(encoding="utf-8"))

            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", t_path, "--set", "phase_status=fixing").returncode,
                0,
            )
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", t_path, "--set", "phase_status=re-reviewing").returncode,
                0,
            )
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", t_path, "--set", "phase_status=reviewing").returncode,
                0,
            )

            # Create another finding and cancel it WITHOUT reason -> doctor ERROR
            p_cf = run_script(
                repo,
                "create_review_finding.py",
                "--target",
                tid,
                "--next-round",
                "--slug",
                "cancel-empty",
                "--title",
                "理由空欄見送り",
                "--severity",
                "minor",
                "--reviewer",
                "worker-middle",
                "--json",
            )
            self.assertEqual(p_cf.returncode, 0, p_cf.stdout + p_cf.stderr)
            cf = parse_json_output(p_cf)
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", hf["path"], "--set", "status=done").returncode,
                0,
            )
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", cf["path"], "--set", "status=cancelled").returncode,
                0,
            )
            run_script(repo, "rebuild_indexes.py", "--scope", "reviews", "--target", tid)

            # Skip directly from planning/reviewing -> closing/working without --force, then close WITH unchecked AC
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    t_path,
                    "--set",
                    "phase=closing",
                    "--set",
                    "phase_status=working",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    t_path,
                    "--set",
                    "status=done",
                    "--set",
                    "phase=closing",
                    "--set",
                    "phase_status=done",
                ).returncode,
                0,
            )

            # Prepend a 3-backtick fence with an info-string line (```bash) and fake H2 BEFORE
            # existing unchecked AC items so _extract_h2_section info-string check is exercised.
            t_full = repo / t_path
            fake_h2_fence = (
                "\n```markdown\n"
                "```bash\n"
                "## Fake H2 inside fence\n"
                "```\n"
            )
            t_with_fence = t_full.read_text(encoding="utf-8").replace(
                "## AC（受け入れ条件）\n",
                "## AC（受け入れ条件）\n" + fake_h2_fence,
                1,
            )
            self.assertIn(fake_h2_fence, t_with_fence)
            t_full.write_text(t_with_fence, encoding="utf-8", newline="\n")

            # Set pr_template to non-existent file -> doctor WARN
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            m["pr_template"] = ".github/pull_request_template.md"
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

            p_doc_bad = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_bad.returncode, 1)
            doc_bad = parse_json_output(p_doc_bad)
            err_joined = "\n".join(doc_bad["errors"])
            warn_joined = "\n".join(doc_bad["warnings"])
            self.assertIn("未チェック項目", err_joined)
            self.assertIn("採否判断（人間選別）に理由が記載されていません", err_joined)
            self.assertIn("pr_template で指定されたファイルが存在しません", warn_joined)

            # Fix all 3 issues and add unchecked-like text inside the same 3-backtick fence after ```bash
            # so _find_unchecked_acs info-string check is also exercised.
            # Also verify backward-compatible detection of legacy `* [ ] ` unchecked AC items.
            t_legacy_ac = t_full.read_text(encoding="utf-8").replace("- [ ] ", "* [ ] ")
            t_full.write_text(t_legacy_ac, encoding="utf-8", newline="\n")
            p_doc_legacy = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_legacy.returncode, 1)
            self.assertIn("未チェック項目", "\n".join(parse_json_output(p_doc_legacy)["errors"]))

            t_fixed = t_full.read_text(encoding="utf-8").replace("* [ ] ", "- [x] ")
            t_fixed = t_fixed.replace(
                "```bash\n## Fake H2 inside fence\n",
                "```bash\n- [ ] code example inside fence with info-string should be ignored\n## Fake H2 inside fence\n",
                1,
            )
            self.assertIn("- [ ] code example inside fence with info-string should be ignored", t_fixed)
            t_full.write_text(t_fixed, encoding="utf-8", newline="\n")
            cf_full = repo / cf["path"]
            cf_full.write_text(
                cf_full.read_text(encoding="utf-8").replace(
                    "<!-- 採用（in-progress）または見送り（cancelled）の判断と理由を記録する -->",
                    "見送り：対象外のため。",
                ),
                encoding="utf-8",
                newline="\n",
            )
            pr_file = repo / ".github" / "pull_request_template.md"
            pr_file.parent.mkdir(parents=True, exist_ok=True)
            pr_file.write_text("## 概要\n", encoding="utf-8", newline="\n")

            p_doc_ok = run_script(repo, "doctor.py", "--json")
            doc_ok = parse_json_output(p_doc_ok)
            self.assertEqual(p_doc_ok.returncode, 0, json.dumps(doc_ok, ensure_ascii=False, indent=2))
            self.assertEqual(doc_ok["errors"], [])
            self.assertFalse(any("pr_template" in w for w in doc_ok["warnings"]))

    def test_doctor_rejects_external_symlink_pr_template(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "symproj", integration_branch="main")
            ext_tpl = Path(td) / "outside_tpl.md"
            ext_tpl.write_text("## Outside\n", encoding="utf-8", newline="\n")
            sym_tpl = repo / ".github" / "escape_tpl.md"
            sym_tpl.parent.mkdir(parents=True, exist_ok=True)
            create_symlink_or_skip(self, sym_tpl, ext_tpl)

            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            m["pr_template"] = ".github/escape_tpl.md"
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            p_doc_sym = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_sym.returncode, 1)
            doc_sym = parse_json_output(p_doc_sym)
            self.assertTrue(any("リポジトリ外を参照しています" in e for e in doc_sym["errors"]))


    def test_scripts_suppress_bytecode_and_doctor_detects_tracked_pycache(self) -> None:
        # 1. Static check: every script entrypoint suppresses bytecode before importing _lib
        scripts_dir = TEMPLATE_DIR / "management" / "scripts"
        py_files = sorted(scripts_dir.glob("*.py"))
        self.assertGreaterEqual(len(py_files), 18)
        for py_path in py_files:
            src = py_path.read_text(encoding="utf-8")
            idx_suppress = src.find("sys.dont_write_bytecode = True")
            idx_lib = src.find("from _lib")
            self.assertGreater(idx_suppress, -1, f"{py_path.name} missing sys.dont_write_bytecode = True")
            self.assertGreater(idx_lib, -1, f"{py_path.name} missing _lib import")
            self.assertLess(
                idx_suppress,
                idx_lib,
                f"{py_path.name} must set sys.dont_write_bytecode before importing _lib",
            )

        for inst_name in ("install.py", "upgrade.py"):
            inst_src = (INSTALLER_DIR / inst_name).read_text(encoding="utf-8")
            self.assertIn("sys.dont_write_bytecode = True", inst_src)
        self.assertIn("PYTHONDONTWRITEBYTECODE=1", (TEMPLATE_DIR / "tools" / "aico").read_text(encoding="utf-8"))
        self.assertIn("PYTHONDONTWRITEBYTECODE=1", (TEMPLATE_DIR / "tools" / "aico.bat").read_text(encoding="utf-8"))

        # 2. Runtime check: no __pycache__ / *.pyc created via direct python, wrapper, or uv run
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "cacheproj", integration_branch="main")
            self.assertFalse((repo / ".gitignore").exists(), "root .gitignore must not be created")

            scripts_gi = repo / "management" / "scripts" / ".gitignore"
            self.assertTrue(scripts_gi.is_file())
            gi_bytes = scripts_gi.read_bytes()
            self.assertNotIn(b"\r", gi_bytes)
            gi_text = gi_bytes.decode("utf-8")
            self.assertIn("__pycache__/", gi_text)
            self.assertIn("*.py[cod]", gi_text)

            # Explicitly clear PYTHONDONTWRITEBYTECODE so CPython would normally write .pyc
            allow_bc_env = {"PYTHONDONTWRITEBYTECODE": ""}

            p_ct = run_script(
                repo,
                "create_ticket.py",
                "--slug",
                "no-cache-ticket",
                "--title",
                "キャッシュ非生成確認",
                "--json",
                env=allow_bc_env,
            )
            self.assertEqual(p_ct.returncode, 0, p_ct.stdout + p_ct.stderr)

            p_wrap = run_wrapper(repo, "doctor", "--json", env=allow_bc_env)
            self.assertEqual(p_wrap.returncode, 0, p_wrap.stdout + p_wrap.stderr)

            if shutil.which("uv") is not None:
                p_uv = run_cmd(
                    ["uv", "run", str(repo / "management" / "scripts" / "ticket_status.py"), "--json"],
                    repo,
                    env=allow_bc_env,
                )
                self.assertEqual(p_uv.returncode, 0, p_uv.stdout + p_uv.stderr)

            cache_artifacts = [
                p
                for p in (repo / "management" / "scripts").rglob("*")
                if "__pycache__" in p.parts or p.suffix.lower() in {".pyc", ".pyo", ".pyd"}
            ]
            self.assertEqual(cache_artifacts, [], f"Bytecode cache leaked: {cache_artifacts}")

            # Even if a __pycache__/*.pyc file is manually created, scripts/.gitignore ignores it
            manual_cache_dir = repo / "management" / "scripts" / "_lib" / "__pycache__"
            manual_cache_dir.mkdir(parents=True, exist_ok=True)
            for idx in range(4):
                (manual_cache_dir / f"mod{idx}.cpython-313.pyc").write_bytes(b"\x00\x00")
            stray_pyc = repo / "management" / "scripts" / "stray.pyc"
            stray_pyc.write_bytes(b"\x00\x00")

            p_st = git(repo, "status", "--short", "--untracked-files=all")
            self.assertNotIn("__pycache__", p_st.stdout)
            self.assertNotIn(".pyc", p_st.stdout)

            # 3. doctor detects Git-tracked __pycache__ / *.pyc as Category 3 WARN with remediation
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            for t in m["tools"]:
                for lvl in ("high", "middle", "low"):
                    m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                    m["worker_models"][t][lvl]["effort"] = lvl
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            run_script(repo, "sync_agents.py")
            run_script(repo, "rebuild_indexes.py")

            git(repo, "add", "-f", "management/scripts/_lib/__pycache__", "management/scripts/stray.pyc")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: simulate tracked pycache")

            p_doc_warn = run_script(repo, "doctor.py", "--strict", "--json")
            self.assertEqual(p_doc_warn.returncode, 1)
            doc_warn = parse_json_output(p_doc_warn)
            self.assertEqual(doc_warn["errors"], [])
            self.assertNotIn("checks", doc_warn["data"])
            cache_warns = [
                w
                for w in doc_warn["warnings"]
                if w.startswith("[コンテキスト・配置構造] ") and "バイトコードキャッシュ" in w
            ]
            self.assertEqual(len(cache_warns), 1, doc_warn["warnings"])
            self.assertIn("5 件", cache_warns[0])
            self.assertIn("ほか 2 件", cache_warns[0])
            self.assertIn(
                "git rm -r --cached management/scripts/_lib/__pycache__ management/scripts/stray.pyc",
                doc_warn["data"]["remediations"][cache_warns[0]],
            )

            # Applying remediation clears the WARN
            git(repo, "rm", "-r", "--cached", "management/scripts/_lib/__pycache__", "management/scripts/stray.pyc")
            git(repo, "commit", "-m", "chore: untrack pycache")
            p_doc_clean = run_script(repo, "doctor.py", "--strict", "--json")
            doc_clean = parse_json_output(p_doc_clean)
            self.assertFalse(any("バイトコードキャッシュ" in w for w in doc_clean["warnings"]), doc_clean["warnings"])
            if shutil.which("uv") is not None:
                self.assertEqual(p_doc_clean.returncode, 0, json.dumps(doc_clean, ensure_ascii=False, indent=2))

    def test_optional_skills_init_toggle_sync_drift_and_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(
                Path(td) / "optproj",
                integration_branch="main",
                tools="claude,codex,antigravity,copilot",
            )

            # Initially all 6 optional skills are deployed in .agents, .claude, .github
            for skill_name in (
                "aico-write-markdown",
                "aico-ticket-pr",
                "aico-create-runbook",
                "aico-runbook-run",
                "aico-archive",
                "aico-feedback",
            ):
                self.assertTrue((repo / ".agents" / "skills" / skill_name / "SKILL.md").is_file())
                self.assertTrue((repo / ".claude" / "skills" / skill_name / "SKILL.md").is_file())
                self.assertTrue((repo / ".github" / "skills" / skill_name / "SKILL.md").is_file())
                if skill_name == "aico-write-markdown":
                    opt_wm_dir = repo / "management" / "templates" / "optional-skills" / "aico-write-markdown"
                    self.assertTrue(opt_wm_dir.is_dir())
                    self.assertTrue((opt_wm_dir / "SKILL.md").is_file())
                    self.assertTrue((opt_wm_dir / "references" / "writing-guide.md").is_file())
                    self.assertFalse((repo / "management" / "templates" / "optional-skills" / "aico-write-markdown.md").exists())
                    for base_dir in (".agents", ".claude", ".github"):
                        self.assertTrue((repo / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md").is_file())
                else:
                    self.assertTrue((repo / "management" / "templates" / "optional-skills" / f"{skill_name}.md").is_file())

            # Validation errors: unknown skill name & overlap between --enable-skills and --disable-skills
            self.assertEqual(
                run_script(repo, "init.py", "--disable-skills", "aico-ticket-plan").returncode,
                1,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "init.py",
                    "--enable-skills",
                    "aico-write-markdown",
                    "--disable-skills",
                    "aico-write-markdown",
                ).returncode,
                1,
            )

            # Disable 2 optional skills -> physically removed from all skill dirs, doctor passes
            p_dis = run_script(
                repo,
                "init.py",
                "--disable-skills",
                "aico-write-markdown,aico-ticket-pr",
                "--json",
            )
            self.assertEqual(p_dis.returncode, 0, p_dis.stdout + p_dis.stderr)
            dis_d = parse_json_output(p_dis)
            self.assertFalse(dis_d["data"]["optional_skills"]["aico-write-markdown"])
            self.assertFalse(dis_d["data"]["optional_skills"]["aico-ticket-pr"])
            self.assertTrue(dis_d["data"]["optional_skills"]["aico-feedback"])
            for disabled in ("aico-write-markdown", "aico-ticket-pr"):
                self.assertFalse((repo / ".agents" / "skills" / disabled).exists())
                self.assertFalse((repo / ".claude" / "skills" / disabled).exists())
                self.assertFalse((repo / ".github" / "skills" / disabled).exists())
            # Backup originals remain untouched for offline restore
            self.assertTrue((repo / "management" / "templates" / "optional-skills" / "aico-ticket-pr.md").is_file())
            self.assertTrue((repo / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "SKILL.md").is_file())
            self.assertTrue((repo / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md").is_file())
            self.assertTrue((repo / ".agents" / "skills" / "aico-feedback" / "SKILL.md").is_file())

            p_doc_ok = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_ok.returncode, 0, p_doc_ok.stdout + p_doc_ok.stderr)

            # Drift 1: leftover disabled skill (including references/) in .agents/skills/ is caught by sync_agents --check & doctor
            leftover = repo / ".agents" / "skills" / "aico-write-markdown" / "SKILL.md"
            leftover_ref = repo / ".agents" / "skills" / "aico-write-markdown" / "references" / "stray.md"
            leftover_ref.parent.mkdir(parents=True, exist_ok=True)
            leftover.write_text("---\nname: aico-write-markdown\ndescription: stray\n---\n", encoding="utf-8")
            leftover_ref.write_text("# stray\n", encoding="utf-8")
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_doc_drift1 = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_drift1.returncode, 1)
            self.assertTrue(any("aico-write-markdown" in e for e in parse_json_output(p_doc_drift1)["errors"]))

            # sync_agents cleans up leftover disabled skill (references/ included)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            self.assertFalse((repo / ".agents" / "skills" / "aico-write-markdown").exists())

            # Drift 2: tampering an enabled optional skill is caught and restored from backup template
            fb_md = repo / ".agents" / "skills" / "aico-feedback" / "SKILL.md"
            tpl_fb = (repo / "management" / "templates" / "optional-skills" / "aico-feedback.md").read_text(encoding="utf-8")
            fb_md.write_text(tpl_fb + "\nTAMPERED\n", encoding="utf-8")
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            self.assertEqual(fb_md.read_text(encoding="utf-8"), tpl_fb)
            self.assertEqual(
                (repo / ".claude" / "skills" / "aico-feedback" / "SKILL.md").read_text(encoding="utf-8"),
                tpl_fb,
            )

            # Offline re-enable via init --enable-skills restores exact 2-layer content to all tool dirs
            p_en = run_script(repo, "init.py", "--enable-skills", "aico-write-markdown", "--json")
            self.assertEqual(p_en.returncode, 0, p_en.stdout + p_en.stderr)
            tpl_wm_skill = (
                repo / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "SKILL.md"
            ).read_text(encoding="utf-8")
            tpl_wm_guide = (
                repo / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            ).read_text(encoding="utf-8")
            for base_dir in (".agents", ".claude", ".github"):
                restored_skill = repo / base_dir / "skills" / "aico-write-markdown" / "SKILL.md"
                restored_guide = repo / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
                self.assertTrue(restored_skill.is_file())
                self.assertTrue(restored_guide.is_file())
                self.assertEqual(restored_skill.read_text(encoding="utf-8"), tpl_wm_skill)
                self.assertEqual(restored_guide.read_text(encoding="utf-8"), tpl_wm_guide)
            self.assertFalse((repo / ".agents" / "skills" / "aico-ticket-pr").exists())

            # Missing backup original triggers ERROR in doctor category 2 without crashing
            (repo / "management" / "templates" / "optional-skills" / "aico-archive.md").unlink()
            p_doc_miss = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_miss.returncode, 1)
            miss_d = parse_json_output(p_doc_miss)
            self.assertTrue(any("退避原本が存在しません" in e for e in miss_d["errors"]), miss_d["errors"])

    def test_optional_skills_regression_empty_subdir_and_init_prevalidation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(
                base / "regproj",
                integration_branch="main",
                tools="codex",
            )
            # Enable claude + copilot + codex, disable aico-write-markdown
            p_init = run_script(
                repo,
                "init.py",
                "--tools",
                "claude,codex,copilot",
                "--disable-skills",
                "aico-write-markdown",
                "--json",
            )
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)

            # Finding 001-A: disabled skill has BOTH a file and nested empty subdirs -> single sync cleans up completely
            for base_dir in (".agents", ".claude", ".github"):
                skill_root = repo / base_dir / "skills" / "aico-write-markdown"
                (skill_root / "references" / "nested").mkdir(parents=True, exist_ok=True)
                (skill_root / "SKILL.md").write_text("---\nname: aico-write-markdown\ndescription: stray\n---\n", encoding="utf-8")

            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_sync1 = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync1.returncode, 0, p_sync1.stdout + p_sync1.stderr)
            for base_dir in (".agents", ".claude", ".github"):
                self.assertFalse((repo / base_dir / "skills" / "aico-write-markdown").exists())
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)
            p_doc1 = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc1.returncode, 0, p_doc1.stdout + p_doc1.stderr)

            # Finding 001-B: disabled skill has ONLY an empty subdir -> single sync cleans up completely
            (repo / ".agents" / "skills" / "aico-write-markdown" / "empty_only").mkdir(parents=True, exist_ok=True)
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            self.assertFalse((repo / ".agents" / "skills" / "aico-write-markdown").exists())
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)

            # Finding 002-A: missing backup original (directory-type) prevents init.py from mutating manifest
            tpl_wm_dir = repo / "management" / "templates" / "optional-skills" / "aico-write-markdown"
            tpl_backup_dir = base / "wm_backup"
            shutil.move(str(tpl_wm_dir), str(tpl_backup_dir))
            manifest_path = repo / "management" / "aico-manifest.json"
            manifest_before = manifest_path.read_text(encoding="utf-8")
            p_fail_tpl = run_script(repo, "init.py", "--enable-skills", "aico-write-markdown", "--json")
            self.assertEqual(p_fail_tpl.returncode, 1)
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), manifest_before)
            shutil.move(str(tpl_backup_dir), str(tpl_wm_dir))

            # Finding 002-B: Broken CLAUDE.md prevents init.py from mutating manifest or writing pr_template,
            # while valid custom CLAUDE.md passes and receives the managed marker block at EOF
            self.assertEqual(run_script(repo, "init.py", "--tools", "codex").returncode, 0)
            claude_md = repo / "CLAUDE.md"
            claude_md.write_text("<!-- AICO:BEGIN -->\n@AGENTS.md\n", encoding="utf-8", newline="\n")
            manifest_before_claude = manifest_path.read_text(encoding="utf-8")
            pr_tpl = repo / ".github" / "pull_request_template.md"
            self.assertFalse(pr_tpl.exists())
            p_fail_claude = run_script(
                repo,
                "init.py",
                "--tools",
                "claude,codex",
                "--pr-template",
                ".github/pull_request_template.md",
                "--json",
            )
            self.assertEqual(p_fail_claude.returncode, 1)
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), manifest_before_claude)
            self.assertFalse(pr_tpl.exists())

            claude_md.write_text("# Custom CLAUDE instructions without markers\n", encoding="utf-8", newline="\n")
            p_ok_claude = run_script(
                repo,
                "init.py",
                "--tools",
                "claude,codex",
                "--pr-template",
                ".github/pull_request_template.md",
                "--json",
            )
            self.assertEqual(p_ok_claude.returncode, 0, p_ok_claude.stdout + p_ok_claude.stderr)
            self.assertEqual(
                claude_md.read_text(encoding="utf-8"),
                "# Custom CLAUDE instructions without markers\n\n<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n",
            )
            self.assertTrue(pr_tpl.is_file())

    def test_skill_overlay_injection_removal_dry_run_check_and_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(
                Path(td) / "overlayproj",
                integration_branch="main",
                tools="claude,codex,copilot",
            )
            review_md = repo / ".agents" / "skills" / "aico-review" / "SKILL.md"
            pr_md = repo / ".agents" / "skills" / "aico-ticket-pr" / "SKILL.md"
            discuss_md = repo / ".agents" / "skills" / "aico-discuss" / "SKILL.md"

            orig_review = review_md.read_bytes()
            orig_pr = pr_md.read_bytes()
            orig_discuss = discuss_md.read_bytes()

            ov_dir = repo / "management" / "custom" / "skills"
            ov_dir.mkdir(parents=True, exist_ok=True)
            (ov_dir / ".gitkeep").write_text("", encoding="utf-8")
            (ov_dir / "aico-review.md").write_text(
                "\n   \n## プロジェクト固有レビュー規約  \n\n  - `worker-high` を優先し `<!-- AICO:OVERRIDE:BEGIN -->` を本文中で言及可  \n\t\n",
                encoding="utf-8",
                newline="\n",
            )
            (ov_dir / "aico-ticket-pr.md").write_text(
                "## PR 固有ルール\n\n- 関連 Issue 番号を記載する。\n",
                encoding="utf-8",
                newline="\n",
            )

            # Before sync: --check fails, doctor detects Category 4 drift ERROR
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_doc_drift = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_drift.returncode, 1)
            doc_drift = parse_json_output(p_doc_drift)
            self.assertTrue(
                any("同期ドリフト" in e and "aico-review/SKILL.md" in e for e in doc_drift["errors"]),
                doc_drift["errors"],
            )

            # --dry-run must not mutate any files
            snap_before = snapshot_tree(repo)
            p_dry = run_script(repo, "sync_agents.py", "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertEqual(snapshot_tree(repo), snap_before)

            # Apply sync
            p_sync = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            sync_data = parse_json_output(p_sync)
            self.assertEqual(sync_data["warnings"], [])
            self.assertNotIn(".agents/skills/aico-discuss/SKILL.md", sync_data["changed_files"])
            self.assertEqual(discuss_md.read_bytes(), orig_discuss)
            self.assertNotIn("AICO:OVERRIDE", discuss_md.read_text(encoding="utf-8"))

            # Verify injection & mirror consistency across .agents, .claude, .github
            for skill_name, expected_snippet in (
                ("aico-review", "  - `worker-high` を優先し `<!-- AICO:OVERRIDE:BEGIN -->` を本文中で言及可  "),
                ("aico-ticket-pr", "- 関連 Issue 番号を記載する。"),
            ):
                ag_bytes = (repo / ".agents" / "skills" / skill_name / "SKILL.md").read_bytes()
                cl_bytes = (repo / ".claude" / "skills" / skill_name / "SKILL.md").read_bytes()
                gh_bytes = (repo / ".github" / "skills" / skill_name / "SKILL.md").read_bytes()
                self.assertEqual(ag_bytes, cl_bytes)
                self.assertEqual(ag_bytes, gh_bytes)
                txt = ag_bytes.decode("utf-8")
                self.assertIn("<!-- AICO:OVERRIDE:BEGIN -->\n\n", txt)
                self.assertIn(expected_snippet, txt)
                self.assertTrue(txt.endswith("\n\n<!-- AICO:OVERRIDE:END -->\n"))

            # Idempotency & clean doctor
            p_sync2 = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync2.returncode, 0)
            self.assertEqual(parse_json_output(p_sync2)["changed_files"], [])
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)
            p_doc_ok = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_ok.returncode, 0, p_doc_ok.stdout + p_doc_ok.stderr)
            doc_ok = parse_json_output(p_doc_ok)
            self.assertEqual(doc_ok["errors"], [])
            self.assertNotIn("checks", doc_ok["data"])
            # No Category 4/5/6/7 warnings either (only optional worker_models warnings if unset)
            cat4567_prefixes = (
                "[スキル・ワーカー同期] ",
                "[マーカー整合] ",
                "[記録・frontmatter・状態・相互参照] ",
                "[一覧鮮度・リンク・Markdown構造] ",
            )
            self.assertEqual(
                [w for w in doc_ok["warnings"] if w.startswith(cat4567_prefixes)],
                [],
                doc_ok["warnings"],
            )

            # Empty/whitespace-only overlay -> WARN + clean removal to original bytes
            (ov_dir / "aico-ticket-pr.md").write_text("  \n\t\n", encoding="utf-8", newline="\n")
            p_sync_empty = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync_empty.returncode, 0, p_sync_empty.stdout + p_sync_empty.stderr)
            empty_res = parse_json_output(p_sync_empty)
            self.assertEqual(empty_res["status"], "warn")
            self.assertTrue(any("空または空白のみ" in w for w in empty_res["warnings"]), empty_res["warnings"])
            for base_dir in (".agents", ".claude", ".github"):
                self.assertEqual((repo / base_dir / "skills" / "aico-ticket-pr" / "SKILL.md").read_bytes(), orig_pr)

            # Deleting overlay file -> drift then clean removal to byte-identical original
            (ov_dir / "aico-review.md").unlink()
            (ov_dir / "aico-ticket-pr.md").unlink()
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_sync_rm = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync_rm.returncode, 0, p_sync_rm.stdout + p_sync_rm.stderr)
            for base_dir in (".agents", ".claude", ".github"):
                self.assertEqual((repo / base_dir / "skills" / "aico-review" / "SKILL.md").read_bytes(), orig_review)
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)

    def test_skill_overlay_guards_warnings_and_doctor_non_aborting(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(
                base / "guardproj",
                integration_branch="main",
                tools="claude,codex,copilot",
            )
            # Disable optional skill aico-archive
            self.assertEqual(
                run_script(repo, "init.py", "--disable-skills", "aico-archive").returncode,
                0,
            )

            ov_dir = repo / "management" / "custom" / "skills"
            ov_dir.mkdir(parents=True, exist_ok=True)

            # 1. All WARN cases
            (ov_dir / "aico-archive.md").write_text("## disabled skill overlay\n", encoding="utf-8", newline="\n")
            (ov_dir / "aico-markdown-write.md").write_text("## obsolete skill overlay\n", encoding="utf-8", newline="\n")
            (ov_dir / "my-custom.md").write_text("## non-aico skill overlay\n", encoding="utf-8", newline="\n")
            (ov_dir / "notes.txt").write_text("not markdown\n", encoding="utf-8", newline="\n")
            (ov_dir / "aico-review").mkdir()
            (ov_dir / "aico-review" / "SKILL.md").write_text("## wrong nested layout\n", encoding="utf-8", newline="\n")
            (ov_dir / "aico-discuss.md").write_text(
                "# Top Heading\n\n```markdown\n# Fenced Heading\n```\n",
                encoding="utf-8",
                newline="\n",
            )

            p_sync_w = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync_w.returncode, 0, p_sync_w.stdout + p_sync_w.stderr)
            w_res = parse_json_output(p_sync_w)
            self.assertEqual(w_res["status"], "warn")
            joined_w = "\n".join(w_res["warnings"])
            for expected_kw in (
                "無効化されているスキル 'aico-archive'",
                "存在しないまたは廃止済みのスキル 'aico-markdown-write'",
                "非 aico-* スキル 'my-custom'",
                ".md 以外のファイル",
                "サブディレクトリ",
                "H1 見出し（# ）",
            ):
                self.assertIn(expected_kw, joined_w)
            # H1 warning overlay is still injected
            self.assertIn("# Top Heading", (repo / ".agents" / "skills" / "aico-discuss" / "SKILL.md").read_text(encoding="utf-8"))

            # Fenced-only H1 must NOT warn
            (ov_dir / "aico-discuss.md").write_text(
                "## Safe Heading\n\n```markdown\n# Fenced Only\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            p_sync_f = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync_f.returncode, 0)
            self.assertFalse(any("H1 見出し" in w for w in parse_json_output(p_sync_f)["warnings"]))

            # Doctor exits 0 with WARN, exits 1 with --strict; Category 6/7 do NOT complain about custom/skills/
            p_doc_w = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_w.returncode, 0, p_doc_w.stdout + p_doc_w.stderr)
            doc_w = parse_json_output(p_doc_w)
            self.assertEqual(doc_w["errors"], [])
            self.assertNotIn("checks", doc_w["data"])
            cat67_prefixes = (
                "[記録・frontmatter・状態・相互参照] ",
                "[一覧鮮度・リンク・Markdown構造] ",
            )
            self.assertEqual(
                [w for w in doc_w["warnings"] if w.startswith(cat67_prefixes)],
                [],
                doc_w["warnings"],
            )
            self.assertEqual(run_script(repo, "doctor.py", "--strict", "--json").returncode, 1)

            # 2. Input guard priority & fail-closed ERRORs + doctor non-aborting collection
            # Input guard on a nonexistent skill name MUST be ERROR (before target skill check)
            (ov_dir / "aico-nonexistent-crlf.md").write_bytes("## crlf\r\n".encode("utf-8"))
            (ov_dir / "aico-nonexistent-bom.md").write_bytes(b"\xef\xbb\xbf## bom\n")
            (ov_dir / "aico-nonexistent-marker.md").write_text(
                "```markdown\n<!-- AICO:BEGIN -->\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            outside_file = base / "outside_secret.md"
            outside_file.write_text("## secret\n", encoding="utf-8", newline="\n")
            ext_link = ov_dir / "aico-review.md"
            broken_link = ov_dir / "aico-ticket-plan.md"
            symlink_supported = True
            try:
                ext_link.symlink_to(outside_file)
                broken_link.symlink_to(ov_dir / "does-not-exist.md")
            except OSError:
                symlink_supported = False

            # Corrupt TWO SKILL.md files (one core, one enabled optional) simultaneously
            core_corrupt = repo / ".agents" / "skills" / "aico-create-ticket" / "SKILL.md"
            opt_corrupt = repo / ".agents" / "skills" / "aico-feedback" / "SKILL.md"
            core_corrupt.write_text(
                core_corrupt.read_text(encoding="utf-8") + "\n<!-- AICO:OVERRIDE:BEGIN -->\nunclosed\n",
                encoding="utf-8",
                newline="\n",
            )
            opt_corrupt.write_text(
                opt_corrupt.read_text(encoding="utf-8")
                + "\n<!-- AICO:OVERRIDE:BEGIN -->\n\n## ok\n\n<!-- AICO:OVERRIDE:END -->\ntrailing garbage\n",
                encoding="utf-8",
                newline="\n",
            )

            # sync_agents.py is fail-closed (exit 1, zero modifications)
            snap_err = snapshot_tree(repo)
            self.assertEqual(run_script(repo, "sync_agents.py", "--json").returncode, 1)
            self.assertEqual(snapshot_tree(repo), snap_err)

            # doctor.py collects ALL errors without aborting and without duplicating across categories
            p_doc_err = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_err.returncode, 1)
            doc_err = parse_json_output(p_doc_err)
            self.assertNotIn("checks", doc_err["data"])
            cat4_errs = [e for e in doc_err["errors"] if e.startswith("[スキル・ワーカー同期] ")]
            cat5_errs = [e for e in doc_err["errors"] if e.startswith("[マーカー整合] ")]
            cat6_errs = [e for e in doc_err["errors"] if e.startswith("[記録・frontmatter・状態・相互参照] ")]
            cat7_errs = [e for e in doc_err["errors"] if e.startswith("[一覧鮮度・リンク・Markdown構造] ")]

            joined_cat4 = "\n".join(cat4_errs)
            self.assertIn("aico-nonexistent-crlf.md", joined_cat4)
            self.assertIn("aico-nonexistent-bom.md", joined_cat4)
            self.assertIn("aico-nonexistent-marker.md", joined_cat4)
            if symlink_supported:
                self.assertIn("aico-review.md", joined_cat4)
                self.assertIn("aico-ticket-plan.md", joined_cat4)
            # SKILL.md AICO:OVERRIDE corruption reported in Cat 5 (BOTH skills), NOT duplicated in Cat 4
            self.assertFalse(any("AICO:OVERRIDE" in m for m in cat4_errs), cat4_errs)
            joined_cat5 = "\n".join(cat5_errs)
            self.assertIn("aico-create-ticket/SKILL.md", joined_cat5)
            self.assertIn("aico-feedback/SKILL.md", joined_cat5)
            # custom/skills/ completely excluded from Cat 6 & Cat 7 (no double reporting or symlink bypass)
            self.assertEqual(cat6_errs, [], cat6_errs)
            self.assertEqual(cat7_errs, [], cat7_errs)


    def test_skill_overlay_review_regressions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(base / "ovreg", integration_branch="main")
            custom_dir = repo / "management" / "custom"
            custom_skills = custom_dir / "skills"
            custom_skills.mkdir(parents=True, exist_ok=True)

            # Inject overlays into both core and optional skills first
            (custom_skills / "aico-review.md").write_text("## 追加観点\n\n- 境界条件を確認する\n", encoding="utf-8", newline="\n")
            (custom_skills / "aico-feedback.md").write_text("## 補足\n\n- 社内管理番号を付記する\n", encoding="utf-8", newline="\n")
            p_sync = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)

            # [Finding 003] UTF-8 BOM in existing core SKILL.md -> cleaned & idempotent (no infinite drift loop)
            rev_md = repo / ".agents" / "skills" / "aico-review" / "SKILL.md"
            rev_md.write_bytes(b"\xef\xbb\xbf" + rev_md.read_bytes())
            p_chk_bom = run_script(repo, "sync_agents.py", "--check", "--json")
            self.assertEqual(p_chk_bom.returncode, 1)
            p_fix_bom = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_fix_bom.returncode, 0, p_fix_bom.stdout + p_fix_bom.stderr)
            for target_md in (
                rev_md,
                repo / ".claude" / "skills" / "aico-review" / "SKILL.md",
                repo / ".github" / "skills" / "aico-review" / "SKILL.md",
            ):
                self.assertFalse(target_md.read_bytes().startswith(b"\xef\xbb\xbf"), str(target_md))
            p_chk_after = run_script(repo, "sync_agents.py", "--check", "--json")
            self.assertEqual(p_chk_after.returncode, 0, p_chk_after.stdout + p_chk_after.stderr)

            # [Finding 004] custom/skills/CLAUDE.md warning remediation must NOT misclassify as root CLAUDE.md
            claude_ov = custom_skills / "CLAUDE.md"
            claude_ov.write_text("## 誤配置\n\n- テスト\n", encoding="utf-8", newline="\n")
            p_doc_claude = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_claude.returncode, 0, p_doc_claude.stdout + p_doc_claude.stderr)
            doc_claude = parse_json_output(p_doc_claude)
            self.assertNotIn("checks", doc_claude["data"])
            claude_warns = [
                w for w in doc_claude["warnings"]
                if w.startswith("[スキル・ワーカー同期] ") and "custom/skills/CLAUDE.md" in w
            ]
            self.assertEqual(len(claude_warns), 1, doc_claude)
            claude_rem = doc_claude["data"]["remediations"][claude_warns[0]]
            self.assertIn("custom/skills/", claude_rem)
            self.assertNotIn("CLAUDE.md の状態を確認し、不要であれば削除してください", claude_rem)
            self.assertNotIn("CLAUDE.md の内容を確認し、不要であれば削除してください", claude_rem)
            claude_ov.unlink()

            # [Finding 002] custom/skills replaced with regular file -> ONLY dir error, NO spurious drift on existing overlays
            shutil.rmtree(custom_skills)
            custom_skills.write_text("not a dir\n", encoding="utf-8", newline="\n")
            p_doc_file = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_file.returncode, 1)
            doc_file = parse_json_output(p_doc_file)
            self.assertNotIn("checks", doc_file["data"])
            cat4_file_errs = [
                e.removeprefix("[スキル・ワーカー同期] ")
                for e in doc_file["errors"]
                if e.startswith("[スキル・ワーカー同期] ")
            ]
            self.assertTrue(any("ディレクトリではなくファイルが存在します" in m for m in cat4_file_errs), cat4_file_errs)
            self.assertFalse(any(m.startswith("同期ドリフト:") for m in cat4_file_errs), cat4_file_errs)
            custom_skills.unlink()

            # [Finding 001] Parent custom dir as external symlink or broken symlink -> rejected & no spurious drift
            outside_custom = base / "outside_custom"
            (outside_custom / "skills").mkdir(parents=True)
            (outside_custom / "skills" / "aico-review.md").write_text("## 外部\n\n- 脱出テスト\n", encoding="utf-8", newline="\n")
            shutil.rmtree(custom_dir)
            symlink_ok = True
            try:
                custom_dir.symlink_to(outside_custom)
            except OSError:
                symlink_ok = False

            if symlink_ok:
                snap_ext = snapshot_tree(repo)
                p_ext_sync = run_script(repo, "sync_agents.py", "--json")
                self.assertEqual(p_ext_sync.returncode, 1)
                self.assertEqual(snapshot_tree(repo), snap_ext)
                self.assertNotIn("脱出テスト", rev_md.read_text(encoding="utf-8"))

                p_doc_ext = run_script(repo, "doctor.py", "--json")
                self.assertEqual(p_doc_ext.returncode, 1)
                doc_ext = parse_json_output(p_doc_ext)
                self.assertNotIn("checks", doc_ext["data"])
                cat4_ext_errs = [
                    e for e in doc_ext["errors"]
                    if e.startswith("[スキル・ワーカー同期] ")
                ]
                self.assertTrue(
                    any("リポジトリ外を参照するシンボリックリンク" in e for e in cat4_ext_errs),
                    cat4_ext_errs,
                )
                self.assertTrue(
                    any("custom/skills/" in doc_ext["data"]["remediations"].get(e, "") for e in cat4_ext_errs),
                    doc_ext,
                )
                self.assertFalse(
                    any(e.removeprefix("[スキル・ワーカー同期] ").startswith("同期ドリフト:") for e in cat4_ext_errs),
                    cat4_ext_errs,
                )

                # Broken parent custom symlink
                custom_dir.unlink()
                custom_dir.symlink_to(repo / "management" / "does-not-exist-custom")
                p_broken_sync = run_script(repo, "sync_agents.py", "--json")
                self.assertEqual(p_broken_sync.returncode, 1)
                p_doc_broken = run_script(repo, "doctor.py", "--json")
                self.assertEqual(p_doc_broken.returncode, 1)
                doc_broken = parse_json_output(p_doc_broken)
                self.assertNotIn("checks", doc_broken["data"])
                cat4_broken_errs = [
                    e.removeprefix("[スキル・ワーカー同期] ")
                    for e in doc_broken["errors"]
                    if e.startswith("[スキル・ワーカー同期] ")
                ]
                self.assertTrue(any("破損シンボリックリンク" in m for m in cat4_broken_errs), cat4_broken_errs)
                self.assertFalse(any(m.startswith("同期ドリフト:") for m in cat4_broken_errs), cat4_broken_errs)

    def test_dir_optional_skill_references_drift_orphan_empty_dir_and_backup_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(
                Path(td) / "dir_opt_drift",
                integration_branch="main",
                tools="claude,codex,copilot",
            )
            opt_wm_dir = repo / "management" / "templates" / "optional-skills" / "aico-write-markdown"
            orig_guide_bytes = (opt_wm_dir / "references" / "writing-guide.md").read_bytes()

            # 1. Tamper, delete, CRLF, and BOM on deployed references/writing-guide.md across .agents, .claude, .github
            ag_guide = repo / ".agents" / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            cl_guide = repo / ".claude" / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            gh_guide = repo / ".github" / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"

            ag_guide.write_text("# Tampered\n", encoding="utf-8", newline="\n")
            cl_guide.unlink()
            gh_guide.write_bytes(orig_guide_bytes.replace(b"\n", b"\r\n"))

            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_doc1 = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc1.returncode, 1)
            errs1 = "\n".join(parse_json_output(p_doc1)["errors"])
            self.assertIn(".agents/skills/aico-write-markdown/references/writing-guide.md", errs1)
            self.assertIn(".claude/skills/aico-write-markdown/references/writing-guide.md", errs1)
            self.assertIn(".github/skills/aico-write-markdown/references/writing-guide.md", errs1)

            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            for g in (ag_guide, cl_guide, gh_guide):
                self.assertEqual(g.read_bytes(), orig_guide_bytes)

            # BOM injection in all 3 directories is detected and normalized
            for g in (ag_guide, cl_guide, gh_guide):
                g.write_bytes(b"\xef\xbb\xbf" + orig_guide_bytes)
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            self.assertEqual(run_script(repo, "doctor.py").returncode, 1)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            for g in (ag_guide, cl_guide, gh_guide):
                self.assertEqual(g.read_bytes(), orig_guide_bytes)

            # 2. Orphan file (references/orphan.md) and empty subdirectories across all 3 directories
            for base_dir in (".agents", ".claude", ".github"):
                skill_root = repo / base_dir / "skills" / "aico-write-markdown"
                (skill_root / "references" / "orphan.md").write_text("# orphan\n", encoding="utf-8", newline="\n")
                (skill_root / "references" / "empty_sub").mkdir(parents=True, exist_ok=True)
                (skill_root / "extra_empty").mkdir(parents=True, exist_ok=True)

            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_doc2 = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc2.returncode, 1)
            errs2 = "\n".join(parse_json_output(p_doc2)["errors"])
            for base_dir in (".agents", ".claude", ".github"):
                self.assertIn(f"{base_dir}/skills/aico-write-markdown/references/orphan.md", errs2)
                self.assertIn(f"{base_dir}/skills/aico-write-markdown/references/empty_sub", errs2)
                self.assertIn(f"{base_dir}/skills/aico-write-markdown/extra_empty", errs2)

            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            for base_dir in (".agents", ".claude", ".github"):
                skill_root = repo / base_dir / "skills" / "aico-write-markdown"
                self.assertFalse((skill_root / "references" / "orphan.md").exists())
                self.assertFalse((skill_root / "references" / "empty_sub").exists())
                self.assertFalse((skill_root / "extra_empty").exists())
                self.assertEqual((skill_root / "references" / "writing-guide.md").read_bytes(), orig_guide_bytes)
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)
            self.assertEqual(run_script(repo, "doctor.py").returncode, 0)

            # 3. Backup original anomalies -> fail-closed ERROR without mutating manifest or deployed tree
            manifest_path = repo / "management" / "aico-manifest.json"

            # 3a. Conflict: both aico-write-markdown.md and aico-write-markdown/ exist
            conflict_md = repo / "management" / "templates" / "optional-skills" / "aico-write-markdown.md"
            conflict_md.write_text("---\nname: aico-write-markdown\ndescription: dup\n---\n", encoding="utf-8", newline="\n")
            snap_conflict = snapshot_tree(repo)
            manifest_before = manifest_path.read_text(encoding="utf-8")

            p_doc_conf = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_conf.returncode, 1)
            self.assertTrue(any("競合" in e for e in parse_json_output(p_doc_conf)["errors"]))
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 1)
            self.assertEqual(run_script(repo, "init.py", "--disable-skills", "aico-archive").returncode, 1)
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), manifest_before)
            self.assertEqual(snapshot_tree(repo), snap_conflict)
            conflict_md.unlink()

            # 3b. Missing SKILL.md inside directory-type backup original
            skill_md_backup = opt_wm_dir / "SKILL.md"
            skill_md_bytes = skill_md_backup.read_bytes()
            skill_md_backup.unlink()
            snap_miss = snapshot_tree(repo)

            p_doc_miss = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_miss.returncode, 1)
            self.assertTrue(any("SKILL.md が存在しません" in e for e in parse_json_output(p_doc_miss)["errors"]))
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 1)
            self.assertEqual(run_script(repo, "init.py", "--disable-skills", "aico-archive").returncode, 1)
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), manifest_before)
            self.assertEqual(snapshot_tree(repo), snap_miss)
            skill_md_backup.write_bytes(skill_md_bytes)

    def test_dir_optional_skill_overlay_targets_only_skill_md(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(
                Path(td) / "dir_opt_overlay",
                integration_branch="main",
                tools="claude,codex,copilot",
            )
            opt_wm_dir = repo / "management" / "templates" / "optional-skills" / "aico-write-markdown"
            orig_skill_bytes = (opt_wm_dir / "SKILL.md").read_bytes()
            orig_guide_bytes = (opt_wm_dir / "references" / "writing-guide.md").read_bytes()

            ov_file = repo / "management" / "custom" / "skills" / "aico-write-markdown.md"
            ov_file.parent.mkdir(parents=True, exist_ok=True)
            ov_file.write_text("## プロジェクト固有 Markdown 規約\n\n- 見出しは 3 階層までとする。\n", encoding="utf-8", newline="\n")

            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_sync = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            self.assertEqual(parse_json_output(p_sync)["warnings"], [])

            for base_dir in (".agents", ".claude", ".github"):
                deployed_skill = repo / base_dir / "skills" / "aico-write-markdown" / "SKILL.md"
                deployed_guide = repo / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
                skill_text = deployed_skill.read_text(encoding="utf-8")
                self.assertIn("<!-- AICO:OVERRIDE:BEGIN -->", skill_text)
                self.assertIn("- 見出しは 3 階層までとする。", skill_text)
                self.assertEqual(deployed_guide.read_bytes(), orig_guide_bytes)
                self.assertNotIn("AICO:OVERRIDE", deployed_guide.read_text(encoding="utf-8"))

            p_doc = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout + p_doc.stderr)

            # Removing overlay reversibly restores SKILL.md to original bytes across all 3 tool dirs
            ov_file.unlink()
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            for base_dir in (".agents", ".claude", ".github"):
                self.assertEqual((repo / base_dir / "skills" / "aico-write-markdown" / "SKILL.md").read_bytes(), orig_skill_bytes)
                self.assertEqual(
                    (repo / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md").read_bytes(),
                    orig_guide_bytes,
                )
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)

    def test_compact_json_and_pretty_output_including_errors(self) -> None:
        def _assert_compact(proc) -> dict:
            raw = proc.stdout
            self.assertTrue(raw.endswith("\n"), repr(raw))
            stripped = raw[:-1]
            self.assertNotIn("\n", stripped, repr(raw))
            parsed = parse_json_output(proc)
            self.assertEqual(
                stripped,
                json.dumps(parsed, ensure_ascii=False, separators=(",", ":")),
                repr(raw),
            )
            return parsed

        def _assert_pretty(proc) -> dict:
            raw = proc.stdout
            self.assertTrue(raw.endswith("\n"), repr(raw))
            stripped = raw[:-1]
            self.assertIn("\n", stripped, repr(raw))
            parsed = parse_json_output(proc)
            self.assertEqual(
                stripped,
                json.dumps(parsed, ensure_ascii=False, indent=2),
                repr(raw),
            )
            return parsed

        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "jsonfmt", integration_branch="main")

            # init.py: --json, standalone --pretty (non-interactive), and --json --pretty
            p_init_j = run_script(repo, "init.py", "--json")
            self.assertEqual(p_init_j.returncode, 0, p_init_j.stdout + p_init_j.stderr)
            d_init_j = _assert_compact(p_init_j)
            self.assertEqual(d_init_j["data"]["integration_branch"], "main")

            p_init_p = run_script(repo, "init.py", "--pretty")
            self.assertEqual(p_init_p.returncode, 0, p_init_p.stdout + p_init_p.stderr)
            d_init_p = _assert_pretty(p_init_p)
            self.assertEqual(d_init_p["data"]["integration_branch"], "main")

            p_init_jp = run_script(repo, "init.py", "--json", "--pretty")
            self.assertEqual(p_init_jp.returncode, 0, p_init_jp.stdout + p_init_jp.stderr)
            _assert_pretty(p_init_jp)

            # doctor.py
            p_doc_j = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_j.returncode, 0, p_doc_j.stdout + p_doc_j.stderr)
            _assert_compact(p_doc_j)

            p_doc_p = run_script(repo, "doctor.py", "--pretty")
            self.assertEqual(p_doc_p.returncode, 0, p_doc_p.stdout + p_doc_p.stderr)
            _assert_pretty(p_doc_p)

            p_doc_jp = run_script(repo, "doctor.py", "--json", "--pretty")
            self.assertEqual(p_doc_jp.returncode, 0, p_doc_jp.stdout + p_doc_jp.stderr)
            _assert_pretty(p_doc_jp)

            # create_discussion.py
            p_disc_j = run_script(repo, "create_discussion.py", "--slug", "j1", "--title", "議論1", "--json")
            self.assertEqual(p_disc_j.returncode, 0, p_disc_j.stdout + p_disc_j.stderr)
            _assert_compact(p_disc_j)

            p_disc_p = run_script(repo, "create_discussion.py", "--slug", "p1", "--title", "議論2", "--pretty")
            self.assertEqual(p_disc_p.returncode, 0, p_disc_p.stdout + p_disc_p.stderr)
            _assert_pretty(p_disc_p)

            p_disc_jp = run_script(
                repo, "create_discussion.py", "--slug", "jp1", "--title", "議論3", "--json", "--pretty"
            )
            self.assertEqual(p_disc_jp.returncode, 0, p_disc_jp.stdout + p_disc_jp.stderr)
            _assert_pretty(p_disc_jp)

            # ticket_status.py
            p_st_j = run_script(repo, "ticket_status.py", "--json")
            self.assertEqual(p_st_j.returncode, 0, p_st_j.stdout + p_st_j.stderr)
            _assert_compact(p_st_j)

            p_st_p = run_script(repo, "ticket_status.py", "--pretty")
            self.assertEqual(p_st_p.returncode, 0, p_st_p.stdout + p_st_p.stderr)
            _assert_pretty(p_st_p)

            p_st_jp = run_script(repo, "ticket_status.py", "--json", "--pretty")
            self.assertEqual(p_st_jp.returncode, 0, p_st_jp.stdout + p_st_jp.stderr)
            _assert_pretty(p_st_jp)

            # run_cli error handling: AicoUsageError (exit 2)
            p_u_j = run_script(repo, "update_frontmatter.py", "--file", "dummy.md", "--json")
            self.assertEqual(p_u_j.returncode, 2)
            du_j = _assert_compact(p_u_j)
            self.assertEqual(du_j["status"], "error")
            self.assertGreaterEqual(len(du_j["errors"]), 1)

            p_u_p = run_script(repo, "update_frontmatter.py", "--file", "dummy.md", "--pretty")
            self.assertEqual(p_u_p.returncode, 2)
            du_p = _assert_pretty(p_u_p)
            self.assertEqual(du_p["status"], "error")
            self.assertGreaterEqual(len(du_p["errors"]), 1)

            p_u_jp = run_script(repo, "update_frontmatter.py", "--file", "dummy.md", "--json", "--pretty")
            self.assertEqual(p_u_jp.returncode, 2)
            _assert_pretty(p_u_jp)

            # run_cli error handling: AicoError (exit 1)
            p_e_j = run_script(
                repo, "update_frontmatter.py", "--file", "does-not-exist.md", "--set", "status=done", "--json"
            )
            self.assertEqual(p_e_j.returncode, 1)
            de_j = _assert_compact(p_e_j)
            self.assertEqual(de_j["status"], "error")
            self.assertGreaterEqual(len(de_j["errors"]), 1)

            p_e_p = run_script(
                repo, "update_frontmatter.py", "--file", "does-not-exist.md", "--set", "status=done", "--pretty"
            )
            self.assertEqual(p_e_p.returncode, 1)
            de_p = _assert_pretty(p_e_p)
            self.assertEqual(de_p["status"], "error")
            self.assertGreaterEqual(len(de_p["errors"]), 1)

            p_e_jp = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                "does-not-exist.md",
                "--set",
                "status=done",
                "--json",
                "--pretty",
            )
            self.assertEqual(p_e_jp.returncode, 1)
            _assert_pretty(p_e_jp)

    def test_doctor_slim_json_worker_models_agg_remediations_and_all_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(
                Path(td) / "docslim",
                integration_branch="main",
                tools="claude,codex,antigravity,copilot",
            )

            # 1. Initial unset worker_models -> 1 aggregated WARN, no data.checks, remediation present
            p_init = run_script(repo, "doctor.py", "--strict", "--json")
            self.assertEqual(p_init.returncode, 1)
            d_init = parse_json_output(p_init)
            self.assertEqual(d_init["status"], "warn")
            self.assertEqual(d_init["errors"], [])
            self.assertNotIn("checks", d_init["data"])
            wm_warns = [
                w
                for w in d_init["warnings"]
                if w.startswith("[マニフェスト・ワーカー設定] ") and "worker_models" in w
            ]
            self.assertEqual(len(wm_warns), 1, d_init["warnings"])
            self.assertIn("21 件", wm_warns[0])
            self.assertIn("claude: 6, codex: 6, antigravity: 3, copilot: 6", wm_warns[0])
            self.assertIn(wm_warns[0], d_init["data"]["remediations"])
            rem_text = "\n".join(d_init["data"]["remediations"].values())
            self.assertIn("tools/aico init", rem_text)
            self.assertIn("tools/aico sync_agents", rem_text)
            self.assertNotIn("tools/aico.sh", rem_text)
            self.assertNotIn("tools/aico.{sh,bat}", rem_text)
            self.assertEqual(d_init["data"]["summary"]["warn"], len(d_init["warnings"]))
            self.assertEqual(d_init["data"]["summary"]["error"], len(d_init["errors"]))

            # 2. Human-readable text output without flags
            p_txt = run_script(repo, "doctor.py")
            self.assertEqual(p_txt.returncode, 0, p_txt.stdout + p_txt.stderr)
            self.assertIn("[OK]", p_txt.stdout)
            self.assertIn("[WARN]", p_txt.stdout)
            for cat in (
                "実行環境",
                "マニフェスト・ワーカー設定",
                "コンテキスト・配置構造",
                "スキル・ワーカー同期",
                "マーカー整合",
                "記録・frontmatter・状態・相互参照",
                "一覧鮮度・リンク・Markdown構造",
            ):
                self.assertIn(f"({cat})", p_txt.stdout)
            self.assertEqual(p_txt.stdout.count("worker_models に未設定項目が 21 件あります"), 1, p_txt.stdout)

            # 3. Populate all worker_models -> sync -> clean state
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            for t in m["tools"]:
                for lvl in ("high", "middle", "low"):
                    m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                    m["worker_models"][t][lvl]["effort"] = lvl
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)

            p_clean = run_script(repo, "doctor.py", "--strict", "--json")
            d_clean = parse_json_output(p_clean)
            self.assertNotIn("checks", d_clean["data"])
            if shutil.which("uv") is not None:
                self.assertEqual(p_clean.returncode, 0, json.dumps(d_clean, ensure_ascii=False, indent=2))
                self.assertEqual(d_clean["errors"], [])
                self.assertEqual(d_clean["warnings"], [])
                self.assertNotIn("remediations", d_clean["data"])

            # 4. --all-checks --json includes data.checks with OK items matching summary
            p_all = run_script(repo, "doctor.py", "--all-checks", "--json")
            d_all = parse_json_output(p_all)
            self.assertIn("checks", d_all["data"])
            checks = d_all["data"]["checks"]
            ok_items = [c for c in checks if c["level"] == "OK"]
            self.assertGreater(len(ok_items), 0)
            self.assertEqual(len(ok_items), d_all["data"]["summary"]["ok"])
            self.assertEqual(sum(1 for c in checks if c["level"] == "WARN"), d_all["data"]["summary"]["warn"])
            self.assertEqual(sum(1 for c in checks if c["level"] == "ERROR"), d_all["data"]["summary"]["error"])

            # 5. Only ERROR with empty remediation -> remediations key omitted
            p_disc = run_script(
                repo, "create_discussion.py", "--slug", "bad-ts", "--title", "不正日時テスト", "--json"
            )
            self.assertEqual(p_disc.returncode, 0, p_disc.stdout + p_disc.stderr)
            self.assertEqual(run_script(repo, "rebuild_indexes.py").returncode, 0)
            disc_path = repo / parse_json_output(p_disc)["path"]
            disc_lines = disc_path.read_text(encoding="utf-8").splitlines()
            for idx, ln in enumerate(disc_lines):
                if ln.startswith("created:"):
                    disc_lines[idx] = "created: bad"
                    break
            disc_path.write_text("\n".join(disc_lines) + "\n", encoding="utf-8", newline="\n")

            p_err = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_err.returncode, 1)
            d_err = parse_json_output(p_err)
            self.assertNotIn("checks", d_err["data"])
            self.assertEqual(d_err["status"], "error")
            self.assertEqual(len(d_err["errors"]), 1, d_err["errors"])
            self.assertTrue(
                d_err["errors"][0].startswith("[記録・frontmatter・状態・相互参照] "),
                d_err["errors"],
            )
            self.assertEqual(d_err["data"]["summary"]["error"], 1)
            self.assertEqual(d_err["data"]["summary"]["warn"], len(d_err["warnings"]))
            if shutil.which("uv") is not None:
                self.assertEqual(d_err["warnings"], [])
                self.assertNotIn("remediations", d_err["data"])

    def test_sync_agents_slim_json_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "syncslim", integration_branch="main")

            # Introduce both deletion (disable aico-archive in manifest) and addition (missing aico-review copy);
            # non-aico custom skill must remain unsynced
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            m["optional_skills"]["aico-archive"] = False
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "aico-review" / "SKILL.md").unlink()

            custom_skill = repo / ".agents" / "skills" / "my-custom" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text(
                "---\nname: my-custom\ndescription: Custom skill\n---\n\n# my-custom\n",
                encoding="utf-8",
                newline="\n",
            )

            # --check with drift -> drift_count present, drifts absent, errors populated
            p_chk1 = run_script(repo, "sync_agents.py", "--check", "--json")
            self.assertEqual(p_chk1.returncode, 1)
            d_chk1 = parse_json_output(p_chk1)
            self.assertEqual(d_chk1["status"], "error")
            self.assertNotIn("drifts", d_chk1["data"])
            self.assertEqual(d_chk1["data"]["only"], "all")
            self.assertTrue(d_chk1["data"]["check"])
            self.assertGreater(d_chk1["data"]["drift_count"], 0)
            self.assertEqual(d_chk1["data"]["drift_count"], len(d_chk1["errors"]))

            # --dry-run -> changed_count / deleted_count present, changed / deleted absent, no disk mutation
            p_dry = run_script(repo, "sync_agents.py", "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            d_dry = parse_json_output(p_dry)
            self.assertNotIn("changed", d_dry["data"])
            self.assertNotIn("deleted", d_dry["data"])
            self.assertTrue(d_dry["data"]["dry_run"])
            self.assertEqual(d_dry["data"]["only"], "all")
            self.assertGreater(d_dry["data"]["changed_count"], 0)
            self.assertGreater(d_dry["data"]["deleted_count"], 0)
            self.assertEqual(
                d_dry["data"]["changed_count"] + d_dry["data"]["deleted_count"],
                len(d_dry["changed_files"]),
            )
            self.assertFalse((repo / ".claude" / "skills" / "my-custom" / "SKILL.md").exists())
            self.assertTrue((repo / ".agents" / "skills" / "aico-archive" / "SKILL.md").is_file())

            # Normal run -> changed_count / deleted_count present, changed / deleted absent
            p_sync = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            d_sync = parse_json_output(p_sync)
            self.assertNotIn("changed", d_sync["data"])
            self.assertNotIn("deleted", d_sync["data"])
            self.assertFalse(d_sync["data"]["dry_run"])
            self.assertEqual(d_sync["data"]["only"], "all")
            self.assertGreater(d_sync["data"]["changed_count"], 0)
            self.assertGreater(d_sync["data"]["deleted_count"], 0)
            self.assertEqual(
                d_sync["data"]["changed_count"] + d_sync["data"]["deleted_count"],
                len(d_sync["changed_files"]),
            )

            # --check after sync -> drift_count == 0, drifts absent, notices present
            p_chk0 = run_script(repo, "sync_agents.py", "--check", "--json")
            self.assertEqual(p_chk0.returncode, 0, p_chk0.stdout + p_chk0.stderr)
            d_chk0 = parse_json_output(p_chk0)
            self.assertEqual(d_chk0["status"], "ok")
            self.assertEqual(d_chk0["errors"], [])
            self.assertNotIn("drifts", d_chk0["data"])
            self.assertEqual(d_chk0["data"], {"only": "all", "check": True, "drift_count": 0, "notices": []})

    def test_update_changed_files_slim_json_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "cfslim", integration_branch="main", commit=False)
            src_dir = repo / "src"
            src_dir.mkdir()
            rename_body = "".join(f"def line_{i}():\n    return {i}\n" for i in range(1, 16))
            (src_dir / "to_rename.py").write_text(rename_body, encoding="utf-8", newline="\n")
            (src_dir / "to_modify.py").write_text("VALUE = 1\n", encoding="utf-8", newline="\n")
            (src_dir / "to_delete.py").write_text("OLD = True\n", encoding="utf-8", newline="\n")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: install and seed src")

            p_t = run_script(repo, "create_ticket.py", "--slug", "cf-slim", "--title", "変更一覧テスト", "--json")
            self.assertEqual(p_t.returncode, 0, p_t.stdout + p_t.stderr)
            t_data = parse_json_output(p_t)
            git(repo, "checkout", "-b", t_data["data"]["branch"])

            # 1. Zero changes: default omits entries; --dry-run and --verbose include entries: []
            p_zero = run_script(repo, "update_changed_files.py", "--json")
            self.assertEqual(p_zero.returncode, 0, p_zero.stdout + p_zero.stderr)
            d_zero = parse_json_output(p_zero)
            self.assertNotIn("entries", d_zero["data"])
            self.assertEqual(d_zero["data"]["count"], 0)
            self.assertEqual(d_zero["data"]["counts"], {"A": 0, "M": 0, "D": 0, "R": 0})
            self.assertFalse(d_zero["data"]["dry_run"])

            for extra_flag in ("--dry-run", "--verbose"):
                p_zv = run_script(repo, "update_changed_files.py", extra_flag, "--json")
                self.assertEqual(p_zv.returncode, 0, p_zv.stdout + p_zv.stderr)
                d_zv = parse_json_output(p_zv)
                self.assertEqual(d_zv["data"]["entries"], [])
                self.assertEqual(d_zv["data"]["count"], 0)
                self.assertEqual(d_zv["data"]["counts"], {"A": 0, "M": 0, "D": 0, "R": 0})

            # 2. Mixed A / M / D / R
            git(repo, "mv", "src/to_rename.py", "src/renamed.py")
            (src_dir / "to_modify.py").write_text("VALUE = 2\n", encoding="utf-8", newline="\n")
            git(repo, "rm", "src/to_delete.py")
            (src_dir / "added.py").write_text("NEW = 1\n", encoding="utf-8", newline="\n")
            git(repo, "add", "src/added.py", "src/to_modify.py")
            git(repo, "commit", "-m", "feat: add modify delete rename")

            p_mix = run_script(repo, "update_changed_files.py", "--json")
            self.assertEqual(p_mix.returncode, 0, p_mix.stdout + p_mix.stderr)
            d_mix = parse_json_output(p_mix)
            self.assertNotIn("entries", d_mix["data"])
            self.assertEqual(d_mix["data"]["counts"], {"A": 1, "M": 1, "D": 1, "R": 1})
            self.assertEqual(d_mix["data"]["count"], sum(d_mix["data"]["counts"].values()))
            self.assertEqual(d_mix["data"]["count"], 4)

            expected_entries = [
                {"status": "A", "path": "src/added.py"},
                {"status": "D", "path": "src/to_delete.py"},
                {"status": "M", "path": "src/to_modify.py"},
                {"status": "R", "path": "src/to_rename.py -> src/renamed.py"},
            ]
            for extra_flag in ("--dry-run", "--verbose"):
                p_mv = run_script(repo, "update_changed_files.py", extra_flag, "--json")
                self.assertEqual(p_mv.returncode, 0, p_mv.stdout + p_mv.stderr)
                d_mv = parse_json_output(p_mv)
                self.assertEqual(d_mv["data"]["counts"], {"A": 1, "M": 1, "D": 1, "R": 1})
                self.assertEqual(d_mv["data"]["count"], 4)
                self.assertEqual(len(d_mv["data"]["entries"]), 4, d_mv["data"]["entries"])
                for entry in expected_entries:
                    self.assertIn(entry, d_mv["data"]["entries"])

    def test_update_frontmatter_slim_json_schema(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "fmslim", integration_branch="main")

            p_disc = run_script(repo, "create_discussion.py", "--slug", "d1", "--title", "議論1", "--json")
            self.assertEqual(p_disc.returncode, 0, p_disc.stdout + p_disc.stderr)
            disc = parse_json_output(p_disc)

            p_t = run_script(repo, "create_ticket.py", "--slug", "t1", "--title", "チケット1", "--json")
            self.assertEqual(p_t.returncode, 0, p_t.stdout + p_t.stderr)
            t = parse_json_output(p_t)

            p_a1 = run_script(
                repo, "create_adr.py", "--slug", "a1", "--title", "ADR1", "--status", "accepted", "--json"
            )
            self.assertEqual(p_a1.returncode, 0, p_a1.stdout + p_a1.stderr)
            a1 = parse_json_output(p_a1)

            p_a2 = run_script(repo, "create_adr.py", "--slug", "a2", "--title", "ADR2", "--status", "open", "--json")
            self.assertEqual(p_a2.returncode, 0, p_a2.stdout + p_a2.stderr)
            a2 = parse_json_output(p_a2)

            def _backdate_updated(rel_path: str) -> None:
                full = repo / rel_path
                lines = full.read_text(encoding="utf-8").splitlines()
                for idx, ln in enumerate(lines):
                    if ln.startswith("updated:"):
                        lines[idx] = "updated: 2026-01-01 00:00:00"
                        break
                full.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

            # 1. Normal update: no frontmatter key, updated_fields in schema order with changed keys + updated
            _backdate_updated(t["path"])
            p_upd = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                t["path"],
                "--set",
                "status=in-progress",
                "--set",
                "phase=planning",
                "--set",
                "phase_status=working",
                "--json",
            )
            self.assertEqual(p_upd.returncode, 0, p_upd.stdout + p_upd.stderr)
            d_upd = parse_json_output(p_upd)
            self.assertNotIn("frontmatter", d_upd["data"])
            self.assertEqual(d_upd["data"]["kind"], "ticket")
            self.assertFalse(d_upd["data"]["dry_run"])
            self.assertEqual(
                list(d_upd["data"]["updated_fields"].keys()),
                ["status", "updated", "phase"],
            )
            self.assertEqual(d_upd["data"]["updated_fields"]["status"], "in-progress")
            self.assertEqual(d_upd["data"]["updated_fields"]["phase"], "planning")
            self.assertNotEqual(d_upd["data"]["updated_fields"]["updated"], "2026-01-01 00:00:00")

            # 2. No-op update: updated_fields == {}, changed_files == []
            p_noop = run_script(
                repo, "update_frontmatter.py", "--file", t["path"], "--set", "status=in-progress", "--json"
            )
            self.assertEqual(p_noop.returncode, 0, p_noop.stdout + p_noop.stderr)
            d_noop = parse_json_output(p_noop)
            self.assertNotIn("frontmatter", d_noop["data"])
            self.assertEqual(d_noop["data"]["updated_fields"], {})
            self.assertEqual(d_noop["changed_files"], [])

            # 3. --set-null on missing key (superseded_by removed from ADR2 frontmatter)
            _backdate_updated(a2["path"])
            a2_full = repo / a2["path"]
            a2_text = a2_full.read_text(encoding="utf-8")
            self.assertIn("superseded_by: null\n", a2_text)
            a2_full.write_text(a2_text.replace("superseded_by: null\n", "", 1), encoding="utf-8", newline="\n")

            p_null = run_script(
                repo, "update_frontmatter.py", "--file", a2["path"], "--set-null", "superseded_by", "--json"
            )
            self.assertEqual(p_null.returncode, 0, p_null.stdout + p_null.stderr)
            d_null = parse_json_output(p_null)
            self.assertNotIn("frontmatter", d_null["data"])
            self.assertIn("superseded_by", d_null["data"]["updated_fields"])
            self.assertIsNone(d_null["data"]["updated_fields"]["superseded_by"])
            self.assertIn("updated", d_null["data"]["updated_fields"])

            # 4. Bidirectional sync (--add discussions=...) -> updated_fields only for --file target; counterpart in changed_files
            _backdate_updated(t["path"])
            p_bidir = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                t["path"],
                "--add",
                f"discussions={disc['id']}",
                "--json",
            )
            self.assertEqual(p_bidir.returncode, 0, p_bidir.stdout + p_bidir.stderr)
            d_bidir = parse_json_output(p_bidir)
            self.assertNotIn("frontmatter", d_bidir["data"])
            self.assertEqual(set(d_bidir["data"]["updated_fields"].keys()), {"discussions", "updated"})
            self.assertEqual(d_bidir["data"]["updated_fields"]["discussions"], [disc["id"]])
            self.assertIn(t["path"], d_bidir["changed_files"])
            self.assertIn(disc["path"], d_bidir["changed_files"])

            # 5. --supersedes -> updated_fields only for --file target; superseded ADR in changed_files
            _backdate_updated(a2["path"])
            p_sup = run_script(
                repo,
                "update_frontmatter.py",
                "--file",
                a2["path"],
                "--set",
                "status=accepted",
                "--supersedes",
                a1["id"],
                "--json",
            )
            self.assertEqual(p_sup.returncode, 0, p_sup.stdout + p_sup.stderr)
            d_sup = parse_json_output(p_sup)
            self.assertNotIn("frontmatter", d_sup["data"])
            self.assertEqual(set(d_sup["data"]["updated_fields"].keys()), {"status", "updated"})
            self.assertEqual(d_sup["data"]["updated_fields"]["status"], "accepted")
            self.assertIn(a2["path"], d_sup["changed_files"])
            self.assertIn(a1["path"], d_sup["changed_files"])

    def test_doctor_root_gitattributes_and_wrapper_eol_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(base / "ga_doc_proj", integration_branch="main", tools="claude")
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            for lvl in ("high", "middle", "low"):
                m["worker_models"]["claude"][lvl]["model"] = f"claude-{lvl}"
                m["worker_models"]["claude"][lvl]["effort"] = "medium"
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: configure worker_models and commit .gitattributes")

            # 1. Baseline passes doctor --strict cleanly (when uv is present)
            p_ok = run_script(repo, "doctor.py", "--strict", "--json")
            d_ok = parse_json_output(p_ok)
            if shutil.which("uv") is not None:
                self.assertEqual(p_ok.returncode, 0, d_ok)
                self.assertEqual(d_ok["warnings"], [])
                self.assertEqual(d_ok["errors"], [])

            # 2. Missing .gitattributes (removed from working tree and index) -> WARN for both tools/aico (lf) and tools/aico.bat (crlf)
            ga_path = repo / ".gitattributes"
            orig_ga_bytes = ga_path.read_bytes()
            git(repo, "rm", ".gitattributes")
            p_miss = run_script(repo, "doctor.py", "--strict", "--json")
            d_miss = parse_json_output(p_miss)
            self.assertEqual(p_miss.returncode, 1)
            self.assertEqual(d_miss["errors"], [])
            self.assertTrue(any("tools/aico の Git eol 属性" in w for w in d_miss["warnings"]), d_miss["warnings"])
            self.assertTrue(any("tools/aico.bat の Git eol 属性" in w for w in d_miss["warnings"]), d_miss["warnings"])
            git(repo, "checkout", "HEAD", "--", ".gitattributes")

            # 3. Trailing override after # AICO:END (eol=crlf or binary/text=unset) -> WARN caught via git check-attr
            ga_path.write_text(
                orig_ga_bytes.decode("utf-8") + "\n/tools/aico text eol=crlf\n",
                encoding="utf-8",
                newline="\n",
            )
            p_ovr = run_script(repo, "doctor.py", "--strict", "--json")
            d_ovr = parse_json_output(p_ovr)
            self.assertEqual(p_ovr.returncode, 1)
            self.assertTrue(any("tools/aico の Git eol 属性" in w and "crlf" in w for w in d_ovr["warnings"]), d_ovr)

            ga_path.write_text(
                orig_ga_bytes.decode("utf-8") + "\n/tools/aico binary\n",
                encoding="utf-8",
                newline="\n",
            )
            p_bin = run_script(repo, "doctor.py", "--strict", "--json")
            d_bin = parse_json_output(p_bin)
            self.assertEqual(p_bin.returncode, 1)
            bin_warns = [w for w in d_bin["warnings"] if "tools/aico の Git eol 属性" in w and "text=unset" in w]
            self.assertEqual(len(bin_warns), 1, d_bin["warnings"])
            bin_rem = d_bin["data"]["remediations"][bin_warns[0]]
            self.assertIn("tools/.gitattributes", bin_rem)
            self.assertIn(".git/info/attributes", bin_rem)
            self.assertIn("core.attributesfile", bin_rem)

            # 4. Manual .gitattributes without # AICO:BEGIN markers is allowed and passes
            ga_path.write_text("/tools/aico text eol=lf\n/tools/aico.bat text eol=crlf\n", encoding="utf-8", newline="\n")
            p_man = run_script(repo, "doctor.py", "--strict", "--json")
            if shutil.which("uv") is not None:
                self.assertEqual(p_man.returncode, 0, parse_json_output(p_man))

            # 5. Git index i/crlf on tools/aico -> WARN with git add --renormalize remediation
            aico_path = repo / "tools" / "aico"
            orig_aico_bytes = aico_path.read_bytes()
            git(repo, "rm", "-f", ".gitattributes")
            aico_path.write_bytes(orig_aico_bytes.replace(b"\n", b"\r\n"))
            git(repo, "-c", "core.autocrlf=false", "add", "tools/aico")
            git(repo, "commit", "-m", "chore: accidentally commit CRLF tools/aico")
            ga_path.write_bytes(orig_ga_bytes)
            aico_path.write_bytes(orig_aico_bytes)
            p_idx = run_script(repo, "doctor.py", "--strict", "--json")
            d_idx = parse_json_output(p_idx)
            self.assertEqual(p_idx.returncode, 1)
            idx_warns = [w for w in d_idx["warnings"] if "Git インデックス上の tools/aico" in w]
            self.assertEqual(len(idx_warns), 1, d_idx["warnings"])
            self.assertIn("git add --renormalize tools/aico", d_idx["data"]["remediations"][idx_warns[0]])

            git(repo, "add", "--renormalize", "tools/aico")
            git(repo, "add", ".gitattributes")
            git(repo, "commit", "-m", "chore: renormalize tools/aico to LF")
            p_renorm = run_script(repo, "doctor.py", "--strict", "--json")
            d_renorm = parse_json_output(p_renorm)
            self.assertFalse(any("Git インデックス上の tools/aico" in w for w in d_renorm["warnings"]), d_renorm["warnings"])
            if shutil.which("uv") is not None:
                self.assertEqual(p_renorm.returncode, 0, d_renorm)

            # 6. Working tree CRLF/BOM on tools/aico -> ERROR; non-CRLF/BOM on tools/aico.bat -> WARN
            aico_path.write_bytes(b"\xef\xbb\xbf" + orig_aico_bytes.replace(b"\n", b"\r\n"))
            bat_path = repo / "tools" / "aico.bat"
            orig_bat_bytes = bat_path.read_bytes()
            bat_path.write_bytes(b"\xef\xbb\xbf" + orig_bat_bytes.replace(b"\r\n", b"\n"))
            p_eol = run_script(repo, "doctor.py", "--json")
            d_eol = parse_json_output(p_eol)
            self.assertEqual(p_eol.returncode, 1)
            aico_errs = [e for e in d_eol["errors"] if "tools/aico に" in e and "POSIX sh" in e]
            self.assertEqual(len(aico_errs), 1, d_eol["errors"])
            aico_rem = d_eol["data"]["remediations"][aico_errs[0]]
            self.assertIn("git add --renormalize tools/aico", aico_rem)
            self.assertIn("tools\\aico.bat update", aico_rem)
            self.assertTrue(aico_rem.startswith("UTF-8（BOM なし）・LF へ変換"), aico_rem)
            self.assertTrue(any("tools/aico.bat の文字コード・改行形式" in w for w in d_eol["warnings"]), d_eol["warnings"])
            aico_path.write_bytes(orig_aico_bytes)
            bat_path.write_bytes(orig_bat_bytes)

            # 7. Broken # AICO: markers in .gitattributes -> Category 5 ERROR; BOM -> Category 3 ERROR (no double error)
            ga_path.write_text("# AICO:BEGIN\n/tools/aico text eol=lf\n", encoding="utf-8", newline="\n")
            p_brk = run_script(repo, "doctor.py", "--json")
            d_brk = parse_json_output(p_brk)
            self.assertEqual(p_brk.returncode, 1)
            self.assertTrue(any(e.startswith("[マーカー整合] .gitattributes:") for e in d_brk["errors"]), d_brk["errors"])

            ga_path.write_bytes(b"\xef\xbb\xbf" + orig_ga_bytes)
            p_bom = run_script(repo, "doctor.py", "--json")
            d_bom = parse_json_output(p_bom)
            self.assertEqual(p_bom.returncode, 1)
            self.assertTrue(any("UTF-8 BOM" in e and ".gitattributes" in e for e in d_bom["errors"]), d_bom["errors"])
            self.assertFalse(any(e.startswith("[マーカー整合] .gitattributes:") for e in d_bom["errors"]), d_bom["errors"])

    def test_doctor_rejects_symlink_gitattributes_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(base / "ga_sym_doc", integration_branch="main", tools="claude")
            ga_path = repo / ".gitattributes"
            ga_path.unlink()
            outside = base / "outside_ga"
            outside.write_text("# AICO:BEGIN\n/tools/aico text eol=lf\n# AICO:END\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, ga_path, outside)

            p_sym = run_script(repo, "doctor.py", "--json")
            d_sym = parse_json_output(p_sym)
            self.assertEqual(p_sym.returncode, 1)
            self.assertTrue(any(".gitattributes が通常ファイルではありません" in e for e in d_sym["errors"]), d_sym)

    def _setup_clean_doctor_repo(
        self,
        repo_dir: Path,
        *,
        integration_branch: str = "develop",
        tools: str = "claude",
    ) -> Path:
        repo = setup_installed_repo(repo_dir, integration_branch=integration_branch, tools=tools)
        m_path = repo / "management" / "aico-manifest.json"
        m = json.loads(m_path.read_text(encoding="utf-8"))
        for t in m["tools"]:
            for lvl in ("high", "middle", "low"):
                m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                m["worker_models"][t][lvl]["effort"] = "medium" if t != "antigravity" else ""
        m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
        self.assertEqual(run_script(repo, "rebuild_indexes.py", clear_ci_env=True).returncode, 0)
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "chore: clean doctor baseline")
        return repo

    def test_doctor_detached_head_ci_env_and_mode_switching(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_clean_doctor_repo(Path(td) / "doc_ci", integration_branch="develop")

            # Create a ticket on working branch and do NOT rebuild global indexes -> global drift on detached HEAD
            t_res = run_script(
                repo,
                "create_ticket.py",
                "--slug",
                "ci-fix",
                "--title",
                "CI テスト",
                "--json",
                clear_ci_env=True,
            )
            self.assertEqual(t_res.returncode, 0, t_res.stdout + t_res.stderr)
            tid = parse_json_output(t_res)["id"]
            branch = f"feature/{tid}"
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "feat: add ticket without rebuilding global indexes")
            git(repo, "checkout", "--detach", "HEAD")

            # 1. Detached HEAD without CI env -> integration fallback WARN + --mode pr hint
            p_amb = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
            d_amb = parse_json_output(p_amb)
            self.assertEqual(d_amb["data"]["mode"], "integration")
            fresh_warns = [w for w in d_amb["warnings"] if "一覧の鮮度ドリフト:" in w]
            self.assertTrue(fresh_warns, d_amb["warnings"])
            for fw in fresh_warns:
                self.assertIn("--mode pr", d_amb["data"]["remediations"][fw])

            p_amb_txt = run_script(repo, "doctor.py", clear_ci_env=True)
            txt_lines = p_amb_txt.stdout.splitlines()
            self.assertTrue(txt_lines[0].startswith("AIco Doctor 診断結果:"), txt_lines)
            self.assertEqual(txt_lines[1], "診断モード: integration", txt_lines)

            has_uv = shutil.which("uv") is not None

            def _assert_pr_clean(
                proc: subprocess.CompletedProcess[str],
                data: dict[str, Any],
                *,
                strict: bool,
            ) -> None:
                self.assertEqual(data["data"]["mode"], "pr", data)
                self.assertEqual(data["errors"], [], data)
                non_uv_warns = [w for w in data["warnings"] if "uv コマンド" not in w]
                self.assertEqual(non_uv_warns, [], data["warnings"])
                expected_rc = 0 if (not strict or has_uv) else 1
                self.assertEqual(proc.returncode, expected_rc, data)

            # 2. GitHub Actions pull_request -> pr mode, no global drift
            p_gh_pr = run_script(
                repo,
                "doctor.py",
                "--strict",
                "--json",
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": branch,
                },
                clear_ci_env=True,
            )
            d_gh_pr = parse_json_output(p_gh_pr)
            _assert_pr_clean(p_gh_pr, d_gh_pr, strict=True)

            # 3. GitHub Actions merge_group -> pr mode (freshness skipped), no global drift
            p_gh_mg = run_script(
                repo,
                "doctor.py",
                "--strict",
                "--json",
                env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "merge_group"},
                clear_ci_env=True,
            )
            d_gh_mg = parse_json_output(p_gh_mg)
            _assert_pr_clean(p_gh_mg, d_gh_mg, strict=True)

            p_gh_mg_txt = run_script(
                repo,
                "doctor.py",
                env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "merge_group"},
                clear_ci_env=True,
            )
            self.assertEqual(p_gh_mg_txt.stdout.splitlines()[1], "診断モード: pr")
            self.assertIn("一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップ", p_gh_mg_txt.stdout)

            # 4. GitLab CI merge_request_event and CI_MERGE_REQUEST_IID -> pr mode, no global drift
            for gl_env in (
                {
                    "GITLAB_CI": "true",
                    "CI_PIPELINE_SOURCE": "merge_request_event",
                    "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME": branch,
                },
                {
                    "GITLAB_CI": "true",
                    "CI_MERGE_REQUEST_IID": "77",
                },
            ):
                p_gl_mr = run_script(repo, "doctor.py", "--strict", "--json", env=gl_env, clear_ci_env=True)
                d_gl_mr = parse_json_output(p_gl_mr)
                _assert_pr_clean(p_gl_mr, d_gl_mr, strict=True)

            # 5. GitLab integration CI_COMMIT_BRANCH -> integration mode WARN without --mode pr hint
            p_gl_int = run_script(
                repo,
                "doctor.py",
                "--json",
                env={"GITLAB_CI": "true", "CI_COMMIT_BRANCH": "develop"},
                clear_ci_env=True,
            )
            d_gl_int = parse_json_output(p_gl_int)
            self.assertEqual(d_gl_int["data"]["mode"], "integration")
            gl_warns = [w for w in d_gl_int["warnings"] if "一覧の鮮度ドリフト:" in w]
            self.assertTrue(gl_warns, d_gl_int["warnings"])
            for gw in gl_warns:
                self.assertEqual(d_gl_int["data"]["remediations"][gw], "tools/aico rebuild_indexes を実行してください")

            # 6. Tag push (GitHub & GitLab) -> integration mode WARN without --mode pr hint
            for tag_env in (
                {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/tags/v0.1.0"},
                {"GITLAB_CI": "true", "CI_COMMIT_TAG": "v0.1.0"},
            ):
                p_tag = run_script(repo, "doctor.py", "--json", env=tag_env, clear_ci_env=True)
                d_tag = parse_json_output(p_tag)
                self.assertEqual(d_tag["data"]["mode"], "integration")
                t_warns = [w for w in d_tag["warnings"] if "一覧の鮮度ドリフト:" in w]
                self.assertTrue(t_warns, d_tag["warnings"])
                for tw in t_warns:
                    self.assertEqual(d_tag["data"]["remediations"][tw], "tools/aico rebuild_indexes を実行してください")

            # 7. Explicit --mode pr / --mode integration override & wrapper & invalid choice
            p_cli_pr = run_wrapper(repo, "doctor", "--mode", "pr", "--json", clear_ci_env=True)
            d_cli_pr = parse_json_output(p_cli_pr)
            _assert_pr_clean(p_cli_pr, d_cli_pr, strict=False)

            p_cli_int = run_script(
                repo,
                "doctor.py",
                "--mode",
                "integration",
                "--json",
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": branch,
                },
                clear_ci_env=True,
            )
            d_cli_int = parse_json_output(p_cli_int)
            self.assertEqual(d_cli_int["data"]["mode"], "integration")
            self.assertTrue(any("一覧の鮮度ドリフト:" in w for w in d_cli_int["warnings"]), d_cli_int["warnings"])

            p_bad = run_script(repo, "doctor.py", "--mode", "invalid", clear_ci_env=True)
            self.assertEqual(p_bad.returncode, 2)

    def test_doctor_pr_mode_checks_matching_ticket_review_index_including_done(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_clean_doctor_repo(Path(td) / "doc_pr_rev", integration_branch="develop")

            t_active = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "active-rev", "--title", "Active", "--json", clear_ci_env=True)
            )["id"]
            t_done = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "done-rev", "--title", "Done", "--json", clear_ci_env=True)
            )["id"]
            t_other = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "other-rev", "--title", "Other", "--json", clear_ci_env=True)
            )["id"]

            # Make t_done status: done (unarchived, all ACs checked, no unresolved findings)
            done_idx = repo / "management" / "04.tickets" / t_done / "index.md"
            done_txt = done_idx.read_text(encoding="utf-8").replace("- [ ] ", "- [x] ")
            done_idx.write_text(done_txt, encoding="utf-8", newline="\n")
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    str(done_idx),
                    "--set",
                    "status=done",
                    "--set",
                    "phase=closing",
                    "--set",
                    "phase_status=done",
                    "--force",
                    clear_ci_env=True,
                ).returncode,
                0,
            )

            self.assertEqual(
                run_script(repo, "create_runbook.py", "--slug", "ops", "--title", "Ops", clear_ci_env=True).returncode,
                0,
            )
            rb_id = parse_json_output(
                run_script(
                    repo,
                    "create_runbook_record.py",
                    "--runbook",
                    "ops",
                    "--slug",
                    "r1",
                    "--title",
                    "Run1",
                    "--json",
                    clear_ci_env=True,
                )
            )["id"]

            # Create findings so review/index.md drifts on t_active, t_done (cancelled finding w/ reason), t_other, and rb_id
            for target_arg in (t_active, t_other, f"ops/{rb_id}"):
                self.assertEqual(
                    run_script(
                        repo,
                        "create_review_finding.py",
                        "--target",
                        target_arg,
                        "--slug",
                        "f1",
                        "--title",
                        "Finding",
                        "--severity",
                        "minor",
                        "--reviewer",
                        "worker",
                        clear_ci_env=True,
                    ).returncode,
                    0,
                )
            f_done_path = repo / parse_json_output(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    t_done,
                    "--slug",
                    "f-done",
                    "--title",
                    "Finding Done",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                    "--json",
                    clear_ci_env=True,
                )
            )["path"]
            f_done_txt = f_done_path.read_text(encoding="utf-8").replace(
                "<!-- 採否理由を記載 -->", "スコープ外のため見送り"
            )
            f_done_path.write_text(f_done_txt, encoding="utf-8", newline="\n")
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    str(f_done_path),
                    "--set",
                    "status=cancelled",
                    clear_ci_env=True,
                ).returncode,
                0,
            )

            # Check active ticket branch under pr mode -> only t_active review/index.md drift reported
            git(repo, "checkout", "-b", f"feature/{t_active}")
            p_act = run_script(repo, "doctor.py", "--mode", "pr", "--json", clear_ci_env=True)
            d_act = parse_json_output(p_act)
            self.assertEqual(d_act["data"]["mode"], "pr")
            act_warns = [w for w in d_act["warnings"] if "一覧の鮮度ドリフト:" in w]
            self.assertEqual(
                act_warns,
                [f"[一覧鮮度・リンク・Markdown構造] 一覧の鮮度ドリフト: management/04.tickets/{t_active}/review/index.md"],
            )
            self.assertEqual(
                d_act["data"]["remediations"][act_warns[0]],
                f"tools/aico rebuild_indexes --scope reviews --target {t_active} を実行してください",
            )

            # Check unarchived done ticket branch on detached HEAD via GitHub PR env -> t_done review/index.md reported
            git(repo, "checkout", "--detach", "HEAD")
            p_done = run_script(
                repo,
                "doctor.py",
                "--json",
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": f"feature/{t_done}",
                },
                clear_ci_env=True,
            )
            d_done = parse_json_output(p_done)
            self.assertEqual(d_done["data"]["mode"], "pr")
            done_warns = [w for w in d_done["warnings"] if "一覧の鮮度ドリフト:" in w]
            self.assertEqual(
                done_warns,
                [f"[一覧鮮度・リンク・Markdown構造] 一覧の鮮度ドリフト: management/04.tickets/{t_done}/review/index.md"],
            )
            self.assertEqual(
                d_done["data"]["remediations"][done_warns[0]],
                f"tools/aico rebuild_indexes --scope reviews --target {t_done} を実行してください",
            )

    def test_doctor_pr_mode_does_not_skip_other_categories(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_clean_doctor_repo(Path(td) / "doc_pr_noskip", integration_branch="develop")

            # Cat 6: create ticket and cancelled review finding with empty decision reason BEFORE corrupting manifest/AGENTS.md
            t_cat6 = parse_json_output(
                run_script(
                    repo,
                    "create_ticket.py",
                    "--slug",
                    "cat6-finding",
                    "--title",
                    "Cat6 Finding",
                    "--json",
                    clear_ci_env=True,
                )
            )["id"]
            f_cat6_res = run_script(
                repo,
                "create_review_finding.py",
                "--target",
                t_cat6,
                "--slug",
                "empty-cancel",
                "--title",
                "Empty Cancel Reason",
                "--severity",
                "minor",
                "--reviewer",
                "worker",
                "--json",
                clear_ci_env=True,
            )
            self.assertEqual(f_cat6_res.returncode, 0, f_cat6_res.stdout + f_cat6_res.stderr)
            f_cat6_path = repo / parse_json_output(f_cat6_res)["path"]
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    str(f_cat6_path),
                    "--set",
                    "status=cancelled",
                    "--json",
                    clear_ci_env=True,
                ).returncode,
                0,
            )

            # Introduce violations across Categories 2, 3, 4, 5, 6, and 7 (links & markdown structure)
            # Cat 2: non-existent integration_branch
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            m["integration_branch"] = "missing-branch"
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

            # Cat 3: coexisting GEMINI.md (no WARN) + CRLF in tools/aico + tools/aico Git eol attribute mismatch
            (repo / "GEMINI.md").write_text("# Coexisting\n", encoding="utf-8", newline="\n")
            aico_sh = repo / "tools" / "aico"
            aico_sh.write_bytes(aico_sh.read_bytes().replace(b"\n", b"\r\n"))
            ga_path = repo / ".gitattributes"
            ga_text = ga_path.read_text(encoding="utf-8")
            self.assertIn("/tools/aico text eol=lf", ga_text)
            ga_path.write_text(
                ga_text.replace("/tools/aico text eol=lf", "/tools/aico text eol=crlf", 1),
                encoding="utf-8",
                newline="\n",
            )

            # Cat 4: delete synced skill file
            (repo / ".claude" / "skills" / "aico-discuss" / "SKILL.md").unlink()

            # Cat 5: corrupt AGENTS.md marker
            (repo / "AGENTS.md").write_text("# Broken\n<!-- AICO:BEGIN -->\n", encoding="utf-8", newline="\n")

            # Cat 6 & Cat 7: bad frontmatter + CRLF + broken relative link + bad markdown structure in discussion
            disc_path = repo / "management" / "02.discussions" / "20261201-000000-discussion-bad.md"
            disc_path.write_bytes(
                (
                    "---\r\n"
                    "id: 20261201-000000-discussion-bad\r\n"
                    "title: Bad\r\n"
                    "status: open\r\n"
                    "created: bad-date\r\n"
                    "updated: 2026-12-01 00:00:00\r\n"
                    "tickets: []\r\n"
                    "adrs: []\r\n"
                    "---\r\n\r\n"
                    "# Bad\r\n\r\n"
                    "# Second H1\r\n\r\n"
                    "[broken](./does-not-exist.md)\r\n"
                ).encode("utf-8")
            )

            git(repo, "checkout", "--detach", "HEAD")
            p = run_script(
                repo,
                "doctor.py",
                "--mode",
                "pr",
                "--all-checks",
                "--json",
                clear_ci_env=True,
            )
            self.assertEqual(p.returncode, 1)
            d = parse_json_output(p)
            self.assertEqual(d["data"]["mode"], "pr")

            errs = "\n".join(d["errors"])
            warns = "\n".join(d["warnings"])
            self.assertIn("[マニフェスト・ワーカー設定] integration_branch 'missing-branch'", errs)
            self.assertNotIn("GEMINI.md", warns)
            self.assertIn("[コンテキスト・配置構造] tools/aico に CR/CRLF 改行 が混入", errs)
            self.assertIn("tools/aico の Git eol 属性", warns)
            self.assertIn("[スキル・ワーカー同期] 同期ドリフト:", errs)
            self.assertIn("[マーカー整合] AGENTS.md:", errs)
            self.assertIn("[記録・frontmatter・状態・相互参照]", errs)
            self.assertIn("CRLF", errs)
            self.assertIn("採否判断（人間選別）に理由が記載されていません", errs)
            self.assertIn("[一覧鮮度・リンク・Markdown構造]", errs)
            self.assertIn("does-not-exist.md", errs)
            self.assertIn("[一覧鮮度・リンク・Markdown構造]", warns)
            self.assertIn("H1", warns)

            # Verify freshness skip OK item is emitted even when cat7_issue is True
            ok_msgs = [c["message"] for c in d["data"]["checks"] if c["level"] == "OK"]
            self.assertIn("一覧鮮度検査は pr モード・対象ブランチ未特定のためスキップしました", ok_msgs)

    def test_doctor_non_git_directory_and_normal_branch_backward_compat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            # 1. Normal integration vs working branch backward compat + data.mode
            repo = self._setup_clean_doctor_repo(base / "doc_compat", integration_branch="develop")
            tid = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "compat", "--title", "Compat", "--json", clear_ci_env=True)
            )["id"]
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "feat: ticket without global rebuild")

            p_int = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
            d_int = parse_json_output(p_int)
            self.assertEqual(d_int["data"]["mode"], "integration")
            int_warns = [w for w in d_int["warnings"] if "一覧の鮮度ドリフト:" in w]
            self.assertTrue(int_warns, d_int["warnings"])
            self.assertEqual(d_int["data"]["remediations"][int_warns[0]], "tools/aico rebuild_indexes を実行してください")

            git(repo, "checkout", "-b", f"feature/{tid}")
            p_wrk = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
            d_wrk = parse_json_output(p_wrk)
            self.assertEqual(d_wrk["data"]["mode"], "pr")
            self.assertFalse(any("一覧の鮮度ドリフト:" in w for w in d_wrk["warnings"]), d_wrk["warnings"])
            p_wrk_txt = run_script(repo, "doctor.py", clear_ci_env=True)
            self.assertEqual(p_wrk_txt.stdout.splitlines()[1], "診断モード: pr")

            # 2. git command unavailable on detached HEAD -> no crash, integration mode, no --mode pr hint
            empty_bin = base / "empty_bin"
            empty_bin.mkdir()
            no_git_path = (
                os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
                if os.name == "nt"
                else str(empty_bin)
            )
            self.assertIsNone(shutil.which("git", path=no_git_path))
            git(repo, "checkout", "--detach", "HEAD")
            for nogit_env in (
                {"PATH": no_git_path},
                {
                    "PATH": no_git_path,
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": f"feature/{tid}",
                },
            ):
                p_nogit_cmd = run_script(repo, "doctor.py", "--json", env=nogit_env, clear_ci_env=True)
                self.assertEqual(p_nogit_cmd.returncode, 1, p_nogit_cmd.stdout + p_nogit_cmd.stderr)
                d_nogit_cmd = parse_json_output(p_nogit_cmd)
                self.assertEqual(d_nogit_cmd["data"]["mode"], "integration")
                self.assertTrue(
                    any("[実行環境] git コマンドが見つかりません" in e for e in d_nogit_cmd["errors"]),
                    d_nogit_cmd["errors"],
                )
                ngc_warns = [w for w in d_nogit_cmd["warnings"] if "一覧の鮮度ドリフト:" in w]
                self.assertTrue(ngc_warns, d_nogit_cmd["warnings"])
                for nw in ngc_warns:
                    self.assertEqual(
                        d_nogit_cmd["data"]["remediations"][nw],
                        "tools/aico rebuild_indexes を実行してください",
                    )

            # 3. Non-Git directory (remove .git) -> no crash, integration mode, no --mode pr hint
            def _handle_remove_readonly(func: Any, path: str, exc: Any) -> None:
                os.chmod(path, stat.S_IWRITE)
                func(path)

            shutil.rmtree(repo / ".git", onerror=_handle_remove_readonly)
            p_nongit = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
            d_nongit = parse_json_output(p_nongit)
            self.assertEqual(d_nongit["data"]["mode"], "integration")
            nongit_warns = [w for w in d_nongit["warnings"] if "一覧の鮮度ドリフト:" in w]
            self.assertTrue(nongit_warns, d_nongit["warnings"])
            for nw in nongit_warns:
                self.assertEqual(d_nongit["data"]["remediations"][nw], "tools/aico rebuild_indexes を実行してください")

    def test_non_aico_skills_and_context_files_non_interference_and_tool_disable(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_clean_doctor_repo(
                Path(td) / "non_interfere", integration_branch="develop", tools="claude,copilot"
            )

            # Non-aico custom skill containing PNG binary, Shift_JIS, scripts/, .py, complex YAML, broken override text
            own = repo / ".agents" / "skills" / "my-custom"
            (own / "scripts").mkdir(parents=True)
            (own / "SKILL.md").write_text(
                "---\nname: wrong-name\nmetadata:\n  nested: x\n---\n\n<!-- AICO:OVERRIDE:BEGIN -->\nunclosed\n",
                encoding="utf-8",
                newline="\n",
            )
            (own / "icon.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            (own / "sjis.txt").write_bytes("日本語\n".encode("cp932"))
            (own / "scripts" / "helper.sh").write_text("echo 1\n", encoding="utf-8", newline="\n")
            (own / "bad.py").write_text("print(1)\n", encoding="utf-8", newline="\n")

            # Existing non-aico skills + stray aico-* artifacts in target skill dirs
            for dst_root in (repo / ".claude" / "skills", repo / ".github" / "skills"):
                (dst_root / "existing-custom").mkdir(parents=True)
                (dst_root / "existing-custom" / "SKILL.md").write_text("keep\n", encoding="utf-8", newline="\n")
                (dst_root / "aico-orphan").mkdir(parents=True)
                (dst_root / "aico-orphan" / "SKILL.md").write_text("old\n", encoding="utf-8", newline="\n")
                (dst_root / "aico-file").write_text("old\n", encoding="utf-8", newline="\n")

            # Coexisting GEMINI.md and .github/copilot-instructions.md
            (repo / "GEMINI.md").write_text("# Gemini\n", encoding="utf-8", newline="\n")
            (repo / ".github" / "copilot-instructions.md").write_text("# Copilot\n", encoding="utf-8", newline="\n")

            p_sync = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            for dst_root in (repo / ".claude" / "skills", repo / ".github" / "skills"):
                self.assertFalse((dst_root / "my-custom").exists())
                self.assertTrue((dst_root / "existing-custom" / "SKILL.md").is_file())
                self.assertFalse((dst_root / "aico-orphan").exists())
                self.assertFalse((dst_root / "aico-file").exists())
            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 0)

            p_doc = run_script(repo, "doctor.py", "--strict", "--json", clear_ci_env=True)
            d_doc = parse_json_output(p_doc)
            self.assertEqual(d_doc["errors"], [], d_doc)
            if shutil.which("uv") is not None:
                self.assertEqual((p_doc.returncode, d_doc["status"], d_doc["warnings"]), (0, "ok", []))

            # Disabling claude removes .claude/skills/aico-* while preserving existing-custom and .claude/skills/
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            m["tools"] = ["copilot"]
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            self.assertFalse(any(p.name.startswith("aico-") for p in (repo / ".claude" / "skills").iterdir()))
            self.assertTrue((repo / ".claude" / "skills" / "existing-custom" / "SKILL.md").is_file())

            # Unreadable auxiliary file under aico-* reports Cat 4 error with _sync_error_remediation guidance
            bad_aux = repo / ".agents" / "skills" / "aico-review" / "references" / "bad.md"
            bad_aux.parent.mkdir(parents=True, exist_ok=True)
            bad_aux.write_bytes(b"\x82\xa0bad\n")
            p_aux = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_aux.returncode, 1)
            d_aux = parse_json_output(p_aux)
            aux_checks = [
                c for c in d_aux["data"]["checks"] if c["level"] == "ERROR" and "aico-review/references/bad.md" in c["message"]
            ]
            self.assertEqual(len(aux_checks), 1, d_aux["data"]["checks"])
            self.assertEqual(aux_checks[0]["category"], "スキル・ワーカー同期")
            self.assertIn("tools/aico update", aux_checks[0]["remediation"])

    def test_doctor_and_archive_ignore_arbitrary_management_areas(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_clean_doctor_repo(Path(td) / "arbitrary_mgmt", integration_branch="develop")

            d_id = parse_json_output(
                run_script(repo, "create_discussion.py", "--slug", "d1", "--title", "D1", "--json", clear_ci_env=True)
            )["id"]
            t_res = parse_json_output(
                run_script(
                    repo,
                    "create_ticket.py",
                    "--slug",
                    "t1",
                    "--title",
                    "T1",
                    "--discussion",
                    d_id,
                    "--json",
                    clear_ci_env=True,
                )
            )
            t_id, t_rel = t_res["id"], t_res["path"]
            t_dir = (repo / t_rel).parent
            d_file = repo / "management" / "02.discussions" / f"{d_id}.md"
            d_file.write_text(
                d_file.read_text(encoding="utf-8") + f"\n- [t1](../04.tickets/{t_id}/index.md)\n",
                encoding="utf-8",
                newline="\n",
            )

            # Add Ticket artifacts/, Runbook attachment, and custom/*.md (non-UTF-8, no H1, broken/relative links)
            art_bad = t_dir / "artifacts" / "bad_cp932.md"
            art_ref = t_dir / "artifacts" / "notes.md"
            art_bad.parent.mkdir(parents=True)
            art_bad.write_bytes("日本語バイナリ相当\n".encode("cp932"))
            art_ref_text = f"No H1 here\n\n[disc](../../../02.discussions/{d_id}.md) [missing](./nope.md)\n"
            art_ref.write_text(art_ref_text, encoding="utf-8", newline="\n")

            run_script(repo, "create_runbook.py", "--slug", "ops", "--title", "Ops", clear_ci_env=True)
            rb_rec = parse_json_output(
                run_script(
                    repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run1", "--title", "Run1", "--json", clear_ci_env=True
                )
            )
            rb_att = (repo / rb_rec["path"]).parent / "evidence.md"
            rb_att.write_bytes("非UTF8添付\n".encode("cp932"))

            custom_ref = repo / "management" / "custom" / "notes.md"
            custom_bad = repo / "management" / "custom" / "cp932.md"
            custom_ref.parent.mkdir(parents=True, exist_ok=True)
            custom_ref_text = f"Custom without H1\n\n[ticket](../04.tickets/{t_id}/index.md) [broken](./missing.md)\n"
            custom_ref.write_text(custom_ref_text, encoding="utf-8", newline="\n")
            custom_bad.write_bytes(b"\xff\xfecustom\n")

            self.assertEqual(run_script(repo, "rebuild_indexes.py", clear_ci_env=True).returncode, 0)
            p_doc1 = run_script(repo, "doctor.py", "--strict", "--json", clear_ci_env=True)
            d_doc1 = parse_json_output(p_doc1)
            self.assertEqual(d_doc1["errors"], [], d_doc1)
            if shutil.which("uv") is not None:
                self.assertEqual((p_doc1.returncode, d_doc1["status"], d_doc1["warnings"]), (0, "ok", []))

            # Archive ticket -> succeeds without crashing or modifying arbitrary-area .md files
            t_idx = repo / t_rel
            t_idx.write_text(t_idx.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8", newline="\n")
            for args in (
                ("--set", "status=in-progress", "--set", "phase=planning", "--set", "phase_status=working"),
                ("--set", "phase=implementation"),
                ("--set", "phase=closing"),
                ("--set", "status=done", "--set", "phase_status=done"),
            ):
                self.assertEqual(
                    run_script(repo, "update_frontmatter.py", "--file", t_rel, *args, clear_ci_env=True).returncode,
                    0,
                )
            p_arch = run_script(repo, "archive_record.py", "--target", t_id, "--json", clear_ci_env=True)
            self.assertEqual(p_arch.returncode, 0, p_arch.stdout + p_arch.stderr)

            arch_dir = repo / "management" / "04.tickets" / "archived" / t_id
            self.assertEqual((arch_dir / "artifacts" / "bad_cp932.md").read_bytes(), "日本語バイナリ相当\n".encode("cp932"))
            self.assertEqual((arch_dir / "artifacts" / "notes.md").read_text(encoding="utf-8"), art_ref_text)
            self.assertEqual(custom_ref.read_text(encoding="utf-8"), custom_ref_text)
            self.assertEqual(rb_att.read_bytes(), "非UTF8添付\n".encode("cp932"))
            self.assertIn(f"04.tickets/archived/{t_id}/index.md", (repo / "management" / "02.discussions" / f"{d_id}.md").read_text(encoding="utf-8"))

            p_doc2 = run_script(repo, "doctor.py", "--strict", "--json", clear_ci_env=True)
            d_doc2 = parse_json_output(p_doc2)
            self.assertEqual(d_doc2["errors"], [], d_doc2)
            if shutil.which("uv") is not None:
                self.assertEqual((p_doc2.returncode, d_doc2["status"], d_doc2["warnings"]), (0, "ok", []))

            # Managed record non-UTF-8 still fails closed in archive_record.py
            (repo / "management" / "02.discussions" / f"{d_id}.md").write_bytes(b"\x82\xa0broken\n")
            run_script(repo, "update_frontmatter.py", "--file", rb_rec["path"], "--set", "status=done", clear_ci_env=True)
            p_arch_fail = run_script(repo, "archive_record.py", "--target", f"ops/{rb_rec['id']}", "--json", clear_ci_env=True)
            self.assertEqual(p_arch_fail.returncode, 1)

    def test_doctor_symlink_boundaries_on_managed_paths_and_skills_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._setup_clean_doctor_repo(base / "sym_bounds", integration_branch="develop")
            d_path = repo / parse_json_output(
                run_script(repo, "create_discussion.py", "--slug", "d1", "--title", "D1", "--json", clear_ci_env=True)
            )["path"]
            t_res = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "t1", "--title", "T1", "--json", clear_ci_env=True)
            )
            t_dir = (repo / t_res["path"]).parent
            self.assertEqual(run_script(repo, "rebuild_indexes.py", clear_ci_env=True).returncode, 0)

            # Arbitrary-area symlink pointing to a managed record is ignored by doctor --strict
            art_dir = t_dir / "artifacts"
            art_dir.mkdir(parents=True)
            create_symlink_or_skip(self, art_dir / "link.md", d_path)
            p_ok = run_script(repo, "doctor.py", "--strict", "--json", clear_ci_env=True)
            d_ok = parse_json_output(p_ok)
            self.assertEqual(d_ok["errors"], [], d_ok)
            if shutil.which("uv") is not None:
                self.assertEqual((p_ok.returncode, d_ok["status"], d_ok["warnings"]), (0, "ok", []))

            # Symlinks at managed logical paths (broken, external, internal) must be flagged as ERROR in Cat 6
            outside_md = base / "outside.md"
            outside_md.write_text("# Outside\n", encoding="utf-8", newline="\n")
            broken_disc = repo / "management" / "02.discussions" / "20261201-000000-discussion-broken.md"
            ext_note = t_dir / "notes" / "001-ext.md"
            ext_note.parent.mkdir(parents=True, exist_ok=True)
            int_manual = repo / "management" / "01.manual" / "linked.md"
            create_symlink_or_skip(self, broken_disc, repo / "management" / "02.discussions" / "missing.md")
            create_symlink_or_skip(self, ext_note, outside_md)
            create_symlink_or_skip(self, int_manual, repo / "management" / "01.manual" / "index.md")

            p_err = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_err.returncode, 1)
            d_err = parse_json_output(p_err)
            cat6_errs = [
                c["message"]
                for c in d_err["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"
            ]
            for rel in (
                "management/02.discussions/20261201-000000-discussion-broken.md",
                f"management/04.tickets/{t_res['id']}/notes/001-ext.md",
                "management/01.manual/linked.md",
            ):
                self.assertTrue(
                    any(m.startswith(f"{rel}: ") and "シンボリックリンクは許可されていません" in m for m in cat6_errs),
                    (rel, cat6_errs),
                )

    def test_doctor_cat3_aico_skill_scripts_and_ext_symlinks_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._setup_clean_doctor_repo(base / "cat3_sym", integration_branch="develop")
            ext_dir = base / "ext_scripts"
            ext_dir.mkdir()
            ext_py = base / "ext_bad.py"
            ext_py.write_text("print(1)\n", encoding="utf-8", newline="\n")
            ext_md = base / "ext_ref.md"
            ext_md.write_text("# ref\n", encoding="utf-8", newline="\n")

            create_symlink_or_skip(self, repo / ".agents" / "skills" / "aico-review" / "scripts", ext_dir)
            create_symlink_or_skip(self, repo / ".agents" / "skills" / "aico-discuss" / "bad.py", ext_py)
            refs_dir = repo / ".agents" / "skills" / "aico-review" / "references"
            refs_dir.mkdir(parents=True, exist_ok=True)
            create_symlink_or_skip(self, refs_dir / "link.md", ext_md)

            p_err = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_err.returncode, 1)
            d_err = parse_json_output(p_err)
            cat3_errs = [
                c["message"]
                for c in d_err["data"]["checks"]
                if c["category"] == "コンテキスト・配置構造" and c["level"] == "ERROR"
            ]
            self.assertTrue(
                any(
                    "scripts/ ディレクトリが混入しています" in m and ".agents/skills/aico-review/scripts" in m
                    for m in cat3_errs
                ),
                cat3_errs,
            )
            self.assertTrue(
                any(
                    "スクリプトファイルが混入しています" in m and ".agents/skills/aico-discuss/bad.py" in m
                    for m in cat3_errs
                ),
                cat3_errs,
            )
            # Symlinked auxiliary markdown under references/ is outside Cat 3/4 symlink error scope
            all_problem_msgs = [c["message"] for c in d_err["data"]["checks"] if c["level"] != "OK"]
            self.assertFalse(any("references/link.md" in m for m in all_problem_msgs), all_problem_msgs)

    def test_doctor_managed_symlinks_pointing_to_arbitrary_and_external_targets_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._setup_clean_doctor_repo(base / "mgmt_sym_targets", integration_branch="develop")
            run_script(repo, "create_discussion.py", "--slug", "d1", "--title", "D1", clear_ci_env=True)
            t_res = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "t1", "--title", "T1", "--json", clear_ci_env=True)
            )
            t_dir = (repo / t_res["path"]).parent
            self.assertEqual(run_script(repo, "rebuild_indexes.py", clear_ci_env=True).returncode, 0)

            art_dir = t_dir / "artifacts"
            art_dir.mkdir(parents=True)
            art_sample = art_dir / "sample.md"
            art_sample.write_text("---\nid: wrong-id\ntitle: '# invalid'\n---\n", encoding="utf-8", newline="\n")
            art_finding = art_dir / "finding.md"
            art_finding.write_text("---\nid: wrong-finding\nstatus: bad\n---\n", encoding="utf-8", newline="\n")

            outside_idx = base / "outside_idx.md"
            outside_idx.write_text("---\nid: ext\nstatus: unknown\n---\n", encoding="utf-8", newline="\n")

            # 1. Symlink at review/findings/ pointing to artifacts/ must only report symlink violation
            finding_link = t_dir / "review" / "findings" / "implementation-round1-001-link.md"
            finding_link.parent.mkdir(parents=True, exist_ok=True)
            create_symlink_or_skip(self, finding_link, art_finding)

            p_f = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_f.returncode, 1)
            d_f = parse_json_output(p_f)
            cat6_f_errs = [
                c["message"]
                for c in d_f["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"
            ]
            finding_rel = f"management/04.tickets/{t_res['id']}/review/findings/implementation-round1-001-link.md"
            self.assertEqual(len(cat6_f_errs), 1, cat6_f_errs)
            self.assertTrue(
                cat6_f_errs[0].startswith(f"{finding_rel}: ")
                and "シンボリックリンクは許可されていません" in cat6_f_errs[0],
                cat6_f_errs,
            )
            self.assertFalse(any("artifacts/" in c["message"] for c in d_f["data"]["checks"] if c["level"] != "OK"))
            self.assertFalse(
                any("一覧の鮮度ドリフト" in c["message"] for c in d_f["data"]["checks"]),
                d_f["data"]["checks"],
            )

            # 2. Add symlinks at primary records pointing to artifacts/ and outside repo
            disc_link = repo / "management" / "02.discussions" / "20261201-000000-discussion-sym.md"
            ext_ticket_dir = repo / "management" / "04.tickets" / "20261201-000000-ticket-ext"
            ext_ticket_dir.mkdir(parents=True)
            ext_ticket_link = ext_ticket_dir / "index.md"
            create_symlink_or_skip(self, disc_link, art_sample)
            create_symlink_or_skip(self, ext_ticket_link, outside_idx)

            p_all = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_all.returncode, 1)
            d_all = parse_json_output(p_all)
            cat6_errs = [
                c["message"]
                for c in d_all["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"
            ]
            expected_rels = (
                "management/02.discussions/20261201-000000-discussion-sym.md",
                "management/04.tickets/20261201-000000-ticket-ext/index.md",
                finding_rel,
            )
            self.assertEqual(len(cat6_errs), len(expected_rels), cat6_errs)
            for rel in expected_rels:
                self.assertTrue(
                    any(m.startswith(f"{rel}: ") and "シンボリックリンクは許可されていません" in m for m in cat6_errs),
                    (rel, cat6_errs),
                )
            self.assertFalse(
                any(
                    "artifacts/" in c["message"] or "outside_idx" in c["message"]
                    for c in d_all["data"]["checks"]
                    if c["level"] != "OK"
                ),
                d_all["data"]["checks"],
            )
            cat6_oks = [
                c["message"]
                for c in d_all["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "OK"
            ]
            self.assertIn("相互参照検査は読み込めない記録があるためスキップしました", cat6_oks)
            self.assertFalse(
                any("一覧の鮮度ドリフト" in c["message"] for c in d_all["data"]["checks"]),
                d_all["data"]["checks"],
            )

    def test_doctor_and_freshness_ignore_symlinked_review_dir_with_skip(self) -> None:
        if str(SCRIPTS_LIB_ROOT) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_LIB_ROOT))
        from _lib import indexes, manifest

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._setup_clean_doctor_repo(base / "rev_dir_sym", integration_branch="develop")
            t1_res = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "t1", "--title", "T1", "--json", clear_ci_env=True)
            )
            t2_res = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "t2", "--title", "T2", "--json", clear_ci_env=True)
            )
            self.assertEqual(
                run_script(
                    repo, "create_runbook.py", "--slug", "ops", "--title", "Ops", clear_ci_env=True
                ).returncode,
                0,
            )
            rec_res = parse_json_output(
                run_script(
                    repo,
                    "create_runbook_record.py",
                    "--runbook",
                    "ops",
                    "--slug",
                    "daily",
                    "--title",
                    "Daily",
                    "--json",
                    clear_ci_env=True,
                )
            )
            self.assertEqual(run_script(repo, "rebuild_indexes.py", clear_ci_env=True).returncode, 0)

            t1_dir = (repo / t1_res["path"]).parent
            t2_dir = (repo / t2_res["path"]).parent
            rec_dir = (repo / rec_res["path"]).parent

            # Arbitrary-area directory containing invalid index.md (no findings marker) and invalid finding
            rev_target = t1_dir / "artifacts" / "rev_dir"
            (rev_target / "findings").mkdir(parents=True, exist_ok=True)
            (rev_target / "index.md").write_text("# Arbitrary\nno marker here\n", encoding="utf-8", newline="\n")
            (rev_target / "findings" / "implementation-round1-001-bad.md").write_text(
                "---\nid: wrong\nstatus: bad\n---\n", encoding="utf-8", newline="\n"
            )

            # Case 1: Normal ticket t1 and Runbook record with review/ symlinked to artifacts/rev_dir
            for container in (t1_dir, rec_dir):
                rev_path = container / "review"
                if rev_path.exists():
                    shutil.rmtree(rev_path)
                create_symlink_or_skip(self, rev_path, rev_target)

            p_case1 = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_case1.returncode, 1)
            d_case1 = parse_json_output(p_case1)
            cat5_errs1 = [
                c["message"]
                for c in d_case1["data"]["checks"]
                if c["category"] == "マーカー整合" and c["level"] == "ERROR"
            ]
            self.assertEqual(cat5_errs1, [], cat5_errs1)
            cat6_errs1 = [
                c["message"]
                for c in d_case1["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"
            ]
            expected_rev_rels1 = (
                f"management/04.tickets/{t1_res['id']}/review",
                f"management/05.runbooks/ops/records/{rec_res['id']}/review",
            )
            self.assertEqual(len(cat6_errs1), len(expected_rev_rels1), cat6_errs1)
            for rel in expected_rev_rels1:
                self.assertTrue(
                    any(m.startswith(f"{rel}: ") and "シンボリックリンクは許可されていません" in m for m in cat6_errs1),
                    (rel, cat6_errs1),
                )
            cat7_probs1 = [
                c["message"]
                for c in d_case1["data"]["checks"]
                if c["category"] == "一覧鮮度・リンク・Markdown構造" and c["level"] != "OK"
            ]
            self.assertEqual(cat7_probs1, [], cat7_probs1)
            self.assertFalse(
                any("artifacts/" in c["message"] for c in d_case1["data"]["checks"] if c["level"] != "OK"),
                d_case1["data"]["checks"],
            )

            # Direct check_index_freshness in both integration and pr modes must skip symlinked review/
            ctx = manifest.resolve_context(SCRIPTS_LIB_ROOT / "doctor.py", str(repo))
            stale_int = indexes.check_index_freshness(ctx, current_branch="develop", mode="integration")
            self.assertEqual(stale_int, [], stale_int)
            t1_branch = f"feature/{t1_res['id']}"
            stale_pr = indexes.check_index_freshness(
                ctx, current_branch=t1_branch, mode="pr", target_branch=t1_branch
            )
            self.assertEqual(stale_pr, [], stale_pr)

            # Case 2: Ticket t2 with BOTH index.md symlinked outside and review/ symlinked to artifacts/rev_dir
            outside_idx = base / "outside_t2.md"
            outside_idx.write_text("# Outside\nno frontmatter or markers\n", encoding="utf-8", newline="\n")
            (t2_dir / "index.md").unlink()
            create_symlink_or_skip(self, t2_dir / "index.md", outside_idx)
            if (t2_dir / "review").exists():
                shutil.rmtree(t2_dir / "review")
            create_symlink_or_skip(self, t2_dir / "review", rev_target)

            p_case2 = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_case2.returncode, 1)
            d_case2 = parse_json_output(p_case2)
            cat5_errs2 = [
                c["message"]
                for c in d_case2["data"]["checks"]
                if c["category"] == "マーカー整合" and c["level"] == "ERROR"
            ]
            self.assertEqual(cat5_errs2, [], cat5_errs2)
            cat6_errs2 = [
                c["message"]
                for c in d_case2["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"
            ]
            expected_rels2 = (
                f"management/04.tickets/{t1_res['id']}/review",
                f"management/04.tickets/{t2_res['id']}/index.md",
                f"management/04.tickets/{t2_res['id']}/review",
                f"management/05.runbooks/ops/records/{rec_res['id']}/review",
            )
            self.assertEqual(len(cat6_errs2), len(expected_rels2), cat6_errs2)
            for rel in expected_rels2:
                self.assertTrue(
                    any(m.startswith(f"{rel}: ") and "シンボリックリンクは許可されていません" in m for m in cat6_errs2),
                    (rel, cat6_errs2),
                )
            cat6_oks2 = [
                c["message"]
                for c in d_case2["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "OK"
            ]
            self.assertIn("相互参照検査は読み込めない記録があるためスキップしました", cat6_oks2)
            cat7_probs2 = [
                c["message"]
                for c in d_case2["data"]["checks"]
                if c["category"] == "一覧鮮度・リンク・Markdown構造" and c["level"] != "OK"
            ]
            self.assertEqual(cat7_probs2, [], cat7_probs2)
            self.assertFalse(
                any(
                    "artifacts/" in c["message"] or "outside_t2" in c["message"]
                    for c in d_case2["data"]["checks"]
                    if c["level"] != "OK"
                ),
                d_case2["data"]["checks"],
            )

            # Case 3: Ticket t3 with notes/ and review/findings/ symlinked to arbitrary area
            t3_res = parse_json_output(
                run_script(repo, "create_ticket.py", "--slug", "t3", "--title", "T3", "--json", clear_ci_env=True)
            )
            t3_dir = (repo / t3_res["path"]).parent
            notes_target = t1_dir / "artifacts" / "notes_dir"
            notes_target.mkdir(parents=True, exist_ok=True)
            (notes_target / "001-bad.md").write_text("---\nid: bad\n---\n", encoding="utf-8", newline="\n")
            if (t3_dir / "notes").exists():
                shutil.rmtree(t3_dir / "notes")
            create_symlink_or_skip(self, t3_dir / "notes", notes_target)
            if (t3_dir / "review" / "findings").exists():
                shutil.rmtree(t3_dir / "review" / "findings")
            (t3_dir / "review").mkdir(parents=True, exist_ok=True)
            create_symlink_or_skip(self, t3_dir / "review" / "findings", rev_target / "findings")

            p_case3 = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_case3.returncode, 1)
            d_case3 = parse_json_output(p_case3)
            cat6_errs3 = [
                c["message"]
                for c in d_case3["data"]["checks"]
                if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"
            ]
            for rel in (
                f"management/04.tickets/{t3_res['id']}/notes",
                f"management/04.tickets/{t3_res['id']}/review/findings",
            ):
                self.assertTrue(
                    any(m.startswith(f"{rel}: ") and "シンボリックリンクは許可されていません" in m for m in cat6_errs3),
                    (rel, cat6_errs3),
                )
            self.assertFalse(
                any(
                    "artifacts/" in c["message"] or "outside_t2" in c["message"]
                    for c in d_case3["data"]["checks"]
                    if c["level"] != "OK"
                ),
                d_case3["data"]["checks"],
            )

    def test_doctor_sync_target_root_non_directory_error_and_remediation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._setup_clean_doctor_repo(
                base / "root_non_dir", integration_branch="develop", tools="claude,copilot"
            )
            self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)

            # Regular file at .github/skills
            gh_skills = repo / ".github" / "skills"
            shutil.rmtree(gh_skills)
            gh_skills.write_text("not a dir\n", encoding="utf-8", newline="\n")

            p_file = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_file.returncode, 1)
            d_file = parse_json_output(p_file)
            cat4_file_errs = [
                c
                for c in d_file["data"]["checks"]
                if c["category"] == "スキル・ワーカー同期" and c["level"] == "ERROR"
            ]
            gh_err = [c for c in cat4_file_errs if ".github/skills" in c["message"]]
            self.assertEqual(len(gh_err), 1, cat4_file_errs)
            self.assertIn("同期先ルートが通常ディレクトリではありません", gh_err[0]["message"])
            self.assertIn("退避・削除", gh_err[0]["remediation"])
            self.assertIn("tools/aico sync_agents", gh_err[0]["remediation"])

            # Symlink at .claude/skills (skipped on unprivileged Windows)
            cl_skills = repo / ".claude" / "skills"
            shutil.rmtree(cl_skills)
            ext_skills = base / "ext_claude_skills"
            ext_skills.mkdir()
            create_symlink_or_skip(self, cl_skills, ext_skills)

            p_sym = run_script(repo, "doctor.py", "--all-checks", "--json", clear_ci_env=True)
            self.assertEqual(p_sym.returncode, 1)
            d_sym = parse_json_output(p_sym)
            cat4_sym_errs = [
                c
                for c in d_sym["data"]["checks"]
                if c["category"] == "スキル・ワーカー同期" and c["level"] == "ERROR"
            ]
            cl_err = [c for c in cat4_sym_errs if ".claude/skills" in c["message"]]
            self.assertEqual(len(cl_err), 1, cat4_sym_errs)
            self.assertIn("同期先ルートが通常ディレクトリではありません", cl_err[0]["message"])
            self.assertIn("退避・削除", cl_err[0]["remediation"])
            self.assertIn("tools/aico sync_agents", cl_err[0]["remediation"])


class _PolicyScriptsTestCase(unittest.TestCase):
    """統合ポリシー別の結合テストで共通に使う補助メソッド（テストは持たない）。"""

    INDEX_FILES = (
        "management/index.md",
        "management/02.discussions/index.md",
        "management/03.adr/index.md",
        "management/04.tickets/index.md",
        "management/05.runbooks/index.md",
    )

    _bases: dict[str, Path]

    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls._base_dir = Path(tmp.name)
        cls._bases = {}

    def _repo(self, policy: str) -> Path:
        """doctor --strict が通る、統合ブランチ (develop) 上の模擬リポジトリ。導入は統合ポリシーごとに 1 回だけ行う。"""
        if policy not in self._bases:
            base = _DoctorTestCase._base_repo(self._base_dir / policy)
            if policy == "pr-only":
                self._switch_to_pr_only(base)
            self._bases[policy] = base
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name) / "repo"
        shutil.copytree(self._bases[policy], repo, symlinks=True)
        return repo

    def _branch(self, repo: Path, name: str) -> None:
        """最新の統合ブランチから新しいブランチを作って切り替える。"""
        git(repo, "checkout", "develop")
        git(repo, "checkout", "-b", name)

    def _write(self, repo: Path, rel: str, text: str = "x\n") -> None:
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def _replace(self, path: Path, old: str, new: str) -> None:
        text = self._text(path)
        self.assertEqual(text.count(old), 1, f"{old!r}\n{text}")
        path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")

    def _section(self, path: Path, heading: str) -> str:
        """`## heading` の本文。"""
        parts = re.split(r"^## (.+)$", self._text(path), flags=re.MULTILINE)
        sections = dict(zip(parts[1::2], parts[2::2]))
        self.assertIn(heading, sections)
        return sections[heading]

    def _field(self, path: Path, key: str) -> str:
        found = re.search(rf"^{key}: *(.*)$", self._text(path), re.MULTILINE)
        self.assertIsNotNone(found, key)
        return found.group(1).strip("'\"")

    def _refs(self, path: Path, key: str) -> list[str]:
        """frontmatter の配列キー（discussions / adrs / tickets など）に記録された ID。"""
        found = re.search(rf"^{key}:(.*\n(?:  - .*\n)*)", self._text(path), re.MULTILINE)
        self.assertIsNotNone(found, key)
        return re.findall(r"[0-9]{8}-[0-9]{6}-[a-z0-9-]+", found.group(1))

    def _ok(self, repo: Path, script: str, *args: str) -> dict[str, Any]:
        proc = run_script(repo, script, *args, "--json", clear_ci_env=True)
        self.assertEqual(proc.returncode, 0, f"{script} {args}\n{proc.stdout}{proc.stderr}")
        return parse_json_output(proc)

    def _ng(self, repo: Path, script: str, *args: str) -> str:
        """終了コード 1 を確認し、エラーメッセージを返す。"""
        proc = run_script(repo, script, *args, "--json", clear_ci_env=True)
        self.assertEqual(proc.returncode, 1, f"{script} {args}\n{proc.stdout}{proc.stderr}")
        return "\n".join(parse_json_output(proc)["errors"])

    def _commit(self, repo: Path, message: str) -> None:
        git(repo, "add", "-A")
        git(repo, "commit", "-m", message)

    def _merge(self, repo: Path, branch: str) -> None:
        git(repo, "checkout", "develop")
        git(repo, "merge", "--no-ff", branch, "-m", f"merge: {branch}")

    def _text(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def _append(self, path: Path, text: str) -> None:
        path.write_text(self._text(path) + text, encoding="utf-8", newline="\n")

    def _switch_to_pr_only(self, repo: Path) -> None:
        """管理用ブランチで pr-only へ切り替え、develop へマージした状態にする。"""
        git(repo, "checkout", "-b", "chore/setup")
        m_path = repo / "management" / "aico-manifest.json"
        m = json.loads(self._text(m_path))
        for t in m["tools"]:
            for lvl in ("high", "middle", "low"):
                m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                m["worker_models"][t][lvl]["effort"] = "medium" if t != "antigravity" else ""
        m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        self._ok(repo, "init.py", "--integration-policy", "pr-only")
        self._commit(repo, "chore: switch to pr-only")
        self._merge(repo, "chore/setup")
        git(repo, "branch", "-d", "chore/setup")

    def _setup_repo(self, repo_dir: Path, *, policy: str = "pr-only") -> Path:
        repo = setup_installed_repo(repo_dir, tools="claude")
        if policy == "pr-only":
            self._switch_to_pr_only(repo)
        return repo

    def _set(self, repo: Path, rel: str, *sets: str) -> None:
        args = [a for s in sets for a in ("--set", s)]
        self._ok(repo, "update_frontmatter.py", "--file", rel, *args)

    def _mutating_commands(self, repo: Path) -> list[tuple[str, tuple[str, ...], bool]]:
        """対象にする記録を作り、全変更系スクリプト（update.py を除く）の実行例を返す。

        各要素は (script, args, --allow-non-integration を受け付けるか)。archive_record.py は最後に実行する。
        """
        disc = self._ok(repo, "create_discussion.py", "--slug", "old", "--title", "旧議事録")
        self._set(repo, disc["path"], "status=cancelled")
        tkt = self._ok(repo, "create_ticket.py", "--slug", "base", "--title", "基準")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        tid = tkt["id"]
        return [
            ("create_discussion.py", ("--slug", "g-disc", "--title", "x"), True),
            ("create_adr.py", ("--slug", "g-adr", "--title", "x"), True),
            ("create_ticket.py", ("--slug", "g-tkt", "--title", "x"), True),
            ("create_ticket_note.py", ("--ticket", tid, "--slug", "g-note", "--title", "x"), False),
            ("create_runbook.py", ("--slug", "g-rb", "--title", "x"), True),
            ("create_runbook_record.py", ("--runbook", "ops", "--slug", "g-run", "--title", "x"), True),
            (
                "create_review_finding.py",
                ("--target", tid, "--slug", "g-f", "--title", "x", "--severity", "minor", "--reviewer", "r"),
                False,
            ),
            (
                "record_review_run.py",
                ("--target", tid, "--kind", "initial", "--reviewer", "r", "--base-commit", "c", "--env", "e"),
                False,
            ),
            ("update_frontmatter.py", ("--file", tkt["path"], "--set", "title=改題"), False),
            ("update_changed_files.py", ("--ticket", tid), False),
            ("rebuild_indexes.py", (), True),
            ("rebuild_indexes.py", ("--scope", "reviews", "--target", tid), True),
            ("sync_agents.py", (), False),
            ("archive_record.py", ("--target", disc["id"]), True),
        ]

    def _check_ac(self, repo: Path, rel: str) -> None:
        path = repo / rel
        path.write_text(self._text(path).replace("- [ ]", "- [x]"), encoding="utf-8", newline="\n")

    def _finish_ticket(self, repo: Path, rel: str) -> None:
        """起票直後のチケットを closing / done まで進める。"""
        self._set(repo, rel, "status=in-progress", "phase=planning", "phase_status=working")
        self._set(repo, rel, "phase=implementation")
        self._set(repo, rel, "phase=closing")
        self._check_ac(repo, rel)
        self._set(repo, rel, "status=done", "phase_status=done")

    def _assert_doctor_strict(self, repo: Path) -> None:
        proc = run_script(repo, "doctor.py", "--strict", "--json", clear_ci_env=True)
        data = parse_json_output(proc)
        self.assertEqual(data["errors"], [], proc.stdout)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def _assert_clean_after_merge(self, repo: Path) -> None:
        self._assert_doctor_strict(repo)
        self.assertEqual(git(repo, "status", "--porcelain").stdout, "")

    def _next_skill(self, repo: Path, ticket: str) -> str:
        data = self._ok(repo, "ticket_status.py", "--ticket", ticket)["data"]
        self.assertEqual(data["integration_policy"], "pr-only")
        self.assertRegex(data["recommended_reason"], "一覧再生成は?不要")
        return data["recommended_next_skill"]


class TestPrOnlyDailyScripts(_PolicyScriptsTestCase):
    """integration_policy (local-update / pr-only) の日次スクリプト結合テスト。"""

    def test_pr_only_branch_guard_on_all_mutating_scripts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "guard")
            git(repo, "checkout", "-b", "chore/fixtures")
            commands = self._mutating_commands(repo)
            self._commit(repo, "chore: fixtures")
            self._merge(repo, "chore/fixtures")
            tid = next(args[1] for script, args, _ in commands if script == "create_ticket_note.py")

            def assert_rejected(root: Path, label: str, *, variants: bool = True) -> None:
                before = snapshot_tree(root)
                for script, args, allows in commands:
                    extras: list[tuple[str, ...]] = [()]
                    if variants:
                        extras.append(("--dry-run",))
                        if allows:
                            extras += [("--allow-non-integration",), ("--allow-non-integration", "--dry-run")]
                    for extra in extras:
                        with self.subTest(env=label, script=script, args=args, extra=extra):
                            msg = self._ng(root, script, *args, *extra)
                            self.assertIn("integration_policy: pr-only", msg)
                            self.assertNotIn("--allow-non-integration", msg)
                self.assertEqual(snapshot_tree(root), before, label)

            assert_rejected(repo, "integration")

            # 読み取り専用は統合ブランチ上でも動く
            before = snapshot_tree(repo)
            self._ok(repo, "sync_agents.py", "--check")
            self._ok(repo, "ticket_status.py")
            self._ok(repo, "ticket_status.py", "--ticket", tid)
            self._ok(repo, "doctor.py")
            self.assertEqual(snapshot_tree(repo), before)

            git(repo, "checkout", "--detach", "HEAD")
            assert_rejected(repo, "detached")

            nongit = Path(td) / "nongit"
            shutil.copytree(repo, nongit, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            assert_rejected(nongit, "non-git", variants=False)

            git(repo, "checkout", "develop")
            git(repo, "checkout", "-b", "feature/guard")
            for script, args, _ in commands:
                with self.subTest(env="working", script=script, args=args):
                    self._ok(repo, script, *args)

    def test_local_update_branch_guard_is_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "lu", policy="local-update")
            tkt = self._ok(repo, "create_ticket.py", "--slug", "base", "--title", "基準")
            disc = self._ok(repo, "create_discussion.py", "--slug", "old", "--title", "旧議事録")
            self._set(repo, disc["path"], "status=cancelled")
            self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
            self._commit(repo, "chore: fixtures")
            git(repo, "checkout", "-b", "feature/work")

            # 07 章 2.3 節で local-update 時に統合ブランチ必須とする全スクリプト
            for script, args in (
                ("create_discussion.py", ("--slug", "d", "--title", "x")),
                ("create_adr.py", ("--slug", "a", "--title", "x")),
                ("create_ticket.py", ("--slug", "t", "--title", "x")),
                ("create_runbook.py", ("--slug", "rb", "--title", "x")),
                ("create_runbook_record.py", ("--runbook", "ops", "--slug", "run", "--title", "x")),
                ("rebuild_indexes.py", ()),
                ("archive_record.py", ("--target", disc["id"])),
            ):
                with self.subTest(script=script):
                    before = snapshot_tree(repo)
                    msg = self._ng(repo, script, *args)
                    self.assertIn("--allow-non-integration", msg)
                    self.assertEqual(snapshot_tree(repo), before)
                    self._ok(repo, script, *args, "--allow-non-integration")

            # 作業ブランチ系は local-update ではどのブランチでも実行できる
            for i, checkout in enumerate((("feature/work",), ("develop",), ("--detach", "develop"))):
                with self.subTest(checkout=checkout):
                    git(repo, "add", "-A")
                    git(repo, "commit", "--allow-empty", "-m", "chore: wip")
                    git(repo, "checkout", *checkout)
                    self._set(repo, tkt["path"], f"title=改題{i}")
                    self._ok(repo, "create_ticket_note.py", "--ticket", tkt["id"], "--slug", f"n{i}", "--title", "x")
                    self._ok(repo, "rebuild_indexes.py", "--scope", "reviews", "--target", tkt["id"])
                    self._ok(repo, "sync_agents.py")

    def test_create_ticket_output_contract_by_policy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "contract", policy="local-update")

            def assert_contract(policy: str, current: str) -> None:
                for i, (extra, matches) in enumerate(
                    (((), False), (("--branch", current), True), (("--branch", "feature/other"), False))
                ):
                    for dry in ((), ("--dry-run",)):
                        with self.subTest(policy=policy, extra=extra, dry=dry):
                            slug = f"c{i}-{len(dry)}-{policy}"
                            data = self._ok(
                                repo, "create_ticket.py", "--slug", slug, "--title", "x", *extra, *dry
                            )["data"]
                            self.assertEqual(data["integration_policy"], policy)
                            self.assertIs(data["branch_matches_current"], matches)
                            proc = run_script(
                                repo,
                                "create_ticket.py",
                                "--slug",
                                f"{slug}-text",
                                "--title",
                                "x",
                                *extra,
                                *dry,
                                clear_ci_env=True,
                            )
                            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                            guided = policy == "pr-only" and not matches
                            for phrase in ("1 PR 完結", "先行マージ", "update_frontmatter.py"):
                                self.assertEqual(phrase in proc.stdout, guided, proc.stdout)

            assert_contract("local-update", "develop")
            git(repo, "reset", "-q", "--hard")
            git(repo, "clean", "-qfd")

            self._switch_to_pr_only(repo)
            git(repo, "checkout", "-b", "feature/contract")
            assert_contract("pr-only", "feature/contract")

            # 案内されたコマンドをそのまま実行すると branch が現在ブランチになる
            proc = run_script(repo, "create_ticket.py", "--slug", "guided", "--title", "x", clear_ci_env=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            found = re.search(r"`(update_frontmatter\.py [^`]+)`", proc.stdout)
            self.assertIsNotNone(found, proc.stdout)
            script, *args = found.group(1).split()
            updated = self._ok(repo, script, *args)
            self.assertEqual(updated["data"]["updated_fields"]["branch"], "feature/contract")
            self.assertIn("branch: feature/contract", self._text(repo / updated["path"]))

    def test_references_are_one_directional_only_under_pr_only(self) -> None:
        for policy in ("local-update", "pr-only"):
            with self.subTest(policy=policy), tempfile.TemporaryDirectory() as td:
                self._check_references(Path(td) / "refs", policy)

    def _check_references(self, repo_dir: Path, policy: str) -> None:
        one_way = policy == "pr-only"
        repo = self._setup_repo(repo_dir, policy=policy)
        if one_way:
            git(repo, "checkout", "-b", "chore/refs")

        def new(script: str, slug: str, *args: str) -> dict[str, Any]:
            return self._ok(repo, script, "--slug", slug, "--title", "x", *args)

        def assert_counterparts(before: dict[str, bytes], source: dict[str, Any], source_id: str) -> None:
            for rel, content in before.items():
                if one_way:
                    self.assertEqual((repo / rel).read_bytes(), content, f"書き戻された: {rel}")
                else:
                    self.assertIn(source_id, self._text(repo / rel), f"書き戻されていない: {rel}")

        def snap(*records: dict[str, Any]) -> dict[str, bytes]:
            return {r["path"]: (repo / r["path"]).read_bytes() for r in records}

        def assert_recorded(record: dict[str, Any], *ids: str) -> None:
            text = self._text(repo / record["path"])
            for rid in ids:
                self.assertIn(rid, text, record["path"])

        disc = new("create_discussion.py", "d1")
        adr = new("create_adr.py", "a1", "--status", "accepted")
        parent = new("create_ticket.py", "parent")
        new("create_runbook.py", "ops")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "r1", "--title", "x")

        # 作成時の指定
        before = snap(disc, parent)
        a2 = new("create_adr.py", "a2", "--discussion", disc["id"], "--ticket", parent["id"])
        assert_counterparts(before, a2, a2["id"])
        assert_recorded(a2, disc["id"], parent["id"])

        before = snap(parent, disc, adr)
        child = new(
            "create_ticket.py", "child", "--parent", parent["id"], "--discussion", disc["id"], "--adr", adr["id"]
        )
        assert_counterparts(before, child, child["id"])
        assert_recorded(child, parent["id"], disc["id"], adr["id"])

        # update_frontmatter.py による更新
        t2 = new("create_ticket.py", "t2")
        d2 = new("create_discussion.py", "d2")
        a3 = new("create_adr.py", "a3")
        t3 = new("create_ticket.py", "t3")
        for source, flags, targets in (
            (t2, ("--set", f"parent={parent['id']}"), (parent,)),
            (t2, ("--add", f"discussions={disc['id']}"), (disc,)),
            (t2, ("--add", f"adrs={adr['id']}"), (adr,)),
            (parent, ("--add", f"children={t3['id']}"), (t3,)),
            (d2, ("--add", f"tickets={parent['id']}"), (parent,)),
            (d2, ("--add", f"adrs={adr['id']}"), (adr,)),
            (a3, ("--add", f"tickets={parent['id']}"), (parent,)),
            (a3, ("--add", f"discussions={disc['id']}"), (disc,)),
        ):
            with self.subTest(flags=flags):
                before = snap(*targets)
                self._ok(repo, "update_frontmatter.py", "--file", source["path"], *flags)
                assert_counterparts(before, source, source["id"])
                assert_recorded(source, flags[1].split("=", 1)[1])

        # 不存在・種別違い・自己参照は両ポリシーで拒否し、何も変更しない
        missing = "20000101-000000-ticket-missing"
        rejected: list[tuple[str, tuple[str, ...]]] = []
        for flag, value in (
            ("--parent", missing),
            ("--parent", disc["id"]),
            ("--discussion", missing),
            ("--discussion", adr["id"]),
            ("--adr", missing),
            ("--adr", disc["id"]),
        ):
            rejected.append(("create_ticket.py", ("--slug", "ng", "--title", "x", flag, value)))
        for flag, value in (
            ("--ticket", missing),
            ("--ticket", disc["id"]),
            ("--discussion", missing),
            ("--discussion", parent["id"]),
        ):
            rejected.append(("create_adr.py", ("--slug", "ng", "--title", "x", flag, value)))
        for source, flag, value in (
            (t2, "--set", f"parent={missing}"),
            (t2, "--set", f"parent={disc['id']}"),
            (t2, "--set", f"parent={t2['id']}"),
            (t2, "--add", f"children={t2['id']}"),
            (t2, "--add", f"children={missing}"),
            (t2, "--add", f"discussions={adr['id']}"),
            (t2, "--add", f"adrs={missing}"),
            (d2, "--add", f"tickets={adr['id']}"),
            (a3, "--add", f"discussions={parent['id']}"),
            (run, "--add", f"followups={missing}"),
        ):
            rejected.append(("update_frontmatter.py", ("--file", source["path"], flag, value)))
        # 参照をパスで指定した場合と、片方向の参照（superseded_by・followups）も同じとする
        for flag, value in (("--parent", disc["path"]), ("--discussion", adr["path"]), ("--adr", disc["path"])):
            rejected.append(("create_ticket.py", ("--slug", "ng", "--title", "x", flag, value)))
        for flag, value in (("--ticket", disc["path"]), ("--discussion", parent["path"])):
            rejected.append(("create_adr.py", ("--slug", "ng", "--title", "x", flag, value)))
        for source, flag, value in (
            (t2, "--set", f"parent={t2['path']}"),
            (t2, "--add", f"children={t2['path']}"),
            (t2, "--add", f"discussions={adr['path']}"),
            (a3, "--set", f"superseded_by={missing}"),
            (a3, "--set", f"superseded_by={disc['id']}"),
            (a3, "--set", f"superseded_by={a3['id']}"),
            (a3, "--set", f"superseded_by={a3['path']}"),
            (run, "--add", f"followups={adr['id']}"),
            (run, "--add", "followups=ops"),
            (run, "--add", f"followups={run['id']}"),
        ):
            rejected.append(("update_frontmatter.py", ("--file", source["path"], flag, value)))
        # 正しい参照と誤った参照を同時に指定した場合
        mixed = ("--add", f"tickets={t2['id']}", "--add", f"adrs={missing}")
        rejected.append(("update_frontmatter.py", ("--file", d2["path"], *mixed)))
        before_tree = snapshot_tree(repo)
        for script, args in rejected:
            with self.subTest(rejected=args):
                self._ng(repo, script, *args)
        self.assertEqual(snapshot_tree(repo), before_tree)

        # 例外: --supersedes と --followup-from は両ポリシーで相手側を更新する
        a4 = new("create_adr.py", "a4", "--status", "accepted", "--supersedes", adr["id"])
        old_text = self._text(repo / adr["path"])
        self.assertIn("status: deprecated", old_text)
        self.assertIn(f"superseded_by: {a4['id']}", old_text)

        a5 = new("create_adr.py", "a5", "--status", "accepted")
        self._ok(
            repo, "update_frontmatter.py", "--file", a3["path"], "--set", "status=accepted", "--supersedes", a5["id"]
        )
        old_text = self._text(repo / a5["path"])
        self.assertIn("status: deprecated", old_text)
        self.assertIn(f"superseded_by: {a3['id']}", old_text)

        ft = new("create_ticket.py", "follow-t", "--followup-from", run["id"])
        fd = new("create_discussion.py", "follow-d", "--followup-from", run["id"])
        assert_recorded(run, ft["id"], fd["id"])

    def test_pr_only_shared_indexes_stay_static(self) -> None:
        static_tail = (
            "PR 型運用（`integration_policy: pr-only`）のため、本ファイルでの自動集計は停止している。  \n"
            "最新の一覧は本ディレクトリ配下の記録原本、またはダッシュボード出力（HTML / JSON）を参照すること。"
        )
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "static")
            git(repo, "checkout", "-b", "chore/records")
            dash = repo / "management" / "index.md"
            note = "手書きメモ（保持対象）\n"
            dash.write_text(
                self._text(dash).replace("## 区分サマリ", f"{note}\n## 区分サマリ", 1),
                encoding="utf-8",
                newline="\n",
            )

            def shared() -> dict[str, tuple[str, int]]:
                tree = snapshot_tree(repo)
                return {rel: tree[rel] for rel in self.INDEX_FILES}

            before = shared()
            self._ok(repo, "create_discussion.py", "--slug", "d", "--title", "議事録S")
            self._ok(repo, "create_adr.py", "--slug", "a", "--title", "ADR-S", "--status", "accepted")
            tkt = self._ok(repo, "create_ticket.py", "--slug", "t", "--title", "チケットS")
            self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順S")
            run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "r", "--title", "実施S")
            self.assertEqual(shared(), before)

            self._ok(repo, "rebuild_indexes.py")
            self.assertEqual(shared(), before)
            self.assertIn(note, self._text(dash))
            self.assertIn("本ファイルでの自動集計は停止している。", self._text(dash))
            self.assertIn("進行中チケットの自動集計は停止している。", self._text(dash))
            for rel in self.INDEX_FILES[1:]:
                self.assertIn(static_tail, self._text(repo / rel), rel)

            # review/index.md は指摘の追加へ追従する（対象指定と全体再生成の双方）
            review_args = ("--slug", "f", "--title", "指摘", "--severity", "minor", "--reviewer", "r")
            finding = self._ok(repo, "create_review_finding.py", "--target", tkt["id"], *review_args)
            self._ok(repo, "rebuild_indexes.py", "--scope", "reviews", "--target", tkt["id"])
            review_index = (repo / tkt["path"]).parent / "review" / "index.md"
            self.assertIn(finding["id"], self._text(review_index))
            rb_finding = self._ok(repo, "create_review_finding.py", "--target", f"ops/{run['id']}", *review_args)
            self._ok(repo, "rebuild_indexes.py")
            rb_index = (repo / run["path"]).parent / "review" / "index.md"
            self.assertIn(rb_finding["id"], self._text(rb_index))
            self.assertEqual(shared(), before)

    def test_pr_only_single_pr_and_ticket_first_flows(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "flow")
            git(repo, "checkout", "-b", "chore/record")
            disc = self._ok(repo, "create_discussion.py", "--slug", "topic", "--title", "方針")
            self._commit(repo, "docs: discussion")
            self._merge(repo, "chore/record")
            self._assert_clean_after_merge(repo)

            with self.subTest(flow="single-pr"):
                git(repo, "checkout", "-b", "feature/single")
                tkt = self._ok(
                    repo,
                    "create_ticket.py",
                    "--slug",
                    "single",
                    "--title",
                    "1 PR 完結",
                    "--branch",
                    "feature/single",
                    "--discussion",
                    disc["id"],
                )
                self._commit(repo, "docs: ticket")
                self._set(repo, tkt["path"], "status=in-progress", "phase=planning", "phase_status=working")
                self._set(repo, tkt["path"], "phase=implementation")
                (repo / "single.txt").write_text("single\n", encoding="utf-8", newline="\n")
                self._ok(repo, "create_ticket_note.py", "--ticket", tkt["id"], "--slug", "memo", "--title", "メモ")
                finding = self._ok(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    tkt["id"],
                    "--slug",
                    "f",
                    "--title",
                    "指摘",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "r",
                    "--status",
                    "in-progress",
                )
                self._set(repo, finding["path"], "status=done")
                self._ok(
                    repo,
                    "record_review_run.py",
                    "--target",
                    tkt["id"],
                    "--kind",
                    "initial",
                    "--reviewer",
                    "r",
                    "--base-commit",
                    "HEAD",
                    "--env",
                    "test",
                )
                self._ok(repo, "rebuild_indexes.py", "--scope", "reviews", "--target", tkt["id"])
                self._set(repo, tkt["path"], "phase=closing")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self._check_ac(repo, tkt["path"])
                self._set(repo, tkt["path"], "status=done", "phase_status=done")
                self._commit(repo, "feat: single")
                self._merge(repo, "feature/single")
                self._assert_clean_after_merge(repo)
                self.assertEqual(self._next_skill(repo, tkt["id"]), "none")

            with self.subTest(flow="ticket-first"):
                git(repo, "checkout", "-b", "chore/backlog")
                tkt = self._ok(repo, "create_ticket.py", "--slug", "later", "--title", "先行起票")
                branch = f"feature/{tkt['id']}"
                self._commit(repo, "docs: backlog")
                self._merge(repo, "chore/backlog")
                self._assert_clean_after_merge(repo)

                git(repo, "checkout", "-b", branch)
                self._finish_ticket(repo, tkt["path"])
                (repo / "later.txt").write_text("later\n", encoding="utf-8", newline="\n")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self._commit(repo, "feat: later")
                self._merge(repo, branch)
                self._assert_clean_after_merge(repo)
                self.assertEqual(self._next_skill(repo, tkt["id"]), "none")

    def test_pr_only_completed_ticket_across_merge_methods(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "merge")
            for method in ("merge", "squash", "rebase"):
                with self.subTest(method=method):
                    branch = f"feature/{method}"
                    git(repo, "checkout", "-b", branch)
                    tkt = self._ok(
                        repo, "create_ticket.py", "--slug", method, "--title", method, "--branch", branch
                    )
                    self._commit(repo, f"docs: {method} ticket")
                    self._finish_ticket(repo, tkt["path"])
                    self._commit(repo, f"docs: {method} done")

                    if method == "merge":
                        self._merge(repo, branch)
                    elif method == "squash":
                        git(repo, "checkout", "develop")
                        git(repo, "merge", "--squash", branch)
                        git(repo, "commit", "-m", "feat: squashed")
                    else:
                        git(repo, "checkout", "develop")
                        (repo / "advance.txt").write_text("advance\n", encoding="utf-8", newline="\n")
                        self._commit(repo, "chore: advance develop")
                        git(repo, "checkout", branch)
                        git(repo, "rebase", "develop")
                        git(repo, "checkout", "develop")
                        git(repo, "merge", "--ff-only", branch)
                    git(repo, "branch", "-D", branch)

                    self.assertEqual(self._next_skill(repo, tkt["id"]), "none")
                    self._assert_clean_after_merge(repo)

    def test_ticket_status_policy_and_pr_only_closed_judgement(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "status", policy="local-update")
            tkt = self._ok(repo, "create_ticket.py", "--slug", "lu", "--title", "x")
            for args in ((), ("--ticket", tkt["id"])):
                with self.subTest(policy="local-update", args=args):
                    data = self._ok(repo, "ticket_status.py", *args)["data"]
                    self.assertEqual(data["integration_policy"], "local-update")
                    self.assertEqual(data["ticket"] is None, not args)
            self._commit(repo, "docs: local-update ticket")
            self._switch_to_pr_only(repo)

            data = self._ok(repo, "ticket_status.py")["data"]
            self.assertIsNone(data["ticket"])
            self.assertEqual(data["integration_policy"], "pr-only")

            git(repo, "checkout", "-b", "feature/closing")
            done = self._ok(repo, "create_ticket.py", "--slug", "d", "--title", "x", "--branch", "feature/closing")
            self._finish_ticket(repo, done["path"])
            cancelled = self._ok(repo, "create_ticket.py", "--slug", "c", "--title", "x")
            self._set(repo, cancelled["path"], "status=cancelled")
            self._commit(repo, "docs: closed tickets")
            git(repo, "branch", "feature/another")

            expected = ((done["id"], "aico-ticket-close"), (cancelled["id"], "aico-ticket-cancel"))
            for checkout in (("feature/closing",), ("feature/another",), ("--detach", "feature/closing")):
                git(repo, "checkout", *checkout)
                if checkout == ("feature/another",):
                    git(repo, "merge", "--ff-only", "feature/closing")
                for ticket_id, skill in expected:
                    with self.subTest(checkout=checkout, skill=skill):
                        self.assertEqual(self._next_skill(repo, ticket_id), skill)

            self._merge(repo, "feature/closing")
            for ticket_id, skill in expected:
                with self.subTest(checkout="develop", skill=skill):
                    self.assertEqual(self._next_skill(repo, ticket_id), "none")

            git(repo, "checkout", "-b", "chore/archive")
            for ticket_id, _ in expected:
                self._ok(repo, "archive_record.py", "--target", ticket_id)
            for ticket_id, skill in expected:
                with self.subTest(checkout="chore/archive", archived=skill):
                    self.assertEqual(self._next_skill(repo, ticket_id), skill)
            self._commit(repo, "chore: archive")
            self._merge(repo, "chore/archive")
            for ticket_id, skill in expected:
                with self.subTest(checkout="develop", archived=skill):
                    self.assertEqual(self._next_skill(repo, ticket_id), "none")

    def test_pr_only_archive_record_rewrites_links_without_index_diff(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._setup_repo(Path(td) / "archive")
            git(repo, "checkout", "-b", "chore/records")
            disc = self._ok(repo, "create_discussion.py", "--slug", "d", "--title", "x")
            tkt = self._ok(repo, "create_ticket.py", "--slug", "t", "--title", "x")
            self._finish_ticket(repo, tkt["path"])
            disc_file = repo / disc["path"]
            tkt_file = repo / tkt["path"]
            disc_name = disc_file.name
            self._append(disc_file, f"\n[チケット](../04.tickets/{tkt['id']}/index.md)\n")
            self._append(tkt_file, f"\n[議事録](../../02.discussions/{disc_name})\n")
            self._commit(repo, "docs: records")
            self._merge(repo, "chore/records")

            git(repo, "checkout", "-b", "chore/archive")
            tree = snapshot_tree(repo)
            before = {rel: tree[rel] for rel in self.INDEX_FILES}
            res = self._ok(repo, "archive_record.py", "--target", tkt["id"])

            moved = repo / "management" / "04.tickets" / "archived" / tkt["id"] / "index.md"
            self.assertTrue(moved.is_file())
            self.assertFalse(tkt_file.parent.exists())
            self.assertIn(f"](../04.tickets/archived/{tkt['id']}/index.md)", self._text(disc_file))
            self.assertIn(f"](../../../02.discussions/{disc_name})", self._text(moved))
            tree = snapshot_tree(repo)
            self.assertEqual({rel: tree[rel] for rel in self.INDEX_FILES}, before)
            for rel in self.INDEX_FILES:
                self.assertNotIn(rel, res["changed_files"])
            self._commit(repo, "chore: archive")
            self._merge(repo, "chore/archive")
            self._assert_clean_after_merge(repo)


class TestInvalidIntegrationBranch(_PolicyScriptsTestCase):
    """integration_branch の設定が不正なときの、変更系スクリプトの停止（Spec 07 2.3 節）。"""

    REMEDIATION = (
        "management/aico-manifest.json を修正するか、"
        "tools/aico init --integration-branch <ブランチ名> を実行してください"
    )
    MISSING = object()  # 項目そのものがない設定
    INVALID: tuple[Any, ...] = (MISSING, None, 5, ["develop"], "", "  ", " develop", "develop ")

    def _commit_integration_branch(self, repo: Path, value: Any) -> None:
        path = repo / "management" / "aico-manifest.json"
        manifest = json.loads(self._text(path))
        manifest.pop("integration_branch", None)
        if value is not self.MISSING:
            manifest["integration_branch"] = value
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        self._commit(repo, "chore: invalid integration_branch")

    def _assert_stops(self, repo: Path, script: str, *args: str) -> None:
        before = snapshot_tree(repo)
        msg = self._ng(repo, script, *args)
        self.assertIn("integration_branch", msg)
        self.assertIn(self.REMEDIATION, msg)
        self.assertNotIn("--allow-non-integration", msg)
        self.assertEqual(snapshot_tree(repo), before)

    def _check_scripts(self, policy: str) -> None:
        repo = self._repo(policy)
        if policy == "pr-only":
            self._branch(repo, "chore/fixtures")
        commands = self._mutating_commands(repo)
        self._commit(repo, "chore: fixtures")
        if policy == "pr-only":
            self._merge(repo, "chore/fixtures")
        git(repo, "branch", "feature/work")

        # local-update では、統合ブランチ名を使うスクリプトだけが停止する
        stops: list[tuple[str, tuple[str, ...]]] = [("update.py", ("--source", str(TEMPLATE_DIR.parent)))]
        continues: list[tuple[str, tuple[str, ...]]] = []
        for script, args, allows in commands:
            uses_name = script == "update_changed_files.py" or (allows and "reviews" not in args)
            if policy == "pr-only" or uses_name:
                stops += [(script, args), *([(script, (*args, "--allow-non-integration"))] if allows else [])]
            else:
                continues.append((script, args))
            if script == "update_changed_files.py":
                (stops if policy == "pr-only" else continues).append((script, (*args, "--base", "develop")))

        for checkout, value in (
            (("develop",), self.MISSING),
            (("feature/work",), " develop"),
            (("--detach", "develop"), None),
        ):
            git(repo, "checkout", *checkout)
            self._commit_integration_branch(repo, value)
            for script, args in stops:
                with self.subTest(checkout=checkout, script=script, args=args):
                    self._assert_stops(repo, script, *args)
            for script, args in continues:
                with self.subTest("continues", checkout=checkout, script=script, args=args):
                    self._ok(repo, script, *args)
            git(repo, "reset", "-q", "--hard")
            git(repo, "clean", "-qfd")

    def test_local_update_scripts_stop_when_they_use_the_branch_name(self) -> None:
        self._check_scripts("local-update")

    def test_pr_only_scripts_always_stop(self) -> None:
        self._check_scripts("pr-only")

    def test_every_invalid_value_is_rejected_and_diagnosed(self) -> None:
        for policy in ("local-update", "pr-only"):
            repo = self._repo(policy)
            if policy == "pr-only":
                self._branch(repo, "chore/work")
            for value in self.INVALID:
                with self.subTest(policy=policy, value="missing" if value is self.MISSING else value):
                    self._commit_integration_branch(repo, value)
                    self._assert_stops(repo, "create_ticket.py", "--slug", "x", "--title", "x")
                    proc = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    data = parse_json_output(proc)
                    self.assertEqual(len(data["errors"]), 1, data["errors"])
                    self.assertIn("integration_branch", data["errors"][0])
                    self.assertEqual(data["data"]["remediations"][data["errors"][0]], self.REMEDIATION)


class TestRecordUpdates(_PolicyScriptsTestCase):
    """既存の記録を更新する処理の結合テスト（Spec 07 2.3 節「既存の記録の書き換え」、4.2・4.3 節）。"""

    OLD = "2026-01-01 00:00:00"
    NOW = object()  # 実行した日時（OLD ではない値）
    NEW = object()  # 実行して作られた記録の ID

    def _create(self, repo: Path, kind: str, slug: str, *args: str) -> dict[str, Any]:
        return self._ok(repo, f"create_{kind}.py", "--slug", slug, "--title", slug, *args)

    def _restyle(self, path: Path, *, crlf: bool = False) -> None:
        """記録の frontmatter を、値を変えずに手書き風（1 行の配列・引用符・コメント・空行・逆の並び順）にする。

        updated だけは、更新されたかどうかを見分けるため、古い日時にする。
        """
        _, head, body = self._text(path).split("---\n", 2)
        entries: dict[str, str] = {}
        key = ""
        for line in head.splitlines():
            if line.startswith("  - "):
                entries[key] = f"[{', '.join(x for x in (entries[key][1:-1], line[4:]) if x)}]"
            elif line and not line.startswith("#"):
                key, _, value = line.partition(":")
                entries[key] = value.strip()
        entries["title"] = "'" + entries["title"].strip("'\"") + "'"
        entries["updated"] = self.OLD
        styled = "".join(f"# {k} の説明\n{k}:  {v}\n\n" for k, v in sorted(entries.items(), reverse=True))
        path.write_text(f"---\n{styled}---\n{body}", encoding="utf-8", newline="\r\n" if crlf else "\n")

    def _without(self, path_text: str, keys: Any) -> str:
        """frontmatter から keys の項目（配列の要素の行を含む）を除いた全文。"""
        lines = path_text.split("\n")
        end = lines.index("---", 1)
        kept: list[str] = []
        dropping = False
        for line in lines[:end]:
            if not line.startswith("  - "):
                dropping = line.partition(":")[0] in keys
            if not dropping:
                kept.append(line)
        return "\n".join(kept + lines[end:])

    def _item(self, text: str, key: str) -> str:
        """frontmatter の項目 key の行（配列の要素の行を含む）。"""
        found = re.search(rf"^{key}:.*\n(?:  - .*\n)*", text, re.MULTILINE)
        self.assertIsNotNone(found, f"{key}\n{text}")
        return found.group(0)

    def _assert_rewrites(
        self, repo: Path, expected: dict[str, dict[str, Any]], script: str, *args: str
    ) -> dict[str, Any]:
        """script が変えた既存の記録が、expected の {記録: {項目: 値}} だけであることを確かめる。

        --file の対象は、値が変わらない場合も改行だけは LF に揃う。
        """
        paths = [p for p in (repo / "management").rglob("*.md") if self._is_record(repo, p)]
        before = {p.relative_to(repo).as_posix(): (p.read_bytes(), self._text(p)) for p in paths}
        result = self._ok(repo, script, *args)
        changed = {rel for rel, (raw, _) in before.items() if (repo / rel).read_bytes() != raw}
        newline_only = {rel for rel in changed if self._text(repo / rel) == before[rel][1]}
        self.assertEqual(changed - newline_only, set(expected))
        self.assertLessEqual(newline_only, {args[1]} if args[0] == "--file" else set())
        for rel, items in expected.items():
            after = self._text(repo / rel)
            self.assertNotIn(b"\r", (repo / rel).read_bytes(), rel)
            self.assertEqual(self._without(after, items), self._without(before[rel][1], items), rel)
            for key, value in items.items():
                values = value if isinstance(value, list) else [value]
                values = [result["id"] if v is self.NEW else v for v in values]
                actual = self._item(after, key)
                if value is self.NOW:
                    self.assertRegex(actual, rf"^{key}: \d{{4}}-\d\d-\d\d \d\d:\d\d:\d\d\n$")
                    self.assertNotIn(self.OLD, actual)
                elif isinstance(value, list):
                    self.assertEqual(actual, f"{key}:\n" + "".join(f"  - {v}\n" for v in values) if values else f"{key}: []\n")
                else:
                    self.assertEqual(actual, f"{key}: {values[0]}\n")
        return result

    def _is_record(self, repo: Path, path: Path) -> bool:
        rel = path.relative_to(repo).as_posix()
        return rel.split("/")[1] in ("02.discussions", "03.adr", "04.tickets", "05.runbooks") and rel not in self.INDEX_FILES

    def test_only_changed_items_are_rewritten(self) -> None:
        """既存の記録を更新するすべての処理で、値が変わった項目の行だけが変わること。"""
        base = self._repo("local-update")
        new = lambda kind, slug, *args: self._create(base, kind, slug, *args)  # noqa: E731
        disc, disc2 = new("discussion", "d"), new("discussion", "d2")
        adr, adr2 = (new("adr", s, "--status", "accepted") for s in ("a", "a2"))
        old_adr = new("adr", "old", "--status", "accepted")
        parent = new("ticket", "p")
        linked = new("ticket", "k", "--parent", parent["id"], "--discussion", disc["id"], "--adr", adr["id"])
        tkt = new("ticket", "t", "--discussion", disc2["id"], "--adr", adr2["id"])
        new("runbook", "ops")
        run = self._ok(base, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "run")
        self._ok(base, "update_frontmatter.py", "--file", run["path"], "--add", f"followups={linked['id']}")
        # 記録に書かれていない項目へ加える場合も確かめる
        path = base / disc["path"]
        path.write_text(self._text(path).replace("adrs: []\n", ""), encoding="utf-8", newline="\n")

        d, d2, a, a2, old, p, k, t = (r["path"] for r in (disc, disc2, adr, adr2, old_adr, parent, linked, tkt))
        did, d2id, aid, a2id, pid, kid, tid = (r["id"] for r in (disc, disc2, adr, adr2, parent, linked, tkt))
        r = run["path"]
        now, created = self.NOW, self.NEW
        update = "update_frontmatter.py"
        # (スクリプト, 引数, {変わる記録: {項目: 値}})
        cases: tuple[tuple[str, tuple[str, ...], dict[str, dict[str, Any]]], ...] = (
            (
                update,
                ("--file", t, "--set", "title=改題", "--add", f"discussions={did}"),
                {t: {"title": "改題", "updated": now, "discussions": [d2id, did]}, d: {"updated": now, "tickets": [kid, tid]}},
            ),
            (
                update,
                ("--file", t, "--set", f"parent={pid}"),
                {t: {"updated": now, "parent": pid}, p: {"children": [kid, tid]}},
            ),
            (
                update,
                ("--file", p, "--add", f"children={tid}"),
                {p: {"updated": now, "children": [kid, tid]}, t: {"parent": pid}},
            ),
            (
                update,
                ("--file", k, "--set-null", "parent"),
                {k: {"updated": now, "parent": "null"}, p: {"children": []}},
            ),
            (
                update,
                ("--file", k, "--remove", f"discussions={did}", "--remove", f"adrs={aid}"),
                {
                    k: {"updated": now, "discussions": [], "adrs": []},
                    d: {"updated": now, "tickets": []},
                    a: {"updated": now, "tickets": []},
                },
            ),
            (
                update,
                ("--file", d, "--add", f"tickets={tid}"),
                {d: {"updated": now, "tickets": [kid, tid]}, t: {"discussions": [d2id, did]}},
            ),
            (
                update,
                ("--file", a, "--supersedes", old_adr["id"]),
                {old: {"updated": now, "status": "deprecated", "superseded_by": aid}},
            ),
            (
                "create_ticket.py",
                ("--slug", "n", "--title", "n", "--parent", pid, "--discussion", did, "--adr", aid),
                {
                    p: {"children": [kid, created]},
                    d: {"updated": now, "tickets": [kid, created]},
                    a: {"updated": now, "tickets": [kid, created]},
                },
            ),
            (
                "create_adr.py",
                ("--slug", "n", "--title", "n", "--status", "accepted", "--discussion", did, "--ticket", tid)
                + ("--supersedes", old_adr["id"]),
                {
                    d: {"updated": now, "adrs": [created]},
                    t: {"adrs": [a2id, created]},
                    old: {"updated": now, "status": "deprecated", "superseded_by": created},
                },
            ),
            *(
                (
                    f"create_{kind}.py",
                    ("--slug", "n", "--title", "n", "--followup-from", f"ops/{run['id']}"),
                    {r: {"updated": now, "followups": [kid, created]}},
                )
                for kind in ("ticket", "discussion")
            ),
        )
        for crlf in (False, True):
            restyled = base.parent / f"restyled-{crlf}"
            shutil.copytree(base, restyled, symlinks=True)
            for rel in (d, d2, a, a2, old, p, k, t, r):
                self._restyle(restyled / rel, crlf=crlf)
            for i, (script, args, expected) in enumerate(cases):
                with self.subTest(crlf=crlf, script=script, args=args):
                    repo = base.parent / f"case-{crlf}-{i}"
                    shutil.copytree(restyled, repo, symlinks=True)
                    self._assert_rewrites(repo, expected, script, *args)

            with self.subTest(crlf=crlf, script="init.py --sync-refs"):
                repo = base.parent / f"sync-{crlf}"
                shutil.copytree(base, repo, symlinks=True)
                self._set_line(repo / d, "tickets", f"[{kid}, {tid}]")
                self._set_line(repo / t, "adrs", f"[{a2id}, {aid}]")
                expected = {t: {"discussions": [d2id, did]}, a: {"updated": now, "tickets": [kid, tid]}}
                for rel in (d, d2, a, a2, old, p, k, t, r):
                    # init.py の最後の診断が通るように、CRLF にするのは、更新されて LF に揃う記録だけとする
                    self._restyle(repo / rel, crlf=crlf and rel in expected)
                self._assert_rewrites(repo, expected, "init.py", "--sync-refs")

    def _set_line(self, path: Path, key: str, value: str) -> None:
        """frontmatter の項目 key を、スクリプトを使わずに 1 行の value へ書き換える。"""
        text = self._text(path)
        path.write_text(text.replace(self._item(text, key), f"{key}: {value}\n"), encoding="utf-8", newline="\n")

    def test_updated_is_refreshed_on_its_own(self) -> None:
        """本文だけを直した記録の更新日時を、--set updated=now で直せること（--help で案内する）。"""
        repo = self._repo("local-update")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        rel = "management/05.runbooks/ops/runbook.md"
        self._restyle(repo / rel)
        proc = run_script(repo, "update_frontmatter.py", "--help", clear_ci_env=True)
        self.assertIn("--set updated=now", " ".join(proc.stdout.split()))
        self._assert_rewrites(
            repo, {rel: {"updated": self.NOW}}, "update_frontmatter.py", "--file", rel, "--set", "updated=now"
        )

    def test_paths_are_recorded_as_ids(self) -> None:
        for policy in ("local-update", "pr-only"):
            with self.subTest(policy=policy):
                self._check_paths(policy)

    def _check_paths(self, policy: str) -> None:
        repo = self._repo(policy)
        if policy == "pr-only":
            self._branch(repo, "docs/refs")
        disc, disc2 = (self._create(repo, "discussion", s) for s in ("d", "d2"))
        adr, adr2 = (self._create(repo, "adr", s, "--status", "accepted") for s in ("a", "a2"))
        parent, tkt, child = (self._create(repo, "ticket", s) for s in ("p", "t", "c"))
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "run")
        folder = parent["path"].removesuffix("/index.md")
        old = self._create(repo, "discussion", "old")
        self._ok(repo, "update_frontmatter.py", "--file", old["path"], "--set", "status=done")
        self._ok(repo, "archive_record.py", "--target", old["id"])
        old["path"] = f"management/02.discussions/archived/{old['id']}.md"

        def assert_id(rel: str, key: str, target: dict[str, Any]) -> None:
            line = self._item(self._text(repo / rel), key)
            self.assertIn(target["id"], line)
            self.assertNotRegex(line, r"[/\\]|\.md")

        # (スクリプト, 引数, 参照の引数, 項目, 参照先, 参照先の書き方)
        for i, (kind, flag, key, target, spec) in enumerate(
            (
                ("ticket", "--parent", "parent", parent, parent["path"]),
                ("ticket", "--parent", "parent", parent, folder),
                ("ticket", "--discussion", "discussions", disc, disc["path"]),
                ("ticket", "--discussion", "discussions", disc, str(repo / disc["path"])),
                ("ticket", "--adr", "adrs", adr, adr["path"].replace("/", "\\")),
                ("adr", "--discussion", "discussions", disc, disc["path"]),
                ("adr", "--ticket", "tickets", parent, folder + "/"),
            )
        ):
            with self.subTest(kind=kind, flag=flag, spec=spec):
                assert_id(self._create(repo, kind, f"n{i}", flag, spec)["path"], key, target)
        for record, flag, key, target in (
            (tkt, "--set", "parent", parent),
            (tkt, "--add", "children", child),
            (tkt, "--add", "discussions", disc),
            (tkt, "--add", "adrs", adr),
            (disc2, "--add", "tickets", tkt),
            (disc2, "--add", "adrs", adr),
            (adr2, "--add", "tickets", tkt),
            (adr2, "--add", "discussions", disc),
            (adr2, "--set", "superseded_by", adr),
            (run, "--add", "followups", disc),
            (child, "--add", "discussions", old),
        ):
            with self.subTest(record=record["path"], flag=flag, key=key, target=target["path"]):
                command = ("update_frontmatter.py", "--file", record["path"], flag, f"{key}={target['path']}")
                updated = self._ok(repo, *command)["data"]["updated_fields"][key]
                self.assertEqual(updated, target["id"] if flag == "--set" else [target["id"]])
                assert_id(record["path"], key, target)
                # 同じ記録を、もう一度パスで指定しても変わらない
                self.assertEqual(self._ok(repo, *command)["changed_files"], [])
                # 以前の版でパスのまま書かれた参照も、同じパスを指定すれば ID に直る
                self._set_line(repo / record["path"], key, target["path"] if flag == "--set" else f"[{target['path']}]")
                self.assertEqual(self._ok(repo, *command)["data"]["updated_fields"][key], updated)
                assert_id(record["path"], key, target)
                if flag == "--set":
                    continue
                # 外すときも、パスで指定できる。パスのまま書かれた参照は、ID でも指定できる。どちらも、相手の記録に反映する
                for written, option, spec, expected in (
                    (target["id"], "--remove", target["path"], []),
                    (target["path"], "--add", target["id"], [target["id"]]),
                    (target["path"], "--remove", target["id"], []),
                ):
                    self._set_line(repo / record["path"], key, f"[{written}]")
                    result = self._ok(repo, *command[:3], option, f"{key}={spec}")
                    self.assertEqual(result["data"]["updated_fields"][key], expected, (written, option, spec))
                    linked = bool(expected) and policy == "local-update" and key != "followups"
                    self.assertEqual(record["id"] in self._text(repo / target["path"]).split("---\n")[1], linked)

        with self.subTest("other items of a record with a path"):
            self._ok(repo, "update_frontmatter.py", "--file", tkt["path"], "--add", f"discussions={disc['id']}")
            for key, value in (("parent", parent["path"]), ("discussions", f"[{disc['path']}]")):
                self._set_line(repo / tkt["path"], key, value)
            synced = policy == "local-update"
            for args, is_child in ((("--set", "title=改題"), synced), (("--set-null", "parent"), False)):
                self._ok(repo, "update_frontmatter.py", "--file", tkt["path"], *args)
                self.assertEqual(tkt["id"] in self._refs(repo / parent["path"], "children"), is_child, args)
                self.assertEqual(tkt["id"] in self._refs(repo / disc["path"], "tickets"), synced, args)
                self.assertIn(disc["path"], self._item(self._text(repo / tkt["path"]), "discussions"), args)
            self._ok(repo, "update_frontmatter.py", "--file", tkt["path"], "--add", f"discussions={disc['id']}")

        with self.subTest("paths other than the given reference"):
            # 同じ項目に残っているパスは ID に直すだけで、別の親を持つ子の記録も変えず、自身を指していても停止しない
            other = self._create(repo, "ticket", "c2")
            self._ok(repo, "update_frontmatter.py", "--file", child["path"], "--set", f"parent={parent['id']}")
            changed = [tkt["path"], *([other["path"]] if policy == "local-update" else [])]
            for rest in (child, tkt):
                for written, option, expected in (
                    (rest["path"], "--add", [rest["id"], other["id"]]),
                    (f"{rest['path']}, {other['id']}", "--remove", [rest["id"]]),
                ):
                    self._set_line(repo / tkt["path"], "children", f"[{written}]")
                    command = ("--file", tkt["path"], option, f"children={other['id']}")
                    result = self._ok(repo, "update_frontmatter.py", *command)
                    self.assertEqual(result["data"]["updated_fields"]["children"], expected, (written, option))
                    self.assertEqual(result["changed_files"], changed, (written, option))
            self._set_line(repo / tkt["path"], "children", "[]")

        with self.subTest("same record as an ID and as a path"):
            both = ("--discussion", disc["id"], "--discussion", disc["path"])
            self.assertEqual(self._refs(repo / self._create(repo, "ticket", "both", *both)["path"], "discussions"), [disc["id"]])
            self.assertEqual(self._refs(repo / self._create(repo, "adr", "both", *both)["path"], "discussions"), [disc["id"]])
            self._ok(
                repo, "update_frontmatter.py", "--file", child["path"],
                "--add", f"adrs={adr['id']}", "--add", f"adrs={adr['path']}",
            )
            self.assertEqual(self._refs(repo / child["path"], "adrs"), [adr["id"]])
        proc = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
        self.assertEqual(parse_json_output(proc)["errors"], [], proc.stdout)

    def test_missing_references_stop_only_new_values(self) -> None:
        """実在しない参照や自己参照が書かれていても、停止しないこと。実在しない参照は、書かれている値のまま外せること。"""
        repo = self._repo("local-update")
        adr = self._create(repo, "adr", "a", "--status", "accepted")["path"]
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "run")["path"]
        other = self._create(repo, "discussion", "d")["id"]
        update = "update_frontmatter.py"
        # 受け付けない種別の記録を指すパスも、書かれている値のまま残し、別の参照を加えられる
        self._set_line(repo / run, "followups", f"[{adr}]")
        result = self._ok(repo, update, "--file", run, "--add", f"followups={other}")
        self.assertEqual(result["data"]["updated_fields"]["followups"], [adr, other])
        for missing in ("20260101-000000-adr-x", "management/03.adr/20260101-000000-adr-x.md"):
            with self.subTest(missing=missing):
                self._set_line(repo / adr, "superseded_by", missing)
                self._set_line(repo / run, "followups", f"[{missing}]")
                for rel, flag in ((adr, "--set"), (run, "--add")):
                    key = "superseded_by" if rel == adr else "followups"
                    result = self._ok(repo, update, "--file", rel, flag, f"{key}={missing}", "--set", f"title={missing[:9]}")
                    self.assertEqual(set(result["data"]["updated_fields"]) - {"updated"}, {"title"})
                    before = snapshot_tree(repo)
                    self.assertIn("見つかりません", self._ng(repo, update, "--file", rel, flag, f"{key}={missing}-other"))
                    self.assertEqual(snapshot_tree(repo), before)
                self._ok(repo, update, "--file", adr, "--set-null", "superseded_by")
                self._ok(repo, update, "--file", run, "--add", f"followups={other}")
                self.assertIn(missing, self._item(self._text(repo / run), "followups"))
                self._ok(repo, update, "--file", run, "--remove", f"followups={missing}")
                self.assertEqual(self._refs(repo / run, "followups"), [other])
        ticket = self._create(repo, "ticket", "t")
        for flag, key, line in (("--set", "parent", "{}"), ("--add", "children", "[{}]")):
            with self.subTest(key=key):
                args = ("--file", ticket["path"], flag, f"{key}={ticket['id']}")
                self.assertIn(f"自身を {key} に", self._ng(repo, update, *args))
                self._set_line(repo / ticket["path"], key, line.format(ticket["id"]))
                result = self._ok(repo, update, *args, "--set", f"title={key}")
                self.assertEqual(set(result["data"]["updated_fields"]) - {"updated"}, {"title"})

    def test_single_value_under_a_list_key_is_one_id(self) -> None:
        """配列の項目に単一の値が書かれていても、相手の記録を更新するときに、その値を 1 つの ID として扱うこと。"""
        repo = self._repo("local-update")
        disc = self._create(repo, "discussion", "d")
        old, new = (self._create(repo, "ticket", s) for s in ("old", "new"))
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "run")
        update, link = "update_frontmatter.py", f"discussions={disc['id']}"
        self._ok(repo, update, "--file", old["path"], "--add", link)
        followup = ("--followup-from", f"ops/{run['id']}")
        # (スクリプト, 引数, 単一の値を書いておく記録, 項目, 実行した後の値)
        for script, args, holder, key, expected in (
            (update, ("--file", new["path"], "--add", link), disc, "tickets", [old["id"], new["id"]]),
            (update, ("--file", old["path"], "--remove", link), disc, "tickets", []),
            ("create_ticket.py", ("--slug", "n", "--title", "n", *followup), run, "followups", [old["id"], self.NEW]),
            ("create_discussion.py", ("--slug", "n", "--title", "n", *followup), run, "followups", [old["id"], self.NEW]),
        ):
            with self.subTest(script=script, args=args):
                self._set_line(repo / holder["path"], key, old["id"])
                result = self._ok(repo, script, *args)
                values = [result["id"] if v is self.NEW else v for v in expected]
                self.assertEqual(self._refs(repo / holder["path"], key), values)

    def test_files_other_than_records_are_rejected(self) -> None:
        repo = self._repo("local-update")
        tkt = self._create(repo, "ticket", "t")
        folder = tkt["path"].removesuffix("/index.md")
        broken = self._create(repo, "discussion", "broken")["path"]
        self._write(repo, broken, "# frontmatter のない記録\n")
        before = snapshot_tree(repo)
        for rel, reason in (
            *((rel, "記録ではないため") for rel in self.INDEX_FILES),
            (f"{folder}/plan.md", "記録ではないため"),
            (f"{folder}/review/index.md", "記録ではないため"),
            ("management/01.manual/index.md", "記録ではないため"),
            ("management/templates/adr.md", "記録ではないため"),
            ("AGENTS.md", "記録ではないため"),
            (broken, "YAML frontmatter がありません"),
        ):
            with self.subTest(rel=rel):
                msg = self._ng(repo, "update_frontmatter.py", "--file", rel, "--set", "title=改題")
                self.assertIn(rel, msg)
                self.assertIn(reason, msg)
                self.assertNotIn("Unexpected error", msg)
        self.assertEqual(snapshot_tree(repo), before)

    def test_followups_kinds_agree_between_update_and_doctor(self) -> None:
        for policy in ("local-update", "pr-only"):
            with self.subTest(policy=policy):
                self._check_followups(policy)

    def _check_followups(self, policy: str) -> None:
        repo = self._repo(policy)
        if policy == "pr-only":
            self._branch(repo, "docs/ops")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run, other = (
            self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", s, "--title", s)
            for s in ("run", "other")
        )
        targets = {
            "discussion": self._create(repo, "discussion", "d")["id"],
            "ticket": self._create(repo, "ticket", "t")["id"],
            "adr": self._create(repo, "adr", "a")["id"],
            "runbook": "ops",
            "runbook_record": other["id"],
            "missing": "20000101-000000-ticket-missing",
        }
        accepted = {"discussion", "ticket"}
        before = self._text(repo / run["path"])
        for kind, target in targets.items():
            with self.subTest("update_frontmatter.py", kind=kind):
                command = ("update_frontmatter.py", "--file", run["path"], "--add", f"followups={target}")
                if kind in accepted:
                    self._ok(repo, *command)
                else:
                    self.assertIn(target, self._ng(repo, *command))
        self.assertEqual(self._item(self._text(repo / run["path"]), "followups").count("  - "), len(accepted))

        (repo / run["path"]).write_text(before, encoding="utf-8", newline="\n")
        self._set_line(repo / run["path"], "followups", f"[{', '.join(targets.values())}]")
        proc = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
        data = parse_json_output(proc)
        listed = {
            kind: [level for level in ("warnings", "errors") if any(f"'{target}'" in m for m in data[level])]
            for kind, target in targets.items()
        }
        self.assertEqual(
            listed,
            {kind: [] for kind in accepted}
            | {kind: ["warnings"] for kind in ("adr", "runbook", "runbook_record")}
            | {"missing": ["errors"]},
        )
        # 案内されたコマンドを、そのまま実行して外す
        warned = [m for m in data["warnings"] if "followups" in m]
        self.assertEqual(len(warned), 3, data["warnings"])
        for message in warned:
            script, *args = data["data"]["remediations"][message].removeprefix("tools/aico ").split()
            self._ok(repo, f"{script}.py", *args[: args.index("--remove") + 2])
        self._ok(
            repo, "update_frontmatter.py", "--file", run["path"], "--remove", f"followups={targets['missing']}"
        )
        data = self._ok(repo, "doctor.py")
        self.assertEqual([m for m in data["warnings"] if "followups" in m], [])


class _DoctorTestCase(unittest.TestCase):
    """doctor.py の結合テストで共通に使う補助メソッドと、期待する文言（テストは持たない）。"""

    CAT2 = "マニフェスト・ワーカー設定"
    CAT3 = "コンテキスト・配置構造"
    CAT4 = "スキル・ワーカー同期"
    CAT5 = "マーカー整合"
    CAT6 = "記録・frontmatter・状態・相互参照"
    CAT7 = "一覧鮮度・リンク・Markdown構造"
    DRIFT = "一覧の鮮度ドリフト: "

    SHARED = (
        "management/index.md",
        "management/02.discussions/index.md",
        "management/03.adr/index.md",
        "management/04.tickets/index.md",
        "management/05.runbooks/index.md",
    )

    REM_POLICY = (
        "management/aico-manifest.json を修正するか、"
        "tools/aico init --integration-policy <local-update|pr-only> を実行してください"
    )
    REM_MISSING = "tools/aico init --sync-refs を実行するか、対象記録の frontmatter を修正してください"
    REM_CONFLICT = (
        "親子関係が競合しているため、対象チケットの parent / children を手動または update_frontmatter.py で"
        "整合させてください（init --sync-refs では複数親競合を自動解消しません）"
    )
    HINT = "（PR / 非統合ブランチでの実行時は tools/aico doctor --mode pr を指定してください）"
    SWITCH = "作業ブランチまたは管理用ブランチへ切り替えてから "
    REM_ALL = "tools/aico rebuild_indexes を実行してください"
    REM_SHARED_WORK = (
        "tools/aico rebuild_indexes を実行してください（pr-only では一覧 5 ファイルを静的案内文へ揃えます）"
    )
    REM_SHARED_SWITCH = (
        "作業ブランチまたは管理用ブランチへ切り替えてから tools/aico rebuild_indexes を実行してください"
        "（pr-only では統合ブランチ上での直接実行は禁止されており、一覧 5 ファイルを静的案内文へ揃えます）"
    )

    OK6_EXEMPT = "すべての記録・frontmatter・3軸状態・参照実在は正常です（pr-only のため双方向一致検査は免除）"
    OK6_INVALID = "記録・frontmatter・3軸状態・参照実在は正常です（integration_policy 不正のため双方向一致検査をスキップ）"
    OK6_INVALID_SUPPLEMENT = "双方向一致検査は integration_policy 不正のためスキップしました"
    OK7_INVALID = "相対リンク・Markdown構造は正常です（integration_policy 不正のため一覧鮮度検査をスキップ）"
    OK7_INVALID_SUPPLEMENT = "一覧鮮度検査は integration_policy 不正のためスキップしました"
    OK7_REVIEW_SKIP = (
        "一覧 5 ファイル（静的案内文）・相対リンク・Markdown構造は正常です"
        "（review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップ）"
    )
    OK7_REVIEW_SKIP_SUPPLEMENT = "review/index.md 鮮度検査のみ pr モード・対象ブランチ未特定のためスキップしました"

    MERGE_GROUP = {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "merge_group"}

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _create(repo: Path, script: str, *args: str) -> tuple[str, Path]:
        proc = run_script(repo, script, *args, "--json", clear_ci_env=True)
        if proc.returncode != 0:
            raise AssertionError(f"{script} failed:\n{proc.stdout}\n{proc.stderr}")
        data = parse_json_output(proc)
        return data["id"], repo / data["path"]

    @staticmethod
    def _set_policy(repo: Path, *value: Any) -> None:
        """value を省略するとキーを削除する。"""
        path = repo / "management" / "aico-manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest.pop("integration_policy", None)
        if value:
            manifest["integration_policy"] = value[0]
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    @staticmethod
    def _set_fields(path: Path, **fields: str) -> None:
        lines = path.read_text(encoding="utf-8").split("\n")
        for key, value in fields.items():
            idx = next(i for i, line in enumerate(lines) if line.startswith(f"{key}:"))
            lines[idx] = f"{key}: {value}"
            while lines[idx + 1].startswith("  - "):
                del lines[idx + 1]
        path.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    @staticmethod
    def _corrupt_auto_blocks(*paths: Path) -> None:
        for path in paths:
            text = path.read_text(encoding="utf-8")
            head, sep, tail = text.partition("<!-- AICO:AUTO:BEGIN:")
            if not sep:
                raise AssertionError(f"auto block not found: {path}")
            label, _, rest = tail.partition("-->")
            path.write_text(f"{head}{sep}{label}-->\n\n手書きの崩れ\n{rest}", encoding="utf-8", newline="\n")

    @classmethod
    def _base_repo(cls, root: Path) -> Path:
        """--strict が通る local-update の模擬リポジトリ (develop)。"""
        repo = setup_installed_repo(root, integration_branch="develop", tools="claude")
        path = repo / "management" / "aico-manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for tool in manifest["tools"]:
            for level in ("high", "middle", "low"):
                manifest["worker_models"][tool][level]["model"] = f"{tool}-{level}"
                manifest["worker_models"][tool][level]["effort"] = "medium"
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        for script in ("sync_agents.py", "rebuild_indexes.py"):
            proc = run_script(repo, script, clear_ci_env=True)
            if proc.returncode != 0:
                raise AssertionError(f"{script} failed:\n{proc.stdout}\n{proc.stderr}")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "chore: clean doctor baseline")
        return repo

    @classmethod
    def _relation_records(cls, repo: Path) -> tuple[dict[str, str], dict[str, Path]]:
        """相互参照が空の議事録 d・ADR a・チケット p1 / p2 / c。"""
        specs = {
            "d": ("create_discussion.py", "rel-d"),
            "a": ("create_adr.py", "rel-a"),
            "p1": ("create_ticket.py", "rel-p1"),
            "p2": ("create_ticket.py", "rel-p2"),
            "c": ("create_ticket.py", "rel-c"),
        }
        ids: dict[str, str] = {}
        paths: dict[str, Path] = {}
        for key, (script, slug) in specs.items():
            ids[key], paths[key] = cls._create(repo, script, "--slug", slug, "--title", slug)
        return ids, paths

    @classmethod
    def _apply_relations(cls, paths: dict[str, Path], values: dict[str, dict[str, str]]) -> None:
        """全記録の参照欄を空へ戻してから values を書き込む。"""
        empty = {
            "d": {"tickets": "[]", "adrs": "[]"},
            "a": {"tickets": "[]", "discussions": "[]"},
            **{k: {"parent": "null", "children": "[]", "discussions": "[]", "adrs": "[]"} for k in ("p1", "p2", "c")},
        }
        for key, path in paths.items():
            cls._set_fields(path, **{**empty[key], **values.get(key, {})})

    @classmethod
    def _review_repo(cls, root: Path, policy: str) -> tuple[Path, dict[str, str], dict[str, str]]:
        """チケット t1 / t2 と Runbook 実施記録 r の review/index.md を持ち、全一覧が最新のリポジトリ。

        戻り値は (repo, {キー: 再生成 --target}, {キー: review/index.md の相対パス})。
        """
        repo = cls._base_repo(root)
        targets: dict[str, str] = {}
        records: dict[str, Path] = {}
        for key in ("t1", "t2"):
            targets[key], records[key] = cls._create(repo, "create_ticket.py", "--slug", f"rev-{key}", "--title", key)
        cls._create(repo, "create_runbook.py", "--slug", "ops", "--title", "ops")
        record_id, records["r"] = cls._create(
            repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run1", "--title", "run1"
        )
        targets["r"] = f"ops/{record_id}"
        template = (repo / "management" / "templates" / "review-index.md").read_bytes()
        reviews: dict[str, str] = {}
        for key, record in records.items():
            review = record.parent / "review" / "index.md"
            review.parent.mkdir(exist_ok=True)
            review.write_bytes(template)
            reviews[key] = review.relative_to(repo).as_posix()
        cls._set_policy(repo, policy)
        git(repo, "checkout", "-b", "chore/setup")
        proc = run_script(
            repo,
            "rebuild_indexes.py",
            *([] if policy == "pr-only" else ["--allow-non-integration"]),
            clear_ci_env=True,
        )
        if proc.returncode != 0:
            raise AssertionError(f"rebuild_indexes.py failed:\n{proc.stdout}\n{proc.stderr}")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "chore: records")
        git(repo, "checkout", "develop")
        git(repo, "merge", "--ff-only", "chore/setup")
        git(repo, "branch", f"feature/{targets['t1']}")
        return repo, targets, reviews

    def _doctor(
        self, repo: Path, *args: str, env: dict[str, str] | None = None
    ) -> tuple[int, dict[str, Any]]:
        proc = run_script(repo, "doctor.py", "--json", "--all-checks", *args, env=env, clear_ci_env=True)
        self.assertNotIn("Traceback", proc.stderr, proc.stdout + proc.stderr)
        return proc.returncode, parse_json_output(proc)

    def _doctor_text(self, repo: Path, *args: str, env: dict[str, str] | None = None) -> list[str]:
        proc = run_script(repo, "doctor.py", *args, env=env, clear_ci_env=True)
        self.assertNotIn("Traceback", proc.stderr, proc.stdout + proc.stderr)
        # ERROR があるときのテキスト出力は stderr へ出る
        return (proc.stdout or proc.stderr).splitlines()

    @staticmethod
    def _items(data: dict[str, Any], category: str, *levels: str) -> list[dict[str, str]]:
        return [
            c
            for c in data["data"]["checks"]
            if c["category"] == category and (not levels or c["level"] in levels)
        ]

    def _assert_only_ok(self, data: dict[str, Any], category: str, message: str) -> None:
        self.assertEqual(
            [(c["level"], c["message"]) for c in self._items(data, category)],
            [("OK", message)],
        )

    def _drifts(self, data: dict[str, Any]) -> dict[str, str]:
        """{ドリフト対象パス: 修復案内}。WARN 以外の水準で出ていれば失敗。"""
        found: dict[str, str] = {}
        for item in self._items(data, self.CAT7):
            if item["message"].startswith(self.DRIFT):
                self.assertEqual(item["level"], "WARN", item)
                found[item["message"][len(self.DRIFT):]] = item["remediation"]
        return found


class TestDoctorIntegrationPolicy(_DoctorTestCase):
    """doctor.py の integration_policy 別診断の結合テスト (Spec 07 5.1-5.3)."""

    def test_invalid_policy_values_continue_diagnosis(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, targets, reviews = self._review_repo(Path(td) / "proj", "local-update")
            ticket = repo / "management" / "04.tickets" / targets["t1"] / "index.md"
            parent = targets["t2"]
            # 片方向参照と一覧ドリフトは、不正値時には報告しない
            self._set_fields(ticket, parent=parent)
            self._corrupt_auto_blocks(*(repo / p for p in (*self.SHARED, *reviews.values())))

            for value in (None, "", 123, "unknown", []):
                with self.subTest(value=value):
                    self._set_policy(repo, value)
                    before = snapshot_tree(repo)
                    rc, data = self._doctor(repo)
                    self.assertEqual(snapshot_tree(repo), before)
                    self.assertEqual(rc, 1, data)
                    self.assertEqual(data["data"]["integration_policy"], "invalid")
                    cat2 = self._items(data, self.CAT2, "ERROR")
                    self.assertEqual(len(cat2), 1, data)
                    self.assertIn("integration_policy", cat2[0]["message"])
                    self.assertEqual(cat2[0]["remediation"], self.REM_POLICY)
                    self.assertEqual(len(data["errors"]), 1, data["errors"])
                    self._assert_only_ok(data, self.CAT6, self.OK6_INVALID)
                    self._assert_only_ok(data, self.CAT7, self.OK7_INVALID)

            with self.subTest("other errors"):
                missing = "20000101-000000-ticket-no-such"
                self._set_fields(ticket, children=f"[{missing}]")
                with ticket.open("a", encoding="utf-8", newline="\n") as fh:
                    fh.write("\n# 重複見出し\n\n[壊れた参照](./no-such-file.md)\n")
                self._set_policy(repo, "unknown")
                before = snapshot_tree(repo)
                rc, data = self._doctor(repo)
                lines = self._doctor_text(repo)
                self.assertEqual(snapshot_tree(repo), before)
                self.assertEqual(rc, 1, data)

                cat6_errors = self._items(data, self.CAT6, "ERROR")
                self.assertEqual(len(cat6_errors), 1, cat6_errors)
                self.assertIn(missing, cat6_errors[0]["message"])
                self.assertEqual(
                    [c["message"] for c in self._items(data, self.CAT6, "OK", "WARN")],
                    [self.OK6_INVALID_SUPPLEMENT],
                )
                self.assertTrue(
                    any("no-such-file.md" in c["message"] for c in self._items(data, self.CAT7, "ERROR")), data
                )
                self.assertTrue(self._items(data, self.CAT7, "WARN"), data)
                self.assertEqual(self._drifts(data), {})
                self.assertEqual(
                    [c["message"] for c in self._items(data, self.CAT7, "OK")], [self.OK7_INVALID_SUPPLEMENT]
                )

                self.assertEqual(lines[2], "統合ポリシー: invalid", lines)
                self.assertIn(f"[OK] ({self.CAT6}) {self.OK6_INVALID_SUPPLEMENT}", lines)
                self.assertIn(f"[OK] ({self.CAT7}) {self.OK7_INVALID_SUPPLEMENT}", lines)

    def test_policy_is_reported_in_json_and_text(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            for label, value, expected in (
                ("local-update", ("local-update",), "local-update"),
                ("pr-only", ("pr-only",), "pr-only"),
                ("missing key", (), "local-update"),
            ):
                with self.subTest(label):
                    self._set_policy(repo, *value)
                    before = snapshot_tree(repo)
                    _, data = self._doctor(repo)
                    lines = self._doctor_text(repo)
                    self.assertEqual(snapshot_tree(repo), before)
                    self.assertEqual(data["data"]["integration_policy"], expected)
                    self.assertTrue(lines[1].startswith("診断モード: "), lines)
                    self.assertEqual(lines[2], f"統合ポリシー: {expected}", lines)
                    self.assertEqual(self._items(data, self.CAT2, "ERROR"), [])

    def test_pr_only_exempts_bidirectional_check_but_not_existence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            ids, paths = self._relation_records(repo)
            self._set_policy(repo, "pr-only")

            with self.subTest("one-sided"):
                self._apply_relations(
                    paths,
                    {
                        "d": {"tickets": f"[{ids['p1']}]", "adrs": f"[{ids['a']}]"},
                        "a": {"tickets": f"[{ids['p2']}]"},
                        "p1": {"children": f"[{ids['p2']}]"},
                        "p2": {"children": f"[{ids['c']}]", "discussions": f"[{ids['d']}]"},
                        "c": {"parent": ids["p1"], "adrs": f"[{ids['a']}]"},
                    },
                )
                before = snapshot_tree(repo)
                _, data = self._doctor(repo)
                self.assertEqual(snapshot_tree(repo), before)
                self._assert_only_ok(data, self.CAT6, self.OK6_EXEMPT)
                lines = self._doctor_text(repo)
                self.assertIn(f"[OK] ({self.CAT6}) {self.OK6_EXEMPT}", lines)

            missing = "20000101-000000-ticket-no-such"
            # (記録, 欄, 種別違いの参照先)
            fields = (
                ("c", "parent", "d"),
                ("p1", "children", "a"),
                ("p2", "discussions", "a"),
                ("p2", "adrs", "d"),
                ("d", "tickets", "a"),
                ("d", "adrs", "p1"),
                ("a", "discussions", "p1"),
                ("a", "tickets", "d"),
            )
            for label in ("nonexistent", "wrong kind"):
                with self.subTest(label):
                    values: dict[str, dict[str, str]] = {}
                    expected: list[tuple[str, str, str]] = []
                    for record, field, wrong in fields:
                        ref = missing if label == "nonexistent" else ids[wrong]
                        values.setdefault(record, {})[field] = ref if field == "parent" else f"[{ref}]"
                        expected.append((paths[record].relative_to(repo).as_posix(), field, ref))
                    self._apply_relations(paths, values)
                    rc, data = self._doctor(repo)
                    self.assertEqual(rc, 1, data)
                    errors = self._items(data, self.CAT6, "ERROR")
                    self.assertEqual(len(errors), len(expected), errors)
                    for rel, field, ref in expected:
                        self.assertTrue(
                            any(e["message"].startswith(f"{rel}: {field} '{ref}' ") for e in errors),
                            (rel, field, ref, errors),
                        )
                    self.assertEqual(self._items(data, self.CAT6, "OK"), [])

    def test_local_update_reports_missing_back_references(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            ids, paths = self._relation_records(repo)
            d, a, p1, c = ids["d"], ids["a"], ids["p1"], ids["c"]
            # (ラベル, 設定する片側, エラー対象の記録, 相手 ID)
            cases = (
                ("discussion->ticket", {"d": {"tickets": f"[{p1}]"}}, "d", p1),
                ("ticket->discussion", {"p1": {"discussions": f"[{d}]"}}, "p1", d),
                ("discussion->adr", {"d": {"adrs": f"[{a}]"}}, "d", a),
                ("adr->discussion", {"a": {"discussions": f"[{d}]"}}, "a", d),
                ("adr->ticket", {"a": {"tickets": f"[{p1}]"}}, "a", p1),
                ("ticket->adr", {"p1": {"adrs": f"[{a}]"}}, "p1", a),
                ("parent only", {"c": {"parent": p1}}, "c", p1),
                ("children only", {"p1": {"children": f"[{c}]"}}, "p1", c),
                ("children only, empty parent", {"p1": {"children": f"[{c}]"}, "c": {"parent": '""'}}, "p1", c),
            )
            for label, values, record, other in cases:
                with self.subTest(label):
                    self._apply_relations(paths, values)
                    rc, data = self._doctor(repo)
                    self.assertEqual(rc, 1, data)
                    errors = [e for e in self._items(data, self.CAT6, "ERROR") if "含まれていません" in e["message"]
                              or "一致しません" in e["message"]]
                    self.assertEqual(len(errors), 1, errors)
                    rel = paths[record].relative_to(repo).as_posix()
                    self.assertTrue(errors[0]["message"].startswith(f"{rel}: "), errors)
                    self.assertIn(other, errors[0]["message"])
                    self.assertEqual(errors[0]["remediation"], self.REM_MISSING)

            with self.subTest("two-sided"):
                self._apply_relations(
                    paths,
                    {
                        "d": {"tickets": f"[{p1}]", "adrs": f"[{a}]"},
                        "a": {"tickets": f"[{p1}]", "discussions": f"[{d}]"},
                        "p1": {"discussions": f"[{d}]", "adrs": f"[{a}]", "children": f"[{c}]"},
                        "c": {"parent": p1},
                    },
                )
                before = snapshot_tree(repo)
                _, data = self._doctor(repo)
                self.assertEqual(snapshot_tree(repo), before)
                self.assertEqual([c_["level"] for c_ in self._items(data, self.CAT6)], ["OK"], data)
                self.assertNotIn("免除", self._items(data, self.CAT6)[0]["message"])
                self.assertNotIn("スキップ", self._items(data, self.CAT6)[0]["message"])

    def test_local_update_reports_parent_conflicts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            ids, paths = self._relation_records(repo)
            p1, p2, c = ids["p1"], ids["p2"], ids["c"]
            has_c = {"children": f"[{c}]"}
            # (ラベル, 設定, エラーになる記録)
            cases = (
                ("C.parent is another parent", {"p1": has_c, "c": {"parent": p2}}, {"p1", "c"}),
                ("C.parent is another listing parent", {"p1": has_c, "p2": has_c, "c": {"parent": p2}}, {"p1"}),
                ("two parents list C", {"p1": has_c, "p2": has_c}, {"p1", "p2"}),
                ("parent P1 but listed by P2", {"p2": has_c, "c": {"parent": p1}}, {"c", "p2"}),
            )
            for label, values, records in cases:
                with self.subTest(label):
                    self._apply_relations(paths, values)
                    before = snapshot_tree(repo)
                    rc, data = self._doctor(repo)
                    self.assertEqual(snapshot_tree(repo), before)
                    self.assertEqual(rc, 1, data)
                    errors = self._items(data, self.CAT6, "ERROR")
                    self.assertEqual(
                        sorted(e["message"].split(": ", 1)[0] for e in errors),
                        sorted(paths[r].relative_to(repo).as_posix() for r in records),
                        errors,
                    )
                    self.assertEqual({e["remediation"] for e in errors}, {self.REM_CONFLICT}, errors)

    def test_pr_only_freshness_scope_and_remediations(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, targets, reviews = self._review_repo(Path(td) / "proj", "pr-only")
            work = f"feature/{targets['t1']}"

            def review_rem(key: str, *, switch: bool = False, hint: bool = False) -> str:
                return (
                    f"{self.SWITCH if switch else ''}tools/aico rebuild_indexes --scope reviews "
                    f"--target {targets[key]} を実行してください{self.HINT if hint else ''}"
                )

            def expected(keys: tuple[str, ...], *, switch: bool, hint: bool = False) -> dict[str, str]:
                shared = self.REM_SHARED_SWITCH if switch else self.REM_SHARED_WORK
                return {
                    **{p: shared for p in self.SHARED},
                    **{reviews[k]: review_rem(k, switch=switch, hint=hint) for k in keys},
                }

            def check(label: str, want: dict[str, str], *args: str, env: dict[str, str] | None = None) -> None:
                with self.subTest(label):
                    before = snapshot_tree(repo)
                    _, data = self._doctor(repo, *args, env=env)
                    self.assertEqual(snapshot_tree(repo), before)
                    self.assertEqual(self._drifts(data), want)

            every = ("t1", "t2", "r")
            pull_request = {
                "GITHUB_ACTIONS": "true",
                "GITHUB_EVENT_NAME": "pull_request",
                "GITHUB_HEAD_REF": work,
            }

            # review/index.md だけを崩した状態
            self._corrupt_auto_blocks(*(repo / p for p in reviews.values()))
            git(repo, "checkout", "--detach", "HEAD")
            with self.subTest("review skipped: clean"):
                _, data = self._doctor(repo, env=self.MERGE_GROUP)
                self._assert_only_ok(data, self.CAT7, self.OK7_REVIEW_SKIP)
                lines = self._doctor_text(repo, env=self.MERGE_GROUP)
                self.assertIn(f"[OK] ({self.CAT7}) {self.OK7_REVIEW_SKIP}", lines)

            # 一覧 5 ファイルも崩す
            self._corrupt_auto_blocks(*(repo / p for p in self.SHARED))

            git(repo, "checkout", work)
            check("work branch", expected(("t1",), switch=False))
            check("work branch --mode pr", expected(("t1",), switch=False), "--mode", "pr")
            check("work branch --mode integration", expected(every, switch=False), "--mode", "integration")

            git(repo, "checkout", "chore/setup")
            with self.subTest("management branch is not a skip"):
                _, data = self._doctor(repo)
                self.assertEqual(self._drifts(data), expected((), switch=False))
                self.assertEqual(self._items(data, self.CAT7, "OK"), [])

            git(repo, "checkout", "develop")
            check("integration branch", expected(every, switch=True))
            check("integration branch --mode pr", expected((), switch=True), "--mode", "pr")

            git(repo, "checkout", "--detach", "HEAD")
            check("detached without CI", expected(every, switch=True, hint=True))
            check("detached --mode integration", expected(every, switch=True), "--mode", "integration")
            check("detached --mode pr", expected((), switch=True), "--mode", "pr")
            check("detached pull_request", expected(("t1",), switch=True), env=pull_request)
            check("detached merge_group", expected((), switch=True), env=self.MERGE_GROUP)
            with self.subTest("review skipped: with other items"):
                rc, data = self._doctor(repo, "--strict", env=self.MERGE_GROUP)
                self.assertEqual(rc, 1, data)
                self.assertEqual(
                    [c["message"] for c in self._items(data, self.CAT7, "OK")],
                    [self.OK7_REVIEW_SKIP_SUPPLEMENT],
                )
                lines = self._doctor_text(repo, env=self.MERGE_GROUP)
                self.assertIn(f"[OK] ({self.CAT7}) {self.OK7_REVIEW_SKIP_SUPPLEMENT}", lines)

    def test_local_update_freshness_remediations_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo, targets, reviews = self._review_repo(Path(td) / "proj", "local-update")
            work = f"feature/{targets['t1']}"
            self._corrupt_auto_blocks(*(repo / p for p in (*self.SHARED, *reviews.values())))
            every = (*self.SHARED, *reviews.values())

            git(repo, "checkout", work)
            with self.subTest("work branch (pr mode)"):
                before = snapshot_tree(repo)
                _, data = self._doctor(repo)
                self.assertEqual(snapshot_tree(repo), before)
                self.assertEqual(
                    self._drifts(data),
                    {
                        reviews["t1"]: (
                            f"tools/aico rebuild_indexes --scope reviews --target {targets['t1']} を実行してください"
                        )
                    },
                )

            git(repo, "checkout", "develop")
            with self.subTest("integration branch"):
                before = snapshot_tree(repo)
                _, data = self._doctor(repo)
                self.assertEqual(snapshot_tree(repo), before)
                self.assertEqual(self._drifts(data), {p: self.REM_ALL for p in every})

            git(repo, "checkout", "--detach", "HEAD")
            with self.subTest("ambiguous detached HEAD"):
                _, data = self._doctor(repo)
                self.assertEqual(self._drifts(data), {p: self.REM_ALL + self.HINT for p in every})


class TestDoctorSelfReferences(_DoctorTestCase):
    """自分自身への参照の診断（Spec 07 5.3 節）。"""

    def test_self_references_are_reported_and_fixed_under_both_policies(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            ids, paths = self._relation_records(repo)
            rels = {key: path.relative_to(repo).as_posix() for key, path in paths.items()}
            p1, p2, a = ids["p1"], ids["p2"], ids["a"]
            # (書き込む値, {(記録, 項目): 外す引数})
            cases = (
                ({"p1": {"parent": p1}}, {("p1", "parent"): "--set-null parent"}),
                ({"p1": {"children": f"[{p1}]"}}, {("p1", "children"): f"--remove children={p1}"}),
                (
                    {"p1": {"parent": p1, "children": f"[{p1}, {p2}]"}, "p2": {"parent": p1}},
                    {("p1", "parent"): "--set-null parent", ("p1", "children"): f"--remove children={p1}"},
                ),
                ({"a": {"superseded_by": a}}, {("a", "superseded_by"): "--set-null superseded_by"}),
            )
            for policy in ("local-update", "pr-only"):
                self._set_policy(repo, policy)
                git(repo, "checkout", "-B", "chore/work")
                for values, expected in cases:
                    with self.subTest(policy=policy, values=values):
                        self._apply_relations(paths, {"a": {"superseded_by": "null"}, **values})
                        rc, data = self._doctor(repo)
                        self.assertEqual(rc, 1, data)
                        self.assertEqual(
                            {(e["message"], e["remediation"]) for e in self._items(data, self.CAT6, "ERROR", "WARN")},
                            {
                                (
                                    f"{rels[record]}: {key} が自分自身を参照しています: {ids[record]}",
                                    f"tools/aico update_frontmatter --file {rels[record]} {option} を実行してください",
                                )
                                for (record, key), option in expected.items()
                            },
                        )
                        self.assertEqual(len(data["errors"]), len(expected), data["errors"])
                        for (record, _), option in expected.items():
                            proc = run_script(
                                repo, "update_frontmatter.py", "--file", rels[record], *option.split(), clear_ci_env=True
                            )
                            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                        _, data = self._doctor(repo)
                        self.assertEqual(self._items(data, self.CAT6, "ERROR", "WARN"), [])

    def test_self_reference_is_not_taken_for_another_parent(self) -> None:
        """自己参照が重なっていても、片側だけの親子関係は、init --sync-refs で直せる欠落として案内すること。"""
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            ids, paths = self._relation_records(repo)
            p1, p2, rel = ids["p1"], ids["p2"], paths["p1"].relative_to(repo).as_posix()
            self._apply_relations(paths, {"p1": {"parent": p2, "children": f"[{p1}]"}})
            _, data = self._doctor(repo)
            self.assertEqual(
                {e["message"]: e["remediation"] for e in self._items(data, self.CAT6, "ERROR", "WARN")},
                {
                    f"{rel}: children が自分自身を参照しています: {p1}": (
                        f"tools/aico update_frontmatter --file {rel} --remove children={p1} を実行してください"
                    ),
                    f"{rel}: parent '{p2}' の children に '{p1}' が含まれていません": self.REM_MISSING,
                },
            )
            for script, *args in (
                ("update_frontmatter.py", "--file", rel, "--remove", f"children={p1}"),
                ("init.py", "--sync-refs"),
            ):
                proc = run_script(repo, script, *args, clear_ci_env=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            _, data = self._doctor(repo)
            self.assertEqual(self._items(data, self.CAT6, "ERROR", "WARN"), [])

    def test_single_value_under_a_list_key_is_one_id(self) -> None:
        """配列の項目に単一の値が書かれていても、型の誤りのほかは、1 つの ID として検査すること。"""
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "proj")
            ids, paths = self._relation_records(repo)
            d, a, p1, p2, c = (ids[k] for k in ("d", "a", "p1", "p2", "c"))
            self._create(repo, "create_runbook.py", "--slug", "ops", "--title", "ops")
            run = self._create(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "run")
            self._set_fields(run[1], followups=d)
            linked = {
                "d": {"tickets": p1, "adrs": a},
                "a": {"tickets": p1, "discussions": d},
                "p1": {"children": c, "discussions": d, "adrs": a},
                "c": {"parent": p1},
            }

            def problems(values: dict[str, dict[str, str]]) -> list[tuple[str, str | None]]:
                self._apply_relations(paths, values)
                items = self._items(self._doctor(repo)[1], self.CAT6, "ERROR", "WARN")
                found = [(i["message"].split(": ", 1)[1], i["remediation"]) for i in items]
                rest = [f for f in found if not f[0].endswith("は文字列配列である必要があります")]
                written = 1 + sum(key != "parent" for fields in values.values() for key in fields)
                self.assertEqual(len(found) - len(rest), written, found)
                return sorted(rest)

            self.assertEqual(problems(linked), [])
            # 途中まで同じ、別の ID を書いた側は、参照先がなく、相手からの参照にも応えていない
            for wrong in (
                {"d": {"tickets": p1, "adrs": a}, "a": {"tickets": p1}, "p1": {"children": c}},
                {"a": {"discussions": d}, "p1": {"discussions": d, "adrs": a}},
            ):
                values = {k: {**v, **{key: f"{x}-x" for key, x in wrong.get(k, {}).items()}} for k, v in linked.items()}
                expected = [
                    text
                    for k, fields in wrong.items()
                    for key, x in fields.items()
                    for text in (f"{key} '{x}-x' が実在する", f"'{ids[k]}' の {key} に '{x}' が含まれていません")
                ]
                found = [message for message, _ in problems(values)]
                parts = r"^\w+ '\S+' が実在する|'\S+' の \w+ に '\S+' が含まれていません$"
                self.assertEqual(sorted(re.search(parts, m).group() for m in found), sorted(expected))
            # 別のチケットの children にある場合は、親が競合していると案内する
            self.assertEqual(
                problems({"p2": {"children": c}, "c": {"parent": p1}}),
                [
                    (f"children '{c}' の parent が '{p2}' と一致しません", self.REM_CONFLICT),
                    (f"parent '{p1}' の children に '{c}' が含まれていません", self.REM_CONFLICT),
                ],
            )

    def test_command_can_be_run_as_shown_under_a_root_with_spaces(self) -> None:
        """管理ルートの名前に空白があっても、案内したコマンドを、そのまま実行できること。"""
        with tempfile.TemporaryDirectory() as td:
            root = "aico records"
            repo = setup_installed_repo(Path(td) / "proj", tools="claude", management_root=root)
            run = functools.partial(run_script, repo, management_root=root, clear_ci_env=True)
            created = parse_json_output(run("create_ticket.py", "--slug", "t", "--title", "t", "--json"))
            self._set_fields(repo / created["path"], parent=created["id"])

            def shown() -> list[str]:
                remediations = parse_json_output(run("doctor.py", "--json"))["data"]["remediations"]
                return [fix for message, fix in remediations.items() if "自分自身を参照しています" in message]

            (fix,) = shown()
            tool, script, *args = shlex.split(fix.removesuffix(" を実行してください"))
            self.assertEqual((tool, script), ("tools/aico", "update_frontmatter"))
            proc = run(f"{script}.py", *args)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(shown(), [])


class TestDoneWithUnresolvedFindings(_DoctorTestCase):
    """未解決の指摘が残る記録を完了にできず、すでに完了なら診断で検出すること（Spec 07 4.3 節、5.3 節）。"""

    def test_ticket_and_runbook_record_are_treated_alike(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._base_repo(Path(td) / "repo")
            tid, ticket = self._create(repo, "create_ticket.py", "--slug", "t", "--title", "t")
            ticket.write_text(
                ticket.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8", newline="\n"
            )
            self._create(repo, "create_runbook.py", "--slug", "ops", "--title", "ops")
            rid, record = self._create(
                repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "run"
            )
            findings: list[tuple[Path, Path]] = []
            expected: list[tuple[str, str]] = []
            for path, target, done in (
                (ticket, tid, {"status": "done", "phase": "closing", "phase_status": "done"}),
                (record, f"ops/{rid}", {"status": "done"}),
            ):
                (open_id, undecided), (adopted_id, adopted) = (
                    self._create(
                        repo, "create_review_finding.py", "--target", target, "--slug", status, "--title", status,
                        "--severity", "minor", "--reviewer", "human", "--status", status,
                    )
                    for status in ("open", "in-progress")
                )
                findings.append((undecided, adopted))
                sets = [arg for key, value in done.items() for arg in ("--set", f"{key}={value}")]
                before = snapshot_tree(repo)
                proc = run_script(
                    repo, "update_frontmatter.py", "--file", str(path), *sets, "--force", "--json", clear_ci_env=True
                )
                with self.subTest(target=target):
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    (message,) = parse_json_output(proc)["errors"]
                    for finding_id in (open_id, adopted_id):
                        self.assertIn(finding_id, message)
                    self.assertEqual(snapshot_tree(repo), before)
                self._set_fields(path, **done)  # この検査がない版で完了にした場合
                rel = path.relative_to(repo).as_posix()
                expected.append(
                    (
                        f"{rel}: status: done ですが未解決指摘が残っています ({open_id}, {adopted_id})",
                        "指摘の対応を終えて status を done にするか、見送る理由を書いて cancelled にしてください",
                    )
                )

            rc, data = self._doctor(repo)
            self.assertEqual(rc, 1)
            self.assertCountEqual(
                [(c["message"], c["remediation"]) for c in self._items(data, self.CAT6, "ERROR")], expected
            )

            # 案内どおりに直す
            reason = "<!-- 採用（in-progress）または見送り（cancelled）の判断と理由を記録する -->"
            for undecided, adopted in findings:
                text = undecided.read_text(encoding="utf-8")
                self.assertIn(reason, text)
                undecided.write_text(text.replace(reason, "- 見送る理由"), encoding="utf-8", newline="\n")
                for path, status in ((undecided, "cancelled"), (adopted, "done")):
                    proc = run_script(repo, "update_frontmatter.py", "--file", str(path), "--set", f"status={status}")
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertEqual(run_script(repo, "rebuild_indexes.py", clear_ci_env=True).returncode, 0)
            rc, data = self._doctor(repo, "--strict")
            self.assertEqual(rc, 0, data["errors"] + data["warnings"])


class TestDoctorUnreadableFiles(_DoctorTestCase):
    """読み込めないファイルがある場合の診断（Spec 07 5.1 節、5.3 節「読み込めないファイルの扱い」）。"""

    OK4 = "スキル・ワーカー同期および SKILL.md 規約は正常です"
    OK5 = "すべての管理マーカー・自動生成マーカー・オーバーレイマーカーは正常です"
    OK6 = "すべての記録・frontmatter・3軸状態・相互参照は正常です"
    OK7 = "一覧鮮度・相対リンク・Markdown構造は正常です"
    OK7_SKIP = "相対リンク・Markdown構造は正常です（読み込めないファイルがあるため一覧鮮度検査をスキップ）"
    EXCEPT = "読み込めないファイルを除き、"
    SKIP6 = "相互参照検査は読み込めない記録があるためスキップしました"
    SKIP7 = "一覧鮮度検査は読み込めないファイルがあるためスキップしました"

    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls._tmp = Path(tmp.name)
        cls._base, cls._files = cls._build(cls._tmp / "base")

    @classmethod
    def _build(cls, root: Path) -> tuple[Path, dict[str, str]]:
        """診断が読むファイルを種類ごとに持ち、--strict が通るリポジトリ (develop) と、{種類: 相対パス}。"""
        repo = cls._base_repo(root)
        files: dict[str, str] = {}

        def create(key: str, script: str, *args: str) -> str:
            rec_id, path = cls._create(repo, script, *args)
            files[key] = path.relative_to(repo).as_posix()
            return rec_id

        def named(slug: str) -> tuple[str, ...]:
            return ("--slug", slug, "--title", slug)

        finding = (*named("f"), "--severity", "minor", "--reviewer", "worker")
        create("discussion", "create_discussion.py", *named("d"))
        create("adr", "create_adr.py", *named("a"))
        ticket = create("ticket", "create_ticket.py", *named("t"))
        folder = files["ticket"].removesuffix("/index.md")
        create("note", "create_ticket_note.py", "--ticket", ticket, *named("n"))
        create("finding", "create_review_finding.py", "--target", ticket, *finding)
        create("runbook", "create_runbook.py", *named("ops"))
        run = f"ops/{create('runbook_record', 'create_runbook_record.py', '--runbook', 'ops', *named('run'))}"
        create("runbook_finding", "create_review_finding.py", "--target", run, *finding)
        archived, path = cls._create(repo, "create_discussion.py", *named("old"))
        for script, *args in (
            ("update_frontmatter.py", "--file", str(path), "--set", "status=done"),
            ("archive_record.py", "--target", archived),
        ):
            proc = run_script(repo, script, *args, clear_ci_env=True)
            if proc.returncode != 0:
                raise AssertionError(f"{script} failed:\n{proc.stdout}\n{proc.stderr}")
        files |= {
            "archived": f"management/02.discussions/archived/{archived}.md",
            "plan": f"{folder}/plan.md",
            "review_index": f"{folder}/review/index.md",
            "dashboard": "management/index.md",
            "ticket_list": "management/04.tickets/index.md",
            "manual": "management/01.manual/index.md",
            "worker": "management/templates/workers/worker-low.md",
            "skill": ".agents/skills/aico-review/SKILL.md",
            "discuss_skill": ".agents/skills/aico-discuss/SKILL.md",
            "optional_skill": ".agents/skills/aico-archive/SKILL.md",
            "own_skill": ".agents/skills/own-skill/SKILL.md",
            "nested_skill": ".agents/skills/aico-review/sub/deep/SKILL.md",
            "stray_skill": ".agents/skills/SKILL.md",
            "agents_md": "AGENTS.md",
            "claude_md": "CLAUDE.md",
        }
        own = "---\nname: own-skill\ndescription: d\n---\n\n# own\n"
        for key, text in (("own_skill", own), ("nested_skill", "# sub\n"), ("stray_skill", "# stray\n")):
            (repo / files[key]).parent.mkdir(parents=True, exist_ok=True)
            (repo / files[key]).write_text(text, encoding="utf-8", newline="\n")
        for script in ("sync_agents.py", "rebuild_indexes.py"):
            proc = run_script(repo, script, clear_ci_env=True)
            if proc.returncode != 0:
                raise AssertionError(f"{script} failed:\n{proc.stdout}\n{proc.stderr}")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "chore: records")
        return repo, files

    def _copy(self, name: str) -> Path:
        repo = self._tmp / name
        shutil.copytree(self._base, repo, symlinks=True)
        return repo

    @staticmethod
    def _break(path: Path, how: str) -> None:
        raw = path.read_bytes()
        if how == "encoding":
            raw += "日本語\n".encode("cp932")
        elif how == "bom":
            raw = b"\xef\xbb\xbf" + raw
        elif how == "syntax":  # 正しい YAML だが、AIco の軽量パーサは対応していない
            raw = raw.replace(b"---\n", b"---\nmetadata:\n  nested: x\n", 1)
        elif how == "missing":
            raw = raw.split(b"---\n", 2)[2]
        else:
            raise ValueError(how)
        path.write_bytes(raw)

    def _problems(self, data: dict[str, Any]) -> list[tuple[str, str, str]]:
        """WARN / ERROR の (カテゴリ, 水準, 対象のファイル)。修復案内がない項目があれば失敗。"""
        found = [c for c in data["data"]["checks"] if c["level"] != "OK"]
        for item in found:
            self.assertTrue(item["remediation"], item)
        return sorted((c["category"], c["level"], c["message"].split(": ")[0]) for c in found)

    def _ok_messages(self, data: dict[str, Any]) -> dict[str, list[str]]:
        cats = (self.CAT4, self.CAT5, self.CAT6, self.CAT7)
        return {cat: [c["message"] for c in self._items(data, cat, "OK")] for cat in cats}

    def test_each_kind_of_file_is_named_and_the_rest_is_still_checked(self) -> None:
        """1 種類ずつ壊したときに、原因のファイルだけを示し、行っていない検査を正常と表示しないこと。"""
        repo = self._copy("each")
        rc, data = self._doctor(repo, "--strict")
        self.assertEqual((rc, self._problems(data)), (0, []), data)

        records = ("discussion", "adr", "ticket", "runbook", "runbook_record", "archived")
        findings = ("finding", "runbook_finding")
        marked = ("ticket", "review_index", "dashboard", "ticket_list", "skill", "optional_skill")
        managed = (*records, *findings, "note", "plan", "review_index", "dashboard", "ticket_list", "manual")
        cases = (
            *((key, how) for key in (*records, *findings, "note") for how in ("syntax", "encoding")),
            *(("discussion", how) for how in ("missing", "bom")),
            *((key, "encoding") for key in ("plan", "review_index", "dashboard", "ticket_list", "manual")),
            *((key, how) for key in ("worker", "skill") for how in ("syntax", "encoding", "missing")),
            *((key, "encoding") for key in ("optional_skill", "nested_skill", "agents_md", "claude_md")),
            *((key, "bom") for key in ("agents_md", "claude_md")),
        )
        for key, how in cases:
            rel = self._files[key]
            original = (repo / rel).read_bytes()
            with self.subTest(key=key, how=how):
                self._break(repo / rel, how)
                if key == "skill" and how != "encoding":
                    proc = run_script(repo, "sync_agents.py", clear_ci_env=True)  # 同期先との差を除いて確かめる
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                before = snapshot_tree(repo)
                rc, data = self._doctor(repo)
                self.assertEqual(snapshot_tree(repo), before)

                level = "ERROR"
                categories = {"agents_md": (self.CAT5,), "claude_md": (self.CAT3,)}.get(
                    key, (self.CAT6,) if key in managed else (self.CAT4,)
                )
                if (key, how) == ("worker", "encoding"):
                    categories = (self.CAT4, self.CAT6)
                self.assertEqual(self._problems(data), sorted((cat, level, rel) for cat in categories), data)
                self.assertEqual(rc, 1)

                unread = how == "encoding"
                skip7 = key in (*records, *findings) or (key in managed and key in marked)
                except7 = self.EXCEPT if unread and key in managed else ""
                expected5 = (self.EXCEPT if unread and key in marked else "") + self.OK5
                self.assertEqual(
                    self._ok_messages(data),
                    {
                        self.CAT4: [] if self.CAT4 in categories else [self.OK4],
                        self.CAT5: [] if key == "agents_md" else [expected5],
                        self.CAT6: [self.SKIP6] if key in records else [] if self.CAT6 in categories else [self.OK6],
                        self.CAT7: [except7 + (self.OK7_SKIP if skip7 else self.OK7)],
                    },
                )
            (repo / rel).write_bytes(original)
            if key in ("skill", "nested_skill"):
                git(repo, "checkout", "--", ".agents", ".claude")

        # Non-aico own_skill and stray_skill are outside AIco scope and must never cause errors/warnings
        for key, hows in (("own_skill", ("syntax", "encoding", "missing", "bom")), ("stray_skill", ("encoding",))):
            rel = self._files[key]
            original = (repo / rel).read_bytes()
            for how in hows:
                with self.subTest(ignored_key=key, how=how):
                    self._break(repo / rel, how)
                    rc, data = self._doctor(repo, "--strict")
                    self.assertEqual((rc, self._problems(data)), (0, []), data)
                (repo / rel).write_bytes(original)

    def test_other_problems_are_reported_together(self) -> None:
        """いくつものファイルを読み込めなくても、ほかのファイルの問題を、同じ 1 回の診断で報告すること。"""
        repo = self._copy("together")
        files = self._files
        for key, how in (
            ("ticket", "syntax"),
            ("discussion", "encoding"),
            ("plan", "encoding"),
            ("skill", "encoding"),
            ("agents_md", "encoding"),
        ):
            self._break(repo / files[key], how)
        # 読み込めないチケットにあるノート・指摘・review/index.md と、ほかの記録・スキル・文書の問題
        for key, old, new in (
            ("note", "title: n\n", ""),
            ("finding", "severity: minor", "severity: huge"),
            ("review_index", "<!-- AICO:AUTO:END:findings -->\n", ""),
            ("adr", "status: open", "status: unknown"),
            ("adr", "superseded_by: null", "superseded_by: 20000101-000000-adr-missing"),
            ("discuss_skill", "description: ", "x_description: "),
            ("own_skill", "description: d\n", ""),
            ("manual", "\n## ", "\n[切れたリンク](./missing.md)\n\n## "),
        ):
            path = repo / files[key]
            text = path.read_text(encoding="utf-8")
            self.assertIn(old, text, key)
            path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

        rc, data = self._doctor(repo)
        self.assertEqual(rc, 1)
        expected = {
            (self.CAT4, files["skill"]),
            (self.CAT4, files["discuss_skill"]),
            (self.CAT5, files["agents_md"]),
            (self.CAT5, files["review_index"]),
            *((self.CAT6, files[key]) for key in ("ticket", "discussion", "plan", "note", "finding", "adr")),
            (self.CAT7, files["manual"]),
        }
        errors = [c for c in data["data"]["checks"] if c["level"] == "ERROR"]
        named = {(c["category"], c["message"].split(": ")[0]) for c in errors}
        self.assertEqual({item for item in named if item[1] in files.values()}, expected, errors)
        # 相互参照は検査していないため、実在しない superseded_by は報告しない
        self.assertFalse(any("adr-missing" in c["message"] for c in errors), errors)
        expected_ok = {self.CAT4: [], self.CAT5: [], self.CAT6: [self.SKIP6], self.CAT7: [self.SKIP7]}
        self.assertEqual(self._ok_messages(data), expected_ok)
        lines = self._doctor_text(repo)
        self.assertIn(f"[OK] ({self.CAT6}) {self.SKIP6}", lines)
        self.assertIn(f"[OK] ({self.CAT7}) {self.SKIP7}", lines)

    def test_skipped_checks_under_other_settings(self) -> None:
        """統合ポリシーやモードによる検査の省略と重なった場合の表示。"""
        repo = self._copy("settings")
        self._break(repo / self._files["discussion"], "syntax")
        problem = [(self.CAT6, "ERROR", self._files["discussion"])]
        for label, policy, args, expected7 in (
            ("pr-only", "pr-only", ("--mode", "integration"), self.OK7_SKIP),
            ("pr mode without a target branch", "local-update", ("--mode", "pr"), self.OK7_SKIP),
            ("invalid policy", "unknown", (), self.OK7_INVALID),
        ):
            with self.subTest(label):
                self._set_policy(repo, policy)
                _, data = self._doctor(repo, *args)
                self.assertEqual([p for p in self._problems(data) if p[0] != self.CAT2], problem)
                self.assertEqual(
                    self._ok_messages(data),
                    {self.CAT4: [self.OK4], self.CAT5: [self.OK5], self.CAT6: [self.SKIP6], self.CAT7: [expected7]},
                )

    def test_bom_is_named_only_where_it_matters_and_is_repaired_as_guided(self) -> None:
        """BOM が付いた CLAUDE.md と AGENTS.md で、原因を示し、案内どおりに直せること。"""
        repo = self._copy("bom")
        bom, issue = b"\xef\xbb\xbf", "UTF-8 BOM が含まれています"
        agents, claude = repo / "AGENTS.md", repo / "CLAUDE.md"
        agents_raw, claude_raw = agents.read_bytes(), claude.read_bytes()

        def problems(*args: str) -> dict[str, str]:
            _, data = self._doctor(repo, *args)
            return {c["message"]: c["remediation"] for c in data["data"]["checks"] if c["level"] != "OK"}

        # 先頭行が開始マーカーでなければ、BOM があってもマーカーを見つけられる
        agents.write_bytes(bom + b"# own rules\n\n" + agents_raw)
        self.assertEqual(problems(), {})
        agents.write_bytes(bom + agents_raw)
        self.assertEqual(
            problems(),
            {f"AGENTS.md: {issue}": "UTF-8（BOM なし）・LF で保存し直すか、Git の履歴から正しい内容へ戻してください"},
        )
        agents.write_bytes(agents_raw)

        rebuild = "CLAUDE.md を UTF-8（BOM なし）で保存し直すか削除してから"
        stopped = [f"CLAUDE.md: {issue} -> {rebuild}再実行してください"]
        for own_rules in (b"", b"# own rules\n"):
            with self.subTest(own_rules=own_rules):
                claude.write_bytes(bom + claude_raw + own_rules)
                self.assertEqual(
                    problems(), {f"CLAUDE.md: {issue}": f"{rebuild} tools/aico sync_agents を実行してください"}
                )
                proc = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertEqual(parse_json_output(proc)["errors"], stopped)
                claude.unlink()
                self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
                self.assertEqual(claude.read_bytes(), claude_raw)
                self.assertEqual(problems(), {})

        # BOM 除去（UTF-8 BOM なしで保存し直し）でも修復でき、独自本文が保持されること
        claude.write_bytes(bom + b"# own rules\n\n" + claude_raw)
        self.assertEqual(
            problems(), {f"CLAUDE.md: {issue}": f"{rebuild} tools/aico sync_agents を実行してください"}
        )
        claude.write_bytes(b"# own rules\n\n" + claude_raw)
        self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
        self.assertEqual(claude.read_bytes(), b"# own rules\n\n" + claude_raw)
        self.assertEqual(problems(), {})
        claude.write_bytes(claude_raw)

        # claude を使わない設定では、消さずに残し、理由を示す
        proc = run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(claude.exists())
        claude.write_bytes(bom + claude_raw)
        self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
        self.assertEqual(claude.read_bytes(), bom + claude_raw)
        shown = {message: fix for message, fix in problems().items() if "CLAUDE.md" in message}
        self.assertEqual(
            shown,
            {
                f"CLAUDE.md を削除せず保護しました（{issue}）": "CLAUDE.md を UTF-8（BOM なし）で保存し直すか、不要であれば削除してください"
            },
        )

        # claude を使う設定へ戻すときは、書き込む前に停止し、案内どおりにすると進められる
        before = snapshot_tree(repo)
        proc = run_script(repo, "init.py", "--tools", "claude", "--json", clear_ci_env=True)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(parse_json_output(proc)["errors"], stopped)
        self.assertEqual(snapshot_tree(repo), before)
        claude.unlink()
        proc = run_script(repo, "init.py", "--tools", "claude", clear_ci_env=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(claude.read_bytes(), claude_raw)

    def test_skill_md_that_is_not_synchronized_is_not_reported(self) -> None:
        """非 aico-* のシンボリックリンク先や aico-* ディレクトリリンクは非干渉とし、aico-* 配下 SKILL.md シンボリックリンクは検知すること。"""
        repo = self._copy("linked")
        skills, shared = repo / ".agents" / "skills", repo / "shared" / "linked-skill"
        broken = shared / "sub" / "SKILL.md"
        broken.parent.mkdir(parents=True)
        broken.write_bytes("# 日本語\n".encode("cp932"))
        body = (repo / self._files["own_skill"]).read_text(encoding="utf-8").replace("own-skill", shared.name)
        (shared / "SKILL.md").write_text(body, encoding="utf-8", newline="\n")
        create_symlink_or_skip(self, skills / shared.name, shared)
        (skills / "own-skill" / "sub").mkdir(parents=True, exist_ok=True)
        create_symlink_or_skip(self, skills / "own-skill" / "sub" / "SKILL.md", broken)
        create_symlink_or_skip(self, skills / "aico-linked", shared)
        proc = run_script(repo, "sync_agents.py", "--check", clear_ci_env=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        rc, data = self._doctor(repo, "--strict")
        self.assertEqual((rc, self._problems(data)), (0, []), data)

        # Core aico-* SKILL.md replaced with symlink -> detected as Cat 4 ERROR without following/overwriting
        core_md = repo / self._files["skill"]
        outside_md = repo.parent / "outside_core_skill.md"
        outside_md.write_text("# Keep intact\n", encoding="utf-8", newline="\n")
        core_md.unlink()
        create_symlink_or_skip(self, core_md, outside_md)
        rc2, data2 = self._doctor(repo)
        self.assertEqual(rc2, 1)
        self.assertEqual(self._problems(data2), [(self.CAT4, "ERROR", self._files["skill"])], data2)
        self.assertEqual(outside_md.read_text(encoding="utf-8"), "# Keep intact\n")

    def test_unreadable_manifest_is_named(self) -> None:
        repo = self._copy("manifest")
        path = repo / "management" / "aico-manifest.json"
        original = path.read_bytes()
        for label, raw in (("syntax", b"{"), ("encoding", original + "日本語".encode("cp932"))):
            with self.subTest(label):
                path.write_bytes(raw)
                proc = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
                self.assertEqual(proc.returncode, 1)
                (message,) = parse_json_output(proc)["errors"]
                self.assertIn(str(path.resolve()), message)
                self.assertNotIn("Unexpected error", message)

    def test_other_scripts_stop_and_name_the_file(self) -> None:
        repo = self._copy("scripts")
        ticket = (repo / self._files["ticket"]).parent.name
        adr = Path(self._files["adr"]).stem
        parent, _ = self._create(repo, "create_ticket.py", "--slug", "p", "--title", "p")
        linked = ("--file", self._files["ticket"], "--set", f"parent={parent}", "--add", f"adrs={adr}")
        for script, *args in (("update_frontmatter.py", *linked), ("rebuild_indexes.py",)):
            proc = run_script(repo, script, *args, clear_ci_env=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for key, how in (("discussion", "syntax"), ("discussion", "encoding"), ("discussion", "bom"), ("finding", "syntax")):
            path = repo / self._files[key]
            original = path.read_bytes()
            self._break(path, how)
            before = snapshot_tree(repo)
            for script, *args in (
                ("rebuild_indexes.py",),
                ("create_ticket.py", "--slug", "x", "--title", "x", "--parent", ticket),
                ("update_frontmatter.py", "--file", self._files[key], "--set", "title=改題"),
                ("update_frontmatter.py", "--file", self._files["ticket"], "--add", "adrs=" + self._files["adr"]),
                ("update_frontmatter.py", "--file", self._files["ticket"], "--remove", f"adrs={adr}"),
                ("update_frontmatter.py", "--file", self._files["ticket"], "--remove", "adrs=" + self._files["adr"]),
                ("update_frontmatter.py", "--file", self._files["ticket"], "--set-null", "parent"),
            ):
                if key == "finding" and script != "rebuild_indexes.py" and self._files[key] not in args:
                    continue  # 指摘を読まない処理
                with self.subTest(key=key, how=how, script=script, args=args):
                    proc = run_script(repo, script, *args, "--json", clear_ci_env=True)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    (message,) = parse_json_output(proc)["errors"]
                    self.assertIn(path.name, message)
                    self.assertNotIn("Unexpected error", message)
                    if how == "bom":
                        self.assertIn("BOM", message)
            self.assertEqual(snapshot_tree(repo), before)
            path.write_bytes(original)


class TestPolicyProcedures(_PolicyScriptsTestCase):
    """スキルの手順どおりに進めた場合の結合テスト（Spec 03 1.3 節、04 3.2・3.3 節、06 2.2 節）。

    スクリプトは、配布スキルの手順に書かれた順序で実行する。手順の記述（ブランチの表、順序、主な決まり）は、
    test_user_guide.py の TestIntegrationPolicyDocs で検査する。
    """

    CLOSE = "aico-ticket-close"
    REVIEW = "aico-review"
    TRIAGE = "aico-review-triage"
    FIX = "aico-review-fix"
    RECHECK = "aico-review-recheck"

    # ------------------------------------------------------------------ helpers

    def _assert_axes(self, repo: Path, rel: str, status: str, phase: str, phase_status: str) -> None:
        self.assertEqual(
            tuple(self._field(repo / rel, k) for k in ("status", "phase", "phase_status")),
            (status, phase, phase_status),
        )

    def _changed_files(self, repo: Path, rel: str) -> list[str]:
        """`## 変更ファイル` に記録されたパス。"""
        return re.findall(r"^\| `\w` \| `([^`]+)` \|$", self._section(repo / rel, "変更ファイル"), re.MULTILINE)

    def _status(self, repo: Path, *args: str) -> dict[str, Any]:
        return self._ok(repo, "ticket_status.py", *args)["data"]

    def _next_skill_for_current(self, repo: Path, tkt: dict[str, Any]) -> str:
        """現在のブランチから tkt が特定されることを確かめ、推奨次スキルを返す。"""
        data = self._status(repo)
        self.assertIsNotNone(data["ticket"], data)
        self.assertEqual(data["ticket"]["id"], tkt["id"])
        return data["recommended_next_skill"]

    def _doctor_errors(self, repo: Path) -> str:
        """doctor.py が ERROR で終了することを確かめ、その内容を返す。"""
        proc = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        return "\n".join(parse_json_output(proc)["errors"])

    def _create_ticket(self, repo: Path, slug: str, *args: str) -> dict[str, Any]:
        return self._ok(repo, "create_ticket.py", "--slug", slug, "--title", slug, *args)

    def _set_updated(self, repo: Path, value: str, *records: dict[str, Any]) -> None:
        """updated を指定した日時にする（同じ秒に続けて更新しても、別の時刻の更新として扱うため）。"""
        for record in records:
            path = repo / record["path"]
            self._replace(path, f"updated: {self._field(path, 'updated')}\n", f"updated: {value}\n")

    def _start_ticket(self, repo: Path, policy: str, slug: str, *args: str) -> tuple[dict[str, Any], str]:
        """統合ポリシーに応じて起票し（pr-only は 1 PR 完結）、作業ブランチ上で着手した状態にする。

        AC は「前半」「後半」の 2 件とする。戻り値は (起票結果, 作業ブランチ名)。
        """
        branch = f"feature/{slug}"
        if policy == "pr-only":
            self._branch(repo, branch)
        else:
            git(repo, "checkout", "develop")
        tkt = self._create_ticket(repo, slug, "--branch", branch, *args)
        path = repo / tkt["path"]
        self._replace(path, "- [ ] <!-- 検証可能な受け入れ条件を記載する -->", "- [ ] 前半\n- [ ] 後半")
        self._set_updated(repo, "2026-01-01 00:00:00", tkt)
        if policy == "local-update":
            self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, f"docs: ticket {slug}")
        if policy == "local-update":
            git(repo, "checkout", "-b", branch)
        self._set(repo, tkt["path"], "status=in-progress", "phase=planning", "phase_status=working")
        return tkt, branch

    def _complete(self, repo: Path, tkt: dict[str, Any]) -> None:
        """aico-ticket-close「1. 作業ブランチ側（クロージング準備）」を行い、完了を確定する。"""
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self._check_ac(repo, tkt["path"])
        self._set(repo, tkt["path"], "status=done", "phase=closing", "phase_status=done")
        self._assert_axes(repo, tkt["path"], "done", "closing", "done")
        self.assertRegex(self._section(repo / tkt["path"], "AC（受け入れ条件）"), r"- \[x\]")

    def _integrate(self, repo: Path, policy: str, branch: str) -> None:
        """ブランチの変更をすべてコミットして統合し、local-update では一覧を再生成する。診断と作業ツリーの状態も確かめる。"""
        git(repo, "checkout", branch)
        git(repo, "add", "-A")
        git(repo, "commit", "--allow-empty", "-m", f"feat: {branch}")
        base = git(repo, "rev-parse", "develop").stdout.strip()
        self._merge(repo, branch)
        if policy == "local-update":
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: rebuild indexes")
        else:
            changed = git(repo, "diff", "--name-only", base, "HEAD").stdout.splitlines()
            self.assertEqual(set(changed) & set(self.INDEX_FILES), set())
        self._assert_clean_after_merge(repo)

    def _finding(self, repo: Path, tkt: dict[str, Any], slug: str, status: str, *args: str) -> str:
        reviewer = "human" if status == "in-progress" else "worker"
        return self._ok(
            repo, "create_review_finding.py", "--target", tkt["id"], "--slug", slug, "--title", slug,
            "--severity", "minor", "--reviewer", reviewer, "--status", status, *args,
        )["path"]

    def _record_run(self, repo: Path, tkt: dict[str, Any], kind: str, *args: str) -> None:
        self._ok(
            repo, "record_review_run.py", "--target", tkt["id"], "--kind", kind,
            "--reviewer", "worker", "--base-commit", "develop", "--env", "test", *args,
        )

    def _rebuild_reviews(self, repo: Path, tkt: dict[str, Any]) -> None:
        self._ok(repo, "rebuild_indexes.py", "--scope", "reviews", "--target", tkt["id"])

    def _decide(self, repo: Path, finding: str, status: str) -> None:
        """指摘の採否（採用 in-progress / 見送り cancelled）を、理由とともに記録する。"""
        self._replace(
            repo / finding,
            "<!-- 採用（in-progress）または見送り（cancelled）の判断と理由を記録する -->",
            "- 人間の判断と理由",
        )
        self._set(repo, finding, f"status={status}")

    def _phase_status(self, repo: Path, tkt: dict[str, Any], value: str) -> None:
        self._set(repo, tkt["path"], f"phase_status={value}")

    def _review_index(self, repo: Path, tkt: dict[str, Any]) -> Path:
        return (repo / tkt["path"]).parent / "review" / "index.md"

    def _listed_findings(self, repo: Path, tkt: dict[str, Any]) -> list[str]:
        """review/index.md の `## 指摘一覧` に載っている各指摘の状態。"""
        rows = re.findall(r"^\| \[.*$", self._section(self._review_index(repo, tkt), "指摘一覧"), re.MULTILINE)
        return [[c.strip() for c in row.strip("|").split("|")][3] for row in rows]

    def _review_runs(self, repo: Path, tkt: dict[str, Any]) -> list[tuple[str, str]]:
        """review/index.md の `## レビュー実施記録` の (フェーズ, 種別)。"""
        section = self._section(self._review_index(repo, tkt), "レビュー実施記録")
        rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in section.splitlines() if "| round" in ln]
        return [(row[0], row[2]) for row in rows]

    def _reread_next_skill(self, repo: Path, tkt: dict[str, Any], data: dict[str, Any]) -> str:
        """ticket_status.py の結果 data に、aico-ticket-status の読み替え（クロージング中のレビューを終えたチケット）を適用する。"""
        ticket = data["ticket"]
        if (ticket["status"], ticket["phase"]) != ("in-progress", "closing"):
            return data["recommended_next_skill"]
        runs = self._review_runs(repo, tkt)
        finished = (
            # 前提：レビューを終えると、この 3 つのいずれかで止まる（fixing は修正の途中なので対象外）
            ticket["phase_status"] in ("reviewing", "triaging", "re-reviewing")
            # 条件 1：指摘ファイルに、未解決の指摘がない
            and not data["findings"]["unresolved"]
            # 条件 2：指摘一覧にも、未解決の指摘がない
            and not {"open", "in-progress"} & set(self._listed_findings(repo, tkt))
            # 条件 3：reviewing の場合は、実施記録の最後の行が closing の初回レビューである
            and (ticket["phase_status"] != "reviewing" or (bool(runs) and runs[-1] == ("closing", "初回レビュー")))
        )
        return "aico-ticket-close" if finished else data["recommended_next_skill"]

    def _assert_next(self, repo: Path, tkt: dict[str, Any], point: str, script: str, reread: str | None = None) -> None:
        """時点 point で、スクリプトの推奨が script、読み替え後が reread（省略時は同じ）であること。"""
        data = self._status(repo, "--ticket", tkt["id"])
        self.assertEqual(data["recommended_next_skill"], script, point)
        self.assertEqual(self._reread_next_skill(repo, tkt, data), reread or script, point)

    def _create_followup(self, repo: Path, policy: str, tkt: dict[str, Any], branch: str) -> dict[str, Any]:
        """aico-ticket-close「3. 途中で区切って閉じる場合」の手順 2（後続チケットの起票）を行う。"""
        if policy == "local-update":
            self._commit(repo, "wip: before followup")
            git(repo, "checkout", "develop")
        followup = self._create_ticket(repo, f"rest-{tkt['id'].rsplit('-', 1)[-1]}")
        self._append(repo / followup["path"], f"\n- 先行チケット：[{tkt['id']}](../{tkt['id']}/index.md)\n")
        if policy == "local-update":
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: followup")
            git(repo, "checkout", branch)
            git(repo, "merge", "--no-ff", "develop", "-m", "merge: develop")
        return followup

    def _hand_over_ac(self, repo: Path, tkt: dict[str, Any], followup: dict[str, Any]) -> None:
        """同じ手順 5（未達成の AC を外し、DoD へ後続チケットへのリンクを記録する）を行う。"""
        path = repo / tkt["path"]
        self._replace(path, "- [ ] 後半\n", "")
        self._replace(
            path,
            "- **関連記録への導線確認**：未確認\n",
            "- **関連記録への導線確認**：確認済み\n"
            f"- **後続チケットへ引き継いだ AC**：後半（[{followup['id']}](../{followup['id']}/index.md)）\n",
        )

    def _assert_handed_over(self, repo: Path, tkt: dict[str, Any], followup: dict[str, Any]) -> None:
        """統合ブランチ上で、本チケットは完了し、後続チケットは着手できること。"""
        self._assert_axes(repo, tkt["path"], "done", "closing", "done")
        self.assertNotIn("後半", self._section(repo / tkt["path"], "AC（受け入れ条件）"))
        self.assertIn(followup["id"], self._section(repo / tkt["path"], "DoD（完了の定義）"))
        self.assertEqual(self._status(repo, "--ticket", tkt["id"])["recommended_next_skill"], "none")
        data = self._status(repo)
        self.assertIn(followup["id"], [c["id"] for c in data["candidates"]])
        self.assertNotIn(tkt["id"], [c["id"] for c in data["candidates"]])
        self.assertEqual(
            self._status(repo, "--ticket", followup["id"])["recommended_next_skill"], "aico-ticket-start"
        )

    # -------------------------------------------------------- 起票・着手（pr-only）

    def test_pr_only_related_records_share_one_admin_branch(self) -> None:
        repo = self._repo("pr-only")
        self._branch(repo, "chore/topic")
        disc = self._ok(repo, "create_discussion.py", "--slug", "topic", "--title", "方針", "--status", "in-progress")
        self._set(repo, disc["path"], "status=done")
        adr = self._ok(repo, "create_adr.py", "--slug", "decision", "--title", "決定", "--discussion", disc["id"])
        self._set(repo, adr["path"], "status=accepted")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "実施")
        refs = ("--discussion", disc["id"], "--adr", adr["id"], "--followup-from", f"ops/{run['id']}")
        parent = self._create_ticket(repo, "parent", *refs)
        child = self._create_ticket(repo, "child", "--parent", parent["id"])
        self._assert_doctor_strict(repo)
        self._commit(repo, "docs: topic")

        # 未マージの記録は、別のブランチでの起票・ADR から参照できない
        self._branch(repo, "feature/other")
        before = snapshot_tree(repo)
        targets = list(zip(refs[::2], refs[1::2])) + [("--parent", parent["id"])]
        for option, target in targets:
            with self.subTest(unmerged=option):
                msg = self._ng(repo, "create_ticket.py", "--slug", "other", "--title", "x", option, target)
                self.assertEqual(msg, f"対象記録が見つかりません: {target}")
        self.assertEqual(snapshot_tree(repo), before)

        self._integrate(repo, "pr-only", "chore/topic")

        # 統合後は、1 PR 完結の起票から参照できる
        self._branch(repo, "feature/after")
        after = self._create_ticket(repo, "after", "--branch", "feature/after", *refs)
        self.assertEqual(self._refs(repo / after["path"], "discussions"), [disc["id"]])
        self.assertEqual(self._refs(repo / after["path"], "adrs"), [adr["id"]])
        self._assert_doctor_strict(repo)
        self._commit(repo, "docs: after")

        # 子は、統合後に最新の統合ブランチから着手する
        self._branch(repo, child["data"]["branch"])
        data = self._status(repo)
        self.assertEqual(data["ticket"]["id"], child["id"])
        self.assertEqual(data["recommended_next_skill"], "aico-ticket-start")
        self._finish_ticket(repo, child["path"])
        self._integrate(repo, "pr-only", child["data"]["branch"])
        self.assertEqual(self._field(repo / child["path"], "parent"), parent["id"])
        self.assertEqual(self._next_skill(repo, child["id"]), "none")
        self._assert_axes(repo, parent["path"], "open", "drafting", "working")

    def test_pr_only_provisional_branch_is_renamed_after_ticket_creation(self) -> None:
        repo = self._repo("pr-only")
        for prefix, args in (("feat/", ("--branch", "feat/{id}")), ("feature/", ())):
            with self.subTest(args=args):
                self._branch(repo, "wip/new")
                tkt = self._create_ticket(repo, prefix.strip("/"), *args)
                branch = tkt["data"]["branch"]
                self.assertEqual(branch, prefix + tkt["id"])
                self.assertIs(tkt["data"]["branch_matches_current"], False)
                self.assertIsNone(self._status(repo)["ticket"])

                git(repo, "branch", "-m", branch)
                data = self._status(repo)
                self.assertEqual(data["ticket"]["id"], tkt["id"])
                self.assertEqual(data["recommended_next_skill"], "aico-ticket-start")
                self.assertEqual(self._field(repo / tkt["path"], "branch"), branch)

                self._write(repo, f"src/{tkt['id']}.txt")
                self._finish_ticket(repo, tkt["path"])
                self._ok(repo, "update_changed_files.py")  # --ticket を省略しても、ブランチ名から特定できる
                self.assertEqual(self._changed_files(repo, tkt["path"]), [f"src/{tkt['id']}.txt"])
                self._integrate(repo, "pr-only", branch)

    def test_pr_only_ticket_cannot_start_before_it_is_merged(self) -> None:
        repo = self._repo("pr-only")
        self._branch(repo, "chore/backlog")
        tkt = self._create_ticket(repo, "later")
        branch = tkt["data"]["branch"]
        self._commit(repo, "docs: backlog")

        self._branch(repo, branch)
        data = self._status(repo)
        self.assertIsNone(data["ticket"])
        self.assertEqual(data["candidates"], [])
        start = ("--set", "status=in-progress", "--set", "phase=planning", "--set", "phase_status=working")
        msg = self._ng(repo, "update_frontmatter.py", "--file", tkt["path"], *start)
        self.assertIn("対象ファイルが存在しません", msg)
        git(repo, "checkout", "develop")
        git(repo, "branch", "-D", branch)

        self._integrate(repo, "pr-only", "chore/backlog")
        self._branch(repo, branch)
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-start")
        self._ok(repo, "update_frontmatter.py", "--file", tkt["path"], *start)
        self._assert_axes(repo, tkt["path"], "in-progress", "planning", "working")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-plan")

    def test_pr_only_one_pr_ticket_starts_on_its_branch_without_merge(self) -> None:
        """1 PR 完結で起票したチケットは、統合を待たず、作業ブランチへ切り替えれば着手できる。"""
        repo = self._repo("pr-only")
        self._branch(repo, "feature/one")
        tkt = self._create_ticket(repo, "one", "--branch", "feature/one")
        self._commit(repo, "docs: one")

        git(repo, "checkout", "develop")
        msg = self._ng(repo, "ticket_status.py", "--ticket", tkt["id"])
        self.assertEqual(msg, f"対象記録が見つかりません: {tkt['id']}")
        self.assertRegex(git(repo, "show", f"feature/one:{tkt['path']}").stdout, r"(?m)^branch: feature/one$")

        git(repo, "checkout", "feature/one")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-start")
        self._set(repo, tkt["path"], "status=in-progress", "phase=planning", "phase_status=working")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-plan")

    def test_pr_only_uncommitted_ticket_starts_after_switching_to_its_branch(self) -> None:
        """起票をコミットせずに別のブランチへ移っていても、作業ブランチへ切り替えれば記録が一緒に移り、着手できる。"""
        repo = self._repo("pr-only")
        self._branch(repo, "feature/one")
        tkt = self._create_ticket(repo, "one", "--branch", "feature/one")

        git(repo, "checkout", "develop")
        self.assertEqual([c["id"] for c in self._status(repo)["candidates"]], [tkt["id"]])
        committed = git(repo, "ls-tree", "-r", "--name-only", "feature/one").stdout.splitlines()
        self.assertNotIn(tkt["path"], committed)

        git(repo, "checkout", "feature/one")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-start")
        self._set(repo, tkt["path"], "status=in-progress", "phase=planning", "phase_status=working")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-plan")

    def test_pr_only_ticket_merged_ahead_starts_on_recreated_branch(self) -> None:
        """起票だけを先に統合した後は、起票に使った作業ブランチを作り直せば、完了の PR が競合しないこと。"""
        for how in ("merge", "squash", "rebase"):
            with self.subTest(how=how):
                repo = self._repo("pr-only")
                other = self._share(repo)
                self._branch(repo, "feature/own")
                tkt = self._create_ticket(repo, "own", "--branch", "feature/own")
                self._commit(repo, "docs: ticket own")
                self._integrate_by_pull_request(repo, other, "feature/own", how)

                git(repo, "branch", "-D", "feature/own")
                git(repo, "push", "origin", "--delete", "feature/own")
                self._branch(repo, "feature/own")
                self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-start")
                self._write(repo, "src/own.txt")
                self._finish_ticket(repo, tkt["path"])
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self._commit(repo, "feat: own")
                self._integrate_by_pull_request(repo, other, "feature/own", how)
                self._assert_axes(repo, tkt["path"], "done", "closing", "done")
                self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/own.txt"])
                self._assert_clean_after_merge(repo)

    # ------------------------------------------------ 作業の途中で、別のチケットへ移る場合

    def _check_commit_before_moving_to_another_ticket(self, policy: str) -> None:
        """AGENTS.md「別の作業へ移るとき」：先にコミットすれば、途中の変更は別のチケットの成果に混ざらない。"""
        repo = self._repo(policy)
        first, first_branch = self._start_ticket(repo, policy, "first")
        self._write(repo, "src/first.txt")
        self._commit(repo, "wip: first")

        second, second_branch = self._start_ticket(repo, policy, "second")
        self._write(repo, "src/second.txt")
        self._set(repo, second["path"], "phase=implementation", "phase_status=working")
        self._set(repo, second["path"], "phase=closing", "phase_status=working")
        self._complete(repo, second)
        self.assertEqual(self._changed_files(repo, second["path"]), ["src/second.txt"])
        self._integrate(repo, policy, second_branch)
        self.assertFalse((repo / "src/first.txt").exists())
        if policy == "pr-only":
            self.assertFalse((repo / first["path"]).exists())
        else:
            self._assert_axes(repo, first["path"], "open", "drafting", "working")

        # 元の作業ブランチへ戻れば、途中から続けられる
        git(repo, "checkout", first_branch)
        self.assertTrue((repo / "src/first.txt").is_file())
        self._assert_axes(repo, first["path"], "in-progress", "planning", "working")
        self.assertEqual(self._next_skill_for_current(repo, first), "aico-ticket-plan")

    def test_local_update_commit_before_moving_to_another_ticket(self) -> None:
        self._check_commit_before_moving_to_another_ticket("local-update")

    def test_pr_only_commit_before_moving_to_another_ticket(self) -> None:
        self._check_commit_before_moving_to_another_ticket("pr-only")

    def test_pr_only_uncommitted_changes_leak_into_another_branch_undetected(self) -> None:
        """コミットせずに別のチケットへ移ると、途中の変更が混ざり、doctor でも見つからない。

        AGENTS.md の決まりと、仕様書・ガイドの「doctor では見つけられない」という説明の根拠である。
        スクリプトで検出するようにした場合は、説明もあわせて見直す。
        """
        repo = self._repo("pr-only")
        self._branch(repo, "feature/first")
        first = self._create_ticket(repo, "first", "--branch", "feature/first")
        self._write(repo, "src/first.txt")

        self._branch(repo, "feature/second")
        second = self._create_ticket(repo, "second", "--branch", "feature/second")
        self._ok(repo, "update_changed_files.py", "--ticket", second["id"])
        self.assertEqual(self._changed_files(repo, second["path"]), ["src/first.txt"])
        self._commit(repo, "docs: second")
        leaked = git(repo, "diff", "--name-only", "develop", "HEAD").stdout.splitlines()
        self.assertLessEqual({first["path"], "src/first.txt"}, set(leaked))
        self.assertEqual(git(repo, "diff", "--name-only", "develop", "feature/first").stdout, "")
        self._assert_doctor_strict(repo)

    # ------------------------------------------------ ローカルの統合ブランチが、リモートより古い場合

    def _share(self, repo: Path) -> Path:
        """統合ブランチをリモートへ push し、別の作業者の作業ツリーを返す。"""
        remote, other = repo.parent / "remote.git", repo.parent / "other"
        git(repo.parent, "init", "--bare", "-b", "develop", str(remote))
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-u", "origin", "develop")
        # 設定は clone と同時に渡す。clone の後に変えると、core.autocrlf=true の環境で、変更ありと判定される
        config = ("user.name=Other", "user.email=other@example.com", "core.autocrlf=false")
        git(repo.parent, "clone", *(arg for item in config for arg in ("-c", item)), str(remote), str(other))
        return other

    def _integrate_other_work(self, repo: Path, other: Path) -> None:
        """別の作業の成果物（src/other.txt）が、リモートの統合ブランチへ統合された状態にする。"""
        git(other, "pull", "--ff-only")
        self._write(other, "src/other.txt")
        self._commit(other, "feat: other")
        git(other, "push", "origin", "develop")
        git(repo, "fetch", "origin")

    def _check_changed_files_before_and_after_refresh(self, repo: Path, tkt: dict[str, Any]) -> None:
        """AGENTS.md「統合ブランチの最新化」：古いままだと別の作業のファイルが載り、最新にすると自分の変更だけになる。

        前半は、仕様書の「doctor.py は、この誤りを検出しない」という説明の根拠でもある。
        スクリプトで検出や回避をするようにした場合は、説明もあわせて見直す。
        """
        self._write(repo, "src/own.txt")
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/other.txt", "src/own.txt"])
        self._assert_doctor_strict(repo)

        git(repo, "fetch", "origin", "develop:develop")
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/own.txt"])
        self._assert_doctor_strict(repo)

    def test_pr_only_changed_files_when_branch_is_created_from_remote_branch(self) -> None:
        repo = self._repo("pr-only")
        self._integrate_other_work(repo, self._share(repo))
        git(repo, "checkout", "--no-track", "-b", "feature/own", "origin/develop")
        tkt = self._create_ticket(repo, "own", "--branch", "feature/own")
        self._check_changed_files_before_and_after_refresh(repo, tkt)

    def _check_changed_files_after_merging_remote_branch(self, policy: str) -> None:
        repo = self._repo(policy)
        other = self._share(repo)
        tkt, _ = self._start_ticket(repo, policy, "own")
        git(repo, "push", "origin", "develop")
        self._commit(repo, "wip: own")
        self._integrate_other_work(repo, other)
        git(repo, "merge", "--no-ff", "origin/develop", "-m", "merge: origin/develop")
        self._check_changed_files_before_and_after_refresh(repo, tkt)

    def test_local_update_changed_files_when_remote_branch_is_merged(self) -> None:
        self._check_changed_files_after_merging_remote_branch("local-update")

    def test_pr_only_changed_files_when_remote_branch_is_merged(self) -> None:
        self._check_changed_files_after_merging_remote_branch("pr-only")

    def test_local_update_changed_files_when_diverged_integration_branch_is_taken_in(self) -> None:
        """未 push のコミットを含む作業ブランチがあるとき、merge ならそのまま、rebase なら作業ブランチも付け替えると正しくなること。"""
        for how in ("merge", "rebase"):
            with self.subTest(how=how):
                repo = self._repo("local-update")
                other = self._share(repo)
                self._write(repo, "src/local.txt")  # 先にローカルだけで統合した、別のチケットの成果物
                self._commit(repo, "feat: local")
                tkt, branch = self._start_ticket(repo, "local-update", "own")
                self._write(repo, "src/own.txt")
                self._commit(repo, "feat: own")
                self._integrate_other_work(repo, other)

                git(repo, "checkout", "develop")
                git(repo, *(("merge", "--no-edit") if how == "merge" else ("rebase",)), "origin/develop")
                git(repo, "checkout", branch)
                if how == "rebase":
                    # 作業ブランチを付け替えないと、別のチケットのファイルが載る
                    self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                    self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/local.txt", "src/own.txt"])
                    self._assert_doctor_strict(repo)
                    git(repo, "checkout", "--", ".")
                    git(repo, "rebase", "develop")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/own.txt"])
                self._commit(repo, "docs: changed files")
                git(repo, "checkout", "develop")
                git(repo, "merge", "--no-edit", branch)

    def test_pr_only_direct_commit_on_integration_branch_leaks_unlisted(self) -> None:
        """統合ブランチへ直接コミットしたまま進めると、別の PR に入り、変更ファイルにも載らないこと（進めずに確認する理由）。"""
        repo = self._repo("pr-only")
        self._share(repo)
        self._write(repo, "src/direct.txt")
        self._commit(repo, "feat: direct")
        # リモートが進んでいなければ、最新化のコマンドは成功する。直接のコミットは、リモートと比べて初めてわかる
        self.assertEqual(git(repo, "pull", "--ff-only").returncode, 0)
        self.assertEqual(git(repo, "log", "--format=%s", "origin/develop..develop").stdout.splitlines(), ["feat: direct"])
        tkt, _ = self._start_ticket(repo, "pr-only", "own")
        self._write(repo, "src/own.txt")
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/own.txt"])
        self.assertIn("src/direct.txt", git(repo, "diff", "--name-only", "origin/develop...HEAD").stdout.splitlines())

    def _integrate_by_pull_request(
        self, repo: Path, other: Path, branch: str, how: str, *, track: bool = True
    ) -> None:
        """ブランチを push し、Git サーバー側（別の作業ツリー）で統合してから、手元の統合ブランチを最新にする。"""
        git(repo, "push", *(["-u"] if track else []), "origin", branch)
        git(other, "pull", "--ff-only")
        if how == "squash":
            git(other, "merge", "--squash", f"origin/{branch}")
            self._commit(other, f"feat: {branch}")
        elif how == "merge":
            git(other, "merge", "--no-ff", f"origin/{branch}", "-m", f"merge: {branch}")
        else:
            git(other, "checkout", "-B", "pr", f"origin/{branch}")
            git(other, "rebase", "--no-ff", "develop")
            git(other, "checkout", "develop")
            git(other, "merge", "--ff-only", "pr")
        git(other, "push", "origin", "develop")
        git(repo, "checkout", "develop")
        git(repo, "pull", "--ff-only")

    def test_local_update_push_before_pull_request_keeps_other_work_out(self) -> None:
        """作業ブランチを PR で統合する前に統合ブランチを push すれば、別の作業が混ざらず、その後も最新にできること。"""
        repo = self._repo("local-update")
        other = self._share(repo)
        self._write(repo, "src/local.txt")  # 先にローカルだけで統合した、別のチケットの成果物
        self._commit(repo, "feat: local")
        tkt, branch = self._start_ticket(repo, "local-update", "own")
        self._write(repo, "src/own.txt")
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self._commit(repo, "feat: own")

        def deliverables() -> list[str]:
            changed = git(repo, "diff", "--name-only", "origin/develop...HEAD").stdout.splitlines()
            return [path for path in changed if not path.startswith("management/")]

        self.assertEqual(deliverables(), ["src/local.txt", "src/own.txt"])
        git(repo, "push", "origin", "develop")
        self.assertEqual(deliverables(), ["src/own.txt"])
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/own.txt"])
        self._integrate_by_pull_request(repo, other, branch, "squash")
        self.assertEqual(git(repo, "log", "--oneline", "origin/develop..develop").stdout, "")

    def test_switch_to_pr_only_when_unpushed_commits_cannot_be_pushed(self) -> None:
        """統合ブランチがすでに保護されている場合の切替手順（Spec 04 4.1 節）で、起票が切替に混ざらず、作業も続けられること。"""
        for how in ("merge", "squash", "rebase"):
            with self.subTest(how=how):
                repo = self._repo("local-update")
                other = self._share(repo)
                tkt, branch = self._start_ticket(repo, "local-update", "own")  # 起票のコミットは未 push
                self._write(repo, "src/own.txt")
                self._commit(repo, "feat: own")

                git(repo, "checkout", "develop")
                self._create_ticket(repo, "later")  # 未 push のコミットを、作業ブランチより先へ進める
                self._ok(repo, "rebuild_indexes.py")
                self._commit(repo, "docs: ticket later")
                git(repo, "branch", "-m", "docs/unpushed")
                git(repo, "checkout", "-b", "develop", "origin/develop")
                self._integrate_by_pull_request(repo, other, "docs/unpushed", how)
                git(repo, "rebase", "--onto", "develop", "docs/unpushed", branch)

                self._branch(repo, "chore/aico-policy")
                self._ok(repo, "init.py", "--integration-policy", "pr-only")
                self._commit(repo, "chore: switch to pr-only")
                changed = git(repo, "diff", "--name-only", "origin/develop...HEAD").stdout.splitlines()
                self.assertIn("management/aico-manifest.json", changed)
                self.assertEqual([path for path in changed if "/04.tickets/2" in path], [])
                self._integrate_by_pull_request(repo, other, "chore/aico-policy", how)

                git(repo, "checkout", branch)
                git(repo, "merge", "--no-edit", "develop")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/own.txt"])
                self._assert_axes(repo, tkt["path"], "in-progress", "planning", "working")
                self._assert_doctor_strict(repo)

    def test_pr_only_unmerged_active_ticket_is_not_listed_on_integration_branch(self) -> None:
        repo = self._repo("pr-only")
        self._branch(repo, "chore/backlog")
        merged = self._create_ticket(repo, "merged")
        self._integrate(repo, "pr-only", "chore/backlog")
        active, branch = self._start_ticket(repo, "pr-only", "active")
        self._commit(repo, "docs: start")

        git(repo, "checkout", "develop")
        data = self._status(repo)
        self.assertIsNone(data["ticket"])
        self.assertEqual([c["id"] for c in data["candidates"]], [merged["id"]])
        msg = self._ng(repo, "ticket_status.py", "--ticket", active["id"])
        self.assertEqual(msg, f"対象記録が見つかりません: {active['id']}")

        # 作業ブランチの一覧で探し、切り替えて確認し直す
        self.assertIn(branch, git(repo, "branch", "--format=%(refname:short)").stdout.splitlines())
        git(repo, "checkout", branch)
        self.assertEqual(self._next_skill_for_current(repo, active), "aico-ticket-plan")

    # ------------------------------------------------ スキルに書いたコマンドで、ほかのブランチの記録を探す場合

    def _written_git_commands(self, skill: str) -> list[str]:
        """配布スキルのコードブロックにある Git のコマンド（書かれた順）。"""
        path = TEMPLATE_DIR / ".agents" / "skills" / skill / "SKILL.md"
        if not path.is_file():
            path = TEMPLATE_DIR / "management" / "templates" / "optional-skills" / f"{skill}.md"
        blocks = re.findall(r"^ *```bash\n(.*?)^ *```$", self._text(path), re.MULTILINE | re.DOTALL)
        return [ln.strip() for block in blocks for ln in block.splitlines() if ln.strip().startswith("git ")]

    def _run_written(self, repo: Path, command: str, values: dict[str, str]) -> list[str]:
        """スキルに書かれた Git のコマンドを、< > を値に置き換えて実行し、出力の行を返す。

        どの OS でも動くように、シェルは使わず、引用符と $( ) を同じように解釈する。
        """

        def run(text: str) -> list[str]:
            proc = run_cmd(shlex.split(text), repo)
            self.assertEqual(proc.stderr, "", text)
            self.assertIn(proc.returncode, (0, 1), text)  # git grep は、見つからない場合に 1 を返す
            return proc.stdout.splitlines()

        for name, value in values.items():
            command = command.replace(f"<{name}>", value)
        self.assertNotRegex(command, r"<[^<>]+>")
        return run(re.sub(r"\$\(((?:[^()]|\([^()]*\))*)\)", lambda m: " ".join(run(m.group(1))), command))

    def _search_children(self, repo: Path, parent: dict[str, Any]) -> tuple[list[str], list[str]]:
        """aico-ticket-cancel に書かれた 2 つのコマンドの結果：(作業ツリーにある子, いずれかのブランチにある子)。"""
        in_tree, in_branches = self._written_git_commands("aico-ticket-cancel")
        values = {"チケットID": parent["id"]}
        return self._run_written(repo, in_tree, values), self._run_written(repo, in_branches, values)

    def _create_child_of_similar_id(self, repo: Path, parent: dict[str, Any]) -> None:
        """親と ID の先頭が同じ、別のチケットの子を作る。同じ秒に起票すると、`<親のID>-ui` のような ID ができる。"""
        path = repo / self._create_ticket(repo, "similar")["path"]
        self._replace(path, "parent: null", f"parent: {parent['id']}-ui")

    def test_pr_only_children_are_found_by_both_commands(self) -> None:
        """親の記録に載らない子も、2 つのコマンドを合わせれば見つかること。

        片方だけでは見つからない場合があることと、ID の先頭が同じだけの、別のチケットの子を拾わないことも確かめる。
        """
        self.assertEqual(
            self._written_git_commands("aico-ticket-close"), self._written_git_commands("aico-ticket-cancel")
        )
        repo = self._repo("pr-only")
        other = self._share(repo)
        self._branch(repo, "chore/family")
        parent = self._create_ticket(repo, "parent")
        first = self._create_ticket(repo, "first", "--parent", parent["id"])
        self.assertEqual(self._search_children(repo, parent), ([first["path"]], []))
        self._commit(repo, "docs: family")
        self.assertEqual(
            self._search_children(repo, parent), ([first["path"]], [f"refs/heads/chore/family:{first['path']}"])
        )
        self._integrate(repo, "pr-only", "chore/family")
        git(repo, "push", "origin", "develop")
        self.assertEqual(self._refs(repo / parent["path"], "children"), [])

        # 親を統合した後に、手元と別の作業者のブランチで、子を起票して着手した。統合済みの子にも、別の作業者が着手した
        start = ("status=in-progress", "phase=planning", "phase_status=working")
        self._branch(repo, "feature/local")
        self._create_child_of_similar_id(repo, parent)
        local = self._create_ticket(repo, "local", "--branch", "feature/local", "--parent", parent["id"])
        self._set(repo, local["path"], *start)
        self._commit(repo, "docs: local")
        git(other, "pull", "--ff-only")
        self._branch(other, "feature/remote")
        remote = self._create_ticket(other, "remote", "--branch", "feature/remote", "--parent", parent["id"])
        self._commit(other, "docs: remote")
        self._branch(other, first["data"]["branch"])
        self._set(other, first["path"], *start)
        self._commit(other, "docs: start first")
        git(other, "push", "origin", "feature/remote", first["data"]["branch"])

        # 統合済みの親を中止する管理用ブランチに、コミットする前の子がある
        self._branch(repo, "chore/cancel")
        self._create_child_of_similar_id(repo, parent)
        draft = self._create_ticket(repo, "draft", "--parent", parent["id"])
        in_tree, in_branches = self._search_children(repo, parent)
        self.assertEqual(set(in_tree), {first["path"], draft["path"]})
        self.assertEqual({ref.split(":")[1] for ref in in_branches}, {first["path"], local["path"]})
        git(repo, "fetch")  # 別の作業者が push したブランチは、取得した後に見つかる
        in_branches = self._search_children(repo, parent)[1]
        self.assertEqual({ref.split(":")[1] for ref in in_branches}, {first["path"], local["path"], remote["path"]})

        # 統合ブランチの記録では未着手の子も、別のブランチでは着手済みである
        status = {
            ref.split(":")[0]: re.search(r"(?m)^status: (.+)$", git(repo, "show", ref).stdout).group(1)
            for ref in in_branches
            if ref.endswith(first["path"])
        }
        self.assertEqual(status["refs/heads/develop"], "open")
        self.assertEqual(status[f"refs/remotes/origin/{first['data']['branch']}"], "in-progress")

    def test_local_update_child_created_after_start_is_found_on_integration_branch(self) -> None:
        """親に着手した後に起票した子は、親の作業ブランチの `children` にも作業ツリーにもなく、統合ブランチで見つかること。"""
        repo = self._repo("local-update")
        parent, branch = self._start_ticket(repo, "local-update", "parent")
        self._commit(repo, "docs: start")
        git(repo, "checkout", "develop")
        child = self._create_ticket(repo, "child", "--parent", parent["id"])
        self._commit(repo, "docs: child")
        git(repo, "checkout", branch)
        self.assertEqual(self._refs(repo / parent["path"], "children"), [])
        self.assertEqual(self._search_children(repo, parent), ([], [f"refs/heads/develop:{child['path']}"]))

    def test_pr_only_child_results_are_read_on_integration_branch(self) -> None:
        """作業ブランチにある子の記録は古いままなので、子の結果は、統合ブランチの記録で確かめること。"""
        repo = self._repo("pr-only")
        self._branch(repo, "chore/family")
        parent = self._create_ticket(repo, "parent")
        child = self._create_ticket(repo, "child", "--parent", parent["id"])
        self._integrate(repo, "pr-only", "chore/family")
        git(repo, "branch", parent["data"]["branch"])
        self._branch(repo, child["data"]["branch"])
        self._finish_ticket(repo, child["path"])
        self._integrate(repo, "pr-only", child["data"]["branch"])

        git(repo, "checkout", parent["data"]["branch"])
        self.assertEqual(self._field(repo / child["path"], "status"), "open")
        self.assertRegex(git(repo, "show", f"develop:{child['path']}").stdout, r"(?m)^status: done$")

    def _check_archive_with_unmerged_references(self, policy: str) -> None:
        """aico-archive の手順どおりに進めれば、未統合のブランチや、統合されたばかりのブランチがあっても、リンクが切れないこと。

        参照を加えたブランチと、対象記録そのものを変えたブランチを、書かれたコマンドと確かめ方で見つけられることと、
        先にアーカイブして切れたリンクを、書かれた直し方で解消できることも確かめる。
        """
        list_branches, find_references, find_edits = self._written_git_commands("aico-archive")
        repo = self._repo(policy)
        other = self._share(repo)
        if policy == "pr-only":
            self._branch(repo, "chore/records")
        disc = self._ok(repo, "create_discussion.py", "--slug", "old", "--title", "旧議事録")
        self._set(repo, disc["path"], "status=done")
        adr = self._ok(repo, "create_adr.py", "--slug", "decision", "--title", "決定")
        self._set(repo, adr["path"], "status=accepted")
        if policy == "pr-only":
            self._integrate(repo, policy, "chore/records")
        else:
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: records")
        to_disc = f"(../../02.discussions/{disc['id']}.md)"

        # 参照を加えて統合したブランチ（3 通り）と、未統合のブランチ（別の作業者が push したもの、手元だけにあるもの、
        # 参照を加えていないもの、対象記録にリンクを加えたもの）
        tickets: dict[str, dict[str, Any]] = {}

        def complete(tree: Path, slug: str) -> None:
            git(tree, "checkout", f"feature/{slug}")
            self._set(tree, tickets[slug]["path"], "phase=closing", "phase_status=working")
            self._complete(tree, tickets[slug])
            self._commit(tree, f"docs: complete {slug}")

        for how in ("merge", "squash", "rebase"):
            tickets[how], branch = self._start_ticket(repo, policy, how)
            self._append(repo / tickets[how]["path"], f"\n- 議事録：[{disc['id']}]{to_disc}\n")
            complete(repo, how)
            git(repo, "push", "origin", "develop")
            self._integrate_by_pull_request(repo, other, branch, how)
        for slug, tree in (("theirs", other), ("mine", repo), ("unrelated", repo)):
            tickets[slug], branch = self._start_ticket(tree, policy, slug)
            if slug != "unrelated":
                self._append(tree / tickets[slug]["path"], f"\n- 議事録：[{disc['id']}]{to_disc}\n")
            self._commit(tree, f"docs: {slug}")
            git(tree, "push", "origin", "develop")  # local-update では、起票を先に共有する
            for each in (repo, other):
                git(each, "checkout", "develop")
                git(each, "pull", "--ff-only")
        git(other, "push", "origin", "feature/theirs")
        self._branch(repo, "docs/edits")
        self._append(repo / disc["path"], f"\n- [決定](../03.adr/{adr['id']}.md)\n")
        self._commit(repo, "docs: edits")
        archive_branch = "develop" if policy == "local-update" else "chore/archive"
        git(repo, "checkout", "develop")
        if policy == "pr-only":
            self._branch(repo, archive_branch)

        def find(command: str) -> set[str]:
            values = {"記録ID": disc["id"], "管理ルート": "management", "対象記録のパス": disc["path"]}
            branches = self._run_written(repo, list_branches, {})
            return {b for b in branches if self._run_written(repo, command, {**values, "ブランチ": b})}

        def refresh() -> None:
            """手順 1：アーカイブを実行するブランチを最新にする。"""
            git(repo, "fetch")
            if policy == "local-update":
                git(repo, "pull", "--ff-only")
            else:
                git(repo, "fetch", "origin", "develop:develop")
                git(repo, "merge", "--no-edit", "develop")

        pull_requests: set[str] = set()  # 統合済みの PR / MR（チケットのないブランチは、PR / MR 一覧で確かめる）

        def is_integrated(branch: str) -> bool:
            name = branch.removeprefix("origin/")
            if name in pull_requests:
                return True
            tkt = tickets.get(name.removeprefix("feature/"))
            shown = tkt and run_cmd(["git", "show", f"develop:{tkt['path']}"], repo)
            return bool(shown) and re.search(r"(?m)^status: (?:done|cancelled)$", shown.stdout) is not None

        rewritten = {f"{remote}feature/{how}" for remote in ("", "origin/") for how in ("squash", "rebase")}
        self.assertEqual(find(find_references), {*rewritten, "feature/mine"})  # git fetch するまで、theirs は見つからない
        refresh()
        self.assertEqual(find(find_references), {*rewritten, "feature/mine", "origin/feature/theirs"})
        self.assertEqual(find(find_edits), {"docs/edits"})
        unmerged = {b for b in find(find_references) | find(find_edits) if not is_integrated(b)}
        self.assertEqual(unmerged, {"feature/mine", "origin/feature/theirs", "docs/edits"})

        # 先にアーカイブすると、統合した後にリンクが切れる。書かれた直し方で解消する
        early = repo.parent / "early"
        shutil.copytree(repo, early, symlinks=True)
        moved = self._ok(early, "archive_record.py", "--target", disc["id"])["path"]
        self._commit(early, "docs: archive")
        archived = to_disc.replace("discussions/", "discussions/archived/")
        fixes = (  # ブランチ, 記録, 切れるリンク先, 直した後
            ("feature/mine", tickets["mine"]["path"], to_disc, archived),
            ("docs/edits", moved, f"(../03.adr/{adr['id']}.md)", f"(../../03.adr/{adr['id']}.md)"),
        )
        if policy == "pr-only":  # 参照を加えたブランチを先に統合した場合は、アーカイブした管理用ブランチで直す
            late = repo.parent / "late"
            shutil.copytree(early, late, symlinks=True)
            for branch, *_ in fixes:
                self._merge(late, branch)
            git(late, "checkout", archive_branch)
            self._assert_doctor_strict(late)  # 取り込むまでは、リンクが切れることがわからない
            git(late, "merge", "--no-edit", "develop")
            errors = self._doctor_errors(late)
            for _, rel, old, new in fixes:
                self.assertIn(f"リンク先が存在しません: {old.strip('()')}", errors)
                self._replace(late / rel, old, new)
            self._integrate(late, policy, archive_branch)
            self._merge(early, archive_branch)
        for branch, rel, old, new in fixes:
            if policy == "pr-only":  # PR / MR を出す前に、最新の統合ブランチを取り込み、そのブランチで直す
                git(early, "checkout", branch)
                self._assert_doctor_strict(early)  # 取り込むまでは、リンクが切れることがわからない
                git(early, "merge", "--no-edit", "develop")
            else:
                self._merge(early, branch)
                self._ok(early, "rebuild_indexes.py")
            self.assertIn(f"リンク先が存在しません: {old.strip('()')}", self._doctor_errors(early))
            self._replace(early / rel, old, new)
            self._assert_doctor_strict(early)
            self._commit(early, f"docs: fix the link of {branch}")
            if policy == "pr-only":
                self._merge(early, branch)
                self._assert_clean_after_merge(early)

        # 未統合のブランチを、別の作業者が統合した。手元は、まだ古い
        for slug, tree in (("mine", repo), ("theirs", other)):
            complete(tree, slug)
            git(tree, "push", "origin", f"feature/{slug}")
        git(repo, "push", "origin", "docs/edits")
        git(repo, "checkout", archive_branch)
        git(other, "checkout", "develop")
        git(other, "fetch")
        for branch in ("feature/mine", "feature/theirs", "docs/edits"):
            git(other, "merge", "--squash", f"origin/{branch}")
            self._commit(other, f"feat: {branch}")
            pull_requests.add(branch)
        if policy == "local-update":
            self._ok(other, "rebuild_indexes.py")
            self._commit(other, "docs: rebuild indexes")
        git(other, "push", "origin", "develop")

        # 管理用ブランチへ統合ブランチを取り込まずにアーカイブすると、統合されたばかりの参照が切れる
        if policy == "pr-only":
            stale = repo.parent / "stale"
            shutil.copytree(repo, stale, symlinks=True)
            git(stale, "fetch", "origin", "develop:develop")
            self._ok(stale, "archive_record.py", "--target", disc["id"])
            self._assert_doctor_strict(stale)
            self._commit(stale, "docs: archive")
            self._merge(stale, archive_branch)
            self.assertIn(f"リンク先が存在しません: {to_disc.strip('()')}", self._doctor_errors(stale))

        # 手順 1 からやり直してアーカイブすると、リンクは切れない
        refresh()
        self.assertEqual({b for b in find(find_references) | find(find_edits) if not is_integrated(b)}, set())
        self._ok(repo, "archive_record.py", "--target", disc["id"])
        if policy == "pr-only":
            self._integrate(repo, policy, archive_branch)
        else:
            self._commit(repo, "docs: archive")
            self._assert_clean_after_merge(repo)

    def test_local_update_archive_with_unmerged_references(self) -> None:
        self._check_archive_with_unmerged_references("local-update")

    def test_pr_only_archive_with_unmerged_references(self) -> None:
        self._check_archive_with_unmerged_references("pr-only")

    def test_local_update_cancel_is_reflected_without_broken_links_or_lost_references(self) -> None:
        """作業中に、統合ブランチで参照の追加とアーカイブがあったチケットの中止を、書かれた確かめ方と直し方で反映できること。

        記録のみ取り込む場合は、残さない成果物へのリンクも切れる。
        """
        repo = self._repo("local-update")
        disc = self._ok(repo, "create_discussion.py", "--slug", "old", "--title", "旧議事録")
        self._set(repo, disc["path"], "status=done")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: discussion")
        tkt, branch = self._start_ticket(repo, "local-update", "work")
        to_disc = f"(../../02.discussions/{disc['id']}.md)"
        design = "[設計](../../../docs/design.md)"
        self._write(repo, "docs/design.md", "# 設計\n")
        self._append(repo / tkt["path"], f"\n- 議事録：[{disc['id']}]{to_disc}\n- {design}\n")
        self._commit(repo, "docs: work")

        git(repo, "checkout", "develop")
        adr = self._ok(repo, "create_adr.py", "--slug", "decision", "--title", "決定", "--ticket", tkt["id"])
        self._set(repo, adr["path"], "status=accepted")
        parent = self._create_ticket(repo, "parent")
        self._ok(repo, "update_frontmatter.py", "--file", parent["path"], "--add", f"children={tkt['id']}")
        self._ok(repo, "archive_record.py", "--target", disc["id"])
        self._commit(repo, "docs: adr, parent and archive")
        self._assert_doctor_strict(repo)

        git(repo, "checkout", branch)
        self._set(repo, tkt["path"], "status=cancelled")
        self._set_updated(repo, "2026-01-01 00:00:00", tkt)
        self._commit(repo, "docs: cancel")
        git(repo, "checkout", "develop")
        for how in ("merge", "records"):
            with self.subTest(how):
                work = repo.parent / how
                shutil.copytree(repo, work, symlinks=True)
                if how == "merge":
                    self._merge(work, branch)
                else:  # 記録のみ取り込む
                    git(work, "checkout", branch, "--", Path(tkt["path"]).parent.as_posix())
                errors = self._doctor_errors(work)
                self.assertIn(f"リンク先が存在しません: {to_disc.strip('()')}", errors)
                for lost in (
                    f"チケット '{tkt['id']}' の adrs に '{adr['id']}' が含まれていません",
                    f"children '{tkt['id']}' の parent が '{parent['id']}' と一致しません",
                    "リンク先が存在しません: ../../../docs/design.md",
                ):
                    self.assertEqual(lost in errors, how == "records", errors)

                self._replace(work / tkt["path"], to_disc, to_disc.replace("discussions/", "discussions/archived/"))
                if how == "records":
                    refs = ("--add", f"adrs={adr['id']}", "--set", f"parent={parent['id']}")
                    self._ok(work, "update_frontmatter.py", "--file", tkt["path"], *refs)
                    self._replace(work / tkt["path"], design, "設計（`docs/design.md`）は残さなかった")
                self._ok(work, "rebuild_indexes.py")  # 参照を加え直すと更新日時が変わるため、直した後に再生成する
                self._assert_doctor_strict(work)
                self._assert_axes(work, tkt["path"], "cancelled", "planning", "working")
                self.assertEqual(self._refs(work / tkt["path"], "adrs"), [adr["id"]])
                self.assertEqual(self._field(work / tkt["path"], "parent"), parent["id"])

    # ------------------------------------------------ 作業中の ADR と、区切って閉じる場合

    def test_pr_only_adr_and_followup_in_working_branch_then_close_partially(self) -> None:
        repo = self._repo("pr-only")
        tkt, branch = self._start_ticket(repo, "pr-only", "big")
        path = repo / tkt["path"]
        self._set(repo, tkt["path"], "phase=implementation", "phase_status=working")
        self._write(repo, "src/first.txt")
        adr = self._ok(repo, "create_adr.py", "--slug", "decision", "--title", "決定", "--ticket", tkt["id"])
        self._set(repo, adr["path"], "status=accepted")
        self.assertEqual(self._refs(repo / adr["path"], "tickets"), [tkt["id"]])

        # 後続チケットに現在の作業ブランチ名を指定すると、branch の重複になる
        followup = self._create_ticket(repo, "rest", "--branch", branch, "--adr", adr["id"])
        self.assertIn(f"branch '{branch}' が重複しています", self._doctor_errors(repo))
        self._set(repo, followup["path"], f"branch=feature/{followup['id']}")
        self._append(repo / followup["path"], f"\n- 先行チケット：[{tkt['id']}](../{tkt['id']}/index.md)\n")
        self._assert_doctor_strict(repo)
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-implement")

        # 未達成の AC を残したまま完了にはできない
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._commit(repo, "wip: closing")
        self._set(repo, tkt["path"], "status=done", "phase_status=done")
        self.assertIn("未チェック項目が 2 件残っています", self._doctor_errors(repo))
        git(repo, "reset", "-q", "--hard")

        self._hand_over_ac(repo, tkt, followup)
        self._complete(repo, tkt)
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/first.txt"])
        self.assertIn("- [x] 前半", self._section(path, "AC（受け入れ条件）"))
        self._assert_doctor_strict(repo)
        self._integrate(repo, "pr-only", branch)
        self._assert_handed_over(repo, tkt, followup)

        self._branch(repo, f"feature/{followup['id']}")
        self.assertEqual(self._next_skill_for_current(repo, followup), "aico-ticket-start")
        self._set(repo, followup["path"], "status=in-progress", "phase=planning", "phase_status=working")
        self._assert_doctor_strict(repo)

    def test_pr_only_adr_merged_ahead_is_linked_from_working_ticket(self) -> None:
        repo = self._repo("pr-only")
        tkt, branch = self._start_ticket(repo, "pr-only", "work")
        self._commit(repo, "docs: work in progress")

        self._branch(repo, "chore/adr")
        new_adr = ("--slug", "shared", "--title", "共有する決定")
        msg = self._ng(repo, "create_adr.py", *new_adr, "--ticket", tkt["id"])
        self.assertEqual(msg, f"対象記録が見つかりません: {tkt['id']}")
        adr = self._ok(repo, "create_adr.py", *new_adr)
        self._set(repo, adr["path"], "status=accepted")
        self._integrate(repo, "pr-only", "chore/adr")

        git(repo, "checkout", branch)
        link = ("update_frontmatter.py", "--file", tkt["path"], "--add", f"adrs={adr['id']}")
        self.assertEqual(self._ng(repo, *link), f"対象記録が見つかりません: {adr['id']}")
        git(repo, "merge", "--no-ff", "develop", "-m", "merge: develop")
        self._ok(repo, *link)
        self._append(repo / tkt["path"], f"\n- [ADR](../../03.adr/{Path(adr['path']).name})\n")
        self.assertEqual(self._refs(repo / tkt["path"], "adrs"), [adr["id"]])
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._complete(repo, tkt)
        self._integrate(repo, "pr-only", branch)

    def test_local_update_followup_on_integration_branch_then_close_partially(self) -> None:
        repo = self._repo("local-update")
        tkt, branch = self._start_ticket(repo, "local-update", "big")
        self._set(repo, tkt["path"], "phase=design", "phase_status=working")
        self._write(repo, "src/first.txt")
        self._commit(repo, "wip: first half")

        git(repo, "checkout", "develop")
        followup = self._create_ticket(repo, "rest")
        self._append(repo / followup["path"], f"\n- 先行チケット：[{tkt['id']}](../{tkt['id']}/index.md)\n")
        self._ok(repo, "rebuild_indexes.py")
        self._assert_doctor_strict(repo)
        self._commit(repo, "docs: followup")

        # 統合ブランチを取り込むまで、後続チケットへのリンクが切れる
        git(repo, "checkout", branch)
        self._hand_over_ac(repo, tkt, followup)
        errors = self._doctor_errors(repo)
        self.assertIn("リンク先が存在しません", errors)
        self.assertIn(followup["id"], errors)
        self._commit(repo, "docs: hand over")
        git(repo, "merge", "--no-ff", "develop", "-m", "merge: develop")
        self._ok(repo, "doctor.py")

        # design からは implementation を経由して closing へ進める
        closing = ("update_frontmatter.py", "--file", tkt["path"], "--set", "phase=closing")
        self.assertIn("フェーズ間の通常遷移外です", self._ng(repo, *closing))
        self._set(repo, tkt["path"], "phase=implementation", "phase_status=working")
        self._ok(repo, *closing)
        self._complete(repo, tkt)
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/first.txt"])
        self._integrate(repo, "local-update", branch)
        self._assert_handed_over(repo, tkt, followup)
        tickets_index = self._text(repo / "management" / "04.tickets" / "index.md")
        for ticket_id in (tkt["id"], followup["id"]):
            self.assertIn(ticket_id, tickets_index)

    def test_pr_only_close_partially_from_fixing_before_closing(self) -> None:
        repo = self._repo("pr-only")
        tkt, branch = self._start_ticket(repo, "pr-only", "big")
        self._set(repo, tkt["path"], "phase=implementation", "phase_status=working")
        self._write(repo, "src/first.txt")
        finding = self._finding(repo, tkt, "rest", "in-progress")
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "fixing")

        followup = self._create_followup(repo, "pr-only", tkt, branch)
        self._decide(repo, finding, "cancelled")
        self._rebuild_reviews(repo, tkt)
        closing = ("update_frontmatter.py", "--file", tkt["path"], "--set", "phase=closing", "--set")
        self.assertIn("フェーズ間の通常遷移外です", self._ng(repo, *closing, "phase_status=working"))
        self.assertIn("done への通常遷移は", self._ng(repo, *closing, "phase_status=done", "--set", "status=done"))
        self._assert_axes(repo, tkt["path"], "in-progress", "implementation", "fixing")
        self._phase_status(repo, tkt, "re-reviewing")
        self._ok(repo, *closing, "phase_status=working")
        self._hand_over_ac(repo, tkt, followup)
        self._complete(repo, tkt)
        self.assertEqual(self._listed_findings(repo, tkt), ["cancelled"])
        self._integrate(repo, "pr-only", branch)
        self._assert_handed_over(repo, tkt, followup)

    def _check_partial_close_in_closing(self, policy: str, *states: str) -> None:
        """クロージング中の各状態から、phase_status を変えずに（fixing だけは re-reviewing へ更新して）区切って閉じる。"""
        repo = self._repo(policy)
        for state in states:
            with self.subTest(policy=policy, state=state):
                tkt, branch = self._start_ticket(repo, policy, state.replace("-", ""))
                self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
                self._write(repo, f"src/{state}.txt")
                finding = None
                if state in ("reviewing", "triaging"):
                    self._phase_status(repo, tkt, "reviewing")
                if state != "working":
                    if state != "reviewing":
                        finding = self._finding(repo, tkt, "f", "open" if state == "triaging" else "in-progress")
                    self._record_run(repo, tkt, "initial")
                    self._rebuild_reviews(repo, tkt)
                if state in ("fixing", "re-reviewing"):
                    self._phase_status(repo, tkt, "fixing")
                if state in ("triaging", "re-reviewing"):
                    self._phase_status(repo, tkt, state)

                followup = self._create_followup(repo, policy, tkt, branch)
                if finding is not None:
                    done = ("--set", "status=done", "--set", "phase_status=done")
                    msg = self._ng(repo, "update_frontmatter.py", "--file", tkt["path"], *done)
                    self.assertIn("done への通常遷移は" if state == "fixing" else "未解決のレビュー指摘", msg)
                    self._decide(repo, finding, "cancelled")
                    self._rebuild_reviews(repo, tkt)
                if state == "fixing":
                    # 全件を見送っても、fixing のままでは完了にできないため読み替えない
                    self._assert_next(repo, tkt, "fixing のまま全件を見送った時点", self.FIX)
                    self._phase_status(repo, tkt, "re-reviewing")
                script = {"working": self.CLOSE, "reviewing": self.REVIEW, "triaging": self.TRIAGE}.get(state, self.RECHECK)
                self._assert_next(repo, tkt, f"{state} から区切って閉じる途中", script, self.CLOSE)
                if state != "working":
                    msg = self._ng(repo, "update_frontmatter.py", "--file", tkt["path"], "--set", "phase_status=working")
                    self.assertIn("同一フェーズ内での通常遷移外です", msg)
                self._hand_over_ac(repo, tkt, followup)
                self._complete(repo, tkt)
                self.assertEqual(self._changed_files(repo, tkt["path"]), [f"src/{state}.txt"])
                self._integrate(repo, policy, branch)
                self._assert_handed_over(repo, tkt, followup)

    def test_local_update_close_partially_in_closing_without_findings(self) -> None:
        self._check_partial_close_in_closing("local-update", "working", "reviewing")

    def test_local_update_close_partially_in_closing_with_unresolved_findings(self) -> None:
        self._check_partial_close_in_closing("local-update", "triaging", "fixing")

    def test_local_update_close_partially_in_closing_after_fix(self) -> None:
        self._check_partial_close_in_closing("local-update", "re-reviewing")

    def test_pr_only_close_partially_in_closing_without_findings(self) -> None:
        self._check_partial_close_in_closing("pr-only", "working", "reviewing")

    def test_pr_only_close_partially_in_closing_with_unresolved_findings(self) -> None:
        self._check_partial_close_in_closing("pr-only", "triaging", "fixing")

    def test_pr_only_close_partially_in_closing_after_fix(self) -> None:
        self._check_partial_close_in_closing("pr-only", "re-reviewing")

    # ------------------------------------------------ クロージング中のレビューと完了後の修正

    def _fix_adopted_finding(self, repo: Path, tkt: dict[str, Any], finding: str, new_file: str) -> None:
        """採用済みの指摘を修正し（aico-review-fix）、再確認で解消する（aico-review-recheck）。"""
        self._phase_status(repo, tkt, "fixing")
        self._write(repo, new_file)
        self._replace(
            repo / finding, "<!-- 実施した修正の概要と関連コミットを記録する -->", f"- `{new_file}` を追加した"
        )
        self._phase_status(repo, tkt, "re-reviewing")
        self._set(repo, finding, "status=done")
        self._record_run(repo, tkt, "recheck")
        self._rebuild_reviews(repo, tkt)

    def _check_completion_after_closing_review(self, policy: str, *routes: str) -> None:
        """レビューを終えた時点の phase_status のまま、変更ファイルを更新して完了を確定する。

        routes は、recheck（再確認で全件解消）・triage（全件見送り）・nofinding（指摘 0 件）とする。
        """
        repo = self._repo(policy)
        for route in routes:
            end_state, runs, listed = {
                "recheck": ("re-reviewing", ["初回レビュー", "再レビュー"], ["done"]),
                "triage": ("triaging", ["初回レビュー"], ["cancelled"]),
                "nofinding": ("reviewing", ["初回レビュー"], []),
            }[route]
            with self.subTest(policy=policy, route=route):
                tkt, branch = self._start_ticket(repo, policy, route)
                self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
                self._write(repo, f"src/{route}.txt")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                added = f"src/{route}_added.txt"
                if route == "recheck":
                    finding = self._finding(repo, tkt, "f", "in-progress")
                    self._record_run(repo, tkt, "initial")
                    self._rebuild_reviews(repo, tkt)
                    self._fix_adopted_finding(repo, tkt, finding, added)
                else:
                    self._phase_status(repo, tkt, "reviewing")
                    finding = self._finding(repo, tkt, "f", "open") if route == "triage" else ""
                    self._record_run(repo, tkt, "initial")
                    self._rebuild_reviews(repo, tkt)
                    if finding:
                        self._phase_status(repo, tkt, "triaging")
                        self._decide(repo, finding, "cancelled")
                        self._rebuild_reviews(repo, tkt)
                    self._write(repo, added)

                self._assert_axes(repo, tkt["path"], "in-progress", "closing", end_state)
                self.assertEqual(self._review_runs(repo, tkt), [("closing", kind) for kind in runs])
                self.assertEqual(self._listed_findings(repo, tkt), listed)
                msg = self._ng(repo, "update_frontmatter.py", "--file", tkt["path"], "--set", "phase_status=working")
                self.assertIn("同一フェーズ内での通常遷移外です", msg)

                self.assertEqual(self._changed_files(repo, tkt["path"]), [f"src/{route}.txt"])
                self._complete(repo, tkt)
                self.assertEqual(sorted(self._changed_files(repo, tkt["path"])), sorted([f"src/{route}.txt", added]))
                self._integrate(repo, policy, branch)
                self.assertEqual(self._status(repo, "--ticket", tkt["id"])["recommended_next_skill"], "none")

    def test_local_update_completion_after_closing_recheck(self) -> None:
        self._check_completion_after_closing_review("local-update", "recheck")

    def test_local_update_completion_after_closing_review_without_fix(self) -> None:
        self._check_completion_after_closing_review("local-update", "triage", "nofinding")

    def test_pr_only_completion_after_closing_recheck(self) -> None:
        self._check_completion_after_closing_review("pr-only", "recheck")

    def test_pr_only_completion_after_closing_review_without_fix(self) -> None:
        self._check_completion_after_closing_review("pr-only", "triage", "nofinding")

    def test_pr_only_reopen_completed_ticket_and_complete_again(self) -> None:
        repo = self._repo("pr-only")
        tkt, branch = self._start_ticket(repo, "pr-only", "reopen")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._write(repo, "src/a.txt")
        self._complete(repo, tkt)
        self._commit(repo, "feat: reopen")

        # 動作や AC に影響しない修正は、完了のまま直して変更ファイルだけを更新できる
        self._write(repo, "src/typo.txt")
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self._assert_axes(repo, tkt["path"], "done", "closing", "done")
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/a.txt", "src/typo.txt"])
        self._assert_doctor_strict(repo)
        self._commit(repo, "fix: typo")

        reopen = (
            "update_frontmatter.py", "--file", tkt["path"],
            "--set", "status=in-progress", "--set", "phase=closing", "--set", "phase_status=working",
        )
        self.assertIn("終了済みチケット（done）からの状態変更には --force が必要です", self._ng(repo, *reopen))
        self._ok(repo, *reopen, "--force")
        self._assert_axes(repo, tkt["path"], "in-progress", "closing", "working")

        finding = self._finding(repo, tkt, "from-pr", "in-progress")
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        # 未解決の指摘が残っている間は、完了を確定し直せない
        done = ("update_frontmatter.py", "--file", tkt["path"], "--set", "status=done", "--set", "phase_status=done")
        self.assertIn("未解決のレビュー指摘", self._ng(repo, *done))
        self._fix_adopted_finding(repo, tkt, finding, "src/b.txt")
        self.assertNotIn("src/b.txt", self._changed_files(repo, tkt["path"]))
        self._complete(repo, tkt)
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/a.txt", "src/b.txt", "src/typo.txt"])
        self.assertEqual(self._listed_findings(repo, tkt), ["done"])
        self._integrate(repo, "pr-only", branch)
        self.assertEqual(self._next_skill(repo, tkt["id"]), "none")

    # ------------------------------------------------ aico-ticket-status の読み替え

    def _check_next_skill_without_findings(self, policy: str) -> None:
        """指摘 0 件で終わるレビューと、完了後に戻したチケットの再確認・追加レビュー。"""
        repo = self._repo(policy)
        tkt, _ = self._start_ticket(repo, policy, "zero")
        self._set(repo, tkt["path"], "phase=implementation", "phase_status=working")
        self._phase_status(repo, tkt, "reviewing")
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        # クロージングより前のフェーズでは読み替えない
        self._assert_next(repo, tkt, "実装レビューの後", self.REVIEW)
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._assert_next(repo, tkt, "クロージング準備中", self.CLOSE)

        self._phase_status(repo, tkt, "reviewing")
        self._assert_next(repo, tkt, "初回レビューの前（最後の実施記録は実装フェーズ）", self.REVIEW)
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        self._assert_next(repo, tkt, "指摘 0 件の記録後", self.REVIEW, self.CLOSE)
        self._complete(repo, tkt)

        self._ok(
            repo, "update_frontmatter.py", "--file", tkt["path"], "--force",
            "--set", "status=in-progress", "--set", "phase=closing", "--set", "phase_status=working",
        )
        self._assert_next(repo, tkt, "完了後に戻した直後", self.CLOSE)
        finding = self._finding(repo, tkt, "human", "in-progress", "--next-round")
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "fixing")
        self._assert_next(repo, tkt, "人間の指摘の修正中", self.FIX)
        self._phase_status(repo, tkt, "re-reviewing")
        self._assert_next(repo, tkt, "再確認の前", self.RECHECK)
        self._set(repo, finding, "status=done")
        self._assert_next(repo, tkt, "再確認の途中（指摘の更新後・実施記録の前）", self.RECHECK)
        self._record_run(repo, tkt, "recheck")
        self._assert_next(repo, tkt, "再確認の途中（指摘一覧の再生成前）", self.RECHECK)
        self._rebuild_reviews(repo, tkt)
        self._assert_next(repo, tkt, "再確認の後", self.RECHECK, self.CLOSE)

        self._phase_status(repo, tkt, "reviewing")
        self._assert_next(repo, tkt, "追加レビューの前（最後の実施記録は再レビュー）", self.REVIEW)
        self._record_run(repo, tkt, "initial", "--next-round")
        self._rebuild_reviews(repo, tkt)
        self._assert_next(repo, tkt, "追加レビューの後", self.REVIEW, self.CLOSE)

    def test_local_update_next_skill_around_closing_review_without_findings(self) -> None:
        self._check_next_skill_without_findings("local-update")

    def test_pr_only_next_skill_around_closing_review_without_findings(self) -> None:
        self._check_next_skill_without_findings("pr-only")

    def _check_next_skill_with_findings(self, policy: str) -> None:
        """選別・修正・再確認（差し戻しと新規指摘を含む）を経て、全件が解消・見送りになるまで。"""
        repo = self._repo(policy)
        tkt, _ = self._start_ticket(repo, policy, "found")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._phase_status(repo, tkt, "reviewing")
        first = self._finding(repo, tkt, "first", "open")
        second = self._finding(repo, tkt, "second", "open")
        self._assert_next(repo, tkt, "指摘の作成後・実施記録の前", self.REVIEW)
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "triaging")
        self._assert_next(repo, tkt, "選別の前", self.TRIAGE)
        self._decide(repo, first, "cancelled")
        self._assert_next(repo, tkt, "選別の途中", self.TRIAGE)
        self._decide(repo, second, "in-progress")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "fixing")
        self._assert_next(repo, tkt, "修正中", self.FIX)

        self._phase_status(repo, tkt, "re-reviewing")
        self._record_run(repo, tkt, "recheck")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "fixing")
        self._assert_next(repo, tkt, "差し戻しの後", self.FIX)
        self._phase_status(repo, tkt, "re-reviewing")
        self._set(repo, second, "status=done")
        # 指摘ファイルだけを見ると未解決 0 件だが、指摘一覧に残っているため、再確認の途中とわかる
        self._assert_next(repo, tkt, "再確認の途中（解消した指摘の更新後・新規指摘の作成前）", self.RECHECK)
        third = self._finding(repo, tkt, "third", "open", "--next-round")
        self._assert_next(repo, tkt, "再確認の途中（新規指摘の作成後）", self.RECHECK)
        self._record_run(repo, tkt, "recheck")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "triaging")
        self._assert_next(repo, tkt, "新規指摘の選別前", self.TRIAGE)
        self._decide(repo, third, "cancelled")
        self._assert_next(repo, tkt, "見送りの記録後・指摘一覧の再生成前", self.TRIAGE)
        self._rebuild_reviews(repo, tkt)
        self._assert_next(repo, tkt, "全件見送りの後", self.TRIAGE, self.CLOSE)

        self.assertEqual(self._review_runs(repo, tkt), [("closing", k) for k in ("初回レビュー", "再レビュー", "再レビュー")])
        self.assertEqual(self._listed_findings(repo, tkt), ["cancelled", "done", "cancelled"])
        self._complete(repo, tkt)

    def test_local_update_next_skill_around_closing_review_with_findings(self) -> None:
        self._check_next_skill_with_findings("local-update")

    def test_pr_only_next_skill_around_closing_review_with_findings(self) -> None:
        self._check_next_skill_with_findings("pr-only")

    # ------------------------------------------------ 中止

    def _record_cancel(self, repo: Path, tkt: dict[str, Any]) -> None:
        self._replace(repo / tkt["path"], "- **状況**：起票完了", "- **状況**：中止（理由：方針の変更）")
        self._set(repo, tkt["path"], "status=cancelled")

    def test_local_update_cancel_started_ticket_does_not_leak_deliverables(self) -> None:
        """aico-ticket-cancel の手順 3：先に作業ブランチへコミットすれば、残さない成果物は統合ブランチに混ざらない。"""
        for method in ("記録のみ取り込む", "統合ブランチ側で直接反映する"):
            with self.subTest(method=method):
                repo = self._repo("local-update")
                tkt, branch = self._start_ticket(repo, "local-update", "started")
                self._write(repo, "src/discarded.txt")
                self._record_cancel(repo, tkt)
                self._commit(repo, "docs: cancel")

                git(repo, "checkout", "develop")
                if method == "記録のみ取り込む":
                    git(repo, "checkout", branch, "--", tkt["path"].rsplit("/", 1)[0])
                else:
                    self._record_cancel(repo, tkt)
                self._ok(repo, "rebuild_indexes.py")
                self._commit(repo, "docs: cancel")
                changed = git(repo, "diff", "--name-only", "HEAD~1", "HEAD").stdout.splitlines()
                self.assertIn(tkt["path"], changed)
                self.assertEqual([p for p in changed if not p.startswith("management/")], [])
                self.assertEqual(self._field(repo / tkt["path"], "status"), "cancelled")
                self._assert_clean_after_merge(repo)

    def _cancel(self, repo: Path, tkt: dict[str, Any], phase: str) -> None:
        """pr-only で、中止を記録する。"""
        self._record_cancel(repo, tkt)
        self._assert_axes(repo, tkt["path"], "cancelled", phase, "working")
        # 統合前はスクリプトが中止のスキルを返すが、aico-ticket-status は統合待ちと案内する
        self.assertEqual(self._next_skill(repo, tkt["id"]), "aico-ticket-cancel")

    def test_pr_only_cancel_started_ticket_on_working_branch(self) -> None:
        """残さない成果物を取り消してリンクも外し、統合の前に変更ファイルを更新すれば、統合される成果物と一致すること。"""
        for kept in ([], ["src/kept.txt"]):
            with self.subTest(kept=kept):
                repo = self._repo("pr-only")
                tkt, branch = self._start_ticket(repo, "pr-only", "started")
                self._set(repo, tkt["path"], "phase=implementation", "phase_status=working")
                for rel in ("src/discarded.txt", *kept):
                    self._write(repo, rel)
                link = "[成果物](../../../src/discarded.txt)"
                self._append(repo / tkt["path"], f"\n- {link}\n")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self._commit(repo, "feat: discarded")

                git(repo, "rm", "-q", "src/discarded.txt")
                self.assertIn("リンク先が存在しません: ../../../src/discarded.txt", self._doctor_errors(repo))
                self._replace(repo / tkt["path"], link, "成果物（`src/discarded.txt`）は残さなかった")
                self._cancel(repo, tkt, "implementation")
                self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
                self.assertEqual(self._changed_files(repo, tkt["path"]), kept)
                base = git(repo, "rev-parse", "develop").stdout.strip()
                self._integrate(repo, "pr-only", branch)
                changed = git(repo, "diff", "--name-only", base, "HEAD").stdout.splitlines()
                self.assertIn(tkt["path"], changed)
                self.assertEqual([p for p in changed if not p.startswith("management/04.tickets/")], kept)
                self._assert_axes(repo, tkt["path"], "cancelled", "implementation", "working")
                self.assertEqual(self._next_skill(repo, tkt["id"]), "none")

    def test_pr_only_cancel_unstarted_ticket_before_and_after_merge(self) -> None:
        repo = self._repo("pr-only")
        with self.subTest(state="unmerged"):
            self._branch(repo, "chore/backlog")
            tkt = self._create_ticket(repo, "unmerged")
            self._commit(repo, "docs: backlog")
            # 別の管理用ブランチには記録がなく、中止できない
            self._branch(repo, "chore/elsewhere")
            msg = self._ng(repo, "update_frontmatter.py", "--file", tkt["path"], "--set", "status=cancelled")
            self.assertIn("対象ファイルが存在しません", msg)
            git(repo, "checkout", "chore/backlog")
            self._cancel(repo, tkt, "drafting")
            self._integrate(repo, "pr-only", "chore/backlog")
            self.assertEqual(self._next_skill(repo, tkt["id"]), "none")

        with self.subTest(state="merged"):
            self._branch(repo, "chore/backlog2")
            tkt = self._create_ticket(repo, "merged")
            self._integrate(repo, "pr-only", "chore/backlog2")
            self._branch(repo, "chore/cancel")
            self._cancel(repo, tkt, "drafting")
            self._integrate(repo, "pr-only", "chore/cancel")
            self._assert_axes(repo, tkt["path"], "cancelled", "drafting", "working")
            self.assertEqual(self._next_skill(repo, tkt["id"]), "none")

        for committed in (True, False):
            with self.subTest(state="discarded", committed=committed):
                before = snapshot_tree(repo)
                self._branch(repo, "feature/discard")
                tkt = self._create_ticket(repo, "discard", "--branch", "feature/discard")
                if committed:
                    self._commit(repo, "docs: discard")
                git(repo, "checkout", "develop")
                git(repo, "branch", "-D", "feature/discard")
                folder = (repo / tkt["path"]).parent
                self.assertIs(folder.exists(), not committed)
                if not committed:  # 未コミットのチケットフォルダは作業ツリーに残るため、合わせて削除する
                    shutil.rmtree(folder)
                self.assertEqual(
                    {k: v[0] for k, v in snapshot_tree(repo).items()}, {k: v[0] for k, v in before.items()}
                )
                self._assert_clean_after_merge(repo)

    def test_pr_only_discard_ticket_created_from_runbook_record(self) -> None:
        """実施記録から引き継いだ起票をコミットせずに破棄すると、実施記録の followups も作業ツリーに残る。"""
        repo = self._repo("pr-only")
        self._branch(repo, "docs/ops")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "実施")
        self._set(repo, run["path"], "status=done")
        self._integrate(repo, "pr-only", "docs/ops")

        self._branch(repo, "feature/discard")
        source = ("--followup-from", f"ops/{run['id']}")
        tkt = self._create_ticket(repo, "discard", "--branch", "feature/discard", *source)
        self.assertEqual(self._refs(repo / run["path"], "followups"), [tkt["id"]])
        git(repo, "checkout", "develop")
        git(repo, "branch", "-D", "feature/discard")
        shutil.rmtree((repo / tkt["path"]).parent)
        self.assertEqual(git(repo, "diff", "--name-only").stdout.splitlines(), [run["path"]])
        self.assertIn(f"followups '{tkt['id']}' が実在する記録ではありません", self._doctor_errors(repo))

        git(repo, "checkout", "--", run["path"])
        self._assert_clean_after_merge(repo)


    # -------------------------------------------- 並行して更新した記録の統合

    def _merge_frontmatter(self, base: str, ours: str, theirs: str) -> str:
        """競合した frontmatter を、aico-ticket-close に書いた直し方のとおり、項目ごとに解消する。

        片方だけが変えた項目は変えた方の値、両方が変えた配列は両方の ID、両方が変えた updated は新しい方を残す。
        """

        def items(text: str) -> dict[str, str]:
            head = text.split("---\n", 2)[1]
            return {m.group(1): m.group(0) for m in re.finditer(r"^(\w+):.*\n(?:  - .*\n)*", head, re.MULTILINE)}

        old, mine, other = items(base), items(ours), items(theirs)
        merged = ""
        for key in old:
            if mine[key] == old[key] or other[key] == mine[key]:
                merged += other[key]
            elif other[key] == old[key]:
                merged += mine[key]
            elif key == "updated":
                merged += max(mine[key], other[key])
            else:
                ids = dict.fromkeys(re.findall(r"[0-9]{8}-[0-9]{6}-[a-z0-9-]+", mine[key] + other[key]))
                self.assertTrue(ids, f"{key} は、両方が変えた配列ではない:\n{mine[key]}{other[key]}")
                merged += f"{key}:\n" + "".join(f"  - {i}\n" for i in ids)
        return f"---\n{merged}---\n"

    def _resolve_record(self, repo: Path, rel: str) -> None:
        """統合や取り込みの途中で競合した記録を、書いた直し方で解消する。"""
        stages = [git(repo, "show", f":{n}:{rel}").stdout for n in (1, 2, 3)]
        body = self._text(repo / rel).split("---\n", 2)[2]
        self.assertNotIn("<<<<<<<", body, rel)
        (repo / rel).write_text(self._merge_frontmatter(*stages) + body, encoding="utf-8", newline="\n")

    def _integrate_with_conflicts(self, repo: Path, branch: str, how: str) -> list[str]:
        """branch を develop へ統合する。競合した記録は書いた直し方で解消し、そのパスを返す。一覧も再生成する。"""
        if how == "rebase":
            git(repo, "checkout", branch)
            proc = run_cmd(["git", "rebase", "develop"], repo)
        else:
            git(repo, "checkout", "develop")
            flags = ("--squash",) if how == "squash" else ("--no-ff", "-m", f"merge: {branch}")
            proc = run_cmd(["git", "merge", *flags, branch], repo)
        conflicted: list[str] = []
        while proc.returncode != 0:
            unmerged = git(repo, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
            self.assertTrue(unmerged, proc.stdout + proc.stderr)
            for rel in unmerged:
                self._resolve_record(repo, rel)
            conflicted += unmerged
            git(repo, "add", "-A")
            if how == "rebase":
                proc = run_cmd(["git", "-c", "core.editor=true", "rebase", "--continue"], repo)
            else:
                break
        if how == "rebase":
            git(repo, "checkout", "develop")
            git(repo, "merge", "--ff-only", branch)
        elif how == "squash" or conflicted:
            git(repo, "commit", "-m", f"merge: {branch}")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: rebuild indexes")
        self._assert_clean_after_merge(repo)
        return conflicted

    def _check_concurrent_reference(self, kind: str, key: str) -> None:
        """作業中のチケットを、統合ブランチで作った記録から参照しても、チケットの記録が競合しないこと。"""
        repo = self._repo("local-update")
        tkt, branch = self._start_ticket(repo, "local-update", "work")
        self._write(repo, "src/work.txt")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._commit(repo, "feat: work")

        git(repo, "checkout", "develop")
        if kind == "adr":
            other = self._ok(repo, "create_adr.py", "--slug", "n", "--title", "n", "--ticket", tkt["id"])
        elif kind == "child":
            other = self._create_ticket(repo, "n", "--parent", tkt["id"])
        else:
            script, field = {
                "parent": ("create_ticket.py", "children"),
                "discussion": ("create_discussion.py", "tickets"),
            }[kind]
            other = self._ok(repo, script, "--slug", "n", "--title", "n")
            self._ok(repo, "update_frontmatter.py", "--file", other["path"], "--add", f"{field}={tkt['id']}")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, f"docs: {kind}")

        git(repo, "checkout", branch)
        self._complete(repo, tkt)
        self._set_updated(repo, "2026-01-02 00:00:00", tkt)
        self._commit(repo, "docs: complete")
        for how in ("merge", "squash", "rebase"):
            with self.subTest(how=how):
                copy = repo.parent / how
                shutil.copytree(repo, copy, symlinks=True)
                self.assertEqual(self._integrate_with_conflicts(copy, branch, how), [])
                self.assertEqual(self._refs(copy / tkt["path"], key), [other["id"]])
                self._assert_axes(copy, tkt["path"], "done", "closing", "done")

    def test_local_update_adr_for_ticket_in_progress_does_not_conflict(self) -> None:
        self._check_concurrent_reference("adr", "adrs")

    def test_local_update_child_of_ticket_in_progress_does_not_conflict(self) -> None:
        self._check_concurrent_reference("child", "children")

    def test_local_update_parent_for_ticket_in_progress_does_not_conflict(self) -> None:
        self._check_concurrent_reference("parent", "parent")

    def test_local_update_discussion_for_ticket_in_progress_does_not_conflict(self) -> None:
        self._check_concurrent_reference("discussion", "discussions")

    def test_local_update_remaining_conflicts_are_resolved_item_by_item(self) -> None:
        """両方のブランチで同じ記録を更新した場合は競合するが、書いた直し方で解消でき、どちらの変更も残ること。"""
        repo = self._repo("local-update")
        disc, disc2 = (self._ok(repo, "create_discussion.py", "--slug", s, "--title", s) for s in ("d", "d2"))
        adr = self._ok(repo, "create_adr.py", "--slug", "a", "--title", "a", "--status", "accepted")
        self._set_updated(repo, "2026-01-01 00:00:00", disc, adr)
        tkt, branch = self._start_ticket(repo, "local-update", "work")
        refs = ("--add", f"discussions={disc['id']}", "--add", f"adrs={adr['id']}")
        self._ok(
            repo, "update_frontmatter.py", "--file", tkt["path"], *refs,
            "--set", "phase=closing", "--set", "phase_status=working",
        )
        self._set_updated(repo, "2026-01-02 00:00:00", tkt, disc, adr)
        self._commit(repo, "docs: references from the working branch")

        git(repo, "checkout", "develop")
        self._set(repo, disc["path"], "status=done")
        new = self._ok(
            repo, "create_adr.py", "--slug", "n", "--title", "n", "--status", "accepted",
            "--ticket", tkt["id"], "--supersedes", adr["id"],
        )
        self._ok(repo, "update_frontmatter.py", "--file", disc2["path"], "--add", f"tickets={tkt['id']}")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: updates on the integration branch")

        git(repo, "checkout", branch)
        self._complete(repo, tkt)
        self._commit(repo, "docs: complete")
        for how in ("merge", "squash", "rebase"):
            with self.subTest(how=how):
                copy = repo.parent / how
                shutil.copytree(repo, copy, symlinks=True)
                conflicted = self._integrate_with_conflicts(copy, branch, how)
                self.assertEqual(set(conflicted), {tkt["path"], disc["path"], adr["path"]})
                self._assert_axes(copy, tkt["path"], "done", "closing", "done")
                self.assertEqual(set(self._refs(copy / tkt["path"], "discussions")), {disc["id"], disc2["id"]})
                self.assertEqual(set(self._refs(copy / tkt["path"], "adrs")), {adr["id"], new["id"]})
                self.assertEqual(self._field(copy / disc["path"], "status"), "done")
                self.assertEqual(self._field(copy / adr["path"], "status"), "deprecated")
                self.assertEqual(self._field(copy / adr["path"], "superseded_by"), new["id"])
                for rel in (disc["path"], adr["path"]):
                    self.assertEqual(self._refs(copy / rel, "tickets"), [tkt["id"]])

    def test_pr_only_conflicts_when_taking_in_integration_branch_are_resolved(self) -> None:
        """PR / MR を出す前の取り込みで、記録と成果物が競合しても、書かれたとおりに解消すると、参照と変更ファイルが正しくなること。"""
        repo = self._repo("pr-only")
        self._branch(repo, "docs/ops")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "実施")
        self._set(repo, run["path"], "status=done")
        self._write(repo, "src/shared.txt", "base\n")
        self._integrate(repo, "pr-only", "docs/ops")

        tickets = {}
        for day, slug in enumerate(("theirs", "mine"), 1):
            tkt, branch = self._start_ticket(repo, "pr-only", slug, "--followup-from", f"ops/{run['id']}")
            self._set_updated(repo, f"2026-01-0{day} 00:00:00", run)
            self._write(repo, "src/shared.txt", f"{slug}\n")
            self._write(repo, f"src/{slug}.txt")
            self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
            self._complete(repo, tkt)
            self._commit(repo, f"feat: {slug}")
            tickets[slug] = tkt
        self._merge(repo, "feature/theirs")

        git(repo, "checkout", "feature/mine")
        self.assertNotEqual(run_cmd(["git", "merge", "--no-edit", "develop"], repo).returncode, 0)
        unmerged = git(repo, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
        self.assertEqual(set(unmerged), {run["path"], "src/shared.txt"})
        self._resolve_record(repo, run["path"])
        self._write(repo, "src/shared.txt", "theirs\n")  # 統合ブランチ側の内容を残す
        self._assert_doctor_strict(repo)
        git(repo, "add", "-A")

        # 取り込みをコミットする前に変更ファイルを更新すると、別の作業のファイルが載る
        mine = tickets["mine"]
        early = repo.parent / "early"
        shutil.copytree(repo, early, symlinks=True)
        self._ok(early, "update_changed_files.py", "--ticket", mine["id"])
        self.assertEqual(self._changed_files(early, mine["path"]), ["src/mine.txt", "src/shared.txt", "src/theirs.txt"])

        git(repo, "commit", "--no-edit")
        self.assertEqual(set(self._refs(repo / run["path"], "followups")), {t["id"] for t in tickets.values()})
        self.assertEqual(self._field(repo / run["path"], "updated"), "2026-01-02 00:00:00")
        self.assertEqual(self._changed_files(repo, mine["path"]), ["src/mine.txt", "src/shared.txt"])
        self._assert_doctor_strict(repo)  # 差分と食い違っていても、診断ではわからない
        self._ok(repo, "update_changed_files.py", "--ticket", mine["id"])
        self.assertEqual(self._changed_files(repo, mine["path"]), ["src/mine.txt"])
        self._integrate(repo, "pr-only", "feature/mine")

    def test_local_update_links_to_records_made_on_integration_branch(self) -> None:
        """作業中に統合ブランチで作った ADR と子へのリンクは、書いた手順で統合ブランチを取り込むと、切れなくなること。"""
        repo = self._repo("local-update")
        tkt, branch = self._start_ticket(repo, "local-update", "work")
        self._write(repo, "src/work.txt")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._commit(repo, "feat: work")

        git(repo, "checkout", "develop")
        adr = self._ok(repo, "create_adr.py", "--slug", "a", "--title", "a", "--ticket", tkt["id"])
        child = self._create_ticket(repo, "child", "--parent", tkt["id"])
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: adr and child")

        git(repo, "checkout", branch)
        links = f"[ADR](../../03.adr/{adr['id']}.md)、[子](../{child['id']}/index.md)"
        self._replace(
            repo / tkt["path"], "- **関連記録への導線確認**：未確認\n", f"- **関連記録への導線確認**：{links}\n"
        )
        broken = self._doctor_errors(repo)
        for record in (adr, child):
            self.assertIn(record["id"], broken)

        self._commit(repo, "docs: progress")
        git(repo, "merge", "--no-ff", "develop", "-m", "merge: develop")
        self._assert_doctor_strict(repo)
        self.assertIn(links, self._text(repo / tkt["path"]))
        self._complete(repo, tkt)
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/work.txt"])
        self._commit(repo, "docs: complete")
        for how in ("merge", "squash", "rebase"):
            with self.subTest(how=how):
                copy = repo.parent / how
                shutil.copytree(repo, copy, symlinks=True)
                self.assertEqual(self._integrate_with_conflicts(copy, branch, how), [])
                self.assertEqual(self._refs(copy / tkt["path"], "adrs"), [adr["id"]])
                self.assertEqual(self._refs(copy / tkt["path"], "children"), [child["id"]])

    # ------------------------------------------------ 21 件の手順補完の模擬リポジトリ検証（AC 3）

    def test_local_update_rebuild_indexes_after_pr_merge(self) -> None:
        """#1: local-update で PR 統合後に最新化せず rebuild_indexes.py すると一覧不変、pull 後の再生成・push で最新化すること。"""
        repo = self._repo("local-update")
        other = self._share(repo)
        tkt, branch = self._start_ticket(repo, "local-update", "pr-close")
        git(repo, "push", "origin", "develop")
        self._write(repo, "src/feat.txt")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._complete(repo, tkt)
        self._commit(repo, "feat: pr-close")

        git(repo, "push", "-u", "origin", branch)
        git(other, "pull", "--ff-only")
        git(other, "merge", "--no-ff", f"origin/{branch}", "-m", f"merge: {branch}")
        git(other, "push", "origin", "develop")

        git(repo, "checkout", "develop")
        stale_tickets_index = self._text(repo / "management/04.tickets/index.md")
        self._ok(repo, "rebuild_indexes.py")
        self.assertEqual(self._text(repo / "management/04.tickets/index.md"), stale_tickets_index)

        git(repo, "pull", "--ff-only")
        self._ok(repo, "rebuild_indexes.py")
        updated_tickets_index = self._text(repo / "management/04.tickets/index.md")
        self.assertNotEqual(updated_tickets_index, stale_tickets_index)
        self.assertIn(f"| [{tkt['id']}]", updated_tickets_index)
        self.assertRegex(updated_tickets_index, rf"\| \[{re.escape(tkt['id'])}\].*\| done \|")
        self._commit(repo, "docs: rebuild indexes")
        git(repo, "push", "origin", "develop")
        self._assert_clean_after_merge(repo)
        self.assertEqual(git(repo, "log", "--oneline", "origin/develop..develop").stdout, "")

    def test_close_partially_handing_over_to_existing_ticket(self) -> None:
        """#2: 途中で区切って閉じるとき、既起票チケットへ引き継ぐ場合は新規起票せず本チケット側リンクのみで完了できること。"""
        for policy in ("local-update", "pr-only"):
            with self.subTest(policy=policy):
                repo = self._repo(policy)
                if policy == "pr-only":
                    self._branch(repo, "chore/existing")
                    existing = self._create_ticket(repo, "existing")
                    self._integrate(repo, "pr-only", "chore/existing")
                else:
                    existing = self._create_ticket(repo, "existing")
                    self._ok(repo, "rebuild_indexes.py")
                    self._commit(repo, "docs: existing")
                existing_before = self._text(repo / existing["path"])

                tkt, branch = self._start_ticket(repo, policy, "partial")
                self._set(repo, tkt["path"], "phase=implementation", "phase_status=working")
                self._write(repo, "src/part1.txt")
                self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
                self._hand_over_ac(repo, tkt, existing)
                self.assertEqual(self._text(repo / existing["path"]), existing_before)
                self._complete(repo, tkt)
                self._assert_doctor_strict(repo)
                self._integrate(repo, policy, branch)
                self._assert_handed_over(repo, tkt, existing)
                self.assertEqual(self._text(repo / existing["path"]), existing_before)

    def test_local_update_reopen_completed_ticket_before_pr_merge(self) -> None:
        """#3: local-update 完了確定後の PR 統合前修正で --force で戻して再確認・再確定し、統合後に一覧再生成できること。"""
        repo = self._repo("local-update")
        other = self._share(repo)
        tkt, branch = self._start_ticket(repo, "local-update", "reopen-lu")
        git(repo, "push", "origin", "develop")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._write(repo, "src/a.txt")
        self._complete(repo, tkt)
        self._commit(repo, "feat: initial done")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-close")

        reopen = (
            "update_frontmatter.py", "--file", tkt["path"],
            "--set", "status=in-progress", "--set", "phase=closing", "--set", "phase_status=working",
        )
        self.assertIn("--force", self._ng(repo, *reopen))
        self._ok(repo, *reopen, "--force")
        self._assert_axes(repo, tkt["path"], "in-progress", "closing", "working")
        self.assertEqual(self._next_skill_for_current(repo, tkt), "aico-ticket-close")

        finding = self._finding(repo, tkt, "pr-fix", "in-progress")
        self._record_run(repo, tkt, "initial")
        self._rebuild_reviews(repo, tkt)
        self._phase_status(repo, tkt, "fixing")
        self._write(repo, "src/b.txt")
        self._phase_status(repo, tkt, "re-reviewing")
        self._set(repo, finding, "status=done")
        self._record_run(repo, tkt, "recheck")
        self._rebuild_reviews(repo, tkt)
        self._assert_next(repo, tkt, "再確認後", self.RECHECK, self.CLOSE)

        self._complete(repo, tkt)
        self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/a.txt", "src/b.txt"])
        self._commit(repo, "fix: pr review")
        self._integrate_by_pull_request(repo, other, branch, "merge")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: rebuild indexes")
        git(repo, "push", "origin", "develop")
        self._assert_clean_after_merge(repo)
        self.assertEqual(self._status(repo, "--ticket", tkt["id"])["recommended_next_skill"], "none")

    def test_local_update_discard_uncommitted_ticket_vs_cancel_committed(self) -> None:
        """#4: local-update で未コミット起票は関連書き戻しを含め破棄でき、コミット済み起票は cancelled を残すこと。"""
        repo = self._repo("local-update")
        parent = self._create_ticket(repo, "parent")
        disc = self._ok(repo, "create_discussion.py", "--slug", "d", "--title", "d")
        adr = self._ok(repo, "create_adr.py", "--slug", "a", "--title", "a", "--status", "accepted")
        self._ok(repo, "create_runbook.py", "--slug", "ops", "--title", "手順")
        run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops", "--slug", "run", "--title", "実施")
        self._set(repo, run["path"], "status=done")
        self._set_updated(repo, "2026-01-01 00:00:00", disc, adr)
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: baseline")
        baseline = snapshot_tree(repo)
        disc_updated_before = self._field(repo / disc["path"], "updated")

        with self.subTest(case="uncommitted_clean"):
            tkt = self._create_ticket(
                repo, "discard-clean",
                "--parent", parent["id"], "--discussion", disc["id"],
                "--adr", adr["id"], "--followup-from", f"ops/{run['id']}",
            )
            self._ok(repo, "rebuild_indexes.py")
            self.assertEqual(self._refs(repo / parent["path"], "children"), [tkt["id"]])
            self.assertEqual(self._refs(repo / disc["path"], "tickets"), [tkt["id"]])
            self.assertEqual(self._refs(repo / adr["path"], "tickets"), [tkt["id"]])
            self.assertEqual(self._refs(repo / run["path"], "followups"), [tkt["id"]])
            self.assertNotEqual(self._field(repo / disc["path"], "updated"), disc_updated_before)

            shutil.rmtree((repo / tkt["path"]).parent)
            changed = set(git(repo, "diff", "--name-only").stdout.splitlines())
            self.assertLessEqual({parent["path"], disc["path"], adr["path"], run["path"]}, changed)
            git(repo, "checkout", "--", ".")
            self.assertEqual(
                {k: v[0] for k, v in snapshot_tree(repo).items()},
                {k: v[0] for k, v in baseline.items()},
            )
            self._assert_clean_after_merge(repo)

        with self.subTest(case="uncommitted_mixed_with_other_changes"):
            self._append(repo / "README.md", "unrelated edit\n")
            self._append(repo / disc["path"], "\n- 議論中メモ\n")
            tkt2 = self._create_ticket(
                repo, "discard-mixed",
                "--parent", parent["id"], "--discussion", disc["id"],
                "--adr", adr["id"], "--followup-from", f"ops/{run['id']}",
            )
            shutil.rmtree((repo / tkt2["path"]).parent)
            changed = set(git(repo, "diff", "--name-only").stdout.splitlines())
            self.assertIn("README.md", changed)
            git(repo, "checkout", "--", parent["path"], adr["path"], run["path"])
            self._replace(repo / disc["path"], f"tickets:\n  - {tkt2['id']}\n", "tickets: []\n")
            self._set_updated(repo, disc_updated_before, disc)
            self._ok(repo, "rebuild_indexes.py")
            self._assert_doctor_strict(repo)
            self.assertIn("unrelated edit", self._text(repo / "README.md"))
            self.assertIn("- 議論中メモ", self._text(repo / disc["path"]))
            self.assertEqual(self._refs(repo / disc["path"], "tickets"), [])
            git(repo, "checkout", "--", ".")
            self._assert_clean_after_merge(repo)

        with self.subTest(case="committed_must_cancel"):
            tkt3 = self._create_ticket(repo, "committed")
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: committed ticket")
            self._record_cancel(repo, tkt3)
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: cancel committed ticket")
            self._assert_axes(repo, tkt3["path"], "cancelled", "drafting", "working")
            self._assert_clean_after_merge(repo)

    def test_cancel_restore_deliverables_at_merge_base_and_checkout_records_only(self) -> None:
        """#5: pr-only で merge-base 分岐点復元（既存・新規・リネーム）と AC/plan [ ] 維持、local-update で記録のみ取り込みができること。"""
        with self.subTest(policy="pr-only"):
            repo = self._repo("pr-only")
            self._branch(repo, "chore/files")
            self._write(repo, "src/existing.txt", "v1\n")
            self._write(repo, "src/to_rename.txt", "orig\n")
            self._integrate(repo, "pr-only", "chore/files")

            tkt, branch = self._start_ticket(repo, "pr-only", "restore5")
            plan_path = (repo / tkt["path"]).parent / "plan.md"
            self._append(plan_path, "\n- [ ] 作業ステップ1\n")
            self._write(repo, "src/existing.txt", "branch-edit\n")
            self._write(repo, "src/new.txt", "new\n")
            git(repo, "mv", "src/to_rename.txt", "src/renamed.txt")
            self._commit(repo, "feat: changes to discard")

            self._branch(repo, "feature/other")
            self._write(repo, "src/existing.txt", "develop-newer\n")
            self._integrate(repo, "pr-only", "feature/other")

            git(repo, "checkout", branch)
            base_commit = git(repo, "merge-base", "develop", "HEAD").stdout.strip()
            git(repo, "checkout", base_commit, "--", "src/existing.txt")
            git(repo, "rm", "-q", "src/new.txt")
            git(repo, "checkout", base_commit, "--", "src/to_rename.txt")
            git(repo, "rm", "-q", "src/renamed.txt")
            self.assertEqual(self._text(repo / "src/existing.txt"), "v1\n")

            self._cancel(repo, tkt, "planning")
            self.assertNotIn("- [x]", self._section(repo / tkt["path"], "AC（受け入れ条件）"))
            self.assertIn("- [ ] 作業ステップ1", self._text(plan_path))
            self.assertNotIn("- [x]", self._text(plan_path))
            self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
            self.assertEqual(self._changed_files(repo, tkt["path"]), [])
            self._commit(repo, "docs: cancel and restore")

            git(repo, "merge", "--no-edit", "develop")
            self._assert_doctor_strict(repo)
            self._integrate(repo, "pr-only", branch)
            self.assertEqual(self._text(repo / "src/existing.txt"), "develop-newer\n")
            self.assertEqual(self._text(repo / "src/to_rename.txt"), "orig\n")
            self.assertFalse((repo / "src/new.txt").exists())
            self.assertFalse((repo / "src/renamed.txt").exists())
            self._assert_axes(repo, tkt["path"], "cancelled", "planning", "working")

        with self.subTest(policy="local-update"):
            repo = self._repo("local-update")
            tkt, branch = self._start_ticket(repo, "local-update", "cancel-lu5")
            plan_path = (repo / tkt["path"]).parent / "plan.md"
            self._append(plan_path, "\n- [ ] 作業ステップ1\n")
            self._write(repo, "src/discarded.txt")
            self._record_cancel(repo, tkt)
            self._commit(repo, "docs: cancel on branch")

            git(repo, "checkout", "develop")
            git(repo, "checkout", branch, "--", Path(tkt["path"]).parent.as_posix())
            self._commit(repo, "docs: checkout cancel record only")
            self.assertFalse((repo / "src/discarded.txt").exists())
            self._assert_axes(repo, tkt["path"], "cancelled", "planning", "working")
            self.assertNotIn("- [x]", self._text(repo / tkt["path"]))
            self.assertNotIn("- [x]", self._text(plan_path))
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: rebuild indexes")
            self._assert_clean_after_merge(repo)

    def test_local_update_cancel_changed_files_after_records_only_import(self) -> None:
        """#6: 記録のみ取り込み後の update_changed_files 消去、一部成果物残置との対比、--committed-only 抑止を検証する。"""
        with self.subTest(case="records_only_and_committed_only"):
            repo = self._repo("local-update")
            tkt, branch = self._start_ticket(repo, "local-update", "rec-only")
            self._write(repo, "src/discarded.txt")
            self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
            self._record_cancel(repo, tkt)
            self._commit(repo, "docs: cancel")

            git(repo, "checkout", "develop")
            git(repo, "checkout", branch, "--", Path(tkt["path"]).parent.as_posix())
            self._commit(repo, "docs: import cancel record")
            self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/discarded.txt"])

            # 未コミット変更が作業ツリーにある場合、--committed-only なしでは混入し、ありなら混入しない
            self._write(repo, "src/unrelated_uncommitted.txt")
            dirty = repo.parent / "dirty_without_flag"
            shutil.copytree(repo, dirty, symlinks=True)
            self._ok(dirty, "update_changed_files.py", "--ticket", tkt["id"])
            self.assertEqual(self._changed_files(dirty, tkt["path"]), ["src/unrelated_uncommitted.txt"])

            warn_res = self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"], "--committed-only")
            self.assertEqual(warn_res["status"], "warn")
            self.assertTrue(warn_res["warnings"])
            self.assertEqual(self._changed_files(repo, tkt["path"]), [])
            (repo / "src/unrelated_uncommitted.txt").unlink()
            self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
            self.assertEqual(self._changed_files(repo, tkt["path"]), [])
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: update changed files and rebuild indexes")
            self._assert_clean_after_merge(repo)

        with self.subTest(case="keep_partial_on_working_branch"):
            repo = self._repo("local-update")
            tkt, branch = self._start_ticket(repo, "local-update", "partial-keep")
            self._write(repo, "src/kept.txt")
            self._write(repo, "src/discarded.txt")
            self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
            self._commit(repo, "feat: both")

            git(repo, "rm", "-q", "src/discarded.txt")
            self._record_cancel(repo, tkt)
            self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
            self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/kept.txt"])
            self._commit(repo, "docs: cancel keeping kept")
            self._integrate(repo, "local-update", branch)
            self.assertEqual(self._changed_files(repo, tkt["path"]), ["src/kept.txt"])
            self.assertTrue((repo / "src/kept.txt").is_file())
            self.assertFalse((repo / "src/discarded.txt").exists())

    def test_pr_only_discuss_recreates_admin_branch_when_merged(self) -> None:
        """#7: pr-only で統合済み管理用ブランチを使い回さず、最新統合ブランチから新規作成して議事録を作成できること。"""
        repo = self._repo("pr-only")
        other = self._share(repo)
        self._branch(repo, "docs/topic1")
        disc1 = self._ok(repo, "create_discussion.py", "--slug", "topic1", "--title", "議題1", "--status", "in-progress")
        self._set(repo, disc1["path"], "status=done")
        self._commit(repo, "docs: topic1")
        self._integrate_by_pull_request(repo, other, "docs/topic1", "squash")
        self._integrate_other_work(repo, other)

        # 統合済みブランチ docs/topic1 の記録は統合ブランチにすでに存在し、docs/topic1 自体には最新変更がない
        self.assertTrue((repo / disc1["path"]).is_file())
        git(repo, "pull", "--ff-only")
        self._branch(repo, "docs/topic2")
        self.assertTrue((repo / "src/other.txt").is_file())
        disc2 = self._ok(repo, "create_discussion.py", "--slug", "topic2", "--title", "議題2", "--status", "in-progress")
        self._set(repo, disc2["path"], "status=done")
        self._assert_doctor_strict(repo)
        self._commit(repo, "docs: topic2")
        self._integrate_by_pull_request(repo, other, "docs/topic2", "merge")
        self._assert_clean_after_merge(repo)

    def test_pr_only_discuss_links_merged_ticket_and_adr_on_disc_side(self) -> None:
        """#8: pr-only で統合済みチケット・ADR を変更せず、議事録側へ ID と本文リンクを記録して doctor --strict が通ること。"""
        repo = self._repo("pr-only")
        self._branch(repo, "chore/adr")
        adr = self._ok(repo, "create_adr.py", "--slug", "dec8", "--title", "決定8", "--status", "accepted")
        self._integrate(repo, "pr-only", "chore/adr")
        tkt, branch = self._start_ticket(repo, "pr-only", "tkt8")
        self._write(repo, "src/tkt8.txt")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._complete(repo, tkt)
        self._integrate(repo, "pr-only", branch)

        tkt_before = self._text(repo / tkt["path"])
        adr_before = self._text(repo / adr["path"])

        self._branch(repo, "docs/retro")
        disc = self._ok(repo, "create_discussion.py", "--slug", "retro", "--title", "振り返り", "--status", "in-progress")
        self._ok(
            repo, "update_frontmatter.py", "--file", disc["path"],
            "--add", f"tickets={tkt['id']}", "--add", f"adrs={adr['id']}",
        )
        self._append(
            repo / disc["path"],
            f"\n- チケット：[{tkt['id']}](../04.tickets/{tkt['id']}/index.md)\n"
            f"- ADR：[{adr['id']}](../03.adr/{adr['id']}.md)\n",
        )
        self._set(repo, disc["path"], "status=done")
        self.assertEqual(self._text(repo / tkt["path"]), tkt_before)
        self.assertEqual(self._text(repo / adr["path"]), adr_before)
        self._assert_doctor_strict(repo)
        self._integrate(repo, "pr-only", "docs/retro")
        self.assertEqual(self._refs(repo / disc["path"], "tickets"), [tkt["id"]])
        self.assertEqual(self._refs(repo / disc["path"], "adrs"), [adr["id"]])
        self.assertEqual(self._text(repo / tkt["path"]), tkt_before)
        self.assertEqual(self._text(repo / adr["path"]), adr_before)

    def test_pr_only_move_accepted_superseding_adr_to_admin_branch(self) -> None:
        """#11: 作業ブランチで accepted --supersedes 済みの ADR を 5 段階手順で管理用ブランチへ移して先行統合できること。"""
        repo = self._repo("pr-only")
        other = self._share(repo)
        self._branch(repo, "chore/old-adr")
        old_adr = self._ok(repo, "create_adr.py", "--slug", "old11", "--title", "旧決定", "--status", "accepted")
        self._commit(repo, "docs: old adr")
        self._integrate_by_pull_request(repo, other, "chore/old-adr", "merge")

        tkt, branch = self._start_ticket(repo, "pr-only", "work11")
        note = self._ok(repo, "create_ticket_note.py", "--ticket", tkt["id"], "--slug", "design", "--title", "設計メモ")
        adr = self._ok(repo, "create_adr.py", "--slug", "new11", "--title", "新決定", "--ticket", tkt["id"])
        self._ok(
            repo, "update_frontmatter.py", "--file", adr["path"],
            "--set", "status=accepted", "--supersedes", old_adr["id"],
        )
        self.assertEqual(self._field(repo / old_adr["path"], "status"), "deprecated")
        self.assertEqual(self._field(repo / old_adr["path"], "superseded_by"), adr["id"])

        unmerged_links = (
            f"\n- チケット：[{tkt['id']}](../04.tickets/{tkt['id']}/index.md)\n"
            f"- メモ：[{note['id']}](../04.tickets/{tkt['id']}/notes/{Path(note['path']).name})\n"
        )
        self._append(repo / adr["path"], unmerged_links)
        plan_path = (repo / tkt["path"]).parent / "plan.md"
        to_adr_from_ticket = f"[{adr['id']}](../../03.adr/{adr['id']}.md)"
        to_adr_from_note = f"[{adr['id']}](../../../03.adr/{adr['id']}.md)"
        self._append(repo / tkt["path"], f"\n- ADR：{to_adr_from_ticket}\n")
        self._append(plan_path, f"\n- ADR参照：{to_adr_from_ticket}\n")
        self._append(repo / note["path"], f"\n- ADR：{to_adr_from_note}\n")

        # 手順 ①: plan.md へ後追いステップを追記して一時コミット
        followup_step = "- [ ] ADR（新決定）の統合後に、`aico-create-adr` に従って、統合ブランチを取り込み、リンクを記録する"
        self._append(plan_path, f"\n{followup_step}\n")
        self._commit(repo, "wip: temp commit before moving adr")

        # 手順 ②: 管理用ブランチへ git checkout で配置
        self._branch(repo, "docs/adr-ahead")
        git(repo, "checkout", branch, "--", adr["path"])

        # 手順 ③: 未マージ参照の除去と --supersedes やり直し → doctor --strict → PR 統合
        self._ok(repo, "update_frontmatter.py", "--file", adr["path"], "--remove", f"tickets={tkt['id']}")
        self._replace(repo / adr["path"], unmerged_links, "\n")
        self._ok(
            repo, "update_frontmatter.py", "--file", adr["path"],
            "--set", "status=accepted", "--supersedes", old_adr["id"],
        )
        self._assert_doctor_strict(repo)
        self._commit(repo, "docs: adr ahead")
        self._integrate_by_pull_request(repo, other, "docs/adr-ahead", "squash")

        # 手順 ④: 作業ブランチ側で ADR 削除・旧 ADR 戻し・未統合 ADR 参照除去 → コミット
        git(repo, "checkout", branch)
        git(repo, "rm", "-q", adr["path"])
        base_commit = git(repo, "merge-base", "develop", "HEAD").stdout.strip()
        git(repo, "checkout", base_commit, "--", old_adr["path"])
        self._replace(repo / tkt["path"], f"\n- ADR：{to_adr_from_ticket}\n", "\n")
        self._replace(plan_path, f"\n- ADR参照：{to_adr_from_ticket}\n", "\n")
        self._replace(repo / note["path"], f"\n- ADR：{to_adr_from_note}\n", "\n")
        self._assert_doctor_strict(repo)
        self._commit(repo, "chore: remove unmerged adr before merge")

        # 手順 ⑤: 最新統合ブランチ取り込み・adrs と本文リンク記録・ステップ [x] 化
        git(repo, "merge", "--no-edit", "develop")
        self.assertTrue((repo / adr["path"]).is_file())
        self.assertEqual(self._field(repo / old_adr["path"], "status"), "deprecated")
        self.assertEqual(self._field(repo / old_adr["path"], "superseded_by"), adr["id"])
        self._ok(repo, "update_frontmatter.py", "--file", tkt["path"], "--add", f"adrs={adr['id']}")
        self._append(repo / tkt["path"], f"\n- ADR：{to_adr_from_ticket}\n")
        self._replace(plan_path, followup_step, followup_step.replace("- [ ]", "- [x]", 1))
        self._write(repo, "src/work11.txt")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._complete(repo, tkt)
        self._commit(repo, "feat: complete with ahead adr")
        self._integrate_by_pull_request(repo, other, branch, "squash")
        self.assertEqual(self._refs(repo / tkt["path"], "adrs"), [adr["id"]])
        self._assert_clean_after_merge(repo)

    def test_three_dot_diff_excludes_other_changes_on_integration_branch(self) -> None:
        """#12: 統合ブランチへ別変更が進んでも git diff <統合ブランチ>...HEAD が分岐後の自作業のみ抽出すること。"""
        repo = self._repo("local-update")
        tkt, branch = self._start_ticket(repo, "local-update", "mine12")
        self._write(repo, "src/mine.txt", "mine content\n")
        self._commit(repo, "feat: mine")

        git(repo, "checkout", "develop")
        other = self._create_ticket(repo, "other12")
        self._write(repo, "src/other.txt", "other content\n")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "feat: other on develop")

        git(repo, "checkout", branch)
        two_dot = git(repo, "diff", "--name-only", "develop", "HEAD").stdout.splitlines()
        three_dot = git(repo, "diff", "--name-only", "develop...HEAD").stdout.splitlines()
        self.assertIn("src/other.txt", two_dot)
        self.assertNotIn("src/other.txt", three_dot)
        self.assertIn("src/mine.txt", three_dot)
        self.assertNotIn(other["path"], three_dot)
        self.assertIn(tkt["path"], three_dot)

    def test_branch_cleanup_after_merge_squash_and_rebase(self) -> None:
        """#13: merge では git branch -d が成功し、squash / rebase では -d 拒否後に統合確認のうえ -D で削除できること。"""
        for how in ("merge", "squash", "rebase"):
            with self.subTest(how=how):
                repo = self._repo("pr-only")
                other = self._share(repo)
                tkt, branch = self._start_ticket(repo, "pr-only", f"clean-{how}")
                self._write(repo, f"src/{how}.txt")
                self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
                self._complete(repo, tkt)
                self._commit(repo, f"feat: {how}")
                self._integrate_by_pull_request(repo, other, branch, how, track=False)

                proc_d = run_cmd(["git", "branch", "-d", branch], repo)
                if how == "merge":
                    self.assertEqual(proc_d.returncode, 0, proc_d.stderr)
                else:
                    self.assertNotEqual(proc_d.returncode, 0)
                    self.assertEqual(self._field(repo / tkt["path"], "status"), "done")
                    self.assertTrue((repo / f"src/{how}.txt").is_file())
                    git(repo, "branch", "-D", branch)
                self.assertNotIn(branch, git(repo, "branch", "--format=%(refname:short)").stdout.splitlines())
                self._assert_clean_after_merge(repo)

    def test_archive_commits_and_integrates_under_both_policies(self) -> None:
        """#14: アーカイブ後のコミット・push（local-update）および最新統合ブランチ取り込み・doctor --strict・PR 統合（pr-only）。"""
        with self.subTest(policy="local-update"):
            repo = self._repo("local-update")
            other = self._share(repo)
            disc = self._ok(repo, "create_discussion.py", "--slug", "arc14", "--title", "arc14")
            self._set(repo, disc["path"], "status=done")
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: disc")
            git(repo, "push", "origin", "develop")

            moved = self._ok(repo, "archive_record.py", "--target", disc["id"])["path"]
            self.assertNotEqual(git(repo, "status", "--porcelain").stdout, "")
            self._assert_doctor_strict(repo)
            self._commit(repo, "docs: archive")
            git(repo, "push", "origin", "develop")
            git(other, "pull", "--ff-only")
            self.assertTrue((other / moved).is_file())
            self._assert_clean_after_merge(repo)

        with self.subTest(policy="pr-only"):
            repo = self._repo("pr-only")
            other = self._share(repo)
            self._branch(repo, "chore/disc14")
            disc = self._ok(repo, "create_discussion.py", "--slug", "arc14p", "--title", "arc14p")
            self._set(repo, disc["path"], "status=done")
            self._commit(repo, "docs: disc")
            self._integrate_by_pull_request(repo, other, "chore/disc14", "merge")

            self._branch(repo, "chore/archive14")
            moved = self._ok(repo, "archive_record.py", "--target", disc["id"])["path"]
            self._commit(repo, "docs: archive")
            self._integrate_other_work(repo, other)
            git(repo, "fetch", "origin", "develop:develop")
            git(repo, "merge", "--no-edit", "develop")
            self._assert_doctor_strict(repo)
            self._integrate_by_pull_request(repo, other, "chore/archive14", "squash")
            self.assertTrue((repo / moved).is_file())
            self.assertFalse((repo / disc["path"]).exists())
            self._assert_clean_after_merge(repo)

    def test_local_update_discuss_update_frontmatter_writeback_and_conflict(self) -> None:
        """#15: local-update で議事録への --add が相手へ書き戻され（チケット updated 不変・ADR 更新）、競合時も解消できること。"""
        repo = self._repo("local-update")
        disc = self._ok(repo, "create_discussion.py", "--slug", "d15", "--title", "d15")
        disc2 = self._ok(repo, "create_discussion.py", "--slug", "d15b", "--title", "d15b")
        adr = self._ok(repo, "create_adr.py", "--slug", "a15", "--title", "a15", "--status", "accepted")
        self._set(repo, disc["path"], "status=done")
        self._set(repo, disc2["path"], "status=done")
        self._set_updated(repo, "2026-01-01 00:00:00", disc, disc2, adr)
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: base")

        tkt, branch = self._start_ticket(repo, "local-update", "work15")
        self._ok(repo, "update_frontmatter.py", "--file", tkt["path"], "--add", f"discussions={disc2['id']}")
        self._write(repo, "src/w15.txt")
        self._set(repo, tkt["path"], "phase=closing", "phase_status=working")
        self._complete(repo, tkt)
        self._set_updated(repo, "2026-01-02 00:00:00", tkt)
        self._commit(repo, "feat: complete with disc2")

        git(repo, "checkout", "develop")
        tkt_updated_before = self._field(repo / tkt["path"], "updated")
        adr_updated_before = self._field(repo / adr["path"], "updated")
        self._ok(
            repo, "update_frontmatter.py", "--file", disc["path"],
            "--add", f"tickets={tkt['id']}", "--add", f"adrs={adr['id']}",
        )
        self.assertEqual(self._refs(repo / tkt["path"], "discussions"), [disc["id"]])
        self.assertEqual(self._field(repo / tkt["path"], "updated"), tkt_updated_before)
        self.assertEqual(self._refs(repo / adr["path"], "discussions"), [disc["id"]])
        self.assertNotEqual(self._field(repo / adr["path"], "updated"), adr_updated_before)
        self._append(
            repo / disc["path"],
            f"\n- チケット：[{tkt['id']}](../04.tickets/{tkt['id']}/index.md)\n"
            f"- ADR：[{adr['id']}](../03.adr/{adr['id']}.md)\n",
        )
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: link disc to tkt and adr")

        conflicted = self._integrate_with_conflicts(repo, branch, "merge")
        self.assertEqual(conflicted, [tkt["path"]])
        self.assertEqual(set(self._refs(repo / tkt["path"], "discussions")), {disc["id"], disc2["id"]})
        self._assert_axes(repo, tkt["path"], "done", "closing", "done")

    def test_local_update_unpushed_integration_branch_detects_remote_commits(self) -> None:
        """#16: 未 push コミットあり統合ブランチで git fetch origin main:main 失敗後、git log main..origin/main で正確に判定できること。"""
        for has_remote_only in (False, True):
            with self.subTest(has_remote_only=has_remote_only):
                repo = self._repo("local-update")
                other = self._share(repo)
                _, branch = self._start_ticket(repo, "local-update", "feat16")
                git(repo, "checkout", "develop")
                self._write(repo, "src/local_unpushed.txt")
                self._commit(repo, "feat: local unpushed")
                if has_remote_only:
                    git(other, "pull", "--ff-only")
                    self._write(other, "src/remote_only.txt")
                    self._commit(other, "feat: remote only")
                    git(other, "push", "origin", "develop")

                git(repo, "checkout", branch)
                proc = run_cmd(["git", "fetch", "origin", "develop:develop"], repo)
                self.assertNotEqual(proc.returncode, 0)
                remote_only = git(repo, "log", "--format=%s", "develop..origin/develop").stdout.splitlines()
                self.assertEqual(remote_only, ["feat: remote only"] if has_remote_only else [])

    def test_archive_moves_leftover_subfolders_after_other_branch_merge(self) -> None:
        """#17: 別ブランチが追加した下位フォルダがアーカイブ後に残存しても、手動移設・../ 補正・元フォルダ削除で doctor --strict が通ること。"""
        with self.subTest(kind="ticket"):
            repo = self._repo("local-update")
            disc = self._ok(repo, "create_discussion.py", "--slug", "d17", "--title", "d17")
            self._set(repo, disc["path"], "status=done")
            tkt = self._create_ticket(repo, "tkt17")
            self._finish_ticket(repo, tkt["path"])
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: done ticket")

            self._branch(repo, "feature/extra17")
            old_dir = (repo / tkt["path"]).parent
            self._write(repo, f"{old_dir.relative_to(repo).as_posix()}/artifacts/report.txt", "artifact\n")
            note = self._ok(repo, "create_ticket_note.py", "--ticket", tkt["id"], "--slug", "extra", "--title", "補足")
            to_disc = f"../../../02.discussions/{disc['id']}.md"
            to_self = "../index.md"
            self._append(repo / note["path"], f"\n- 議事録：[{disc['id']}]({to_disc})\n- チケット本体：[index]({to_self})\n")
            self._commit(repo, "feat: leftover artifacts and note")

            git(repo, "checkout", "develop")
            archived_path = self._ok(repo, "archive_record.py", "--target", tkt["id"])["path"]
            archived_dir = repo / archived_path
            self.assertEqual(archived_dir.relative_to(repo).as_posix(), f"management/04.tickets/archived/{tkt['id']}")
            self._commit(repo, "docs: archive ticket")

            git(repo, "merge", "--no-edit", "feature/extra17")
            self.assertTrue(old_dir.is_dir())
            self.assertTrue((old_dir / "artifacts/report.txt").is_file())
            self.assertTrue((old_dir / "notes" / Path(note["path"]).name).is_file())

            shutil.move(str(old_dir / "artifacts"), str(archived_dir / "artifacts"))
            shutil.move(str(old_dir / "notes"), str(archived_dir / "notes"))
            moved_note = archived_dir / "notes" / Path(note["path"]).name
            self._replace(moved_note, to_disc, f"../{to_disc}")
            self.assertIn(f"({to_self})", self._text(moved_note))
            self.assertNotIn(f"(../{to_self})", self._text(moved_note))
            old_dir.rmdir()
            self.assertFalse(old_dir.exists())
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: move leftover subfolders into archived")
            self._assert_clean_after_merge(repo)

        with self.subTest(kind="runbook_record"):
            repo = self._repo("local-update")
            self._ok(repo, "create_runbook.py", "--slug", "ops17", "--title", "手順17")
            run = self._ok(repo, "create_runbook_record.py", "--runbook", "ops17", "--slug", "run17", "--title", "実施17")
            self._set(repo, run["path"], "status=done")
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: done runbook record")

            self._branch(repo, "feature/run-extra17")
            old_dir = (repo / run["path"]).parent
            self._write(repo, f"{old_dir.relative_to(repo).as_posix()}/artifacts/log.txt", "log\n")
            self._commit(repo, "feat: leftover runbook artifacts")

            git(repo, "checkout", "develop")
            archived_path = self._ok(repo, "archive_record.py", "--target", f"ops17/{run['id']}")["path"]
            archived_dir = repo / archived_path
            self.assertEqual(
                archived_dir.relative_to(repo).as_posix(),
                f"management/05.runbooks/ops17/records/archived/{run['id']}",
            )
            self._commit(repo, "docs: archive runbook record")

            git(repo, "merge", "--no-edit", "feature/run-extra17")
            self.assertTrue(old_dir.is_dir())
            shutil.move(str(old_dir / "artifacts"), str(archived_dir / "artifacts"))
            old_dir.rmdir()
            self.assertFalse(old_dir.exists())
            self._ok(repo, "rebuild_indexes.py")
            self._commit(repo, "docs: move leftover runbook artifacts")
            self._assert_clean_after_merge(repo)

    def test_pr_only_cancel_resolves_body_conflict_with_archived_links(self) -> None:
        """#18: pr-only 中止記録コミット後の取り込みで本文が競合した場合、archived/ 反映と中止追記の両方を残して解消できること。"""
        repo = self._repo("pr-only")
        self._branch(repo, "chore/init18")
        disc = self._ok(repo, "create_discussion.py", "--slug", "d18", "--title", "d18")
        self._set(repo, disc["path"], "status=done")
        tkt = self._create_ticket(repo, "tkt18", "--branch", "feature/tkt18")
        orig_link = f"- 関連議事録：[{disc['id']}](../../02.discussions/{disc['id']}.md)"
        self._append(repo / tkt["path"], f"\n{orig_link}\n")
        self._set_updated(repo, "2026-01-01 00:00:00", tkt)
        self._integrate(repo, "pr-only", "chore/init18")

        self._branch(repo, "feature/tkt18")
        self._set(repo, tkt["path"], "status=in-progress", "phase=planning", "phase_status=working")
        self._record_cancel(repo, tkt)
        self._replace(
            repo / tkt["path"],
            orig_link,
            f"- 関連議事録（中止時確認済み）：[{disc['id']}](../../02.discussions/{disc['id']}.md)",
        )
        self._set_updated(repo, "2026-01-02 00:00:00", tkt)
        self._ok(repo, "update_changed_files.py", "--ticket", tkt["id"])
        self._commit(repo, "docs: cancel tkt18")

        self._branch(repo, "chore/archive18")
        self._ok(repo, "archive_record.py", "--target", disc["id"])
        self._integrate(repo, "pr-only", "chore/archive18")

        git(repo, "checkout", "feature/tkt18")
        self.assertNotEqual(run_cmd(["git", "merge", "--no-edit", "develop"], repo).returncode, 0)
        unmerged = git(repo, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
        self.assertEqual(unmerged, [tkt["path"]])
        merged_fm = self._merge_frontmatter(*(git(repo, "show", f":{n}:{tkt['path']}").stdout for n in (1, 2, 3)))
        ours_body = git(repo, "show", f":2:{tkt['path']}").stdout.split("---\n", 2)[2]
        resolved_body = ours_body.replace(
            f"../../02.discussions/{disc['id']}.md",
            f"../../02.discussions/archived/{disc['id']}.md",
        )
        (repo / tkt["path"]).write_text(merged_fm + resolved_body, encoding="utf-8", newline="\n")
        git(repo, "add", tkt["path"])
        git(repo, "commit", "--no-edit")
        self._assert_doctor_strict(repo)
        self._integrate(repo, "pr-only", "feature/tkt18")
        self.assertIn(f"../../02.discussions/archived/{disc['id']}.md", self._text(repo / tkt["path"]))
        self.assertIn("中止時確認済み", self._text(repo / tkt["path"]))
        self._assert_axes(repo, tkt["path"], "cancelled", "planning", "working")

    def test_pr_only_close_deliverable_conflict_two_branches(self) -> None:
        """#19: pr-only 取り込みの成果物競合で、既存仕様内（done 維持）と仕様変更（--force で戻して再確定）の 2 分岐を検証する。"""
        repo = self._repo("pr-only")
        self._branch(repo, "chore/base19")
        self._write(repo, "src/shared.txt", "base\n")
        self._integrate(repo, "pr-only", "chore/base19")

        t_theirs, b_theirs = self._start_ticket(repo, "pr-only", "theirs19")
        self._write(repo, "src/shared.txt", "theirs\n")
        self._set(repo, t_theirs["path"], "phase=closing", "phase_status=working")
        self._complete(repo, t_theirs)
        self._commit(repo, "feat: theirs")

        t_mine, b_mine = self._start_ticket(repo, "pr-only", "mine19")
        self._write(repo, "src/shared.txt", "mine\n")
        self._write(repo, "src/mine.txt", "m\n")
        self._set(repo, t_mine["path"], "phase=closing", "phase_status=working")
        self._complete(repo, t_mine)
        self._commit(repo, "feat: mine")

        self._merge(repo, b_theirs)

        with self.subTest(branch="within_spec_keep_done"):
            copy = repo.parent / "within_spec"
            shutil.copytree(repo, copy, symlinks=True)
            git(copy, "checkout", b_mine)
            self.assertNotEqual(run_cmd(["git", "merge", "--no-edit", "develop"], copy).returncode, 0)
            self._write(copy, "src/shared.txt", "theirs\nmine\n")
            git(copy, "add", "src/shared.txt")
            git(copy, "commit", "--no-edit")
            self._assert_axes(copy, t_mine["path"], "done", "closing", "done")
            self._ok(copy, "update_changed_files.py", "--ticket", t_mine["id"])
            self._replace(
                copy / t_mine["path"],
                "- **AC 検証結果と根拠**：",
                "- **AC 検証結果と根拠**：競合解消後に再検証済み",
            )
            self._assert_doctor_strict(copy)
            self._commit(copy, "docs: re-verify after merge")
            self._integrate(copy, "pr-only", b_mine)
            self.assertEqual(self._changed_files(copy, t_mine["path"]), ["src/mine.txt", "src/shared.txt"])

        with self.subTest(branch="spec_changed_reopen_with_force"):
            copy = repo.parent / "spec_changed"
            shutil.copytree(repo, copy, symlinks=True)
            git(copy, "checkout", b_mine)
            self.assertNotEqual(run_cmd(["git", "merge", "--no-edit", "develop"], copy).returncode, 0)
            reopen = (
                "update_frontmatter.py", "--file", t_mine["path"],
                "--set", "status=in-progress", "--set", "phase=closing", "--set", "phase_status=working",
            )
            self.assertIn("--force", self._ng(copy, *reopen))
            self._ok(copy, *reopen, "--force")
            self._write(copy, "src/shared.txt", "theirs\nadjusted\n")
            git(copy, "add", "-A")
            git(copy, "commit", "--no-edit")

            finding = self._finding(copy, t_mine, "spec-conflict-fix", "in-progress")
            self._record_run(copy, t_mine, "initial")
            self._rebuild_reviews(copy, t_mine)
            self._phase_status(copy, t_mine, "fixing")

            plan_path = (copy / t_mine["path"]).parent / "plan.md"
            self._append(plan_path, "\n- [ ] 追加仕様へ合わせる\n")
            self._replace(copy / t_mine["path"], "- [x] 後半\n", "- [x] 後半\n- [ ] 追加仕様\n")
            self._write(copy, "src/extra19.txt", "extra\n")
            self._replace(plan_path, "- [ ] 追加仕様へ合わせる", "- [x] 追加仕様へ合わせる")

            self._phase_status(copy, t_mine, "re-reviewing")
            self._set(copy, finding, "status=done")
            self._record_run(copy, t_mine, "recheck")
            self._rebuild_reviews(copy, t_mine)
            self._assert_next(copy, t_mine, "再確認後", self.RECHECK, self.CLOSE)

            self._complete(copy, t_mine)
            self._assert_doctor_strict(copy)
            self._commit(copy, "feat: update spec and re-complete")
            self._integrate(copy, "pr-only", b_mine)
            self.assertEqual(
                self._changed_files(copy, t_mine["path"]),
                ["src/extra19.txt", "src/mine.txt", "src/shared.txt"],
            )

    def test_git_show_unmerged_branch_status_and_manual_link_fix_keeps_updated(self) -> None:
        """#20: 未統合ブランチのチケット状態を git show で判別でき、リンク切れ手動修正時に updated を変えず doctor --strict が通ること。"""
        repo = self._repo("pr-only")
        self._branch(repo, "chore/disc20")
        disc = self._ok(repo, "create_discussion.py", "--slug", "d20", "--title", "d20")
        self._set(repo, disc["path"], "status=done")
        self._integrate(repo, "pr-only", "chore/disc20")

        to_disc = f"../../02.discussions/{disc['id']}.md"
        t_wip, b_wip = self._start_ticket(repo, "pr-only", "wip20")
        self._append(repo / t_wip["path"], f"\n- 議事録：[{disc['id']}]({to_disc})\n")
        self._commit(repo, "docs: wip20")

        t_done, b_done = self._start_ticket(repo, "pr-only", "done20")
        self._append(repo / t_done["path"], f"\n- 議事録：[{disc['id']}]({to_disc})\n")
        self._set(repo, t_done["path"], "phase=closing", "phase_status=working")
        self._complete(repo, t_done)
        self._commit(repo, "docs: done20")

        self._branch(repo, "chore/archive20")
        self._ok(repo, "archive_record.py", "--target", disc["id"])
        self._integrate(repo, "pr-only", "chore/archive20")

        self.assertRegex(git(repo, "show", f"{b_wip}:{t_wip['path']}").stdout, r"(?m)^status: in-progress$")
        self.assertRegex(git(repo, "show", f"{b_done}:{t_done['path']}").stdout, r"(?m)^status: done$")

        git(repo, "checkout", b_done)
        git(repo, "merge", "--no-edit", "develop")
        self.assertIn(f"リンク先が存在しません: {to_disc}", self._doctor_errors(repo))
        updated_before = self._field(repo / t_done["path"], "updated")
        self._replace(repo / t_done["path"], to_disc, to_disc.replace("discussions/", "discussions/archived/"))
        self.assertEqual(self._field(repo / t_done["path"], "updated"), updated_before)
        self._assert_doctor_strict(repo)
        self._integrate(repo, "pr-only", b_done)

    def test_local_update_ticket_status_reread_from_integration_branch(self) -> None:
        """#21: local-update で統合ブランチ照会が open を返しても、git fetch 後の git show で実態確認して読み替えられること。"""
        repo = self._repo("local-update")
        other = self._share(repo)

        t_done, b_done = self._start_ticket(repo, "local-update", "done21")
        self._write(repo, "src/done21.txt")
        self._set(repo, t_done["path"], "phase=closing", "phase_status=working")
        self._complete(repo, t_done)
        self._commit(repo, "feat: done21")

        t_prog, b_prog = self._start_ticket(repo, "local-update", "prog21")
        self._commit(repo, "docs: prog21 in-progress")

        git(repo, "checkout", "develop")
        t_remote = self._create_ticket(repo, "remote21", "--branch", "feature/remote21")
        self._ok(repo, "rebuild_indexes.py")
        self._commit(repo, "docs: remote21")
        git(repo, "push", "origin", "develop")

        git(other, "pull", "--ff-only")
        git(other, "checkout", "-b", "feature/remote21")
        self._record_cancel(other, t_remote)
        self._commit(other, "docs: remote cancel")
        git(other, "push", "origin", "feature/remote21")

        for tkt in (t_done, t_prog, t_remote):
            data = self._status(repo, "--ticket", tkt["id"])
            self.assertEqual(data["ticket"]["status"], "open")
            self.assertEqual(data["recommended_next_skill"], "aico-ticket-start")

        git(repo, "fetch")
        self.assertRegex(git(repo, "show", f"{b_done}:{t_done['path']}").stdout, r"(?m)^status: done$")
        self.assertRegex(git(repo, "show", f"{b_prog}:{t_prog['path']}").stdout, r"(?m)^status: in-progress$")
        self.assertRegex(git(repo, "show", f"origin/feature/remote21:{t_remote['path']}").stdout, r"(?m)^status: cancelled$")

        # done -> 統合・一覧再生成、in-progress -> 作業ブランチ再開
        self._integrate(repo, "local-update", b_done)
        self.assertEqual(self._status(repo, "--ticket", t_done["id"])["recommended_next_skill"], "none")
        git(repo, "checkout", b_prog)
        self.assertEqual(self._next_skill_for_current(repo, t_prog), "aico-ticket-plan")
        self._assert_doctor_strict(repo)


class TestClaudeMdCoexistenceAndDoctorCategories(_DoctorTestCase):
    """CLAUDE.md のマーカー共存・移行・手書きスキップ・claude 無効化 3 分岐・Cat 3/4/5 分担テスト。"""

    EXPECTED_BLOCK_LF = b"<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n"
    EXPECTED_BLOCK_CRLF = b"<!-- AICO:BEGIN -->\r\n@AGENTS.md\r\n<!-- AICO:END -->\r\n"

    @classmethod
    def _clean_repo(cls, root: Path, *, tools: str = "claude") -> Path:
        repo = setup_installed_repo(root, integration_branch="develop", tools=tools)
        path = repo / "management" / "aico-manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for t in ("claude", "codex", "antigravity", "copilot"):
            for lvl in ("high", "middle", "low"):
                manifest["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                if t != "antigravity":
                    manifest["worker_models"][t][lvl]["effort"] = "medium"
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        for script in ("sync_agents.py", "rebuild_indexes.py"):
            proc = run_script(repo, script, clear_ci_env=True)
            if proc.returncode != 0:
                raise AssertionError(f"{script} failed:\n{proc.stdout}\n{proc.stderr}")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "chore: baseline")
        return repo

    def _cat_problems(self, repo: Path) -> list[tuple[str, str, str]]:
        _, data = self._doctor(repo)
        return sorted(
            (c["category"], c["level"], c["message"])
            for c in data["data"]["checks"]
            if c["level"] != "OK"
        )

    def test_claude_md_creation_legacy_migration_and_custom_append_preserve_eol(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._clean_repo(base / "repo", tools="claude")
            claude = repo / "CLAUDE.md"

            # 1. Missing CLAUDE.md -> sync_agents creates 3-line LF UTF-8 without BOM
            claude.unlink()
            p_chk = run_script(repo, "sync_agents.py", "--check", "--json", clear_ci_env=True)
            self.assertEqual(p_chk.returncode, 1)
            self.assertIn("要作成／更新: CLAUDE.md", parse_json_output(p_chk)["errors"])
            p_sync = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            self.assertEqual(claude.read_bytes(), self.EXPECTED_BLOCK_LF)
            self.assertEqual(self._doctor(repo, "--strict")[0], 0)

            # 2. Legacy 1-line @AGENTS.md -> auto-migrates to 3-line marker block
            for legacy in (b"@AGENTS.md", b"@AGENTS.md\r\n", b"\n@AGENTS.md\n\n"):
                with self.subTest("legacy", legacy=legacy):
                    claude.write_bytes(legacy)
                    self.assertEqual(run_script(repo, "sync_agents.py", "--check", clear_ci_env=True).returncode, 1)
                    self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
                    self.assertEqual(claude.read_bytes(), self.EXPECTED_BLOCK_LF)
                    self.assertEqual(run_script(repo, "sync_agents.py", "--check", clear_ci_env=True).returncode, 0)

            # 3. Custom CLAUDE.md appends marker block at EOF preserving LF / CRLF / whitespace-only line / no EOF EOL
            append_cases = [
                ("lf", b"# Project Rules\n", b"# Project Rules\n\n" + self.EXPECTED_BLOCK_LF),
                ("crlf", b"# Project Rules\r\nLine 2\r\n", b"# Project Rules\r\nLine 2\r\n\r\n" + self.EXPECTED_BLOCK_CRLF),
                ("crlf_trailing_blank", b"# Project Rules\r\n\r\n", b"# Project Rules\r\n\r\n" + self.EXPECTED_BLOCK_CRLF),
                ("whitespace_line_kept", b"# Project Rules\n   \n", b"# Project Rules\n   \n\n" + self.EXPECTED_BLOCK_LF),
                ("no_eof_eol_crlf", b"# Project Rules\r\nLine 2", b"# Project Rules\r\nLine 2\r\n\r\n" + self.EXPECTED_BLOCK_CRLF),
                ("lone_cr_only_eol", b"# Project Rules\r", b"# Project Rules\r\r" + self.EXPECTED_BLOCK_LF),
            ]
            for label, src_bytes, expected_bytes in append_cases:
                with self.subTest("append", label=label):
                    claude.write_bytes(src_bytes)
                    self.assertEqual(run_script(repo, "sync_agents.py", "--check", clear_ci_env=True).returncode, 1)
                    p_app = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
                    self.assertEqual(p_app.returncode, 0, p_app.stdout + p_app.stderr)
                    self.assertEqual(claude.read_bytes(), expected_bytes)
                    self.assertEqual(run_script(repo, "sync_agents.py", "--check", clear_ci_env=True).returncode, 0)
                    self.assertEqual(self._doctor(repo, "--strict")[0], 0)

            # Lone CR roundtrip: append -> disable claude removes marker cleanly back to original bytes
            claude.write_bytes(b"# Project Rules\r")
            self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
            self.assertEqual(claude.read_bytes(), b"# Project Rules\r\r" + self.EXPECTED_BLOCK_LF)
            self.assertEqual(run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True).returncode, 0)
            self.assertEqual(claude.read_bytes(), b"# Project Rules\r")
            self.assertEqual(run_script(repo, "init.py", "--tools", "claude", clear_ci_env=True).returncode, 0)

            # 4. Managed block sync updates inner content while preserving CRLF outside & inside
            claude.write_bytes(
                b"# Header\r\n\r\n<!-- AICO:BEGIN -->\r\noutdated\r\n<!-- AICO:END -->\r\n\r\n# Footer\r\n"
            )
            self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
            self.assertEqual(
                claude.read_bytes(),
                b"# Header\r\n\r\n" + self.EXPECTED_BLOCK_CRLF + b"\r\n# Footer\r\n",
            )
            self.assertEqual(self._doctor(repo, "--strict")[0], 0)

            # 5. CLAUDE.md containing AICO:OVERRIDE block does not self-corrupt on append, re-sync, or disable
            for ov_label, ov_src in (
                ("override_at_eof", b"# Custom\n<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\n"),
                ("override_with_trailing", b"<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\nbar\n"),
            ):
                with self.subTest("override_coexist", label=ov_label):
                    claude.write_bytes(ov_src)
                    p_ov_app = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
                    self.assertEqual(p_ov_app.returncode, 0, p_ov_app.stdout + p_ov_app.stderr)
                    self.assertEqual(claude.read_bytes(), ov_src + b"\n" + self.EXPECTED_BLOCK_LF)
                    self.assertEqual(run_script(repo, "sync_agents.py", "--check", clear_ci_env=True).returncode, 0)
                    self.assertEqual(self._doctor(repo, "--strict")[0], 0)
                    # Drift in managed block re-syncs without failing on AICO:OVERRIDE trailing check
                    claude.write_bytes(ov_src + b"\n<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\n")
                    self.assertEqual(run_script(repo, "sync_agents.py", clear_ci_env=True).returncode, 0)
                    self.assertEqual(claude.read_bytes(), ov_src + b"\n" + self.EXPECTED_BLOCK_LF)
                    # Disabling claude cleanly removes only AICO:BEGIN block back to original ov_src
                    self.assertEqual(run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True).returncode, 0)
                    self.assertEqual(claude.read_bytes(), ov_src)
                    self.assertEqual(self._doctor(repo, "--strict")[0], 0)
                    self.assertEqual(run_script(repo, "init.py", "--tools", "claude", clear_ci_env=True).returncode, 0)

    def test_handwritten_agents_ref_skips_with_notices_and_passes_strict_doctor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._clean_repo(base / "handwritten", tools="claude")
            claude = repo / "CLAUDE.md"
            handwritten_bytes = b"# Custom CLAUDE\r\n\r\n   @./AGENTS.md\t\r\n\r\n## Local Rules\r\n"
            claude.write_bytes(handwritten_bytes)

            # sync_agents --dry-run, normal, and --check all return OK + notices and keep CLAUDE.md untouched
            for args in (("--dry-run", "--json"), ("--json",), ("--check", "--json")):
                with self.subTest(args=args):
                    proc = run_script(repo, "sync_agents.py", *args, clear_ci_env=True)
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    d = parse_json_output(proc)
                    self.assertEqual(d["status"], "ok")
                    self.assertEqual(d["warnings"], [])
                    self.assertEqual(len(d["data"]["notices"]), 1)
                    self.assertIn("手書きの @AGENTS.md 参照が既にあるため", d["data"]["notices"][0])
                    self.assertEqual(claude.read_bytes(), handwritten_bytes)

            p_txt = run_script(repo, "sync_agents.py", clear_ci_env=True)
            self.assertEqual(p_txt.returncode, 0)
            self.assertIn("通知:", p_txt.stdout)
            self.assertIn("手書きの @AGENTS.md 参照が既にあるため", p_txt.stdout)

            # init.py also emits notices in JSON and text with status=ok
            p_init = run_script(repo, "init.py", "--tools", "claude", "--json", clear_ci_env=True)
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
            d_init = parse_json_output(p_init)
            self.assertEqual(d_init["status"], "ok")
            self.assertEqual(len(d_init["data"]["notices"]), 1)
            self.assertEqual(claude.read_bytes(), handwritten_bytes)

            p_init_txt = run_script(repo, "init.py", "--tools", "claude", clear_ci_env=True)
            self.assertEqual(p_init_txt.returncode, 0)
            self.assertIn("通知:", p_init_txt.stdout)

            # doctor --strict passes with zero warnings/errors
            rc, doc = self._doctor(repo, "--strict")
            self.assertEqual(rc, 0, doc)
            self.assertEqual(doc["warnings"], [])
            self.assertEqual(doc["errors"], [])

            # Fenced / commented / 4-space indented @AGENTS.md is NOT treated as handwritten ref -> appends marker
            non_ref = b"```md\n@AGENTS.md\n```\n<!-- @AGENTS.md -->\n    @AGENTS.md\n"
            claude.write_bytes(non_ref)
            p_app = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
            self.assertEqual(p_app.returncode, 0, p_app.stdout + p_app.stderr)
            self.assertEqual(parse_json_output(p_app)["data"]["notices"], [])
            self.assertEqual(claude.read_bytes(), non_ref + b"\n" + self.EXPECTED_BLOCK_LF)

    def test_claude_disable_three_branches_and_abnormal_handling(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._clean_repo(base / "disable", tools="claude")
            claude = repo / "CLAUDE.md"

            # Branch 1: Empty outside markers (or whitespace-only / legacy 1-line) -> deleted
            for label, content in (
                ("only_block", self.EXPECTED_BLOCK_LF),
                ("blank_outside", b"  \r\n\n" + self.EXPECTED_BLOCK_CRLF + b"\t\n"),
                ("legacy_one_line", b"@AGENTS.md\r\n"),
            ):
                with self.subTest("delete", label=label):
                    claude.write_bytes(content)
                    self.assertEqual(run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True).returncode, 0)
                    self.assertFalse(claude.exists())
                    self.assertEqual(self._doctor(repo, "--strict")[0], 0)
                    self.assertEqual(run_script(repo, "init.py", "--tools", "claude", clear_ci_env=True).returncode, 0)

            # Branch 2: Non-empty outside markers -> removes only marker + at most 1 separator blank line, preserves EOL
            remove_cases = [
                ("tail_crlf", b"# Header\r\n\r\n" + self.EXPECTED_BLOCK_CRLF, b"# Header\r\n"),
                ("tail_two_blanks", b"# Header\n\n\n" + self.EXPECTED_BLOCK_LF, b"# Header\n\n"),
                ("tail_ws_line_kept", b"# Header\n   \n\n" + self.EXPECTED_BLOCK_LF, b"# Header\n   \n"),
                ("head_crlf", self.EXPECTED_BLOCK_CRLF + b"\r\n# Tail\r\n", b"# Tail\r\n"),
                ("middle_prefers_pre", b"# Head\n\n" + self.EXPECTED_BLOCK_LF + b"\n# Tail\n", b"# Head\n\n# Tail\n"),
                ("middle_fallback_post", b"# Head\n" + self.EXPECTED_BLOCK_LF + b"\n# Tail\n", b"# Head\n# Tail\n"),
                ("middle_no_eof_eol", b"# Head\r\n\r\n" + self.EXPECTED_BLOCK_CRLF + b"# Tail", b"# Head\r\n# Tail"),
            ]
            for label, src_bytes, expected_bytes in remove_cases:
                with self.subTest("remove_block", label=label):
                    claude.write_bytes(src_bytes)
                    p_off = run_script(repo, "init.py", "--tools", "codex", "--json", clear_ci_env=True)
                    self.assertEqual(p_off.returncode, 0, p_off.stdout + p_off.stderr)
                    self.assertEqual(claude.read_bytes(), expected_bytes)
                    self.assertEqual(parse_json_output(p_off)["warnings"], [])
                    self.assertEqual(self._doctor(repo, "--strict")[0], 0)
                    self.assertEqual(run_script(repo, "init.py", "--tools", "claude", clear_ci_env=True).returncode, 0)

            # Branch 3: Unmarked custom CLAUDE.md (with or without handwritten @AGENTS.md) -> untouched & no warning
            self.assertEqual(run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True).returncode, 0)
            for custom in (b"# Own only\r\n", b"# Own with ref\n@AGENTS.md\n"):
                with self.subTest("protect_custom", custom=custom):
                    claude.write_bytes(custom)
                    p_s = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
                    self.assertEqual(p_s.returncode, 0, p_s.stdout + p_s.stderr)
                    self.assertEqual(parse_json_output(p_s)["warnings"], [])
                    self.assertEqual(claude.read_bytes(), custom)
                    self.assertEqual(self._doctor(repo, "--strict")[0], 0)

            # Abnormal CLAUDE.md when claude is disabled:
            # - non-UTF-8 / BOM / directory -> protected with WARN (status=warn), Cat 4 WARN + new remediation
            # - broken marker -> ERROR (sync_agents fails, doctor Cat 5 ERROR)
            for label, setup_fn, warn_substr, rem_substr in (
                (
                    "non_utf8",
                    lambda: claude.write_bytes(b"\x82\xa0bad\n"),
                    "UTF-8 として読み込めません",
                    "UTF-8（BOM なし）で保存し直すか、不要であれば削除してください",
                ),
                (
                    "bom",
                    lambda: claude.write_bytes(b"\xef\xbb\xbf# bom\n"),
                    "UTF-8 BOM が含まれています",
                    "UTF-8（BOM なし）で保存し直すか、不要であれば削除してください",
                ),
                (
                    "directory",
                    lambda: (claude.unlink(missing_ok=True), claude.mkdir(), (claude / "k.txt").write_text("k\n", encoding="utf-8")),
                    "ディレクトリが存在します",
                    "シンボリックリンクや非ファイルを解消し、通常ファイルへ置き換えるか不要であれば削除してください",
                ),
            ):
                with self.subTest("disabled_warn", label=label):
                    if claude.is_dir():
                        shutil.rmtree(claude)
                    elif claude.exists():
                        claude.unlink()
                    setup_fn()
                    p_sw = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
                    self.assertEqual(p_sw.returncode, 0, p_sw.stdout + p_sw.stderr)
                    d_sw = parse_json_output(p_sw)
                    self.assertEqual(d_sw["status"], "warn")
                    self.assertTrue(any("CLAUDE.md を削除せず保護しました" in w and warn_substr in w for w in d_sw["warnings"]))
                    rc_d, doc_d = self._doctor(repo)
                    self.assertEqual(rc_d, 0)
                    cat4_warns = self._items(doc_d, self.CAT4, "WARN")
                    self.assertEqual(len(cat4_warns), 1, doc_d)
                    self.assertIn(rem_substr, cat4_warns[0]["remediation"])
                    self.assertEqual(self._items(doc_d, self.CAT5, "ERROR"), [])
                    self.assertEqual(self._doctor(repo, "--strict")[0], 1)

            if claude.is_dir():
                shutil.rmtree(claude)
            claude.write_bytes(b"<!-- AICO:BEGIN -->\n@AGENTS.md\n")
            p_brk = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
            self.assertEqual(p_brk.returncode, 1)
            self.assertTrue(any("CLAUDE.md" in e for e in parse_json_output(p_brk)["errors"]))
            brk_problems = self._cat_problems(repo)
            self.assertEqual(len(brk_problems), 1, brk_problems)
            self.assertEqual(brk_problems[0][:2], (self.CAT5, "ERROR"))
            self.assertIn("CLAUDE.md:", brk_problems[0][2])

    def test_doctor_claude_md_category_separation_no_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._clean_repo(base / "cats", tools="claude")
            claude = repo / "CLAUDE.md"

            # Missing -> Cat 3 ERROR only (no Cat 4 drift)
            claude.unlink()
            miss_problems = self._cat_problems(repo)
            self.assertEqual(miss_problems, [(self.CAT3, "ERROR", "tools に claude が有効ですが CLAUDE.md が存在しません")])

            # Directory -> Cat 3 ERROR only
            claude.mkdir()
            (claude / "k.txt").write_text("k\n", encoding="utf-8")
            dir_problems = self._cat_problems(repo)
            self.assertEqual(len(dir_problems), 1, dir_problems)
            self.assertEqual(dir_problems[0][:2], (self.CAT3, "ERROR"))
            self.assertIn("CLAUDE.md が通常ファイルではありません", dir_problems[0][2])
            shutil.rmtree(claude)

            # Non-UTF-8 and BOM -> Cat 3 ERROR only
            for raw, substr in (
                (b"\x82\xa0bad\n", "UTF-8 として読み込めません"),
                (b"\xef\xbb\xbf# bom\n", "UTF-8 BOM が含まれています"),
            ):
                claude.write_bytes(raw)
                enc_problems = self._cat_problems(repo)
                self.assertEqual(len(enc_problems), 1, enc_problems)
                self.assertEqual(enc_problems[0][:2], (self.CAT3, "ERROR"))
                self.assertIn(substr, enc_problems[0][2])

            # Broken marker (including invalid AICO:AUTO <id>) -> Cat 5 ERROR only
            for broken_claude in (
                b"<!-- AICO:BEGIN -->\n@AGENTS.md\n",
                b"<!-- AICO:AUTO:BEGIN:Bad_Id -->\n<!-- AICO:AUTO:END:Bad_Id -->\n",
            ):
                claude.write_bytes(broken_claude)
                brk_problems = self._cat_problems(repo)
                self.assertEqual(len(brk_problems), 1, brk_problems)
                self.assertEqual(brk_problems[0][:2], (self.CAT5, "ERROR"))
                self.assertIn("CLAUDE.md:", brk_problems[0][2])

            # Sync drift (block mismatch, legacy 1-line, unmarked custom) -> Cat 4 ERROR only
            for raw in (
                b"<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\n",
                b"@AGENTS.md\n",
                b"# Custom without marker\n",
            ):
                claude.write_bytes(raw)
                rc, data = self._doctor(repo)
                self.assertEqual(rc, 1)
                problems = [(c["category"], c["level"], c["message"]) for c in data["data"]["checks"] if c["level"] != "OK"]
                self.assertEqual(len(problems), 1, problems)
                self.assertEqual(problems[0][0], self.CAT4)
                self.assertIn("同期ドリフト:", problems[0][2])

            # Disabled: lingering marker / legacy 1-line -> Cat 4 ERROR only
            claude.write_bytes(self.EXPECTED_BLOCK_LF)
            self.assertEqual(run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True).returncode, 0)
            for leftover in (self.EXPECTED_BLOCK_LF, b"# h\n\n" + self.EXPECTED_BLOCK_LF, b"@AGENTS.md\n"):
                claude.write_bytes(leftover)
                rc, data = self._doctor(repo)
                self.assertEqual(rc, 1)
                problems = [(c["category"], c["level"], c["message"]) for c in data["data"]["checks"] if c["level"] != "OK"]
                self.assertEqual(len(problems), 1, problems)
                self.assertEqual(problems[0][0], self.CAT4)
                self.assertIn("同期ドリフト:", problems[0][2])

    def test_claude_md_symlink_categories_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._clean_repo(base / "sym_cats", tools="claude")
            outside = base / "outside_claude.md"
            outside.write_text("# outside\n", encoding="utf-8", newline="\n")
            claude = repo / "CLAUDE.md"
            claude.unlink()
            create_symlink_or_skip(self, claude, outside)

            # claude enabled: symlink -> Cat 3 ERROR only, sync_agents stops without touching symlink target
            sym_problems = self._cat_problems(repo)
            self.assertEqual(len(sym_problems), 1, sym_problems)
            self.assertEqual(sym_problems[0][:2], (self.CAT3, "ERROR"))
            self.assertIn("CLAUDE.md がシンボリックリンクです", sym_problems[0][2])
            p_on = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
            self.assertEqual(p_on.returncode, 1)
            self.assertTrue(claude.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "# outside\n")

            # Switch to codex (remove symlink temporarily so init can switch, then re-link)
            claude.unlink()
            self.assertEqual(run_script(repo, "init.py", "--tools", "codex", clear_ci_env=True).returncode, 0)
            create_symlink_or_skip(self, claude, outside)
            p_off = run_script(repo, "sync_agents.py", "--json", clear_ci_env=True)
            self.assertEqual(p_off.returncode, 0, p_off.stdout + p_off.stderr)
            d_off = parse_json_output(p_off)
            self.assertEqual(d_off["status"], "warn")
            self.assertTrue(any("CLAUDE.md を削除せず保護しました" in w for w in d_off["warnings"]))
            rc, doc = self._doctor(repo)
            self.assertEqual(rc, 0)
            cat4_warns = self._items(doc, self.CAT4, "WARN")
            self.assertEqual(len(cat4_warns), 1, doc)
            self.assertIn("シンボリックリンクや非ファイルを解消し", cat4_warns[0]["remediation"])
            self.assertEqual(self._items(doc, self.CAT3, "ERROR"), [])
            self.assertEqual(self._items(doc, self.CAT5, "ERROR"), [])
            self.assertTrue(claude.is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "# outside\n")


if __name__ == "__main__":
    unittest.main()
