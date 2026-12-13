"""CLI / E2E integration tests for all 15 daily scripts, _launcher.py, and tools/aico.{sh,bat}."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import (
    INSTALLER_DIR,
    TEMPLATE_DIR,
    create_symlink_or_skip,
    git,
    parse_json_output,
    run_cmd,
    run_script,
    run_wrapper,
    setup_installed_repo,
    snapshot_tree,
)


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

            # Update plan.md with checklist for ticket_status check
            (child_dir / "plan.md").write_text(
                "# 計画\n\n* [x] タスク1\n* [ ] タスク2\n", encoding="utf-8", newline="\n"
            )

            # 13. ticket_status.py auto-detects ticket from current branch
            p_st = run_script(repo, "ticket_status.py", "--json")
            self.assertEqual(p_st.returncode, 0, p_st.stdout + p_st.stderr)
            st_data = parse_json_output(p_st)["data"]
            self.assertEqual(st_data["ticket"]["id"], child_id)
            self.assertEqual(st_data["plan_progress"], {"done": 1, "total": 2})
            self.assertEqual(st_data["findings"]["counts"]["open"], 2)
            self.assertEqual(st_data["recommended_next_skill"], "aico-review")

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
            self.assertEqual(
                cf_def["data"]["entries"],
                [{"status": "A", "path": "src/app.py"}, {"status": "A", "path": "temp_dirty.txt"}],
            )

            # --committed-only triggers WARN on dirty tree and excludes untracked files
            p_cf1 = run_script(repo, "update_changed_files.py", "--committed-only", "--json")
            self.assertEqual(p_cf1.returncode, 0, p_cf1.stdout + p_cf1.stderr)
            cf1 = parse_json_output(p_cf1)
            self.assertEqual(cf1["status"], "warn")
            self.assertFalse(cf1["data"]["includes_uncommitted"])
            self.assertEqual(cf1["data"]["entries"], [{"status": "A", "path": "src/app.py"}])
            (repo / "temp_dirty.txt").unlink()

            # 2nd run is idempotent (0 changed files)
            p_cf2 = run_script(repo, "update_changed_files.py", "--json")
            self.assertEqual(p_cf2.returncode, 0)
            self.assertEqual(parse_json_output(p_cf2)["changed_files"], [])

            # Check all ACs before closing so doctor.py quality gate passes
            child_idx_full = repo / child_t["path"]
            child_idx_full.write_text(
                child_idx_full.read_text(encoding="utf-8").replace("* [ ] ", "* [x] "),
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

            # Complete runbook_record -> archive runbook_record -> archive runbook
            self.assertEqual(
                run_script(repo, "update_frontmatter.py", "--file", rec["path"], "--set", "status=done").returncode,
                0,
            )
            self.assertEqual(run_script(repo, "archive_record.py", "--target", rec_ref).returncode, 0)
            self.assertEqual(run_script(repo, "archive_record.py", "--target", "db-backup").returncode, 0)

            p_doc = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout)

    def test_sync_agents_and_doctor_all_categories(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "syncproj", integration_branch="main")

            # Add custom skill and custom agent
            custom_skill = repo / ".agents" / "skills" / "my-custom" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text(
                "---\nname: my-custom\ndescription: Custom skill\n---\n\n# my-custom\n",
                encoding="utf-8",
                newline="\n",
            )
            custom_agent = repo / ".claude" / "agents" / "my-reviewer.md"
            custom_agent.write_text("# Custom Agent\n", encoding="utf-8", newline="\n")

            # --check detects drift without modifying files
            p_chk = run_script(repo, "sync_agents.py", "--check", "--json")
            self.assertEqual(p_chk.returncode, 1)
            self.assertFalse((repo / ".claude" / "skills" / "my-custom" / "SKILL.md").exists())

            # Apply sync -> mirrors custom skill and keeps custom agent
            p_sync1 = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync1.returncode, 0, p_sync1.stdout + p_sync1.stderr)
            self.assertTrue((repo / ".claude" / "skills" / "my-custom" / "SKILL.md").is_file())
            self.assertTrue((repo / ".github" / "skills" / "my-custom" / "SKILL.md").is_file())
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

            # Populate worker_models -> sync -> doctor --strict passes!
            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            for t in m["tools"]:
                for lvl in ("high", "middle", "low"):
                    m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                    m["worker_models"][t][lvl]["effort"] = lvl
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            run_script(repo, "sync_agents.py")

            p_strict_ok = run_script(repo, "doctor.py", "--strict", "--json")
            doc_ok = parse_json_output(p_strict_ok)
            if shutil.which("uv") is not None:
                self.assertEqual(p_strict_ok.returncode, 0, json.dumps(doc_ok, ensure_ascii=False, indent=2))

            # Introduce faults across categories and verify doctor detects them
            (repo / "GEMINI.md").write_text("# forbidden\n", encoding="utf-8", newline="\n")
            (repo / "management" / "archived").mkdir()
            (repo / ".agents" / "skills" / "my-custom" / "bad.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
            (repo / "management" / "01.manual" / "01.getting-started.md").write_text(
                "# Title\n\n[broken](./does-not-exist.md)\n", encoding="utf-8", newline="\n"
            )
            p_bad_doc = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_bad_doc.returncode, 1)
            bad_d = parse_json_output(p_bad_doc)
            all_err = "\n".join(bad_d["errors"])
            all_warn = "\n".join(bad_d["warnings"])
            self.assertIn("GEMINI.md", all_warn)
            self.assertIn("archived/", all_err)
            self.assertIn("bad.py", all_err)
            self.assertIn("リンク先が存在しません", all_err)

    def test_wrapper_japanese_space_path_nontty_and_no_uv_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "テスト repo スペース", integration_branch="main")

            # Non-TTY no-args returns exit 0 with menu (no hang)
            p_menu = run_wrapper(repo, stdin_text="")
            self.assertEqual(p_menu.returncode, 0, p_menu.stderr)
            self.assertIn("doctor", p_menu.stdout)

            # Unknown command returns exit 2
            p_unk = run_wrapper(repo, "unknown_cmd")
            self.assertEqual(p_unk.returncode, 2)

            # Run doctor via wrapper with Japanese/space path & without uv on PATH (Python fallback)
            no_uv_bin = Path(td) / "bin_no_uv"
            no_uv_bin.mkdir()
            if os.name == "nt":
                def _dir_has_uv(d: Path) -> bool:
                    return any((d / name).is_file() for name in ("uv.exe", "uv.cmd", "uv.bat", "uv"))

                def _find_git_exe_dir_without_uv(git_exe_str: str) -> Path | None:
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
                    p_exec = run_cmd(exec_cmd, cwd=repo)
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
                git_dir = _find_git_exe_dir_without_uv(git_exe)
                if git_dir is None:
                    self.skipTest("uv と同居していない実体 git.exe ディレクトリを特定できないためスキップ")
                path_entries.append(str(git_dir))

                system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
                path_entries.append(str(system32))
                no_uv_path = os.pathsep.join(dict.fromkeys(path_entries))
                self.assertIsNone(shutil.which("uv", path=no_uv_path))
                p_fb = run_wrapper(repo, "doctor", "--json", env={"PATH": no_uv_path})
            else:
                for tool_name in ("python3", "git", "bash", "dirname", "pwd"):
                    found = shutil.which(tool_name)
                    if found:
                        (no_uv_bin / tool_name).symlink_to(found)
                p_fb = run_wrapper(repo, "doctor", "--json", env={"PATH": str(no_uv_bin)})

            self.assertEqual(p_fb.returncode, 0, p_fb.stdout + p_fb.stderr)
            d_fb = parse_json_output(p_fb)
            self.assertTrue(any("uv コマンドが見つかりません" in w for w in d_fb["warnings"]))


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
            t_fixed = t_full.read_text(encoding="utf-8").replace("* [ ] ", "* [x] ")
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
        self.assertIn("PYTHONDONTWRITEBYTECODE=1", (TEMPLATE_DIR / "tools" / "aico.sh").read_text(encoding="utf-8"))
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
            cache_checks = [
                c
                for c in doc_warn["data"]["checks"]
                if c["category"] == "コンテキスト・配置構造" and c["level"] == "WARN" and "バイトコードキャッシュ" in c["message"]
            ]
            self.assertEqual(len(cache_checks), 1, doc_warn["data"]["checks"])
            self.assertIn("5 件", cache_checks[0]["message"])
            self.assertIn("ほか 2 件", cache_checks[0]["message"])
            self.assertIn(
                "git rm -r --cached management/scripts/_lib/__pycache__ management/scripts/stray.pyc",
                cache_checks[0]["remediation"],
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

            # Finding 002-B: CLAUDE.md custom conflict prevents init.py from mutating manifest or writing pr_template
            # First disable claude so CLAUDE.md can be created with custom user content
            self.assertEqual(run_script(repo, "init.py", "--tools", "codex").returncode, 0)
            claude_md = repo / "CLAUDE.md"
            claude_md.write_text("# Custom CLAUDE instructions without markers\n", encoding="utf-8", newline="\n")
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
                "## PR 固有ルール\n\n* 関連 Issue 番号を記載する。\n",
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
                ("aico-ticket-pr", "* 関連 Issue 番号を記載する。"),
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
            # No Category 4/5/6/7 warnings either (only optional worker_models warnings if unset)
            for chk in doc_ok["data"]["checks"]:
                if chk["category"] in ("スキル・ワーカー同期", "マーカー整合", "記録・frontmatter・状態・相互参照", "一覧鮮度・リンク・Markdown構造"):
                    self.assertEqual(chk["level"], "OK", chk)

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
            for chk in doc_w["data"]["checks"]:
                if chk["category"] in ("記録・frontmatter・状態・相互参照", "一覧鮮度・リンク・Markdown構造"):
                    self.assertEqual(chk["level"], "OK", chk)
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
            cat4_errs = [c["message"] for c in doc_err["data"]["checks"] if c["category"] == "スキル・ワーカー同期" and c["level"] == "ERROR"]
            cat5_errs = [c["message"] for c in doc_err["data"]["checks"] if c["category"] == "マーカー整合" and c["level"] == "ERROR"]
            cat6_errs = [c["message"] for c in doc_err["data"]["checks"] if c["category"] == "記録・frontmatter・状態・相互参照" and c["level"] == "ERROR"]
            cat7_errs = [c["message"] for c in doc_err["data"]["checks"] if c["category"] == "一覧鮮度・リンク・Markdown構造" and c["level"] == "ERROR"]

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
            (custom_skills / "aico-review.md").write_text("## 追加観点\n\n* 境界条件を確認する\n", encoding="utf-8", newline="\n")
            (custom_skills / "aico-feedback.md").write_text("## 補足\n\n* 社内管理番号を付記する\n", encoding="utf-8", newline="\n")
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
            claude_ov.write_text("## 誤配置\n\n* テスト\n", encoding="utf-8", newline="\n")
            p_doc_claude = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_claude.returncode, 0, p_doc_claude.stdout + p_doc_claude.stderr)
            doc_claude = parse_json_output(p_doc_claude)
            claude_warns = [
                c for c in doc_claude["data"]["checks"]
                if c["category"] == "スキル・ワーカー同期" and c["level"] == "WARN" and "custom/skills/CLAUDE.md" in c["message"]
            ]
            self.assertEqual(len(claude_warns), 1, doc_claude)
            self.assertIn("custom/skills/", claude_warns[0]["remediation"])
            self.assertNotIn("CLAUDE.md の内容を確認してください", claude_warns[0]["remediation"])
            claude_ov.unlink()

            # [Finding 002] custom/skills replaced with regular file -> ONLY dir error, NO spurious drift on existing overlays
            shutil.rmtree(custom_skills)
            custom_skills.write_text("not a dir\n", encoding="utf-8", newline="\n")
            p_doc_file = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc_file.returncode, 1)
            doc_file = parse_json_output(p_doc_file)
            cat4_file_errs = [
                c["message"] for c in doc_file["data"]["checks"]
                if c["category"] == "スキル・ワーカー同期" and c["level"] == "ERROR"
            ]
            self.assertTrue(any("ディレクトリではなくファイルが存在します" in m for m in cat4_file_errs), cat4_file_errs)
            self.assertFalse(any(m.startswith("同期ドリフト:") for m in cat4_file_errs), cat4_file_errs)
            custom_skills.unlink()

            # [Finding 001] Parent custom dir as external symlink or broken symlink -> rejected & no spurious drift
            outside_custom = base / "outside_custom"
            (outside_custom / "skills").mkdir(parents=True)
            (outside_custom / "skills" / "aico-review.md").write_text("## 外部\n\n* 脱出テスト\n", encoding="utf-8", newline="\n")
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
                cat4_ext_checks = [
                    c for c in doc_ext["data"]["checks"]
                    if c["category"] == "スキル・ワーカー同期" and c["level"] == "ERROR"
                ]
                self.assertTrue(
                    any("リポジトリ外を参照するシンボリックリンク" in c["message"] for c in cat4_ext_checks),
                    cat4_ext_checks,
                )
                self.assertTrue(
                    any("custom/skills/" in c["remediation"] for c in cat4_ext_checks),
                    cat4_ext_checks,
                )
                self.assertFalse(
                    any(c["message"].startswith("同期ドリフト:") for c in cat4_ext_checks),
                    cat4_ext_checks,
                )

                # Broken parent custom symlink
                custom_dir.unlink()
                custom_dir.symlink_to(repo / "management" / "does-not-exist-custom")
                p_broken_sync = run_script(repo, "sync_agents.py", "--json")
                self.assertEqual(p_broken_sync.returncode, 1)
                p_doc_broken = run_script(repo, "doctor.py", "--json")
                self.assertEqual(p_doc_broken.returncode, 1)
                doc_broken = parse_json_output(p_doc_broken)
                cat4_broken_errs = [
                    c["message"] for c in doc_broken["data"]["checks"]
                    if c["category"] == "スキル・ワーカー同期" and c["level"] == "ERROR"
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
            ov_file.write_text("## プロジェクト固有 Markdown 規約\n\n* 見出しは 3 階層までとする。\n", encoding="utf-8", newline="\n")

            self.assertEqual(run_script(repo, "sync_agents.py", "--check").returncode, 1)
            p_sync = run_script(repo, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            self.assertEqual(parse_json_output(p_sync)["warnings"], [])

            for base_dir in (".agents", ".claude", ".github"):
                deployed_skill = repo / base_dir / "skills" / "aico-write-markdown" / "SKILL.md"
                deployed_guide = repo / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
                skill_text = deployed_skill.read_text(encoding="utf-8")
                self.assertIn("<!-- AICO:OVERRIDE:BEGIN -->", skill_text)
                self.assertIn("* 見出しは 3 階層までとする。", skill_text)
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


if __name__ == "__main__":
    unittest.main()
