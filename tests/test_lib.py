"""Unit tests for template/management/scripts/_lib/ modules."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from tests.helpers import SCRIPTS_LIB_ROOT, create_symlink_or_skip, run_script, setup_installed_repo

if str(SCRIPTS_LIB_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_LIB_ROOT))

from _lib import (  # noqa: E402
    agents_sync,
    cli,
    frontmatter,
    fs,
    git_utils,
    indexes,
    manifest,
    markdown_links,
    markers,
    naming,
    validation,
)
from _lib.cli import AicoError  # noqa: E402


class TestNaming(unittest.TestCase):
    def test_slug_validation(self) -> None:
        for ok in ("a", "auth-flow", "v2-api-1", "01-test"):
            self.assertTrue(naming.is_valid_slug(ok), ok)
        for bad in ("", "Auth", "-lead", "trail-", "a--b", "a_b", "日本語", "a b"):
            self.assertFalse(naming.is_valid_slug(bad), bad)

    def test_title_validation(self) -> None:
        self.assertTrue(naming.is_valid_title("認証フロー設計"))
        self.assertFalse(naming.is_valid_title(""))
        self.assertFalse(naming.is_valid_title("   "))
        self.assertFalse(naming.is_valid_title("line1\nline2"))
        self.assertFalse(naming.is_valid_title("# heading"))
        self.assertFalse(naming.is_valid_title("tab\tchar"))

    def test_semver(self) -> None:
        self.assertEqual(naming.parse_semver("0.1.0"), (0, 1, 0))
        self.assertEqual(naming.parse_semver("10.2.3"), (10, 2, 3))
        self.assertEqual(naming.parse_semver("v0.1.0"), (0, 1, 0))
        self.assertIsNone(naming.parse_semver("0.1"))
        self.assertIsNone(naming.parse_semver("0.1.0-alpha"))


class TestFrontmatter(unittest.TestCase):
    def test_roundtrip_scalars_lists_nulls(self) -> None:
        data = {
            "id": "20261124-010000-ticket-auth-flow",
            "title": "認証: OAuth2 \"導入\" 検討",
            "status": "open",
            "parent": None,
            "children": [],
            "discussions": ["20261124-005000-discussion-kickoff"],
        }
        body = "# 認証\n\n本文です。\n"
        dumped = frontmatter.dump_frontmatter(data, body, list(data.keys()))
        parsed, parsed_body = frontmatter.parse_frontmatter(dumped)
        self.assertEqual(parsed, data)
        self.assertEqual(parsed_body, body)

    def test_block_list_parsing(self) -> None:
        text = "---\nid: test\nitems:\n  - one\n  - \"two: 2\"\n---\n\nBody\n"
        data, body = frontmatter.parse_frontmatter(text)
        self.assertEqual(data, {"id": "test", "items": ["one", "two: 2"]})
        self.assertEqual(body, "\nBody\n")

    def test_missing_frontmatter(self) -> None:
        data, body = frontmatter.parse_frontmatter("# Just a heading\n")
        self.assertIsNone(data)
        self.assertEqual(body, "# Just a heading\n")


class TestMarkers(unittest.TestCase):
    def test_multiple_unique_auto_markers(self) -> None:
        text = (
            "# Dashboard\n\n"
            "<!-- AICO:AUTO:BEGIN:summary -->\nold1\n<!-- AICO:AUTO:END:summary -->\n\n"
            "<!-- AICO:AUTO:BEGIN:active-tickets -->\nold2\n<!-- AICO:AUTO:END:active-tickets -->\n"
        )
        blocks, errs = markers.validate_markers(text)
        self.assertEqual(errs, [])
        self.assertEqual([b.label for b in blocks], ["summary", "active-tickets"])
        table = "| Col1 | Col2 |\n| :--- | :--- |\n| a | b |"
        updated = markers.replace_auto_block(text, "summary", table)
        updated = markers.replace_auto_block(updated, "active-tickets", "new2")
        self.assertIn("<!-- AICO:AUTO:BEGIN:summary -->\n\n| Col1 | Col2 |", updated)
        self.assertIn("| a | b |\n\n<!-- AICO:AUTO:END:summary -->", updated)
        self.assertIn("<!-- AICO:AUTO:BEGIN:active-tickets -->\n\nnew2\n\n<!-- AICO:AUTO:END:active-tickets -->", updated)
        # Idempotent on repeated replacement
        updated_again = markers.replace_auto_block(updated, "summary", table)
        self.assertEqual(updated_again, updated)

    def test_detects_duplicate_nested_unclosed_reversed(self) -> None:
        dup = (
            "<!-- AICO:AUTO:BEGIN:list -->\na\n<!-- AICO:AUTO:END:list -->\n"
            "<!-- AICO:AUTO:BEGIN:list -->\nb\n<!-- AICO:AUTO:END:list -->\n"
        )
        _, errs = markers.validate_markers(dup)
        self.assertTrue(any("重複" in e for e in errs))

        nested = (
            "<!-- AICO:AUTO:BEGIN:a -->\n"
            "<!-- AICO:AUTO:BEGIN:b -->\n"
            "<!-- AICO:AUTO:END:b -->\n"
            "<!-- AICO:AUTO:END:a -->\n"
        )
        _, errs2 = markers.validate_markers(nested)
        self.assertTrue(any("入れ子" in e for e in errs2))

        reversed_m = "<!-- AICO:END -->\n<!-- AICO:BEGIN -->\n"
        _, errs3 = markers.validate_markers(reversed_m)
        self.assertTrue(len(errs3) >= 1)

        unclosed = "<!-- AICO:BEGIN -->\nhello\n"
        _, errs4 = markers.validate_markers(unclosed)
        self.assertTrue(len(errs4) >= 1)


    def test_override_block_roundtrip_trim_idempotency_and_errors(self) -> None:
        base = "---\nname: aico-review\ndescription: test\n---\n\n# aico-review\n\nLine with break  \n"
        raw_override = "\n   \n  ## Project Rules  \n\n  - indented item  \n\n  Inline `<!-- AICO:OVERRIDE:BEGIN -->` mention\n\t\n"
        injected = markers.upsert_override_block(base, raw_override)

        expected = (
            base
            + "\n<!-- AICO:OVERRIDE:BEGIN -->\n\n"
            + "  ## Project Rules  \n\n  - indented item  \n\n  Inline `<!-- AICO:OVERRIDE:BEGIN -->` mention\n\n"
            + "<!-- AICO:OVERRIDE:END -->\n"
        )
        self.assertEqual(injected, expected)
        # Idempotent re-application
        self.assertEqual(markers.upsert_override_block(injected, raw_override), expected)
        # Replace with new body
        replaced = markers.upsert_override_block(injected, "## Updated\n\n- rule 2\n")
        self.assertIn("## Updated\n\n- rule 2", replaced)
        self.assertNotIn("Project Rules", replaced)
        # Clean removal via remove_override_block & whitespace-only upsert -> byte-identical to original base
        self.assertEqual(markers.remove_override_block(injected), base)
        self.assertEqual(markers.upsert_override_block(injected, "   \n\t\n"), base)
        self.assertEqual(markers.remove_override_block(base), base)

        # Forbidden marker lines (fence-agnostic line-leading only)
        self.assertEqual(markers.find_forbidden_marker_lines("text `<!-- AICO:BEGIN -->` ok\n"), [])
        fenced_forbidden = "```markdown\n  <!-- AICO:OVERRIDE:BEGIN -->\n```\n"
        self.assertEqual(markers.find_forbidden_marker_lines(fenced_forbidden), [2])
        with self.assertRaises(AicoError):
            markers.upsert_override_block(base, fenced_forbidden)

        # Marker corruption detection for AICO:OVERRIDE
        for broken in (
            base + "\n<!-- AICO:OVERRIDE:BEGIN -->\nhello\n",
            base + "\n<!-- AICO:OVERRIDE:END -->\n",
            base + "\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:OVERRIDE:BEGIN -->\n",
            base + "\n<!-- AICO:OVERRIDE:BEGIN -->\na\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:OVERRIDE:BEGIN -->\nb\n<!-- AICO:OVERRIDE:END -->\n",
            "<!-- AICO:BEGIN -->\n<!-- AICO:OVERRIDE:BEGIN -->\n<!-- AICO:OVERRIDE:END -->\n<!-- AICO:END -->\n",
            base + "\n<!-- AICO:OVERRIDE:BEGIN -->\na\n<!-- AICO:END -->\n",
            injected + "trailing text after end\n",
        ):
            _, errs = markers.validate_markers(broken)
            self.assertTrue(len(errs) >= 1, f"Expected marker error for: {broken!r}")
            with self.assertRaises(AicoError):
                markers.remove_override_block(broken)

    def test_hash_managed_markers_validation(self) -> None:
        blocks_none, errs_none = markers.validate_hash_managed_markers("* text=auto\n")
        self.assertEqual(blocks_none, [])
        self.assertEqual(errs_none, [])

        ok_text = "* text=auto\n\n# AICO:BEGIN\n/tools/aico text eol=lf\n# AICO:END\n# trailing\n"
        blocks_ok, errs_ok = markers.validate_hash_managed_markers(ok_text)
        self.assertEqual(errs_ok, [])
        self.assertEqual(len(blocks_ok), 1)
        self.assertEqual((blocks_ok[0].begin_line, blocks_ok[0].end_line), (2, 4))

        for bad in (
            "# AICO:BEGIN\n/tools/aico text eol=lf\n",
            "# AICO:END\n",
            "# AICO:BEGIN\n# AICO:BEGIN\n# AICO:END\n# AICO:END\n",
            "# AICO:BEGIN\na\n# AICO:END\n# AICO:BEGIN\nb\n# AICO:END\n",
        ):
            _, errs_bad = markers.validate_hash_managed_markers(bad)
            self.assertTrue(len(errs_bad) >= 1, f"Expected hash marker error for: {bad!r}")


class TestFs(unittest.TestCase):
    def test_utf8_lf_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            ok_f = p / "ok.md"
            ok_f.write_bytes("日本語\n".encode("utf-8"))
            self.assertEqual(fs.check_utf8_lf(ok_f), [])

            bom_f = p / "bom.md"
            bom_f.write_bytes(b"\xef\xbb\xbfhello\n")
            self.assertTrue(any("BOM" in e for e in fs.check_utf8_lf(bom_f)))

            crlf_f = p / "crlf.md"
            crlf_f.write_bytes(b"hello\r\nworld\r\n")
            self.assertTrue(any("CRLF" in e for e in fs.check_utf8_lf(crlf_f)))

    def test_atomic_write_idempotency_and_failure_safety(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / "file.txt"
            self.assertTrue(fs.write_text_atomic(target, "v1\n"))
            mtime1 = target.stat().st_mtime_ns
            # Identical content skips write
            self.assertFalse(fs.write_text_atomic(target, "v1\n"))
            self.assertEqual(target.stat().st_mtime_ns, mtime1)

            # Simulated failure during os.replace leaves original intact and cleans up temp file
            with mock.patch("os.replace", side_effect=OSError("disk full")):
                with self.assertRaises(AicoError):
                    fs.write_text_atomic(target, "v2\n")
            self.assertEqual(target.read_text(encoding="utf-8"), "v1\n")
            leftovers = [x.name for x in Path(td).iterdir() if x.name.startswith(".aico-tmp-")]
            self.assertEqual(leftovers, [])


class TestMarkdownLinks(unittest.TestCase):
    def test_extract_links_ignores_code_and_external(self) -> None:
        md = (
            "# Title\n\n"
            "[ok](./other.md#sec)\n"
            "[ext](https://example.com)\n"
            "[anchor](#sec)\n"
            "`[inline](./ignored.md)`\n"
            "```markdown\n[fenced](./also-ignored.md)\n```\n"
        )
        links = markdown_links.extract_relative_links(md)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].path_part, "./other.md")
        self.assertEqual(links[0].suffix, "#sec")

    def test_structure_warnings(self) -> None:
        md = "# H1\n\n# Duplicate H1\n\n#### Skipped H4\n\n```\nno lang\n```\n"
        warns = markdown_links.check_markdown_structure(md)
        self.assertTrue(any("H1" in w for w in warns))
        self.assertTrue(any("飛んで" in w for w in warns))
        self.assertTrue(any("言語識別子" in w for w in warns))

    def test_plan_link_rewrites_bidirectional(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mgmt = Path(td) / "management"
            disc = mgmt / "02.discussions" / "d1.md"
            tkt = mgmt / "04.tickets" / "t1" / "index.md"
            disc.parent.mkdir(parents=True)
            tkt.parent.mkdir(parents=True)
            disc.write_text("# D1\n\nSee [ticket](../04.tickets/t1/index.md)\n", encoding="utf-8", newline="\n")
            tkt.write_text("# T1\n\nSee [disc](../../02.discussions/d1.md)\n", encoding="utf-8", newline="\n")

            new_tkt_dir = mgmt / "04.tickets" / "archived" / "t1"
            plans = markdown_links.plan_link_rewrites_for_move(mgmt, tkt.parent, new_tkt_dir)
            self.assertEqual(len(plans), 2)
            by_internal = {p.is_internal_to_moved: p for p in plans}
            self.assertIn("../04.tickets/archived/t1/index.md", by_internal[False].new_content)
            self.assertIn("../../../02.discussions/d1.md", by_internal[True].new_content)


class TestValidation(unittest.TestCase):
    def test_3axis_validation(self) -> None:
        self.assertEqual(validation.validate_ticket_3axis("open", "drafting", "working"), [])
        self.assertEqual(validation.validate_ticket_3axis("in-progress", "planning", "reviewing"), [])
        self.assertEqual(validation.validate_ticket_3axis("done", "closing", "done"), [])
        self.assertEqual(validation.validate_ticket_3axis("cancelled", "design", "fixing"), [])

        self.assertTrue(validation.validate_ticket_3axis("open", "planning", "working"))
        self.assertTrue(validation.validate_ticket_3axis("done", "implementation", "done"))
        self.assertTrue(validation.validate_ticket_3axis("in-progress", "closing", "done"))

    def test_transitions_and_force(self) -> None:
        old = {
            "id": "20261124-010000-ticket-a",
            "created": "2026-11-24 01:00:00",
            "status": "in-progress",
            "phase": "implementation",
            "phase_status": "working",
        }
        # Normal forward -> closing
        ok_next = {**old, "phase": "closing", "phase_status": "working"}
        self.assertEqual(validation.validate_transition("ticket", old, ok_next, force=False), [])

        # Backwards -> planning rejected without force, allowed with force
        back = {**old, "phase": "planning", "phase_status": "working"}
        self.assertTrue(validation.validate_transition("ticket", old, back, force=False))
        self.assertEqual(validation.validate_transition("ticket", old, back, force=True), [])

        # Immutable key rejected even with force
        bad_id = {**old, "id": "changed"}
        self.assertTrue(validation.validate_transition("ticket", old, bad_id, force=True))

        # Human review direct adopt: working -> fixing and reviewing -> fixing (no --force)
        to_fix = {**old, "phase_status": "fixing"}
        self.assertEqual(validation.validate_transition("ticket", old, to_fix, force=False), [])
        old_rev = {**old, "phase_status": "reviewing"}
        self.assertEqual(validation.validate_transition("ticket", old_rev, to_fix, force=False), [])

        # Multi-round in same phase: re-reviewing -> reviewing (no --force)
        old_rerev = {**old, "phase_status": "re-reviewing"}
        to_rev = {**old, "phase_status": "reviewing"}
        self.assertEqual(validation.validate_transition("ticket", old_rerev, to_rev, force=False), [])

        # Research-only skip: planning -> closing (no --force)
        old_plan = {**old, "phase": "planning", "phase_status": "working"}
        to_close = {**old, "phase": "closing", "phase_status": "working"}
        self.assertEqual(validation.validate_transition("ticket", old_plan, to_close, force=False), [])

        # Disallowed shortcut still rejected without force
        bad_jump = {**old, "phase_status": "re-reviewing"}
        self.assertTrue(validation.validate_transition("ticket", old, bad_jump, force=False))

    def test_determine_next_skill_table(self) -> None:
        t_open = {"status": "open", "phase": "drafting", "phase_status": "working"}
        self.assertEqual(
            validation.determine_next_skill(t_open, current_branch="develop", integration_branch="develop")[0],
            "aico-ticket-start",
        )
        t_plan = {"status": "in-progress", "phase": "planning", "phase_status": "working"}
        self.assertEqual(
            validation.determine_next_skill(t_plan, current_branch="feature/x", integration_branch="develop")[0],
            "aico-ticket-plan",
        )
        t_rev = {"status": "in-progress", "phase": "implementation", "phase_status": "reviewing"}
        self.assertEqual(
            validation.determine_next_skill(t_rev, current_branch="feature/x", integration_branch="develop")[0],
            "aico-review",
        )
        t_done = {"status": "done", "phase": "closing", "phase_status": "done"}
        # On feature branch -> aico-ticket-close (post-merge step remaining)
        self.assertEqual(
            validation.determine_next_skill(t_done, current_branch="feature/x", integration_branch="develop")[0],
            "aico-ticket-close",
        )
        # On integration branch but unreflected -> aico-ticket-close
        self.assertEqual(
            validation.determine_next_skill(
                t_done, current_branch="develop", integration_branch="develop", index_reflected=False
            )[0],
            "aico-ticket-close",
        )
        # On integration branch and reflected -> none
        self.assertEqual(
            validation.determine_next_skill(
                t_done, current_branch="develop", integration_branch="develop", index_reflected=True
            )[0],
            "none",
        )


class TestAgentsSyncRenderers(unittest.TestCase):
    def test_codex_toml_valid_with_and_without_model_effort(self) -> None:
        toml1 = agents_sync._render_codex_worker_toml(
            "worker-high", "高精度ワーカー", "本文テスト\n\"quoted\"\n", "", ""
        )
        parsed1 = tomllib.loads(toml1)
        self.assertEqual(parsed1["name"], "worker-high")
        self.assertNotIn("model", parsed1)
        self.assertNotIn("model_reasoning_effort", parsed1)

        toml2 = agents_sync._render_codex_worker_toml(
            "worker-high", "高精度ワーカー", "本文テスト\n", "gpt-5.3-codex", "high"
        )
        parsed2 = tomllib.loads(toml2)
        self.assertEqual(parsed2["model"], "gpt-5.3-codex")
        self.assertEqual(parsed2["model_reasoning_effort"], "high")

    def test_worker_adapters_antigravity_and_copilot_spec(self) -> None:
        from _lib.agents_sync import ANTIGRAVITY_WORKER_TOOLS, _render_markdown_worker
        from _lib.frontmatter import parse_frontmatter
        from _lib.manifest import EFFORT_SUPPORTED_TOOLS, validate_manifest

        self.assertEqual(EFFORT_SUPPORTED_TOOLS, ("claude", "codex", "copilot"))
        self.assertNotIn("antigravity", EFFORT_SUPPORTED_TOOLS)
        self.assertEqual(
            ANTIGRAVITY_WORKER_TOOLS,
            ("read_file", "edit_file", "write_file", "run_command", "manage_task", "search_web"),
        )

        # Antigravity omits effort even if provided, sets subagent/mainAgent/tools
        ag_md = _render_markdown_worker(
            "worker-high",
            "desc",
            "# body\n",
            "pro",
            "high",
            effort_key=None,
            extra_fields={"subagent": True, "mainAgent": False, "tools": list(ANTIGRAVITY_WORKER_TOOLS)},
        )
        self.assertIn("model: pro", ag_md)
        self.assertNotIn("effort:", ag_md)
        self.assertIn("subagent: true", ag_md)
        self.assertIn("mainAgent: false", ag_md)
        for tool_name in ANTIGRAVITY_WORKER_TOOLS:
            self.assertIn(f"  - {tool_name}", ag_md)
        ag_fm, _ = parse_frontmatter(ag_md)
        assert ag_fm is not None
        self.assertEqual(list(ag_fm.keys()), ["name", "description", "model", "subagent", "mainAgent", "tools"])
        self.assertEqual(ag_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

        # Antigravity safely omits model when empty while keeping subagent/mainAgent/tools
        ag_empty = _render_markdown_worker(
            "worker-low",
            "desc",
            "# body\n",
            "",
            "",
            effort_key=None,
            extra_fields={"subagent": True, "mainAgent": False, "tools": list(ANTIGRAVITY_WORKER_TOOLS)},
        )
        self.assertNotIn("\nmodel:", ag_empty)
        self.assertIn("subagent: true", ag_empty)
        self.assertIn("mainAgent: false", ag_empty)
        ag_empty_fm, _ = parse_frontmatter(ag_empty)
        assert ag_empty_fm is not None
        self.assertEqual(list(ag_empty_fm.keys()), ["name", "description", "subagent", "mainAgent", "tools"])
        self.assertEqual(ag_empty_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

        # Direct plan_sync verification for Antigravity key order and non-empty / empty model
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as tmp:
            repo_dir = Path(tmp)
            mgmt_dir = repo_dir / "management"
            tpl_dir = mgmt_dir / "templates" / "workers"
            tpl_dir.mkdir(parents=True, exist_ok=True)
            for lvl in ("high", "middle", "low"):
                (tpl_dir / f"worker-{lvl}.md").write_text(
                    f"---\nname: worker-{lvl}\ndescription: desc {lvl}\n---\n\n# worker-{lvl}\n",
                    encoding="utf-8",
                    newline="\n",
                )
            ctx = AicoContext(
                repo_root=repo_dir,
                management_root=mgmt_dir,
                manifest_path=mgmt_dir / "aico-manifest.json",
                manifest={
                    "tools": ["antigravity"],
                    "worker_models": {
                        "antigravity": {
                            "high": {"model": "pro", "effort": ""},
                            "middle": {"model": "flash", "effort": ""},
                            "low": {"model": "", "effort": ""},
                        }
                    },
                },
            )
            sync_plan = agents_sync.plan_sync(ctx, only="workers")
            written_by_rel = {p.relative_to(repo_dir).as_posix(): content for p, content in sync_plan.writes}
            high_fm, _ = parse_frontmatter(written_by_rel[".agents/agents/worker-high.md"])
            assert high_fm is not None
            self.assertEqual(list(high_fm.keys()), ["name", "description", "model", "subagent", "mainAgent", "tools"])
            self.assertEqual(high_fm["model"], "pro")
            self.assertEqual(high_fm["subagent"], "true")
            self.assertEqual(high_fm["mainAgent"], "false")
            self.assertIn("subagent: true\n", written_by_rel[".agents/agents/worker-high.md"])
            self.assertIn("mainAgent: false\n", written_by_rel[".agents/agents/worker-high.md"])
            self.assertEqual(high_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

            low_fm, _ = parse_frontmatter(written_by_rel[".agents/agents/worker-low.md"])
            assert low_fm is not None
            self.assertEqual(list(low_fm.keys()), ["name", "description", "subagent", "mainAgent", "tools"])
            self.assertNotIn("model", low_fm)
            self.assertNotIn("effort", low_fm)
            self.assertEqual(low_fm["tools"], list(ANTIGRAVITY_WORKER_TOOLS))

        # Copilot uses reasoning-effort instead of effort and omits Antigravity-only fields
        cp_md = _render_markdown_worker(
            "worker-middle", "desc", "# body\n", "claude-opus-5.5", "medium", effort_key="reasoning-effort"
        )
        self.assertIn("model: claude-opus-5.5", cp_md)
        self.assertIn("reasoning-effort: medium", cp_md)
        self.assertNotIn("\neffort:", cp_md)
        self.assertNotIn("subagent:", cp_md)
        self.assertNotIn("mainAgent:", cp_md)

        # validate_manifest produces 0 warnings when antigravity effort == "" and others set
        manifest = {
            "schema_version": 1,
            "aico_version": "0.1.0",
            "source_repository": "",
            "management_root": "management",
            "integration_branch": "main",
            "tools": ["claude", "codex", "antigravity", "copilot"],
            "worker_models": {
                "claude": {
                    "high": {"model": "opus", "effort": "high"},
                    "middle": {"model": "sonnet", "effort": "high"},
                    "low": {"model": "haiku", "effort": "high"},
                },
                "codex": {
                    "high": {"model": "gpt-6.2-astra", "effort": "high"},
                    "middle": {"model": "gpt-6.2-sol", "effort": "medium"},
                    "low": {"model": "gpt-6.2-sol", "effort": "low"},
                },
                "antigravity": {
                    "high": {"model": "pro", "effort": ""},
                    "middle": {"model": "flash", "effort": ""},
                    "low": {"model": "flash_lite", "effort": ""},
                },
                "copilot": {
                    "high": {"model": "gemini-4-neon", "effort": "high"},
                    "middle": {"model": "claude-opus-5.5", "effort": "medium"},
                    "low": {"model": "gpt-6.2-sol", "effort": "low"},
                },
            },
        }
        errs, warns = validate_manifest(manifest)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

        # Optional pr_template backward compatibility (omitted / empty / valid / invalid)
        self.assertNotIn("pr_template", manifest)
        manifest_empty = {**manifest, "pr_template": ""}
        self.assertEqual(validate_manifest(manifest_empty), ([], []))
        manifest_ok = {**manifest, "pr_template": ".github/pull_request_template.md"}
        self.assertEqual(validate_manifest(manifest_ok), ([], []))
        for bad_pt in ("/etc/passwd", "../escape.md", "C:/abs.md", "dir/", 123):
            bad_m = {**manifest, "pr_template": bad_pt}
            b_errs, _ = validate_manifest(bad_m)
            self.assertTrue(b_errs, f"Expected error for pr_template={bad_pt!r}")

    def test_optional_skills_validation_and_resolution(self) -> None:
        from _lib.cli import AicoError
        from _lib.manifest import OPTIONAL_SKILLS, resolve_optional_skills, validate_manifest

        base_manifest = {
            "schema_version": 1,
            "aico_version": "0.2.2",
            "source_repository": "",
            "management_root": "management",
            "integration_branch": "main",
            "tools": ["claude"],
            "worker_models": {
                t: {lvl: {"model": "m", "effort": "low"} for lvl in ("high", "middle", "low")}
                for t in ("claude", "codex", "antigravity", "copilot")
            },
        }
        # Missing optional_skills key is backward-compatible -> all True
        errs, _ = validate_manifest(base_manifest)
        self.assertEqual(errs, [])
        self.assertEqual(resolve_optional_skills(base_manifest), {k: True for k in OPTIONAL_SKILLS})

        # Partial optional_skills with False -> missing keys default to True
        partial = dict(base_manifest, optional_skills={"aico-write-markdown": False, "aico-ticket-pr": False})
        errs, _ = validate_manifest(partial)
        self.assertEqual(errs, [])
        resolved = resolve_optional_skills(partial)
        self.assertFalse(resolved["aico-write-markdown"])
        self.assertFalse(resolved["aico-ticket-pr"])
        self.assertTrue(resolved["aico-archive"])
        self.assertTrue(resolved["aico-feedback"])

        # Unknown skill name -> ERROR
        bad_key = dict(base_manifest, optional_skills={"aico-unknown": False})
        errs, _ = validate_manifest(bad_key)
        self.assertTrue(any("未知のスキル名" in e for e in errs), errs)
        with self.assertRaises(AicoError):
            resolve_optional_skills(bad_key, strict=True)

        # Non-bool values (str / int / None) -> ERROR
        for bad_val in ("false", 0, 1, None):
            bad_type = dict(base_manifest, optional_skills={"aico-write-markdown": bad_val})
            errs, _ = validate_manifest(bad_type)
            self.assertTrue(any("真偽値" in e for e in errs), (bad_val, errs))
            with self.assertRaises(AicoError):
                resolve_optional_skills(bad_type, strict=True)

        # Non-dict optional_skills -> ERROR
        for bad_container in (["aico-write-markdown"], None, "aico-write-markdown"):
            bad_obj = dict(base_manifest, optional_skills=bad_container)
            errs, _ = validate_manifest(bad_obj)
            self.assertTrue(any("オブジェクト" in e for e in errs), (bad_container, errs))

    def test_optional_skill_originals_mixed_conflict_and_missing_skill_md(self) -> None:
        from _lib.manifest import OPTIONAL_SKILLS

        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            opt_dir = repo / "management" / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)

            # Mix single .md and directory-type originals, plus __pycache__ / .pyc noise (ignored)
            for name in ("aico-ticket-pr", "aico-create-runbook", "aico-runbook-run", "aico-archive", "aico-feedback"):
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: {name}\n---\n",
                    encoding="utf-8",
                    newline="\n",
                )
            (opt_dir / "__pycache__").mkdir()
            (opt_dir / "__pycache__" / "junk.pyc").write_bytes(b"\x00\x01")
            (opt_dir / "stale.pyc").write_bytes(b"\x00\x01")

            wm_dir = opt_dir / "aico-write-markdown"
            (wm_dir / "references" / "nested").mkdir(parents=True)
            (wm_dir / "__pycache__").mkdir()
            (wm_dir / "__pycache__" / "ignored.pyc").write_bytes(b"\x00")
            (wm_dir / "ignored.pyo").write_bytes(b"\x00")
            (wm_dir / "SKILL.md").write_text(
                "---\nname: aico-write-markdown\ndescription: wm\n---\n",
                encoding="utf-8",
                newline="\n",
            )
            (wm_dir / "references" / "writing-guide.md").write_text("# Guide\n", encoding="utf-8", newline="\n")
            (wm_dir / "references" / "nested" / "note.md").write_text("# Note\n", encoding="utf-8", newline="\n")

            resolved, errs = agents_sync.resolve_all_optional_skills_originals(
                opt_dir, repo, OPTIONAL_SKILLS, check_encoding=True
            )
            self.assertEqual(errs, [], errs)
            self.assertEqual(set(resolved.keys()), set(OPTIONAL_SKILLS))
            self.assertEqual(list(resolved["aico-feedback"].keys()), ["SKILL.md"])
            self.assertEqual(
                sorted(resolved["aico-write-markdown"].keys()),
                ["SKILL.md", "references/nested/note.md", "references/writing-guide.md"],
            )

            # Conflict: both <name>.md and <name>/ exist -> fail-closed error
            (opt_dir / "aico-write-markdown.md").write_text(
                "---\nname: aico-write-markdown\ndescription: dup\n---\n",
                encoding="utf-8",
                newline="\n",
            )
            fmap_conflict, conflict_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-write-markdown", repo, check_encoding=True
            )
            self.assertEqual(fmap_conflict, {})
            self.assertTrue(any("競合" in e for e in conflict_errs), conflict_errs)

            resolved_part, all_errs = agents_sync.resolve_all_optional_skills_originals(
                opt_dir, repo, OPTIONAL_SKILLS, check_encoding=True
            )
            self.assertNotIn("aico-write-markdown", resolved_part)
            self.assertIn("aico-feedback", resolved_part)
            self.assertTrue(any("競合" in e for e in all_errs), all_errs)
            (opt_dir / "aico-write-markdown.md").unlink()

            # Missing SKILL.md inside directory-type original -> ERROR
            (wm_dir / "SKILL.md").unlink()
            fmap_miss, miss_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-write-markdown", repo, check_encoding=True
            )
            self.assertEqual(fmap_miss, {})
            self.assertTrue(any("SKILL.md が存在しません" in e for e in miss_errs), miss_errs)

            # SKILL.md is a directory instead of a file -> ERROR
            (wm_dir / "SKILL.md").mkdir()
            fmap_dir_md, dir_md_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-write-markdown", repo, check_encoding=True
            )
            self.assertEqual(fmap_dir_md, {})
            self.assertTrue(any("ディレクトリではなくファイル" in e for e in dir_md_errs), dir_md_errs)

            # Neither .md nor dir exists -> ERROR
            fmap_none, none_errs = agents_sync.resolve_optional_skill_original(
                opt_dir, "aico-nonexistent", repo, check_encoding=True
            )
            self.assertEqual(fmap_none, {})
            self.assertTrue(any("退避原本が存在しません" in e for e in none_errs), none_errs)

    def test_diagnose_sync_collects_all_original_errors_without_aborting(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)

            # 1. Valid directory skill + valid single .md skill (must still be planned in writes)
            wm_dir = opt_dir / "aico-write-markdown"
            (wm_dir / "references").mkdir(parents=True)
            (wm_dir / "SKILL.md").write_text("---\nname: aico-write-markdown\ndescription: ok\n---\n", encoding="utf-8", newline="\n")
            (wm_dir / "references" / "writing-guide.md").write_text("# Guide\n", encoding="utf-8", newline="\n")
            (opt_dir / "aico-runbook-run.md").write_text("---\nname: aico-runbook-run\ndescription: ok\n---\n", encoding="utf-8", newline="\n")

            # 2. Conflict (.md and dir both exist)
            (opt_dir / "aico-ticket-pr.md").write_text("---\nname: aico-ticket-pr\ndescription: c1\n---\n", encoding="utf-8", newline="\n")
            (opt_dir / "aico-ticket-pr").mkdir()
            (opt_dir / "aico-ticket-pr" / "SKILL.md").write_text("---\nname: aico-ticket-pr\ndescription: c2\n---\n", encoding="utf-8", newline="\n")

            # 3. Missing SKILL.md
            (opt_dir / "aico-create-runbook" / "references").mkdir(parents=True)
            (opt_dir / "aico-create-runbook" / "references" / "extra.md").write_text("# Extra\n", encoding="utf-8", newline="\n")

            # 4. Non-UTF-8 single .md
            (opt_dir / "aico-archive.md").write_bytes(b"\xff\xfeinvalid-utf8")

            # 5. Directory skill with CRLF, BOM, non-UTF-8, scripts/, forbidden extensions, and symlinks
            fb_dir = opt_dir / "aico-feedback"
            (fb_dir / "references").mkdir(parents=True)
            (fb_dir / "scripts").mkdir(parents=True)
            (fb_dir / "scripts" / "helper.txt").write_text("bad\n", encoding="utf-8", newline="\n")
            (fb_dir / "SKILL.md").write_bytes(b"---\r\nname: aico-feedback\r\ndescription: crlf\r\n---\r\n")
            (fb_dir / "references" / "bom.md").write_bytes(b"\xef\xbb\xbf# BOM\n")
            (fb_dir / "references" / "bad_utf8.md").write_bytes(b"\xff\xfe\x00bad")
            (fb_dir / "references" / "bad.py").write_text("print(1)\n", encoding="utf-8", newline="\n")
            (fb_dir / "references" / "bad.sh").write_text("echo 1\n", encoding="utf-8", newline="\n")

            # 6. Direct stray scripts/ and forbidden ext at optional-skills/ root
            (opt_dir / "scripts").mkdir()
            (opt_dir / "stray.ps1").write_text("Write-Host 1\n", encoding="utf-8", newline="\n")

            outside_file = base / "outside.md"
            outside_file.write_text("# Outside\n", encoding="utf-8", newline="\n")
            symlink_supported = True
            try:
                (fb_dir / "references" / "outside_link.md").symlink_to(outside_file)
                (fb_dir / "references" / "broken_link.md").symlink_to(fb_dir / "references" / "missing_target.md")
            except OSError as exc:
                if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
                    symlink_supported = False
                else:
                    raise

            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={
                    "tools": ["claude"],
                    "optional_skills": {
                        "aico-write-markdown": True,
                        "aico-ticket-pr": True,
                        "aico-create-runbook": True,
                        "aico-runbook-run": True,
                        "aico-archive": True,
                        "aico-feedback": True,
                    },
                },
            )

            # plan_sync(..., collect_errors=True) and diagnose_sync must collect ALL errors without aborting
            plan = agents_sync.plan_sync(ctx, only="skills", collect_errors=True)
            drifts, diag_errs, _ = agents_sync.diagnose_sync(ctx, only="skills")
            self.assertEqual(plan.errors, diag_errs)

            joined = "\n".join(plan.errors)
            self.assertIn("aico-ticket-pr", joined)
            self.assertIn("競合", joined)
            self.assertIn("aico-create-runbook", joined)
            self.assertIn("SKILL.md が存在しません", joined)
            self.assertIn("aico-archive.md", joined)
            self.assertIn("aico-feedback/SKILL.md", joined)
            self.assertIn("CRLF", joined)
            self.assertIn("aico-feedback/references/bom.md", joined)
            self.assertIn("BOM", joined)
            self.assertIn("aico-feedback/references/bad_utf8.md", joined)
            self.assertIn("aico-feedback/references/bad.py", joined)
            self.assertIn("aico-feedback/references/bad.sh", joined)
            self.assertIn("aico-feedback/scripts", joined)
            self.assertIn("optional-skills/scripts", joined)
            self.assertIn("stray.ps1", joined)
            if symlink_supported:
                self.assertIn("outside_link.md", joined)
                self.assertIn("broken_link.md", joined)

            # Valid optional skills were still planned despite errors on other skills
            planned_write_rels = {p.relative_to(repo).as_posix() for p, _ in plan.writes}
            self.assertIn(".agents/skills/aico-write-markdown/SKILL.md", planned_write_rels)
            self.assertIn(".agents/skills/aico-write-markdown/references/writing-guide.md", planned_write_rels)
            self.assertIn(".agents/skills/aico-runbook-run/SKILL.md", planned_write_rels)
            self.assertTrue(drifts)

            # collect_errors=False remains fail-closed
            with self.assertRaises(AicoError):
                agents_sync.plan_sync(ctx, only="skills", collect_errors=False)

    def test_optional_skill_symlink_guards_with_skip(self) -> None:
        from _lib.manifest import AicoContext

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "repo"
            mgmt = repo / "management"
            opt_dir = mgmt / "templates" / "optional-skills"
            opt_dir.mkdir(parents=True)

            outside_dir = base / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "SKILL.md").write_text("---\nname: ext\ndescription: ext\n---\n", encoding="utf-8", newline="\n")
            outside_file = outside_dir / "secret.md"
            outside_file.write_text("# Secret\n", encoding="utf-8", newline="\n")

            create_symlink_or_skip(self, opt_dir / "aico-archive.md", outside_file)
            create_symlink_or_skip(self, opt_dir / "aico-ticket-pr", outside_dir)
            (opt_dir / "aico-feedback").mkdir()
            (opt_dir / "aico-feedback" / "SKILL.md").write_text(
                "---\nname: aico-feedback\ndescription: ok\n---\n",
                encoding="utf-8",
                newline="\n",
            )
            create_symlink_or_skip(self, opt_dir / "aico-feedback" / "broken.md", opt_dir / "aico-feedback" / "missing.md")

            for name in ("aico-write-markdown", "aico-create-runbook", "aico-runbook-run"):
                (opt_dir / f"{name}.md").write_text(
                    f"---\nname: {name}\ndescription: ok\n---\n",
                    encoding="utf-8",
                    newline="\n",
                )

            ctx = AicoContext(
                repo_root=repo,
                management_root=mgmt,
                manifest_path=mgmt / "aico-manifest.json",
                manifest={"tools": ["claude"]},
            )
            _, errs, _ = agents_sync.diagnose_sync(ctx, only="skills")
            joined = "\n".join(errs)
            self.assertIn("aico-archive.md", joined)
            self.assertIn("aico-ticket-pr", joined)
            self.assertIn("aico-feedback/broken.md", joined)
            self.assertIn("リポジトリ外", joined)
            self.assertIn("破損シンボリックリンク", joined)


class TestCliEmitResult(unittest.TestCase):
    def _capture_emit(self, **kwargs) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            rc = cli.emit_result(**kwargs)
        return rc, out.getvalue(), err.getvalue()

    def test_compact_json_default(self) -> None:
        kwargs = {
            "as_json": True,
            "status": "ok",
            "record_id": "20261211-080653-ticket-test",
            "path": "management/04.tickets/t1/index.md",
            "changed_files": ["a.md", "b.md"],
            "warnings": ["警告メッセージ"],
            "errors": [],
            "data": {"count": 2, "nested": {"ok": True}},
        }
        expected = json.dumps(
            cli.build_json_payload(
                status=kwargs["status"],
                record_id=kwargs["record_id"],
                path=kwargs["path"],
                changed_files=kwargs["changed_files"],
                warnings=kwargs["warnings"],
                errors=kwargs["errors"],
                data=kwargs["data"],
            ),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        for extra in ({}, {"pretty": False}):
            rc, out, err = self._capture_emit(**kwargs, **extra)
            self.assertEqual(rc, cli.EXIT_OK)
            self.assertEqual(err, "")
            self.assertTrue(out.endswith("\n"))
            self.assertEqual(out.count("\n"), 1)
            self.assertEqual(out[:-1], expected)
            self.assertNotIn(": ", out)
            self.assertNotIn(", ", out)

    def test_pretty_json_with_and_without_as_json(self) -> None:
        base_kwargs = {
            "pretty": True,
            "status": "ok",
            "record_id": "rec-1",
            "path": "management/index.md",
            "changed_files": ["management/index.md"],
            "warnings": [],
            "errors": [],
            "data": {"items": [1, 2]},
        }
        expected = json.dumps(
            cli.build_json_payload(
                status=base_kwargs["status"],
                record_id=base_kwargs["record_id"],
                path=base_kwargs["path"],
                changed_files=base_kwargs["changed_files"],
                warnings=base_kwargs["warnings"],
                errors=base_kwargs["errors"],
                data=base_kwargs["data"],
            ),
            ensure_ascii=False,
            indent=2,
        ) + "\n"
        for as_json in (True, False):
            rc, out, err = self._capture_emit(as_json=as_json, **base_kwargs)
            self.assertEqual(rc, cli.EXIT_OK)
            self.assertEqual(err, "")
            self.assertEqual(out, expected)
            self.assertGreater(len(out.splitlines()), 1)

    def test_text_output_with_warnings_and_errors(self) -> None:
        rc_ok, out_ok, err_ok = self._capture_emit(
            as_json=False,
            pretty=False,
            status="ok",
            text="完了しました\n",
            warnings=["注意1"],
        )
        self.assertEqual(rc_ok, cli.EXIT_OK)
        self.assertEqual(out_ok, "完了しました\n")
        self.assertEqual(err_ok, "WARN: 注意1\n")

        rc_err, out_err, err_err = self._capture_emit(
            as_json=False,
            pretty=False,
            status="error",
            text="処理に失敗しました",
            warnings=["注意2"],
            errors=["致命的エラー"],
        )
        self.assertEqual(rc_err, cli.EXIT_ERROR)
        self.assertEqual(out_err, "")
        self.assertEqual(err_err, "処理に失敗しました\nWARN: 注意2\nERROR: 致命的エラー\n")


class TestManifestValidation(unittest.TestCase):
    def _make_manifest(
        self,
        *,
        tools: list[str] | None = None,
        worker_models: dict | None = None,
    ) -> dict:
        default_wm = {
            t: {lvl: {"model": "", "effort": ""} for lvl in manifest.WORKER_LEVELS}
            for t in manifest.ALLOWED_TOOLS
        }
        return {
            "schema_version": 1,
            "aico_version": "0.1.0",
            "source_repository": "",
            "management_root": "management",
            "integration_branch": "main",
            "tools": list(manifest.ALLOWED_TOOLS) if tools is None else tools,
            "worker_models": default_wm if worker_models is None else worker_models,
        }

    def test_worker_models_all_unset_aggregates_single_warning(self) -> None:
        data = self._make_manifest()
        errs, warns = manifest.validate_manifest(data)
        self.assertEqual(errs, [])
        self.assertEqual(len(warns), 1)
        self.assertIn("21 件", warns[0])
        self.assertIn("claude: 6, codex: 6, antigravity: 3, copilot: 6", warns[0])

    def test_worker_models_partial_tools_and_fields_aggregates_only_enabled(self) -> None:
        data = self._make_manifest(tools=["claude", "antigravity"])
        data["worker_models"]["claude"]["high"] = {"model": "claude-opus-4-6", "effort": "high"}
        errs, warns = manifest.validate_manifest(data)
        self.assertEqual(errs, [])
        self.assertEqual(len(warns), 1)
        self.assertIn("7 件", warns[0])
        self.assertIn("claude: 4, antigravity: 3", warns[0])
        self.assertNotIn("codex", warns[0])
        self.assertNotIn("copilot", warns[0])

    def test_worker_models_all_configured_emits_no_warnings(self) -> None:
        wm = {
            t: {
                lvl: {
                    "model": f"{t}-{lvl}",
                    "effort": "high" if t in manifest.EFFORT_SUPPORTED_TOOLS else "",
                }
                for lvl in manifest.WORKER_LEVELS
            }
            for t in manifest.ALLOWED_TOOLS
        }
        data = self._make_manifest(worker_models=wm)
        errs, warns = manifest.validate_manifest(data)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    def test_worker_models_invalid_types_and_missing_keys_report_errors(self) -> None:
        # 1. トップレベル必須キー欠損 (worker_models)
        missing_top = self._make_manifest()
        del missing_top["worker_models"]
        errs1, _ = manifest.validate_manifest(missing_top)
        self.assertTrue(any("worker_models" in e for e in errs1), errs1)

        # 2. worker_models 自体が型不正（オブジェクトでない）
        bad_wm_type = self._make_manifest()
        bad_wm_type["worker_models"] = []
        errs2, _ = manifest.validate_manifest(bad_wm_type)
        self.assertTrue(any("worker_models はオブジェクト" in e for e in errs2), errs2)

        # 3. ツールキー欠損 (worker_models.copilot)
        missing_tool = self._make_manifest()
        del missing_tool["worker_models"]["copilot"]
        errs3, _ = manifest.validate_manifest(missing_tool)
        self.assertTrue(any("worker_models.copilot" in e for e in errs3), errs3)

        # 4. level 内必須キー欠損 (model) と型不正 (effort が int)
        bad_level = self._make_manifest()
        del bad_level["worker_models"]["claude"]["high"]["model"]
        bad_level["worker_models"]["claude"]["high"]["effort"] = 123
        errs4, _ = manifest.validate_manifest(bad_level)
        self.assertTrue(any("worker_models.claude.high.model" in e for e in errs4), errs4)
        self.assertTrue(any("worker_models.claude.high.effort" in e for e in errs4), errs4)


class TestDoctorModeResolutionAndFreshness(unittest.TestCase):
    def test_is_inside_git_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            non_git = base / "plain"
            non_git.mkdir()
            self.assertFalse(git_utils.is_inside_git_worktree(non_git))

            repo = setup_installed_repo(base / "repo", integration_branch="main", tools="claude")
            self.assertTrue(git_utils.is_inside_git_worktree(repo))
            self.assertTrue(git_utils.is_inside_git_worktree(repo / "management"))

            with mock.patch.object(git_utils, "is_git_available", return_value=False):
                self.assertFalse(git_utils.is_inside_git_worktree(repo))

    def test_resolve_doctor_mode_priorities_and_edge_cases(self) -> None:
        fn = indexes.resolve_doctor_mode

        # Priority 1: explicit CLI mode
        self.assertEqual(
            fn("main", cli_mode="integration", current_branch="feature/x", env={}),
            indexes.DoctorModeResolution("integration", None, "cli", False),
        )
        self.assertEqual(
            fn("main", cli_mode="pr", current_branch=" feature/x ", env={}),
            indexes.DoctorModeResolution("pr", "feature/x", "cli", False),
        )
        # Integration branch on --mode pr excludes current_branch and falls through to CI or None
        self.assertEqual(
            fn("main", cli_mode="pr", current_branch="main", env={}),
            indexes.DoctorModeResolution("pr", None, "cli", False),
        )
        # pull_request_target + --mode pr picks GITHUB_HEAD_REF even when current_branch == integration
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch="main",
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request_target",
                    "GITHUB_HEAD_REF": " feature/pr-head ",
                    "GITHUB_REF": "refs/heads/main",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/pr-head", "cli", False),
        )
        # Non-refs/heads/ GITHUB_REF (refs/tags/, refs/pull/) or empty after prefix must not be adopted
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_REF": "refs/tags/v1.0.0",
                    "GITHUB_REF_TYPE": "branch",
                    "GITHUB_REF_NAME": "feature/fallback-name",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/fallback-name", "cli", False),
        )
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_REF": "refs/pull/12/merge",
                },
            ),
            indexes.DoctorModeResolution("pr", None, "cli", False),
        )
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_REF": "refs/heads/   ",
                },
            ),
            indexes.DoctorModeResolution("pr", None, "cli", False),
        )
        # GitLab candidates on --mode pr
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITLAB_CI": "true",
                    "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME": "feature/mr",
                    "CI_COMMIT_BRANCH": "feature/commit",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/mr", "cli", False),
        )
        self.assertEqual(
            fn(
                "main",
                cli_mode="pr",
                current_branch=None,
                env={
                    "GITLAB_CI": "true",
                    "CI_COMMIT_BRANCH": "feature/commit",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/commit", "cli", False),
        )
        with self.assertRaises(ValueError):
            fn("main", cli_mode="invalid", env={})

        # Priority 2: non-git, invalid manifest, local branch
        self.assertEqual(
            fn("main", current_branch="feature/x", env={}, in_git_worktree=False),
            indexes.DoctorModeResolution("integration", None, "non_git_fallback", False),
        )
        for bad_integ in (None, "", "   ", 123):
            self.assertEqual(
                fn(bad_integ, current_branch="feature/x", env={}),
                indexes.DoctorModeResolution("integration", None, "invalid_manifest_fallback", False),
            )
        self.assertEqual(
            fn("develop", current_branch=" develop ", env={}),
            indexes.DoctorModeResolution("integration", "develop", "git_branch", False),
        )
        self.assertEqual(
            fn("develop", current_branch="feature/a", env={}),
            indexes.DoctorModeResolution("pr", "feature/a", "git_branch", False),
        )

        # Priority 3: GitHub Actions detached HEAD
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "merge_group"},
            ),
            indexes.DoctorModeResolution("pr", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": "feature/gh-pr",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/gh-pr", "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request",
                    "GITHUB_HEAD_REF": "develop",
                },
            ),
            indexes.DoctorModeResolution("pr", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/tags/v0.1.0"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "v0.1.0"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/develop"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF_TYPE": "branch", "GITHUB_REF_NAME": "develop"},
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        # pull_request_target delegates to GITHUB_REF / fallback instead of unconditional pr
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request_target",
                    "GITHUB_REF": "refs/heads/develop",
                    "GITHUB_HEAD_REF": "feature/fork",
                },
            ),
            indexes.DoctorModeResolution("integration", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITHUB_EVENT_NAME": "pull_request_target",
                    "GITHUB_HEAD_REF": "feature/fork",
                },
            ),
            indexes.DoctorModeResolution("integration", None, "detached_fallback", True),
        )
        # 3e cases
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/pull/99/merge"},
            ),
            indexes.DoctorModeResolution("pr", None, "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/feature/topic"},
            ),
            indexes.DoctorModeResolution("pr", "feature/topic", "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/  "},
            ),
            indexes.DoctorModeResolution("integration", None, "detached_fallback", True),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_REF_TYPE": "branch", "GITHUB_REF_NAME": "feature/name"},
            ),
            indexes.DoctorModeResolution("pr", "feature/name", "github_actions", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "", "GITHUB_HEAD_REF": "feature/unset-ev"},
            ),
            indexes.DoctorModeResolution("pr", "feature/unset-ev", "github_actions", False),
        )

        # Priority 3: GitLab CI detached HEAD
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITLAB_CI": "true",
                    "CI_PIPELINE_SOURCE": "merge_request_event",
                    "CI_MERGE_REQUEST_SOURCE_BRANCH_NAME": "feature/gl-mr",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/gl-mr", "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_MERGE_REQUEST_IID": "42"},
            ),
            indexes.DoctorModeResolution("pr", None, "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_COMMIT_TAG": "v1.2.3"},
            ),
            indexes.DoctorModeResolution("integration", None, "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_COMMIT_BRANCH": "develop"},
            ),
            indexes.DoctorModeResolution("integration", None, "gitlab_ci", False),
        )
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={"GITLAB_CI": "true", "CI_COMMIT_BRANCH": "feature/gl-br"},
            ),
            indexes.DoctorModeResolution("pr", "feature/gl-br", "gitlab_ci", False),
        )

        # Dual CI flags fall through from GitHub to GitLab when GitHub rules don't match
        self.assertEqual(
            fn(
                "develop",
                current_branch=None,
                env={
                    "GITHUB_ACTIONS": "true",
                    "GITLAB_CI": "true",
                    "CI_COMMIT_BRANCH": "feature/dual",
                },
            ),
            indexes.DoctorModeResolution("pr", "feature/dual", "gitlab_ci", False),
        )

        # Standalone CI flags and empty detached HEAD -> Priority 4
        for standalone_env in (
            {},
            {"CI": "true"},
            {"GITHUB_ACTIONS": "true"},
            {"GITLAB_CI": "true"},
        ):
            self.assertEqual(
                fn("develop", current_branch=None, env=standalone_env),
                indexes.DoctorModeResolution("integration", None, "detached_fallback", True),
                standalone_env,
            )

    def test_check_index_freshness_modes_and_backward_compat(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = setup_installed_repo(Path(td) / "fresh_repo", integration_branch="develop", tools="claude")
            t_a = json.loads(
                run_script(
                    repo, "create_ticket.py", "--slug", "alpha", "--title", "Alpha", "--json"
                ).stdout
            )["id"]
            t_b = json.loads(
                run_script(
                    repo, "create_ticket.py", "--slug", "beta", "--title", "Beta", "--json"
                ).stdout
            )["id"]
            self.assertEqual(
                run_script(
                    repo, "create_runbook.py", "--slug", "deploy", "--title", "Deploy"
                ).returncode,
                0,
            )
            rb_rec = json.loads(
                run_script(
                    repo,
                    "create_runbook_record.py",
                    "--runbook",
                    "deploy",
                    "--slug",
                    "run1",
                    "--title",
                    "Run1",
                    "--json",
                ).stdout
            )["id"]

            # Move ticket B to status: done (still unarchived)
            b_index = repo / "management" / "04.tickets" / t_b / "index.md"
            self.assertEqual(
                run_script(
                    repo,
                    "update_frontmatter.py",
                    "--file",
                    str(b_index),
                    "--set",
                    "status=done",
                    "--set",
                    "phase=closing",
                    "--set",
                    "phase_status=done",
                    "--force",
                ).returncode,
                0,
            )
            # Create findings so review/index.md drifts for A, B, and Runbook record
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    t_a,
                    "--slug",
                    "f-a",
                    "--title",
                    "Finding A",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    t_b,
                    "--slug",
                    "f-b",
                    "--title",
                    "Finding B",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(
                    repo,
                    "create_review_finding.py",
                    "--target",
                    f"deploy/{rb_rec}",
                    "--slug",
                    "f-rb",
                    "--title",
                    "Finding RB",
                    "--severity",
                    "minor",
                    "--reviewer",
                    "worker",
                ).returncode,
                0,
            )

            ctx = manifest.resolve_context(
                repo / "management" / "scripts" / "doctor.py",
                str(repo),
            )

            # integration mode checks all global indexes + all review/index.md
            stale_int = indexes.check_index_freshness(ctx, current_branch=None, mode="integration")
            self.assertIn("management/index.md", stale_int)
            self.assertIn("management/04.tickets/index.md", stale_int)
            self.assertIn(f"management/04.tickets/{t_a}/review/index.md", stale_int)
            self.assertIn(f"management/04.tickets/{t_b}/review/index.md", stale_int)
            self.assertIn(f"management/05.runbooks/deploy/records/{rb_rec}/review/index.md", stale_int)

            # pr mode without target_branch skips freshness check
            self.assertEqual(
                indexes.check_index_freshness(ctx, current_branch=None, mode="pr", target_branch=None),
                [],
            )

            # pr mode with target_branch checks only matching ticket's review/index.md
            self.assertEqual(
                indexes.check_index_freshness(
                    ctx, current_branch=None, mode="pr", target_branch=f"feature/{t_a}"
                ),
                [f"management/04.tickets/{t_a}/review/index.md"],
            )
            # Also works for unarchived done ticket matching target_branch
            self.assertEqual(
                indexes.check_index_freshness(
                    ctx, current_branch=None, mode="pr", target_branch=f"feature/{t_b}"
                ),
                [f"management/04.tickets/{t_b}/review/index.md"],
            )

            # Backward compat when mode is omitted
            self.assertEqual(
                indexes.check_index_freshness(ctx, current_branch=f"feature/{t_a}"),
                [f"management/04.tickets/{t_a}/review/index.md"],
            )
            self.assertEqual(
                indexes.check_index_freshness(ctx, current_branch=None),
                stale_int,
            )

            with self.assertRaises(ValueError):
                indexes.check_index_freshness(ctx, current_branch=None, mode="invalid")


if __name__ == "__main__":
    unittest.main()
