"""CLI / E2E tests for install.py, init.py, update.py, upgrade.py, and sequential migrations."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.helpers import (
    INSTALLER_DIR,
    REPO_ROOT,
    SCRIPTS_LIB_ROOT,
    create_symlink_or_skip,
    find_git_bash,
    git,
    init_git_repo,
    make_source_copy,
    parse_json_output,
    run_cmd,
    run_script,
    run_wrapper,
    setup_installed_repo,
    snapshot_tree,
)


def _assert_compact_json_output(
    test_case: unittest.TestCase,
    proc: subprocess.CompletedProcess[str],
) -> dict[str, Any]:
    """Verify 1-line compact JSON output (separators=(',', ':')) and empty stderr."""
    payload = parse_json_output(proc)
    lines = proc.stdout.splitlines()
    test_case.assertEqual(len(lines), 1, proc.stdout)
    test_case.assertTrue(proc.stdout.endswith("\n"), proc.stdout)
    expected = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    test_case.assertEqual(lines[0], expected)
    test_case.assertEqual(proc.stderr, "")
    return payload


def _assert_pretty_json_output(
    test_case: unittest.TestCase,
    proc: subprocess.CompletedProcess[str],
) -> dict[str, Any]:
    """Verify multi-line indent=2 pretty JSON output and empty stderr."""
    payload = parse_json_output(proc)
    lines = proc.stdout.splitlines()
    test_case.assertGreater(len(lines), 1, proc.stdout)
    expected = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    test_case.assertEqual(proc.stdout, expected)
    test_case.assertEqual(proc.stderr, "")
    return payload


def _create_mock_remote_bare_repo(base_dir: Path, versions: list[tuple[str, int, dict[str, str]]]) -> Path:
    """Create a local bare Git repo tagged with vX.Y.Z releases to act as a remote Git URL."""
    base_dir.mkdir(parents=True, exist_ok=True)
    work = base_dir / "work_remote"
    bare = base_dir / "origin.git"
    git(base_dir, "init", "--bare", str(bare))

    for idx, (ver, schema_ver, extra_migrations) in enumerate(versions):
        stage = base_dir / f"stage_{ver}"
        make_source_copy(stage, version=ver, schema_version=schema_ver, strip_git=True)
        for m_name, m_code in extra_migrations.items():
            (stage / "installer" / "migrations" / m_name).write_text(m_code, encoding="utf-8", newline="\n")

        if idx == 0:
            stage.rename(work)
            git(work, "init", "-b", "main")
            git(work, "config", "user.name", "Release")
            git(work, "config", "user.email", "release@example.com")
            git(work, "remote", "add", "origin", str(bare))
        else:
            shutil.rmtree(work / "template")
            shutil.rmtree(work / "installer")
            shutil.copytree(stage / "template", work / "template")
            shutil.copytree(stage / "installer", work / "installer")

        # Marker in AGENTS.md so we can verify managed block updates cleanly
        agents_p = work / "template" / "AGENTS.md"
        agents_txt = agents_p.read_text(encoding="utf-8")
        agents_txt = agents_txt.replace("\n<!-- AICO:END -->", f"\n<!-- version:{ver} -->\n<!-- AICO:END -->")
        agents_p.write_text(agents_txt, encoding="utf-8", newline="\n")

        git(work, "add", "-A")
        git(work, "commit", "-m", f"release: v{ver}")
        git(work, "tag", f"v{ver}")
        git(work, "push", "origin", "main", "--tags")

    return bare


class TestInstallAndInit(unittest.TestCase):
    def test_install_from_three_sources_and_existing_agents_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)

            # Prepare 3 source types: (1) local git clone, (2) .git-less archive, (3) bare remote repo
            src_clone = make_source_copy(base / "src_clone", version="0.1.0", strip_git=False)
            src_archive = make_source_copy(base / "src_archive", version="0.1.0", strip_git=True)
            bare_remote = _create_mock_remote_bare_repo(base / "remote", [("0.1.0", 1, {})])
            remote_url = bare_remote.as_uri()

            # Case 1: local clone + existing AGENTS.md -> preserves outer content, source_repository == ""
            repo1 = init_git_repo(base / "proj1", default_branch="main")
            (repo1 / "AGENTS.md").write_text("# My Project Rules\n\nKeep me intact.\n", encoding="utf-8", newline="\n")
            git(repo1, "add", ".")
            git(repo1, "commit", "-m", "add existing AGENTS.md")

            # Dry-run leaves repo untouched
            snap = snapshot_tree(repo1)
            p_dry = run_cmd(
                [sys.executable, str(src_clone / "installer" / "install.py"), "--dry-run", "--json"],
                repo1,
            )
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertEqual(snapshot_tree(repo1), snap)

            # Actual install from local clone
            p1 = run_cmd(
                [sys.executable, str(src_clone / "installer" / "install.py"), "--json"],
                repo1,
            )
            self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
            agents_after = (repo1 / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("# My Project Rules\n\nKeep me intact.", agents_after)
            self.assertIn("<!-- AICO:BEGIN -->", agents_after)
            # CLAUDE.md must NOT be placed by install.py (delegated to init / sync_agents.py)
            self.assertFalse((repo1 / "CLAUDE.md").exists())
            m1 = json.loads((repo1 / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m1["source_repository"], "")

            # Case 2: .git-less extracted archive -> source_repository == "" (no local path leak!)
            repo2 = init_git_repo(base / "proj2", default_branch="main")
            p2 = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src_archive), "--json"],
                repo2,
            )
            self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
            m2 = json.loads((repo2 / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m2["source_repository"], "")

            # Case 3: remote mock Git URL -> records remote URL in source_repository
            repo3 = init_git_repo(base / "proj3", default_branch="main")
            p3 = run_cmd(
                [
                    sys.executable,
                    str(INSTALLER_DIR / "install.py"),
                    "--source",
                    remote_url,
                    "--ref",
                    "v0.1.0",
                    "--json",
                ],
                repo3,
            )
            self.assertEqual(p3.returncode, 0, p3.stdout + p3.stderr)
            m3 = json.loads((repo3 / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m3["source_repository"], remote_url)

    def test_install_names_the_cause_and_the_fix_of_unusable_context_files(self) -> None:
        bom, cp932 = b"\xef\xbb\xbf", "# 独自の規約\n".encode("cp932")
        block = (REPO_ROOT / "template" / "AGENTS.md").read_bytes()
        encoding_fix = "UTF-8（BOM なし）・LF で保存し直してから再実行してください"
        claude_encoding_fix = "UTF-8（BOM なし）で保存し直してから再実行してください"
        claude_marker_fix = "CLAUDE.md の AIco マーカーを修復するか、不要なマーカー行を削除してから再実行してください"

        def install(repo: Path) -> subprocess.CompletedProcess[str]:
            return run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT)], repo)

        with tempfile.TemporaryDirectory() as td:
            # (label, file, content, cause and fix shown, content after following the fix or None to delete it)
            for label, name, raw, shown, fixed in (
                ("agents", "AGENTS.md", cp932, ("AGENTS.md: UTF-8 として読み込めません", encoding_fix), "# 独自の規約\n".encode()),
                ("claude", "CLAUDE.md", b"@AGENTS.md\n" + cp932, ("CLAUDE.md: UTF-8 として読み込めません", claude_encoding_fix), None),
                ("claude-bom", "CLAUDE.md", bom + b"@AGENTS.md\n", ("CLAUDE.md: UTF-8 BOM が含まれています", claude_encoding_fix), None),
                ("claude-broken-marker", "CLAUDE.md", b"<!-- AICO:BEGIN -->\n@AGENTS.md\n", ("CLAUDE.md の AIco マーカーが破損しています", claude_marker_fix), b"# own\n"),
                ("claude-bad-auto-id", "CLAUDE.md", b"<!-- AICO:AUTO:BEGIN:Bad_Id -->\n<!-- AICO:AUTO:END:Bad_Id -->\n", ("CLAUDE.md の AIco マーカーが破損しています", claude_marker_fix), b"# own\n"),
            ):
                with self.subTest(label):
                    repo = init_git_repo(Path(td) / label)
                    (repo / name).write_bytes(raw)
                    git(repo, "add", "-A")
                    git(repo, "commit", "-m", "docs: own rules")
                    before = snapshot_tree(repo)
                    proc = install(repo)
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    self.assertIn(shown[0], proc.stderr)
                    self.assertIn(f" -> {shown[1]}", proc.stderr)
                    self.assertEqual(snapshot_tree(repo), before)

                    if fixed is None:
                        (repo / name).unlink()
                    else:
                        (repo / name).write_bytes(fixed)
                    git(repo, "commit", "-am", "docs: fixed")
                    proc = install(repo)
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

            # Custom CLAUDE.md and legacy single-line @AGENTS.md pass install.py untouched; only existing managed block stops
            for label, raw, rc in (
                ("crlf", b"@AGENTS.md\r\n", 0),
                ("no-newline", b"@AGENTS.md", 0),
                ("blank-lines", b"\n@AGENTS.md\n\n", 0),
                ("own-rules", b"@AGENTS.md\n\n# own\n", 0),
                ("custom-only", b"# Custom Claude Instructions\r\n", 0),
                ("override-with-trailing", b"<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\nbar\n", 0),
                ("already-managed", b"<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n", 1),
            ):
                with self.subTest(label):
                    repo = init_git_repo(Path(td) / label)
                    (repo / "CLAUDE.md").write_bytes(raw)
                    git(repo, "add", "-A")
                    git(repo, "commit", "-m", "docs: CLAUDE.md")
                    before = snapshot_tree(repo)
                    proc = install(repo)
                    self.assertEqual(proc.returncode, rc, proc.stdout + proc.stderr)
                    self.assertEqual((repo / "CLAUDE.md").read_bytes(), raw)
                    if rc:
                        self.assertIn("CLAUDE.md にすでに <!-- AICO:BEGIN --> が含まれています", proc.stderr)
                        self.assertEqual(snapshot_tree(repo), before)

            # A BOM does not hide the marker of an installed AGENTS.md, and does no harm without one
            for label, raw, rc in (("marker", bom + block, 1), ("plain", bom + "# 独自の規約\n".encode(), 0)):
                with self.subTest(label):
                    repo = init_git_repo(Path(td) / label)
                    (repo / "AGENTS.md").write_bytes(raw)
                    git(repo, "add", "-A")
                    git(repo, "commit", "-m", "docs: AGENTS.md")
                    before = snapshot_tree(repo)
                    proc = install(repo)
                    self.assertEqual(proc.returncode, rc, proc.stdout + proc.stderr)
                    self.assertEqual((repo / "AGENTS.md").read_bytes().count(b"<!-- AICO:BEGIN -->"), 1)
                    if rc:
                        self.assertIn("AGENTS.md にすでに <!-- AICO:BEGIN --> が含まれています", proc.stderr)
                        self.assertEqual(snapshot_tree(repo), before)

    def test_install_custom_management_root_and_all_conflict_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = init_git_repo(base / "custom_proj", default_branch="main")

            # Guard 1: Non-git-root execution fails (exit 1)
            sub = repo / "subdir"
            sub.mkdir()
            p_sub = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT)], sub)
            self.assertEqual(p_sub.returncode, 1)

            # Guard 2: Dirty tree fails without --allow-dirty
            (repo / "dirty.txt").write_text("x\n", encoding="utf-8", newline="\n")
            p_dirty = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT)], repo)
            self.assertEqual(p_dirty.returncode, 1)
            (repo / "dirty.txt").unlink()

            # Guard 3: Custom CLAUDE.md passes install.py untouched and coexists with markers on init
            claude_coexist_repo = init_git_repo(base / "custom_claude_coexist", default_branch="main")
            (claude_coexist_repo / "CLAUDE.md").write_text("# Custom Claude Instructions\n", encoding="utf-8", newline="\n")
            git(claude_coexist_repo, "add", "CLAUDE.md")
            git(claude_coexist_repo, "commit", "-m", "add custom CLAUDE.md")
            p_cl = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT)], claude_coexist_repo)
            self.assertEqual(p_cl.returncode, 0, p_cl.stdout + p_cl.stderr)
            self.assertEqual((claude_coexist_repo / "CLAUDE.md").read_text(encoding="utf-8"), "# Custom Claude Instructions\n")
            p_cl_init = run_wrapper(
                claude_coexist_repo, "init", "--integration-branch", "main", "--tools", "claude,codex", "--json"
            )
            self.assertEqual(p_cl_init.returncode, 0, p_cl_init.stdout + p_cl_init.stderr)
            self.assertEqual(
                (claude_coexist_repo / "CLAUDE.md").read_text(encoding="utf-8"),
                "# Custom Claude Instructions\n\n<!-- AICO:BEGIN -->\n@AGENTS.md\n<!-- AICO:END -->\n",
            )
            p_cl_reinit = run_wrapper(claude_coexist_repo, "init", "--tools", "codex", "--json")
            self.assertEqual(p_cl_reinit.returncode, 0, p_cl_reinit.stdout + p_cl_reinit.stderr)
            self.assertEqual((claude_coexist_repo / "CLAUDE.md").read_text(encoding="utf-8"), "# Custom Claude Instructions\n")

            # Install with custom --management-root
            custom_root = "docs/aico-mgmt"
            p_ok = run_cmd(
                [
                    sys.executable,
                    str(INSTALLER_DIR / "install.py"),
                    "--source",
                    str(REPO_ROOT),
                    "--management-root",
                    custom_root,
                    "--json",
                ],
                repo,
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stdout + p_ok.stderr)
            self.assertIn(f'AICO_DEFAULT_MANAGEMENT_ROOT="{custom_root}"', (repo / "tools" / "aico").read_text(encoding="utf-8"))
            self.assertIn(r'set "AICO_DEFAULT_MANAGEMENT_ROOT=docs\aico-mgmt"', (repo / "tools" / "aico.bat").read_text(encoding="utf-8"))

            # Guard 4: Re-running install.py on already-installed repo fails with zero changes
            git(repo, "add", ".")
            git(repo, "commit", "-m", "install custom root")
            snap_dup = snapshot_tree(repo)
            p_dup = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT), "--management-root", "other-mgmt"],
                repo,
            )
            self.assertEqual(p_dup.returncode, 1)
            self.assertEqual(snapshot_tree(repo), snap_dup)

            # Verify wrapper line endings (aico -> LF, aico.bat -> CRLF) and POSIX exec bit
            sh_path = repo / "tools" / "aico"
            sh_bytes = sh_path.read_bytes()
            bat_bytes = (repo / "tools" / "aico.bat").read_bytes()
            self.assertNotIn(b"\r", sh_bytes)
            if os.name != "nt":
                self.assertNotEqual(sh_path.stat().st_mode & 0o111, 0)
            self.assertIn(b"\r\n", bat_bytes)
            self.assertNotIn(b"\n", bat_bytes.replace(b"\r\n", b""))

            # tools/aico / tools/aico.bat init & doctor work seamlessly with custom management root!
            p_init = run_wrapper(
                repo,
                "init",
                "--integration-branch",
                "main",
                "--tools",
                "claude,codex",
                "--json",
            )
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
            self.assertTrue((repo / "CLAUDE.md").is_file())
            self.assertTrue((repo / ".codex" / "agents" / "worker-high.toml").is_file())
            self.assertFalse((repo / ".github" / "skills").exists())

            # Re-running init removing claude cleans up AIco-managed CLAUDE.md & .claude/skills/
            p_reinit = run_wrapper(repo, "init", "--tools", "codex", "--json")
            self.assertEqual(p_reinit.returncode, 0, p_reinit.stdout + p_reinit.stderr)
            self.assertFalse((repo / "CLAUDE.md").exists())
            self.assertFalse((repo / ".claude" / "skills").exists())

            # Non-TTY init with no args does not hang and --dry-run changes nothing
            snap_init = snapshot_tree(repo)
            p_nontty = run_wrapper(repo, "init", "--dry-run", "--json", stdin_text="")
            self.assertEqual(p_nontty.returncode, 0, p_nontty.stdout + p_nontty.stderr)
            self.assertEqual(snapshot_tree(repo), snap_init)

    def test_install_optional_skills_fail_closed_on_invalid_sources(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = init_git_repo(base / "proj_fail", default_branch="main")
            (repo / "AGENTS.md").write_text("# Custom Header\n", encoding="utf-8", newline="\n")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "add AGENTS.md")
            snap_before = snapshot_tree(repo)

            src_base = make_source_copy(base / "src_clean", version="0.3.0", strip_git=True)

            def _assert_fail_closed(
                case_name: str,
                mutator: Any,
                expected_substrings: list[str],
                forbidden_substrings: list[str] | None = None,
            ) -> None:
                with self.subTest(case=case_name):
                    src_case = base / f"src_{case_name}"
                    shutil.copytree(src_base, src_case)
                    opt_dir = src_case / "template" / "management" / "templates" / "optional-skills"
                    mutator(opt_dir)
                    proc = run_cmd(
                        [sys.executable, str(src_case / "installer" / "install.py"), "--source", str(src_case), "--json"],
                        repo,
                    )
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    payload = parse_json_output(proc)
                    self.assertEqual(payload["status"], "error", payload)
                    joined = "\n".join(payload["errors"])
                    for sub in expected_substrings:
                        self.assertIn(sub, joined, payload)
                    for forbid in (forbidden_substrings or []):
                        self.assertNotIn(forbid, joined, payload)
                    self.assertEqual(snapshot_tree(repo), snap_before)
                    self.assertFalse((repo / "management").exists())
                    self.assertFalse((repo / ".agents").exists())
                    self.assertFalse((repo / "tools").exists())

            _assert_fail_closed(
                "conflict_md_and_dir",
                lambda d: (d / "aico-write-markdown.md").write_text(
                    "---\nname: aico-write-markdown\ndescription: dup\n---\n",
                    encoding="utf-8",
                    newline="\n",
                ),
                ["競合", "aico-write-markdown"],
            )
            _assert_fail_closed(
                "missing_skill_md",
                lambda d: (d / "aico-write-markdown" / "SKILL.md").unlink(),
                ["SKILL.md が存在しません", "aico-write-markdown"],
            )
            _assert_fail_closed(
                "scripts_dir_under_skill",
                lambda d: (
                    (d / "aico-write-markdown" / "scripts").mkdir(),
                    (d / "aico-write-markdown" / "scripts" / "helper.txt").write_text("x\n", encoding="utf-8", newline="\n"),
                ),
                ["scripts/", "禁止"],
            )
            _assert_fail_closed(
                "scripts_dir_at_root",
                lambda d: (
                    (d / "scripts").mkdir(),
                    (d / "scripts" / "helper.txt").write_text("x\n", encoding="utf-8", newline="\n"),
                ),
                ["scripts/", "禁止"],
            )
            _assert_fail_closed(
                "scripts_dir_under_non_aico_dir",
                lambda d: (
                    (d / "extra" / "scripts").mkdir(parents=True),
                    (d / "extra" / "scripts" / "helper.txt").write_text("x\n", encoding="utf-8", newline="\n"),
                ),
                ["extra/scripts", "禁止"],
            )
            _assert_fail_closed(
                "forbidden_ext_top_no_duplicate_error",
                lambda d: (d / "aico-evil.py").write_text("print(1)\n", encoding="utf-8", newline="\n"),
                ["aico-evil.py", "禁止拡張子", ".py"],
                forbidden_substrings=["種別が不正です（ディレクトリではありません）"],
            )
            _assert_fail_closed(
                "forbidden_ext_in_skill_and_non_aico",
                lambda d: (
                    (d / "aico-write-markdown" / "references" / "run.sh").write_text("echo 1\n", encoding="utf-8", newline="\n"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "tool.ps1").write_text("Write-Host 1\n", encoding="utf-8", newline="\n"),
                ),
                ["run.sh", "tool.ps1", "禁止拡張子"],
            )
            _assert_fail_closed(
                "bom_in_skill_md",
                lambda d: (d / "aico-feedback.md").write_bytes(b"\xef\xbb\xbf" + (d / "aico-feedback.md").read_bytes()),
                ["aico-feedback.md", "UTF-8 BOM"],
            )
            _assert_fail_closed(
                "bom_in_dir_skill_reference",
                lambda d: (d / "aico-write-markdown" / "references" / "writing-guide.md").write_bytes(
                    b"\xef\xbb\xbf# Guide\n"
                ),
                ["writing-guide.md", "UTF-8 BOM"],
            )
            _assert_fail_closed(
                "bom_in_non_aico_top_and_subdir",
                lambda d: (
                    (d / "notes.txt").write_bytes(b"\xef\xbb\xbf# Note\n"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "readme.md").write_bytes(b"\xef\xbb\xbf# Sub\n"),
                ),
                ["notes.txt", "extra/readme.md", "UTF-8 BOM"],
            )
            _assert_fail_closed(
                "non_utf8_in_skill_md",
                lambda d: (d / "aico-feedback.md").write_bytes(b"\xff\xfeinvalid-utf8"),
                ["aico-feedback.md", "UTF-8 として読み込めません"],
            )
            _assert_fail_closed(
                "non_utf8_in_dir_skill_reference",
                lambda d: (d / "aico-write-markdown" / "references" / "writing-guide.md").write_bytes(b"\xff\xfe\x00bad"),
                ["writing-guide.md", "UTF-8 として読み込めません"],
            )
            _assert_fail_closed(
                "non_utf8_in_non_aico_top_and_subdir",
                lambda d: (
                    (d / "bad_top.txt").write_bytes(b"\xff\xfetop"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "bad_sub.bin").write_bytes(b"\xff\xfesub"),
                ),
                ["bad_top.txt", "extra/bad_sub.bin", "UTF-8 として読み込めません"],
            )

    def test_install_optional_skills_symlink_guards_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = init_git_repo(base / "proj_sym_fail", default_branch="main")
            snap_before = snapshot_tree(repo)
            src_base = make_source_copy(base / "src_clean", version="0.3.0", strip_git=True)

            outside_file = base / "outside.md"
            outside_file.write_text("# Outside\n", encoding="utf-8", newline="\n")
            outside_dir = base / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "SKILL.md").write_text("---\nname: ext\ndescription: ext\n---\n", encoding="utf-8", newline="\n")

            def _assert_sym_fail(case_name: str, mutator: Any, expected_substrings: list[str]) -> None:
                with self.subTest(case=case_name):
                    src_case = base / f"src_{case_name}"
                    shutil.copytree(src_base, src_case)
                    opt_dir = src_case / "template" / "management" / "templates" / "optional-skills"
                    mutator(opt_dir)
                    proc = run_cmd(
                        [sys.executable, str(src_case / "installer" / "install.py"), "--source", str(src_case), "--json"],
                        repo,
                    )
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    payload = parse_json_output(proc)
                    joined = "\n".join(payload["errors"])
                    for sub in expected_substrings:
                        self.assertIn(sub, joined, payload)
                    self.assertEqual(snapshot_tree(repo), snap_before)
                    self.assertFalse((repo / "management").exists())
                    self.assertFalse((repo / ".agents").exists())

            _assert_sym_fail(
                "external_file_symlink_skill",
                lambda d: (
                    (d / "aico-feedback.md").unlink(),
                    create_symlink_or_skip(self, d / "aico-feedback.md", outside_file),
                ),
                ["aico-feedback.md", "配布元ルート外"],
            )
            _assert_sym_fail(
                "external_dir_symlink_skill",
                lambda d: (
                    shutil.rmtree(d / "aico-write-markdown"),
                    create_symlink_or_skip(self, d / "aico-write-markdown", outside_dir),
                ),
                ["aico-write-markdown", "配布元ルート外"],
            )
            _assert_sym_fail(
                "broken_symlink_in_dir_skill",
                lambda d: create_symlink_or_skip(
                    self,
                    d / "aico-write-markdown" / "references" / "broken.md",
                    d / "aico-write-markdown" / "references" / "missing.md",
                ),
                ["broken.md", "破損シンボリックリンク"],
            )
            _assert_sym_fail(
                "external_symlink_non_aico_file",
                lambda d: create_symlink_or_skip(self, d / "stray_link.md", outside_file),
                ["stray_link.md", "配布元ルート外"],
            )
            _assert_sym_fail(
                "broken_symlink_in_non_aico_dir",
                lambda d: (
                    (d / "extra").mkdir(),
                    create_symlink_or_skip(self, d / "extra" / "broken.md", d / "extra" / "missing.md"),
                ),
                ["extra/broken.md", "破損シンボリックリンク"],
            )
            _assert_sym_fail(
                "circular_dir_symlink",
                lambda d: create_symlink_or_skip(self, d / "aico-write-markdown" / "loop", Path("..")),
                ["loop", "循環参照"],
            )

    def test_install_optional_skills_valid_internal_dir_symlink_consistency(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_sym_ok", version="0.3.0", strip_git=True)
            shared_refs = src / "shared_assets" / "wm_refs"
            shared_refs.mkdir(parents=True)
            shared_extra = src / "shared_assets" / "extra"
            shared_extra.mkdir(parents=True)

            opt_dir = src / "template" / "management" / "templates" / "optional-skills"
            orig_refs = opt_dir / "aico-write-markdown" / "references"
            expected_guide_bytes = (orig_refs / "writing-guide.md").read_bytes()
            shutil.move(str(orig_refs / "writing-guide.md"), str(shared_refs / "writing-guide.md"))
            orig_refs.rmdir()
            create_symlink_or_skip(self, orig_refs, shared_refs)

            (shared_extra / "note.md").write_text("# Extra Note\n", encoding="utf-8", newline="\n")
            (shared_extra / "__pycache__").mkdir()
            (shared_extra / "__pycache__" / "ignored.pyc").write_bytes(b"\x00\x01")
            (shared_extra / "ignored.pyc").write_bytes(b"\x00\x01")
            create_symlink_or_skip(self, opt_dir / "notes", shared_extra)

            repo = init_git_repo(base / "proj_sym_ok", default_branch="main")
            p_inst = run_cmd(
                [sys.executable, str(src / "installer" / "install.py"), "--source", str(src), "--json"],
                repo,
            )
            self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)

            tpl_guide = repo / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            dep_guide = repo / ".agents" / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            tpl_note = repo / "management" / "templates" / "optional-skills" / "notes" / "note.md"
            self.assertTrue(tpl_guide.is_file() and not tpl_guide.is_symlink())
            self.assertTrue(dep_guide.is_file() and not dep_guide.is_symlink())
            self.assertEqual(tpl_guide.read_bytes(), expected_guide_bytes)
            self.assertEqual(dep_guide.read_bytes(), expected_guide_bytes)
            self.assertTrue(tpl_note.is_file())
            self.assertFalse((repo / "management" / "templates" / "optional-skills" / "notes" / "ignored.pyc").exists())
            self.assertFalse((repo / "management" / "templates" / "optional-skills" / "notes" / "__pycache__").exists())

            p_init = run_wrapper(repo, "init", "--integration-branch", "main", "--tools", "claude,codex", "--json")
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
            p_doc = run_script(repo, "doctor.py", "--json")
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout + p_doc.stderr)

    def test_install_json_compact_and_pretty_outputs_including_init_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_json", version="0.3.0", strip_git=True)

            # 1. --json outputs single-line compact JSON
            repo_compact = init_git_repo(base / "proj_compact", default_branch="main")
            p_compact = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--json"],
                repo_compact,
            )
            self.assertEqual(p_compact.returncode, 0, p_compact.stdout + p_compact.stderr)
            d_compact = _assert_compact_json_output(self, p_compact)
            self.assertEqual(d_compact["status"], "ok")
            self.assertEqual(d_compact["data"]["aico_version"], "0.3.0")

            # 2. --pretty alone (without --json) outputs multi-line indent=2 JSON
            repo_pretty = init_git_repo(base / "proj_pretty", default_branch="main")
            p_pretty = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--pretty"],
                repo_pretty,
            )
            self.assertEqual(p_pretty.returncode, 0, p_pretty.stdout + p_pretty.stderr)
            d_pretty = _assert_pretty_json_output(self, p_pretty)
            self.assertEqual(d_pretty["status"], "ok")
            self.assertEqual(d_pretty["data"]["aico_version"], "0.3.0")

            # 3. --init --pretty alone runs init.py --json non-interactively and merges data["init"]
            repo_init = init_git_repo(base / "proj_init_pretty", default_branch="main")
            p_init_pretty = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--init", "--pretty"],
                repo_init,
                stdin_text="",
            )
            self.assertEqual(p_init_pretty.returncode, 0, p_init_pretty.stdout + p_init_pretty.stderr)
            d_init = _assert_pretty_json_output(self, p_init_pretty)
            self.assertIn("init", d_init["data"])
            self.assertIn(d_init["data"]["init"]["status"], ("ok", "warn"))
            self.assertTrue((repo_init / "management" / "index.md").is_file())
            self.assertTrue((repo_init / "management" / "aico-manifest.json").is_file())
            self.assertTrue((repo_init / ".agents" / "skills" / "aico-discuss" / "SKILL.md").is_file())
            self.assertTrue((repo_init / "CLAUDE.md").is_file())

            # 4. Error outputs under --json (1-line compact) and --pretty alone (multi-line indent=2)
            non_git_dir = base / "not_a_git_repo"
            non_git_dir.mkdir()
            git_repo_err = init_git_repo(base / "proj_err", default_branch="main")
            error_cases: list[tuple[str, Path, list[str]]] = [
                ("non_git_dir", non_git_dir, []),
                ("escape_management_root", git_repo_err, ["--management-root", "../escape"]),
            ]
            for case_name, cwd, extra_args in error_cases:
                for flag, asserter in (("--json", _assert_compact_json_output), ("--pretty", _assert_pretty_json_output)):
                    with self.subTest(case=case_name, flag=flag):
                        proc_err = run_cmd(
                            [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), *extra_args, flag],
                            cwd,
                        )
                        self.assertEqual(proc_err.returncode, 1, proc_err.stdout + proc_err.stderr)
                        err_payload = asserter(self, proc_err)
                        self.assertEqual(err_payload["status"], "error", err_payload)
                        self.assertTrue(err_payload["errors"], err_payload)

    def test_install_wrapper_guards_and_messages(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_wrap", version="0.4.0", strip_git=True)

            # 1. Existing tools/aico conflict stops with zero writes
            repo_aico = init_git_repo(base / "proj_existing_aico", default_branch="main")
            (repo_aico / "tools").mkdir()
            (repo_aico / "tools" / "aico").write_text("#!/bin/sh\necho custom\n", encoding="utf-8", newline="\n")
            git(repo_aico, "add", ".")
            git(repo_aico, "commit", "-m", "existing tools/aico")
            snap_aico = snapshot_tree(repo_aico)
            p_aico = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--json"], repo_aico)
            self.assertEqual(p_aico.returncode, 1)
            self.assertIn("tools/aico", "\n".join(parse_json_output(p_aico)["errors"]))
            self.assertEqual(snapshot_tree(repo_aico), snap_aico)
            self.assertFalse((repo_aico / "management").exists())

            # 2. Non-directory tools stops with zero writes
            repo_nondir = init_git_repo(base / "proj_tools_file", default_branch="main")
            (repo_nondir / "tools").write_text("not a dir\n", encoding="utf-8", newline="\n")
            git(repo_nondir, "add", ".")
            git(repo_nondir, "commit", "-m", "tools is file")
            snap_nondir = snapshot_tree(repo_nondir)
            p_nondir = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--json"], repo_nondir)
            self.assertEqual(p_nondir.returncode, 1)
            self.assertEqual(snapshot_tree(repo_nondir), snap_nondir)
            self.assertFalse((repo_nondir / "management").exists())

            # 3. Source template/tools/aico is non-regular file (directory) -> RC=1, zero writes
            src_bad = base / "src_bad_wrapper"
            shutil.copytree(src, src_bad)
            (src_bad / "template" / "tools" / "aico").unlink()
            (src_bad / "template" / "tools" / "aico").mkdir()
            repo_bad_src = init_git_repo(base / "proj_bad_src", default_branch="main")
            snap_bad_src = snapshot_tree(repo_bad_src)
            p_bad_src = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src_bad), "--json"], repo_bad_src)
            self.assertEqual(p_bad_src.returncode, 1)
            self.assertEqual(snapshot_tree(repo_bad_src), snap_bad_src)
            self.assertFalse((repo_bad_src / "management").exists())
            self.assertFalse((repo_bad_src / ".agents").exists())
            self.assertFalse((repo_bad_src / "tools").exists())

            # 4. Already-installed error messages mention tools/aico update and NOT tools/aico.sh
            repo_installed = setup_installed_repo(base / "proj_installed", integration_branch="main", source_dir=src)
            (repo_installed / "management").rename(repo_installed / "management_bak")
            shutil.rmtree(repo_installed / "tools")
            p_re_skill = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--allow-dirty", "--json"],
                repo_installed,
            )
            self.assertEqual(p_re_skill.returncode, 1)
            err_skill = "\n".join(parse_json_output(p_re_skill)["errors"])
            self.assertIn("tools/aico update", err_skill)
            self.assertNotIn("tools/aico.sh", err_skill)

            shutil.rmtree(repo_installed / ".agents" / "skills")
            p_re_agents = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--allow-dirty", "--json"],
                repo_installed,
            )
            self.assertEqual(p_re_agents.returncode, 1)
            err_agents = "\n".join(parse_json_output(p_re_agents)["errors"])
            self.assertIn("tools/aico update", err_agents)
            self.assertNotIn("tools/aico.sh", err_agents)

    def test_install_wrapper_symlink_guards_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_wrap_sym", version="0.4.0", strip_git=True)

            # 1. Broken symlink at target tools/aico -> RC=1, zero changes
            repo_broken = init_git_repo(base / "proj_broken_aico", default_branch="main")
            (repo_broken / "tools").mkdir()
            create_symlink_or_skip(self, repo_broken / "tools" / "aico", repo_broken / "tools" / "missing")
            p_brk = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--allow-dirty", "--json"],
                repo_broken,
            )
            self.assertEqual(p_brk.returncode, 1)
            self.assertIn("tools/aico", "\n".join(parse_json_output(p_brk)["errors"]))
            self.assertTrue((repo_broken / "tools" / "aico").is_symlink())
            self.assertFalse((repo_broken / "management").exists())

            # 2. Source template/tools/aico is a symlink -> RC=1, zero changes
            src_sym = base / "src_sym_aico"
            shutil.copytree(src, src_sym)
            outside_target = base / "outside_aico"
            outside_target.write_text("#!/bin/sh\n", encoding="utf-8", newline="\n")
            (src_sym / "template" / "tools" / "aico").unlink()
            create_symlink_or_skip(self, src_sym / "template" / "tools" / "aico", outside_target)

            repo_src_sym = init_git_repo(base / "proj_src_sym", default_branch="main")
            snap_src_sym = snapshot_tree(repo_src_sym)
            p_src_sym = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src_sym), "--json"],
                repo_src_sym,
            )
            self.assertEqual(p_src_sym.returncode, 1)
            self.assertEqual(snapshot_tree(repo_src_sym), snap_src_sym)
            self.assertFalse((repo_src_sym / "management").exists())
            self.assertFalse((repo_src_sym / ".agents").exists())
            self.assertFalse((repo_src_sym / "tools").exists())


class TestUpdateUpgradeAndMigrations(unittest.TestCase):
    def test_upgrade_preserves_assets_chains_migrations_and_enforces_guards(self) -> None:
        mig_01_02 = """
from pathlib import Path
import json

FROM_VERSION = "0.1.0"
TO_VERSION = "0.2.0"

def check(ctx):
    assert Path(ctx["manifest_path"]).is_file()
    return True

def plan(ctx):
    return ["Record 0.1.0->0.2.0 in migration_trace.json"]

def apply(ctx):
    p = Path(ctx["management_root"]) / "migration_trace.json"
    trace = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else []
    if "0.1.0->0.2.0" not in trace:
        trace.append("0.1.0->0.2.0")
    p.write_text(json.dumps(trace) + "\\n", encoding="utf-8", newline="\\n")
    return [p]

def verify(ctx):
    p = Path(ctx["management_root"]) / "migration_trace.json"
    return "0.1.0->0.2.0" in json.loads(p.read_text(encoding="utf-8"))
"""
        mig_02_03 = """
from pathlib import Path
import json

FROM_VERSION = "0.2.0"
TO_VERSION = "0.3.0"

def check(ctx):
    p = Path(ctx["management_root"]) / "migration_trace.json"
    return p.is_file() and "0.1.0->0.2.0" in json.loads(p.read_text(encoding="utf-8"))

def plan(ctx):
    return ["Append 0.2.0->0.3.0 to migration_trace.json"]

def apply(ctx):
    p = Path(ctx["management_root"]) / "migration_trace.json"
    trace = json.loads(p.read_text(encoding="utf-8"))
    if "0.2.0->0.3.0" not in trace:
        trace.append("0.2.0->0.3.0")
    p.write_text(json.dumps(trace) + "\\n", encoding="utf-8", newline="\\n")
    return [p]

def verify(ctx):
    p = Path(ctx["management_root"]) / "migration_trace.json"
    return json.loads(p.read_text(encoding="utf-8")) == ["0.1.0->0.2.0", "0.2.0->0.3.0"]
"""
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            bare_remote = _create_mock_remote_bare_repo(
                base / "remote",
                [
                    ("0.1.0", 1, {}),
                    ("0.2.0", 1, {"v0.1.0_to_v0.2.0.py": mig_01_02}),
                    ("0.3.0", 2, {"v0.1.0_to_v0.2.0.py": mig_01_02, "v0.2.0_to_v0.3.0.py": mig_02_03}),
                ],
            )
            remote_url = bare_remote.as_uri()

            # Install v0.1.0 from remote into target project
            repo = init_git_repo(base / "target_proj", default_branch="develop")
            (repo / "AGENTS.md").write_text("# Project Custom Header\n\nPreserved across upgrades.\n", encoding="utf-8", newline="\n")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "add custom AGENTS.md")

            self.assertEqual(
                run_cmd(
                    [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", remote_url, "--ref", "v0.1.0"],
                    repo,
                ).returncode,
                0,
            )
            self.assertEqual(
                run_script(repo, "init.py", "--integration-branch", "develop", "--tools", "claude,codex").returncode,
                0,
            )

            # Populate user assets: discussion, custom skill, custom agent, worker_models, obsolete aico skill
            p_disc = run_script(repo, "create_discussion.py", "--slug", "user-note", "--title", "ユーザー議事録", "--json")
            self.assertEqual(p_disc.returncode, 0)
            disc_path = repo / parse_json_output(p_disc)["path"]
            run_script(repo, "rebuild_indexes.py")

            custom_skill = repo / ".agents" / "skills" / "custom-deploy" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text("---\nname: custom-deploy\ndescription: Custom deploy\n---\n\n# custom-deploy\n", encoding="utf-8", newline="\n")

            custom_agent = repo / ".claude" / "agents" / "custom-bot.md"
            custom_agent.write_text("# Custom Bot\n", encoding="utf-8", newline="\n")

            obsolete_skill = repo / ".agents" / "skills" / "aico-obsolete" / "SKILL.md"
            obsolete_skill.parent.mkdir(parents=True)
            obsolete_skill.write_text("---\nname: aico-obsolete\ndescription: Old\n---\n\n# old\n", encoding="utf-8", newline="\n")

            m_path = repo / "management" / "aico-manifest.json"
            m = json.loads(m_path.read_text(encoding="utf-8"))
            m["worker_models"]["claude"]["high"] = {"model": "claude-opus-test", "effort": "high"}
            m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            run_script(repo, "sync_agents.py")

            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: setup v0.1.0 with user assets")

            # 1. --check compares versions without modifying files
            snap_chk = snapshot_tree(repo)
            p_chk = run_script(repo, "update.py", "--check", "--json")
            self.assertEqual(p_chk.returncode, 0, p_chk.stdout + p_chk.stderr)
            d_chk = parse_json_output(p_chk)["data"]
            self.assertEqual(d_chk["current_version"], "0.1.0")
            self.assertEqual(d_chk["target_version"], "0.3.0")
            self.assertTrue(d_chk["update_available"])
            self.assertEqual(snapshot_tree(repo), snap_chk)

            # 2. Guards: dirty tree rejected; feature branch rejected
            (repo / "dirty.tmp").write_text("dirty\n", encoding="utf-8", newline="\n")
            self.assertEqual(run_script(repo, "update.py").returncode, 1)
            (repo / "dirty.tmp").unlink()

            git(repo, "checkout", "-b", "feature/wip")
            self.assertEqual(run_script(repo, "update.py").returncode, 1)
            git(repo, "checkout", "develop")

            # 3. --dry-run makes zero changes
            snap_dry = snapshot_tree(repo)
            p_dry = run_script(repo, "update.py", "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertEqual(len(parse_json_output(p_dry)["data"]["migrations"]), 2)
            self.assertEqual(snapshot_tree(repo), snap_dry)

            # 4. Upgrade v0.1.0 -> v0.3.0 (multi-version chained migrations 0.1.0 -> 0.2.0 -> 0.3.0!)
            p_up = run_script(repo, "update.py", "--json")
            self.assertEqual(p_up.returncode, 0, p_up.stdout + p_up.stderr)
            up_d = parse_json_output(p_up)
            self.assertEqual(up_d["data"]["from_version"], "0.1.0")
            self.assertEqual(up_d["data"]["to_version"], "0.3.0")

            # Verify chained migration execution order
            trace = json.loads((repo / "management" / "migration_trace.json").read_text(encoding="utf-8"))
            self.assertEqual(trace, ["0.1.0->0.2.0", "0.2.0->0.3.0"])

            # Verify ALL user assets preserved & AIco-owned updated
            self.assertTrue(disc_path.is_file())
            self.assertTrue(custom_skill.is_file())
            self.assertFalse((repo / ".claude" / "skills" / "custom-deploy").exists())
            self.assertTrue(custom_agent.is_file())
            self.assertFalse(obsolete_skill.exists())
            agents_txt = (repo / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("# Project Custom Header\n\nPreserved across upgrades.", agents_txt)
            self.assertIn("<!-- version:0.3.0 -->", agents_txt)

            m_after = json.loads(m_path.read_text(encoding="utf-8"))
            self.assertEqual(m_after["aico_version"], "0.3.0")
            self.assertEqual(m_after["schema_version"], 2)
            self.assertEqual(m_after["source_repository"], remote_url)
            self.assertEqual(m_after["worker_models"]["claude"]["high"]["model"], "claude-opus-test")

            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: upgraded to v0.3.0")

            # 5. Same-version re-run is idempotent (0 diffs!)
            p_same = run_script(repo, "update.py", "--json")
            self.assertEqual(p_same.returncode, 0, p_same.stdout + p_same.stderr)
            self.assertEqual(parse_json_output(p_same)["changed_files"], [])

            # 6. Downgrade (--to v0.2.0) is rejected with exit 1
            p_down = run_script(repo, "update.py", "--to", "v0.2.0")
            self.assertEqual(p_down.returncode, 1)

    def test_broken_and_failing_migrations_and_archive_source(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v010 = make_source_copy(base / "src_v010", version="0.1.0", strip_git=True)
            repo = setup_installed_repo(base / "proj", integration_branch="main", source_dir=src_v010)

            # Source archive (no .git) with broken migration chain (0.1.0->0.2.0 and 0.3.0->0.4.0, missing 0.2.0->0.3.0)
            src_broken = make_source_copy(base / "src_broken", version="0.4.0", schema_version=2, strip_git=True)
            (src_broken / "installer" / "migrations" / "v0.1.0_to_v0.2.0.py").write_text(
                'FROM_VERSION="0.1.0"\nTO_VERSION="0.2.0"\ndef check(c): return True\ndef plan(c): return []\ndef apply(c): return []\ndef verify(c): return True\n',
                encoding="utf-8",
                newline="\n",
            )
            (src_broken / "installer" / "migrations" / "v0.3.0_to_v0.4.0.py").write_text(
                'FROM_VERSION="0.3.0"\nTO_VERSION="0.4.0"\ndef check(c): return True\ndef plan(c): return []\ndef apply(c): return []\ndef verify(c): return True\n',
                encoding="utf-8",
                newline="\n",
            )
            p_brk = run_script(repo, "update.py", "--source", str(src_broken), "--json")
            self.assertEqual(p_brk.returncode, 1)
            self.assertIn("途切れています", p_brk.stdout + p_brk.stderr)

            # Source archive with failing migration check() -> stops with exit 1
            src_fail = make_source_copy(base / "src_fail", version="0.2.0", schema_version=1, strip_git=True)
            (src_fail / "installer" / "migrations" / "v0.1.0_to_v0.2.0.py").write_text(
                'FROM_VERSION="0.1.0"\nTO_VERSION="0.2.0"\ndef check(c): return (False, "simulated precheck failure")\ndef plan(c): return ["step"]\ndef apply(c): return []\ndef verify(c): return True\n',
                encoding="utf-8",
                newline="\n",
            )
            p_fail = run_script(repo, "update.py", "--source", str(src_fail), "--json")
            self.assertEqual(p_fail.returncode, 1)
            self.assertIn("simulated precheck failure", p_fail.stdout + p_fail.stderr)
            git(repo, "checkout", "--", ".")

            # Emergency direct upgrade.py execution from .git-less archive (PATCH 0.1.0 -> 0.1.1, no migration needed)
            src_patch = make_source_copy(base / "src_patch", version="0.1.1", schema_version=1, strip_git=True)
            p_em = run_cmd(
                [sys.executable, str(src_patch / "installer" / "upgrade.py"), "--json"],
                repo,
            )
            self.assertEqual(p_em.returncode, 0, p_em.stdout + p_em.stderr)
            m_after = json.loads((repo / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m_after["aico_version"], "0.1.1")

    def test_install_with_init_flag_and_upgrade_removes_obsolete_workflow_reference(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_cur", version="0.1.0", strip_git=True)

            # 1. --init --dry-run --json leaves tree untouched and flags init_planned
            repo_dry = init_git_repo(base / "proj_dry", default_branch="main")
            snap = snapshot_tree(repo_dry)
            p_dry = run_cmd(
                [sys.executable, str(src / "installer" / "install.py"), "--init", "--dry-run", "--json"],
                repo_dry,
            )
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            d_dry = parse_json_output(p_dry)
            self.assertTrue(d_dry["data"].get("init_planned"))
            self.assertEqual(snapshot_tree(repo_dry), snap)

            # 2. --init --json runs install + init and returns single merged JSON
            repo_json = init_git_repo(base / "proj_json", default_branch="main")
            p_json = run_cmd(
                [sys.executable, str(src / "installer" / "install.py"), "--init", "--json"],
                repo_json,
            )
            self.assertEqual(p_json.returncode, 0, p_json.stdout + p_json.stderr)
            d_json = parse_json_output(p_json)
            self.assertIn("init", d_json["data"])
            self.assertTrue((repo_json / "CLAUDE.md").is_file())
            self.assertTrue((repo_json / ".github" / "agents" / "worker-high.agent.md").is_file())

            # 3. --init text mode prints placement + next-steps tutorial guidance
            repo_txt = init_git_repo(base / "proj_txt", default_branch="main")
            p_txt = run_cmd(
                [sys.executable, str(src / "installer" / "install.py"), "--init"],
                repo_txt,
                stdin_text="",
            )
            self.assertEqual(p_txt.returncode, 0, p_txt.stdout + p_txt.stderr)
            self.assertIn("02.tutorial.md", p_txt.stdout)
            self.assertIn("05.worker-models.md", p_txt.stdout)
            self.assertIn("次のステップ:", p_txt.stdout)
            self.assertNotIn("WARN:", p_txt.stderr)

            # 4. Normal install (no --init) prints 01.getting-started.md guidance
            repo_plain = init_git_repo(base / "proj_plain", default_branch="main")
            p_plain = run_cmd(
                [sys.executable, str(src / "installer" / "install.py")],
                repo_plain,
            )
            self.assertEqual(p_plain.returncode, 0, p_plain.stdout + p_plain.stderr)
            self.assertIn("01.getting-started.md", p_plain.stdout)
            self.assertIn("tools/aico init", p_plain.stdout)
            self.assertNotIn("tools/aico.sh", p_plain.stdout)

            # 5. Upgrade removes obsolete 01.manual/workflow-reference.md cleanly and passes doctor
            repo_upg = setup_installed_repo(base / "proj_upg", integration_branch="main", source_dir=src)
            obsolete_ref = repo_upg / "management" / "01.manual" / "workflow-reference.md"
            obsolete_ref.write_text("# Old Workflow Reference\n", encoding="utf-8", newline="\n")
            git(repo_upg, "add", ".")
            git(repo_upg, "commit", "-m", "simulate v0.1.0 with workflow-reference.md")

            src_v2 = make_source_copy(base / "src_v2", version="0.2.0", schema_version=1, strip_git=True)
            p_upg = run_script(repo_upg, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            self.assertEqual(
                json.loads((repo_upg / "management" / "aico-manifest.json").read_text(encoding="utf-8"))["aico_version"],
                "0.2.0",
            )
            self.assertFalse(obsolete_ref.exists())
            for expected in ("index.md", "01.getting-started.md", "02.tutorial.md", "03.cheatsheet.md", "04.user-guide.md", "05.worker-models.md"):
                self.assertTrue((repo_upg / "management" / "01.manual" / expected).is_file())

            # Configure recommended 4-tool settings and verify sync_agents + doctor == 0 warn / 0 error
            m_path = repo_upg / "management" / "aico-manifest.json"
            m_data = json.loads(m_path.read_text(encoding="utf-8"))
            m_data["worker_models"] = {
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
            }
            m_path.write_text(json.dumps(m_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            p_sync = run_script(repo_upg, "sync_agents.py", "--json")
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            ag_high = (repo_upg / ".agents" / "agents" / "worker-high.md").read_text(encoding="utf-8")
            self.assertNotIn("effort:", ag_high)
            self.assertIn("model: pro", ag_high)
            self.assertIn("subagent: true", ag_high)
            self.assertIn("mainAgent: false", ag_high)
            for tname in ("read_file", "edit_file", "write_file", "run_command", "manage_task", "search_web"):
                self.assertIn(f"  - {tname}", ag_high)
            cp_mid = (repo_upg / ".github" / "agents" / "worker-middle.agent.md").read_text(encoding="utf-8")
            self.assertIn("model: claude-opus-5.5", cp_mid)
            self.assertIn("reasoning-effort: medium", cp_mid)
            self.assertNotIn("subagent:", cp_mid)
            p_doc = run_script(repo_upg, "doctor.py", "--strict", "--json")
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout + p_doc.stderr)


    def test_init_pr_template_placement_no_overwrite_and_upgrade_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            repo = setup_installed_repo(base / "prproj", integration_branch="main", source_dir=src_v1)

            # 1. init --pr-template creates file from AIco template when absent
            p_init1 = run_script(
                repo,
                "init.py",
                "--pr-template",
                ".github/pull_request_template.md",
                "--json",
            )
            self.assertEqual(p_init1.returncode, 0, p_init1.stdout + p_init1.stderr)
            d1 = parse_json_output(p_init1)
            self.assertEqual(d1["data"]["pr_template"], ".github/pull_request_template.md")
            self.assertEqual(d1["data"]["pr_template_action"], "created")
            pr_dst = repo / ".github" / "pull_request_template.md"
            self.assertTrue(pr_dst.is_file())
            self.assertEqual(
                pr_dst.read_text(encoding="utf-8"),
                (repo / "management" / "templates" / "pr-template.md").read_text(encoding="utf-8"),
            )

            # 2. Customize project PR template -> re-running init must NOT overwrite it
            custom_body = "## Custom Project PR Template\n\n- [ ] Project check\n"
            pr_dst.write_text(custom_body, encoding="utf-8", newline="\n")
            p_init2 = run_script(
                repo,
                "init.py",
                "--pr-template",
                ".github/pull_request_template.md",
                "--json",
            )
            self.assertEqual(p_init2.returncode, 0, p_init2.stdout + p_init2.stderr)
            d2 = parse_json_output(p_init2)
            self.assertEqual(d2["data"]["pr_template_action"], "kept_existing")
            self.assertEqual(pr_dst.read_text(encoding="utf-8"), custom_body)

            # 3. Upgrade preserves both manifest.pr_template and customized project PR template
            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: configure custom pr template")
            src_v2 = make_source_copy(base / "src_v2", version="0.2.0", schema_version=1, strip_git=True)
            p_upg = run_script(repo, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            m_after = json.loads((repo / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(m_after["aico_version"], "0.2.0")
            self.assertEqual(m_after["pr_template"], ".github/pull_request_template.md")
            self.assertEqual(pr_dst.read_text(encoding="utf-8"), custom_body)

            # 4. Unsafe path and existing directory rejected WITHOUT mutating aico-manifest.json
            manifest_before_bad = (repo / "management" / "aico-manifest.json").read_text(encoding="utf-8")
            p_bad = run_script(repo, "init.py", "--pr-template", "../escape.md", "--json")
            self.assertEqual(p_bad.returncode, 1)
            self.assertEqual((repo / "management" / "aico-manifest.json").read_text(encoding="utf-8"), manifest_before_bad)

            p_dir = run_script(repo, "init.py", "--pr-template", ".github", "--json")
            self.assertEqual(p_dir.returncode, 1)
            self.assertEqual((repo / "management" / "aico-manifest.json").read_text(encoding="utf-8"), manifest_before_bad)

            # 5. Clearing pr_template to "" passes doctor cleanly
            p_clr = run_script(repo, "init.py", "--pr-template", "", "--json")
            self.assertEqual(p_clr.returncode, 0, p_clr.stdout + p_clr.stderr)
            self.assertEqual(parse_json_output(p_clr)["data"]["pr_template_action"], "unset")

    def test_init_rejects_external_symlink_pr_template(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = setup_installed_repo(base / "prsymproj", integration_branch="main")
            manifest_path = repo / "management" / "aico-manifest.json"
            manifest_before = manifest_path.read_text(encoding="utf-8")

            ext_file = base / "outside-pr-template.md"
            ext_file.write_text("## Outside\n", encoding="utf-8", newline="\n")
            ext_link = repo / "ext-pr-link.md"
            create_symlink_or_skip(self, ext_link, ext_file)

            p_sym = run_script(repo, "init.py", "--pr-template", "ext-pr-link.md", "--json")
            self.assertEqual(p_sym.returncode, 1)
            sym_data = parse_json_output(p_sym)
            self.assertTrue(
                any("リポジトリ外を参照しています" in e for e in sym_data["errors"]),
                sym_data,
            )
            self.assertEqual(manifest_path.read_text(encoding="utf-8"), manifest_before)

    def test_install_and_upgrade_normalize_crlf_source_and_emit_crlf_bat(self) -> None:
        def _poison_newlines(src_root: Path) -> None:
            tpl_root = src_root / "template"
            for p in tpl_root.rglob("*"):
                if not p.is_file():
                    continue
                if p.suffix.lower() in {".md", ".py", ".json", ".sh", ".toml"} or p.name in {".gitignore", ".gitattributes", "aico"}:
                    txt = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
                    p.write_bytes(txt.replace("\n", "\r\n").encode("utf-8"))
                elif p.suffix.lower() == ".bat":
                    txt = p.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
                    p.write_bytes(txt.encode("utf-8"))

        def _assert_deployed_newlines(repo_dir: Path) -> None:
            for check_dir in (repo_dir / "management", repo_dir / ".agents" / "skills"):
                for p in check_dir.rglob("*"):
                    if p.is_file() and (p.suffix.lower() in {".md", ".py", ".json", ".sh", ".toml"} or p.name == ".gitignore"):
                        self.assertNotIn(b"\r", p.read_bytes(), f"CRLF leaked into {p}")
            self.assertNotIn(b"\r", (repo_dir / "AGENTS.md").read_bytes())
            self.assertNotIn(b"\r", (repo_dir / ".gitattributes").read_bytes())
            self.assertNotIn(b"\r", (repo_dir / "tools" / "aico").read_bytes())
            bat_raw = (repo_dir / "tools" / "aico.bat").read_bytes()
            self.assertIn(b"\r\n", bat_raw)
            self.assertNotIn(b"\n", bat_raw.replace(b"\r\n", b""))
            self.assertNotIn(b"\r", bat_raw.replace(b"\r\n", b""))

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            src_v2 = make_source_copy(base / "src_v2", version="0.2.0", strip_git=True)
            _poison_newlines(src_v1)
            _poison_newlines(src_v2)

            repo = init_git_repo(base / "crlf_proj", default_branch="main")
            p_inst = run_cmd(
                [sys.executable, str(src_v1 / "installer" / "install.py"), "--source", str(src_v1), "--json"],
                repo,
            )
            self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)
            _assert_deployed_newlines(repo)

            p_init = run_script(repo, "init.py", "--integration-branch", "main", "--tools", "claude,codex", "--json")
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: install from CRLF source")

            # Upgrade from CRLF v0.2.0 source normalizes all assets & passes doctor
            p_upg = run_script(repo, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            _assert_deployed_newlines(repo)
            git(repo, "add", ".")
            git(repo, "commit", "-m", "chore: upgrade from CRLF source")

            # Same-version re-run remains idempotent (0 changed files)
            p_same = run_script(repo, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p_same.returncode, 0, p_same.stdout + p_same.stderr)
            self.assertEqual(parse_json_output(p_same)["changed_files"], [])


    def test_distribution_source_versions_are_consistent_semver(self) -> None:
        semver_re = re.compile(r"^\d+\.\d+\.\d+$")
        manifest = json.loads(
            (REPO_ROOT / "template" / "management" / "aico-manifest.json").read_text(encoding="utf-8")
        )
        manifest_ver = manifest["aico_version"]
        self.assertRegex(manifest_ver, semver_re)

        version_re = re.compile(r'^AICO_VERSION\s*=\s*"([^"]+)"', re.MULTILINE)
        for name in ("install.py", "upgrade.py"):
            src = (INSTALLER_DIR / name).read_text(encoding="utf-8")
            matches = version_re.findall(src)
            self.assertEqual(len(matches), 1, f"{name} must declare AICO_VERSION exactly once")
            self.assertRegex(matches[0], semver_re)
            self.assertEqual(
                matches[0],
                manifest_ver,
                f"installer/{name} AICO_VERSION ({matches[0]}) != template aico_version ({manifest_ver})",
            )

    def test_install_and_upgrade_deploy_scripts_gitignore_without_root_gitignore_or_pycache(self) -> None:
        allow_bc_env = {"PYTHONDONTWRITEBYTECODE": ""}
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)

            # 1. Fresh install with custom management_root and NO root .gitignore
            repo_custom = init_git_repo(base / "custom_no_gi", default_branch="main")
            p_inst = run_cmd(
                [
                    sys.executable,
                    str(INSTALLER_DIR / "install.py"),
                    "--source",
                    str(REPO_ROOT),
                    "--management-root",
                    "ops/aico",
                    "--json",
                ],
                repo_custom,
                env=allow_bc_env,
            )
            self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)
            p_init = run_wrapper(
                repo_custom,
                "init",
                "--integration-branch",
                "main",
                "--tools",
                "claude",
                "--json",
                env=allow_bc_env,
            )
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)

            self.assertFalse((repo_custom / ".gitignore").exists())
            custom_gi = repo_custom / "ops" / "aico" / "scripts" / ".gitignore"
            self.assertTrue(custom_gi.is_file())
            self.assertNotIn(b"\r", custom_gi.read_bytes())
            self.assertIn("__pycache__/", custom_gi.read_text(encoding="utf-8"))

            leaked = [
                p
                for p in (repo_custom / "ops" / "aico" / "scripts").rglob("*")
                if "__pycache__" in p.parts or p.suffix.lower() in {".pyc", ".pyo", ".pyd"}
            ]
            self.assertEqual(leaked, [], f"Bytecode cache leaked on fresh install/init: {leaked}")
            st_out = git(repo_custom, "status", "--short", "--untracked-files=all").stdout
            self.assertNotIn("__pycache__", st_out)
            self.assertNotIn(".pyc", st_out)

            # 2. Upgrade from simulated v0.2.1 (no scripts/.gitignore, tracked .pyc) -> v0.2.2
            src_old = make_source_copy(base / "src_old", version="0.2.1", strip_git=True)
            old_gi = src_old / "template" / "management" / "scripts" / ".gitignore"
            if old_gi.exists():
                old_gi.unlink()
            src_new = make_source_copy(base / "src_new", version="0.2.2", strip_git=True)

            repo_upg = setup_installed_repo(
                base / "upg_pycache",
                integration_branch="main",
                tools="claude",
                source_dir=src_old,
                commit=False,
            )
            # Fill worker_models for claude so baseline doctor warnings are 0
            m_upg_path = repo_upg / "management" / "aico-manifest.json"
            m_upg = json.loads(m_upg_path.read_text(encoding="utf-8"))
            for tier in ("high", "middle", "low"):
                m_upg["worker_models"]["claude"][tier]["model"] = "claude-sonnet-4-6"
                m_upg["worker_models"]["claude"][tier]["effort"] = "medium"
            m_upg_path.write_text(json.dumps(m_upg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            p_sync = run_script(repo_upg, "sync_agents.py", "--json", env=allow_bc_env)
            self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)
            self.assertFalse((repo_upg / "management" / "scripts" / ".gitignore").exists())
            tracked_pyc = repo_upg / "management" / "scripts" / "_lib" / "__pycache__" / "cli.cpython-313.pyc"
            tracked_pyc.parent.mkdir(parents=True, exist_ok=True)
            tracked_pyc.write_bytes(b"\x00\x00")
            git(repo_upg, "add", "-A")
            git(repo_upg, "commit", "-m", "chore: install v0.2.1 with tracked pyc")

            p_upg = run_script(repo_upg, "update.py", "--source", str(src_new), "--json", env=allow_bc_env)
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            upg_d = parse_json_output(p_upg)
            self.assertEqual(upg_d["status"], "warn", upg_d)
            self.assertIn("management/scripts/.gitignore", upg_d["changed_files"])
            self.assertTrue(
                any("バイトコードキャッシュ" in w for w in upg_d["warnings"]),
                upg_d["warnings"],
            )
            self.assertTrue((repo_upg / "management" / "scripts" / ".gitignore").is_file())
            self.assertFalse((repo_upg / ".gitignore").exists())

            p_doc = run_script(repo_upg, "doctor.py", "--json", env=allow_bc_env)
            self.assertEqual(p_doc.returncode, 0, p_doc.stdout + p_doc.stderr)
            doc_d = parse_json_output(p_doc)
            self.assertNotIn("checks", doc_d["data"])
            bc_warnings = [w for w in doc_d["warnings"] if "バイトコードキャッシュ" in w]
            self.assertEqual(len(bc_warnings), 1, doc_d["warnings"])
            self.assertIn("remediations", doc_d["data"])
            self.assertIn(bc_warnings[0], doc_d["data"]["remediations"])
            self.assertIn(
                "git rm -r --cached management/scripts/_lib/__pycache__",
                doc_d["data"]["remediations"][bc_warnings[0]],
            )

            # Text mode update surfaces doctor summary, warnings, and remediation command
            git(repo_upg, "add", "-A")
            git(repo_upg, "commit", "-m", "chore: upgrade to v0.2.2 with tracked pyc remaining")
            p_txt = run_wrapper(repo_upg, "update", "--source", str(src_new), env=allow_bc_env)
            self.assertEqual(p_txt.returncode, 0, p_txt.stdout + p_txt.stderr)
            self.assertIn("doctor 診断結果:", p_txt.stdout)
            self.assertIn("WARN=1, ERROR=0", p_txt.stdout)
            self.assertIn("警告（1件）:", p_txt.stdout)
            self.assertIn("バイトコードキャッシュ", p_txt.stdout)
            self.assertIn("git rm -r --cached management/scripts/_lib/__pycache__", p_txt.stdout)

            # After untracking the cached pyc, text mode reports WARN=0 and omits warning block
            git(repo_upg, "rm", "-r", "--cached", "management/scripts/_lib/__pycache__")
            git(repo_upg, "commit", "-m", "chore: untrack scripts bytecode cache")
            p_clean = run_wrapper(repo_upg, "update", "--source", str(src_new), env=allow_bc_env)
            self.assertEqual(p_clean.returncode, 0, p_clean.stdout + p_clean.stderr)
            self.assertIn("WARN=0, ERROR=0", p_clean.stdout)
            self.assertNotIn("警告（", p_clean.stdout)

    def test_optional_skills_install_upgrade_legacy_migration_and_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_base = make_source_copy(base / "src_base", version="0.3.0", strip_git=True)

            # 1. Fresh install deploys core 15 + default-enabled optional 6 skills (no legacy aico-markdown-write)
            repo_fresh = init_git_repo(base / "fresh_opt", default_branch="main")
            p_inst = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src_base), "--json"],
                repo_fresh,
            )
            self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)
            installed_skills = sorted(p.name for p in (repo_fresh / ".agents" / "skills").iterdir() if p.is_dir())
            self.assertEqual(len(installed_skills), 21, installed_skills)
            self.assertIn("aico-write-markdown", installed_skills)
            self.assertTrue((repo_fresh / ".agents" / "skills" / "aico-write-markdown" / "SKILL.md").is_file())
            self.assertTrue((repo_fresh / ".agents" / "skills" / "aico-write-markdown" / "references" / "writing-guide.md").is_file())
            self.assertNotIn("aico-markdown-write", installed_skills)

            # 2. Disable 2 optional skills, then upgrade to next version -> false settings preserved & not resurrected
            p_init = run_wrapper(
                repo_fresh,
                "init",
                "--integration-branch",
                "main",
                "--tools",
                "claude,codex,copilot",
                "--disable-skills",
                "aico-write-markdown,aico-archive",
                "--json",
            )
            self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
            git(repo_fresh, "add", "-A")
            git(repo_fresh, "commit", "-m", "chore: install with 2 optional skills disabled")

            src_vnext = make_source_copy(base / "src_vnext", version="0.3.1", strip_git=True)
            # Modify an enabled optional skill template to verify update propagates to enabled ones
            fb_tpl_vnext = src_vnext / "template" / "management" / "templates" / "optional-skills" / "aico-feedback.md"
            fb_tpl_vnext.write_text(
                fb_tpl_vnext.read_text(encoding="utf-8") + "\n<!-- v0.3.1 marker -->\n",
                encoding="utf-8",
                newline="\n",
            )
            p_upg = run_script(repo_fresh, "update.py", "--source", str(src_vnext), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            m_after = json.loads((repo_fresh / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertFalse(m_after["optional_skills"]["aico-write-markdown"])
            self.assertFalse(m_after["optional_skills"]["aico-archive"])
            self.assertTrue(m_after["optional_skills"]["aico-feedback"])
            for disabled in ("aico-write-markdown", "aico-archive"):
                self.assertFalse((repo_fresh / ".agents" / "skills" / disabled).exists())
                self.assertFalse((repo_fresh / ".claude" / "skills" / disabled).exists())
                self.assertFalse((repo_fresh / ".github" / "skills" / disabled).exists())
            self.assertIn(
                "<!-- v0.3.1 marker -->",
                (repo_fresh / ".claude" / "skills" / "aico-feedback" / "SKILL.md").read_text(encoding="utf-8"),
            )

            # 3. Legacy v0.2.2 (no optional_skills key, no templates/optional-skills, legacy aico-markdown-write present)
            repo_legacy = setup_installed_repo(
                base / "legacy_opt",
                integration_branch="main",
                tools="claude,codex,copilot",
                source_dir=src_base,
                commit=False,
            )
            m_leg_path = repo_legacy / "management" / "aico-manifest.json"
            m_leg = json.loads(m_leg_path.read_text(encoding="utf-8"))
            m_leg.pop("optional_skills", None)
            m_leg["aico_version"] = "0.2.2"
            m_leg_path.write_text(json.dumps(m_leg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            shutil.rmtree(repo_legacy / "management" / "templates" / "optional-skills")
            for base_dir in (".agents", ".claude", ".github"):
                shutil.rmtree(repo_legacy / base_dir / "skills" / "aico-write-markdown")
                leg_md = repo_legacy / base_dir / "skills" / "aico-markdown-write" / "SKILL.md"
                leg_md.parent.mkdir(parents=True, exist_ok=True)
                leg_md.write_text("---\nname: aico-markdown-write\ndescription: legacy\n---\n", encoding="utf-8")
            git(repo_legacy, "add", "-A")
            git(repo_legacy, "commit", "-m", "chore: simulate legacy v0.2.2 layout")

            # Dry-run upgrade must not modify any file
            snap_before = snapshot_tree(repo_legacy)
            p_dry = run_script(repo_legacy, "update.py", "--source", str(src_vnext), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertEqual(snapshot_tree(repo_legacy), snap_before)

            # Real upgrade fills optional_skills=all True, removes legacy aico-markdown-write, deploys aico-write-markdown
            p_mig = run_script(repo_legacy, "update.py", "--source", str(src_vnext), "--json")
            self.assertEqual(p_mig.returncode, 0, p_mig.stdout + p_mig.stderr)
            m_mig = json.loads(m_leg_path.read_text(encoding="utf-8"))
            self.assertEqual(len(m_mig["optional_skills"]), 6)
            self.assertTrue(all(v is True for v in m_mig["optional_skills"].values()))
            for base_dir in (".agents", ".claude", ".github"):
                self.assertFalse((repo_legacy / base_dir / "skills" / "aico-markdown-write").exists())
                self.assertTrue((repo_legacy / base_dir / "skills" / "aico-write-markdown" / "SKILL.md").is_file())
                self.assertTrue((repo_legacy / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md").is_file())
            p_doc_mig = run_script(repo_legacy, "doctor.py", "--json")
            self.assertEqual(p_doc_mig.returncode, 0, p_doc_mig.stdout + p_doc_mig.stderr)

    def test_upgrade_rejects_explicit_null_optional_skills(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            repo = setup_installed_repo(
                base / "null_opt",
                integration_branch="main",
                tools="claude,codex",
                source_dir=src_v1,
                commit=False,
            )
            m_path = repo / "management" / "aico-manifest.json"
            m_data = json.loads(m_path.read_text(encoding="utf-8"))
            m_data["optional_skills"] = None
            m_raw = json.dumps(m_data, ensure_ascii=False, indent=2) + "\n"
            m_path.write_text(m_raw, encoding="utf-8", newline="\n")
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: broken explicit null optional_skills")

            src_vnext = make_source_copy(base / "src_v2", version="0.2.0", strip_git=True)
            for extra_args in (["--dry-run"], []):
                p_upg = run_script(repo, "update.py", "--source", str(src_vnext), *extra_args, "--json")
                self.assertEqual(p_upg.returncode, 1, p_upg.stdout + p_upg.stderr)
                d_upg = parse_json_output(p_upg)
                self.assertTrue(any("optional_skills" in e for e in d_upg["errors"]), d_upg)
                self.assertFalse(any("ダウングレード" in e for e in d_upg["errors"]), d_upg)
                self.assertEqual(m_path.read_text(encoding="utf-8"), m_raw)

    def test_upgrade_protects_custom_skills_base_compares_core_and_reinjects_overlay(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v0 = make_source_copy(base / "src_v0", version="0.2.0", strip_git=True)
            repo = setup_installed_repo(
                base / "ov_upgrade",
                integration_branch="main",
                tools="claude,codex,copilot",
                source_dir=src_v0,
                commit=False,
            )
            ov_dir = repo / "management" / "custom" / "skills"
            ov_dir.mkdir(parents=True, exist_ok=True)
            rev_ov_text = "## レビュー固有ルール\n\n- セキュリティ観点の追加確認を行う。\n"
            tkt_ov_text = "## 起票固有ルール\n\n- GitHub Issue 番号を併記する。\n"
            fb_ov_text = "## フィードバック固有ルール\n\n- 社内連絡先を記載しない。\n"
            (ov_dir / "aico-review.md").write_text(rev_ov_text, encoding="utf-8", newline="\n")
            (ov_dir / "aico-create-ticket.md").write_text(tkt_ov_text, encoding="utf-8", newline="\n")
            (ov_dir / "aico-feedback.md").write_text(fb_ov_text, encoding="utf-8", newline="\n")

            self.assertEqual(run_script(repo, "sync_agents.py").returncode, 0)
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: configure skill overlays")

            # Prepare v0.3.0 source:
            # - aico-review/SKILL.md is UNCHANGED in base
            # - aico-create-ticket/SKILL.md base IS UPDATED + extra auxiliary file references/extra.md added
            # - aico-feedback.md optional template IS UPDATED
            src_vnext = make_source_copy(base / "src_vnext", version="0.3.0", strip_git=True)
            ct_src = src_vnext / "template" / ".agents" / "skills" / "aico-create-ticket" / "SKILL.md"
            ct_src.write_text(
                ct_src.read_text(encoding="utf-8") + "\n<!-- v0.3.0 core update -->\n",
                encoding="utf-8",
                newline="\n",
            )
            aux_src = src_vnext / "template" / ".agents" / "skills" / "aico-create-ticket" / "references" / "extra.md"
            aux_src.parent.mkdir(parents=True, exist_ok=True)
            aux_src.write_text("# Extra Reference\n", encoding="utf-8", newline="\n")
            fb_src = src_vnext / "template" / "management" / "templates" / "optional-skills" / "aico-feedback.md"
            fb_src.write_text(
                fb_src.read_text(encoding="utf-8") + "\n<!-- v0.3.0 optional update -->\n",
                encoding="utf-8",
                newline="\n",
            )

            # 1. --dry-run must NOT mutate files and must NOT flag unchanged core skill aico-review/SKILL.md
            snap_before = snapshot_tree(repo)
            p_dry = run_script(repo, "update.py", "--source", str(src_vnext), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            dry_res = parse_json_output(p_dry)
            self.assertEqual(snapshot_tree(repo), snap_before)
            self.assertNotIn(".agents/skills/aico-review/SKILL.md", dry_res["changed_files"])
            self.assertIn(".agents/skills/aico-create-ticket/SKILL.md", dry_res["changed_files"])
            self.assertIn(".agents/skills/aico-create-ticket/references/extra.md", dry_res["changed_files"])

            # 2. Real upgrade protects custom/skills/, updates bases + aux file, and re-injects overlays
            p_upg = run_script(repo, "update.py", "--source", str(src_vnext), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            self.assertEqual((ov_dir / "aico-review.md").read_text(encoding="utf-8"), rev_ov_text)
            self.assertEqual((ov_dir / "aico-create-ticket.md").read_text(encoding="utf-8"), tkt_ov_text)
            self.assertEqual((ov_dir / "aico-feedback.md").read_text(encoding="utf-8"), fb_ov_text)

            for base_dir in (".agents", ".claude", ".github"):
                rev_after = (repo / base_dir / "skills" / "aico-review" / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("セキュリティ観点の追加確認を行う。", rev_after)
                ct_after = (repo / base_dir / "skills" / "aico-create-ticket" / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("<!-- v0.3.0 core update -->", ct_after)
                self.assertIn("GitHub Issue 番号を併記する。", ct_after)
                self.assertTrue((repo / base_dir / "skills" / "aico-create-ticket" / "references" / "extra.md").is_file())
                fb_after = (repo / base_dir / "skills" / "aico-feedback" / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("<!-- v0.3.0 optional update -->", fb_after)
                self.assertIn("社内連絡先を記載しない。", fb_after)
            self.assertEqual(run_script(repo, "doctor.py", "--json").returncode, 0)

            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: upgraded to v0.3.0")

            # 3. CRLF in existing core SKILL.md (with valid overlay) IS detected and normalized on upgrade
            rev_skill_p = repo / ".agents" / "skills" / "aico-review" / "SKILL.md"
            rev_skill_p.write_bytes(rev_skill_p.read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8"))
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: introduce CRLF into aico-review SKILL.md")

            src_vnext2 = make_source_copy(base / "src_vnext2", version="0.3.1", strip_git=True)
            p_dry_crlf = run_script(repo, "update.py", "--source", str(src_vnext2), "--dry-run", "--json")
            self.assertEqual(p_dry_crlf.returncode, 0, p_dry_crlf.stdout + p_dry_crlf.stderr)
            self.assertIn(".agents/skills/aico-review/SKILL.md", parse_json_output(p_dry_crlf)["changed_files"])

            p_upg_crlf = run_script(repo, "update.py", "--source", str(src_vnext2), "--json")
            self.assertEqual(p_upg_crlf.returncode, 0, p_upg_crlf.stdout + p_upg_crlf.stderr)
            rev_raw_after = rev_skill_p.read_bytes()
            self.assertNotIn(b"\r", rev_raw_after)
            self.assertIn("セキュリティ観点の追加確認を行う。", rev_raw_after.decode("utf-8"))
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: upgraded to v0.3.1")

            # 4. Corrupted AICO:OVERRIDE marker in existing core SKILL.md -> fail-closed with ZERO file modifications
            rev_skill_p.write_text(
                rev_skill_p.read_text(encoding="utf-8") + "corrupted trailing line\n",
                encoding="utf-8",
                newline="\n",
            )
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: corrupt aico-review AICO:OVERRIDE marker")

            src_vnext3 = make_source_copy(base / "src_vnext3", version="0.3.2", strip_git=True)
            agents_src3 = src_vnext3 / "template" / "AGENTS.md"
            agents_src3.write_text(
                agents_src3.read_text(encoding="utf-8").replace("<!-- AICO:END -->", "\n<!-- v0.3.2 note -->\n<!-- AICO:END -->"),
                encoding="utf-8",
                newline="\n",
            )
            snap_corrupt = snapshot_tree(repo)
            p_fail = run_script(repo, "update.py", "--source", str(src_vnext3), "--json")
            self.assertEqual(p_fail.returncode, 1, p_fail.stdout + p_fail.stderr)
            d_fail = parse_json_output(p_fail)
            self.assertTrue(any("AICO:OVERRIDE" in e for e in d_fail["errors"]), d_fail)
            self.assertFalse(any("ダウングレード" in e for e in d_fail["errors"]), d_fail)
            self.assertEqual(snapshot_tree(repo), snap_corrupt)

            # 5. [Finding 005] Non-UTF-8 corrupted enabled optional skill SKILL.md -> fail-closed with ZERO file modifications
            git(repo, "checkout", "--", ".agents/skills/aico-review/SKILL.md")
            git(repo, "reset", "--hard", "HEAD~1")
            fb_skill_p = repo / ".agents" / "skills" / "aico-feedback" / "SKILL.md"
            fb_skill_p.write_bytes(b"\xff\xfeinvalid-utf8-bytes")
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: corrupt enabled optional skill with non-utf8 bytes")

            snap_non_utf8 = snapshot_tree(repo)
            p_fail_opt = run_script(repo, "update.py", "--source", str(src_vnext3), "--json")
            self.assertEqual(p_fail_opt.returncode, 1, p_fail_opt.stdout + p_fail_opt.stderr)
            d_fail_opt = parse_json_output(p_fail_opt)
            self.assertTrue(any("UTF-8" in e for e in d_fail_opt["errors"]), d_fail_opt)
            self.assertFalse(any("ダウングレード" in e for e in d_fail_opt["errors"]), d_fail_opt)
            self.assertEqual(snapshot_tree(repo), snap_non_utf8)

    def test_upgrade_migrates_legacy_single_file_write_markdown_to_dir_layout(self) -> None:
        legacy_wm_text = (
            "---\n"
            "name: aico-write-markdown\n"
            "description: legacy v0.3.0 single-file write-markdown\n"
            "---\n\n"
            "# aico-write-markdown\n\n"
            "LEGACY_V030_SINGLE_FILE_MARKER\n"
        )

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v030 = make_source_copy(base / "src_v030", version="0.3.0", strip_git=True)
            src_vnext = make_source_copy(base / "src_v031", version="0.3.1", strip_git=True)

            def _setup_v030_single_file_repo(repo_dir: Path, *, disable_wm: bool = False, overlay_text: str | None = None) -> Path:
                repo = setup_installed_repo(
                    repo_dir,
                    integration_branch="main",
                    tools="claude,codex,copilot",
                    source_dir=src_v030,
                    commit=False,
                )
                opt_dir = repo / "management" / "templates" / "optional-skills"
                shutil.rmtree(opt_dir / "aico-write-markdown")
                (opt_dir / "aico-write-markdown.md").write_text(legacy_wm_text, encoding="utf-8", newline="\n")

                if overlay_text is not None:
                    ov_dir = repo / "management" / "custom" / "skills"
                    ov_dir.mkdir(parents=True, exist_ok=True)
                    (ov_dir / "aico-write-markdown.md").write_text(overlay_text, encoding="utf-8", newline="\n")

                if disable_wm:
                    p_dis = run_script(repo, "init.py", "--disable-skills", "aico-write-markdown", "--json")
                    self.assertEqual(p_dis.returncode, 0, p_dis.stdout + p_dis.stderr)
                else:
                    p_sync = run_script(repo, "sync_agents.py", "--json")
                    self.assertEqual(p_sync.returncode, 0, p_sync.stdout + p_sync.stderr)

                m_path = repo / "management" / "aico-manifest.json"
                m_data = json.loads(m_path.read_text(encoding="utf-8"))
                self.assertEqual(m_data["aico_version"], "0.3.0")
                git(repo, "add", "-A")
                git(repo, "commit", "-m", "chore: simulate v0.3.0 single-file aico-write-markdown")
                return repo

            expected_skill_bytes = (
                src_vnext / "template" / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "SKILL.md"
            ).read_bytes()
            expected_guide_bytes = (
                src_vnext / "template" / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            ).read_bytes()

            # Case 1: Enabled -> --dry-run is non-mutating, real upgrade removes old .md and deploys 2-layer dir
            repo_en = _setup_v030_single_file_repo(base / "v030_enabled")
            self.assertFalse((repo_en / ".agents" / "skills" / "aico-write-markdown" / "references").exists())

            snap_en = snapshot_tree(repo_en)
            p_dry = run_script(repo_en, "update.py", "--source", str(src_vnext), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertEqual(snapshot_tree(repo_en), snap_en)

            p_upg_en = run_script(repo_en, "update.py", "--source", str(src_vnext), "--json")
            self.assertEqual(p_upg_en.returncode, 0, p_upg_en.stdout + p_upg_en.stderr)
            self.assertFalse((repo_en / "management" / "templates" / "optional-skills" / "aico-write-markdown.md").exists())
            self.assertEqual(
                (repo_en / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "SKILL.md").read_bytes(),
                expected_skill_bytes,
            )
            self.assertEqual(
                (repo_en / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md").read_bytes(),
                expected_guide_bytes,
            )
            for base_dir in (".agents", ".claude", ".github"):
                self.assertEqual(
                    (repo_en / base_dir / "skills" / "aico-write-markdown" / "SKILL.md").read_bytes(),
                    expected_skill_bytes,
                )
                self.assertEqual(
                    (repo_en / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md").read_bytes(),
                    expected_guide_bytes,
                )
            self.assertEqual(run_script(repo_en, "doctor.py", "--json").returncode, 0)

            # Case 2: Overlay configured -> old .md removed, new SKILL.md updated + overlay re-injected, references/ deployed, doctor OK
            ov_text = "## プロジェクト固有 Markdown ルール\n\n- 箇条書きの句点は統一する。\n"
            repo_ov = _setup_v030_single_file_repo(base / "v030_overlay", overlay_text=ov_text)
            self.assertIn(
                "LEGACY_V030_SINGLE_FILE_MARKER",
                (repo_ov / ".agents" / "skills" / "aico-write-markdown" / "SKILL.md").read_text(encoding="utf-8"),
            )

            p_upg_ov = run_script(repo_ov, "update.py", "--source", str(src_vnext), "--json")
            self.assertEqual(p_upg_ov.returncode, 0, p_upg_ov.stdout + p_upg_ov.stderr)
            self.assertFalse((repo_ov / "management" / "templates" / "optional-skills" / "aico-write-markdown.md").exists())
            self.assertEqual(
                (repo_ov / "management" / "custom" / "skills" / "aico-write-markdown.md").read_text(encoding="utf-8"),
                ov_text,
            )
            for base_dir in (".agents", ".claude", ".github"):
                skill_text = (repo_ov / base_dir / "skills" / "aico-write-markdown" / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotIn("LEGACY_V030_SINGLE_FILE_MARKER", skill_text)
                self.assertIn("references/writing-guide.md", skill_text)
                self.assertIn("<!-- AICO:OVERRIDE:BEGIN -->", skill_text)
                self.assertIn("- 箇条書きの句点は統一する。", skill_text)
                guide_path = repo_ov / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
                self.assertEqual(guide_path.read_bytes(), expected_guide_bytes)
                self.assertNotIn("AICO:OVERRIDE", guide_path.read_text(encoding="utf-8"))
            self.assertEqual(run_script(repo_ov, "doctor.py", "--json").returncode, 0)

            # Case 3: Disabled -> backup updated to new dir, false & undeployed preserved, then init --enable-skills restores 2 layers
            repo_dis = _setup_v030_single_file_repo(base / "v030_disabled", disable_wm=True)
            p_upg_dis = run_script(repo_dis, "update.py", "--source", str(src_vnext), "--json")
            self.assertEqual(p_upg_dis.returncode, 0, p_upg_dis.stdout + p_upg_dis.stderr)
            self.assertFalse((repo_dis / "management" / "templates" / "optional-skills" / "aico-write-markdown.md").exists())
            self.assertEqual(
                (repo_dis / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "SKILL.md").read_bytes(),
                expected_skill_bytes,
            )
            self.assertEqual(
                (repo_dis / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md").read_bytes(),
                expected_guide_bytes,
            )
            m_dis = json.loads((repo_dis / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertFalse(m_dis["optional_skills"]["aico-write-markdown"])
            for base_dir in (".agents", ".claude", ".github"):
                self.assertFalse((repo_dis / base_dir / "skills" / "aico-write-markdown").exists())
            self.assertEqual(run_script(repo_dis, "doctor.py", "--json").returncode, 0)

            # Subsequent init --enable-skills restores both SKILL.md and references/writing-guide.md
            p_reen = run_script(repo_dis, "init.py", "--enable-skills", "aico-write-markdown", "--json")
            self.assertEqual(p_reen.returncode, 0, p_reen.stdout + p_reen.stderr)
            for base_dir in (".agents", ".claude", ".github"):
                self.assertEqual(
                    (repo_dis / base_dir / "skills" / "aico-write-markdown" / "SKILL.md").read_bytes(),
                    expected_skill_bytes,
                )
                self.assertEqual(
                    (repo_dis / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md").read_bytes(),
                    expected_guide_bytes,
                )
            self.assertEqual(run_script(repo_dis, "doctor.py", "--json").returncode, 0)

    def test_upgrade_optional_skills_fail_closed_on_invalid_sources(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            src_v2_base = make_source_copy(base / "src_v2_clean", version="0.2.0", strip_git=True)

            base_repo = setup_installed_repo(
                base / "base_proj",
                integration_branch="main",
                tools="claude,codex,copilot",
                source_dir=src_v1,
            )
            snap_clean_repo = snapshot_tree(base_repo)

            def _assert_src_fail(
                case_name: str,
                mutator: Any,
                expected_substrings: list[str],
                forbidden_substrings: list[str] | None = None,
            ) -> None:
                with self.subTest(side="source", case=case_name):
                    src_case = base / f"src_bad_{case_name}"
                    shutil.copytree(src_v2_base, src_case)
                    mutator(src_case / "template" / "management" / "templates" / "optional-skills")
                    proc = run_script(base_repo, "update.py", "--source", str(src_case), "--json")
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    payload = parse_json_output(proc)
                    joined = "\n".join(payload["errors"])
                    for sub in expected_substrings:
                        self.assertIn(sub, joined, payload)
                    for forbid in (forbidden_substrings or []):
                        self.assertNotIn(forbid, joined, payload)
                    self.assertEqual(snapshot_tree(base_repo), snap_clean_repo)

            # Part A: Invalid distribution source optional-skills
            _assert_src_fail(
                "conflict_md_and_dir",
                lambda d: (d / "aico-write-markdown.md").write_text(
                    "---\nname: aico-write-markdown\ndescription: dup\n---\n",
                    encoding="utf-8",
                    newline="\n",
                ),
                ["競合", "aico-write-markdown"],
            )
            _assert_src_fail(
                "missing_skill_md",
                lambda d: (d / "aico-write-markdown" / "SKILL.md").unlink(),
                ["SKILL.md が存在しません", "aico-write-markdown"],
            )
            _assert_src_fail(
                "scripts_dir_under_skill",
                lambda d: (
                    (d / "aico-write-markdown" / "scripts").mkdir(),
                    (d / "aico-write-markdown" / "scripts" / "x.txt").write_text("x\n", encoding="utf-8", newline="\n"),
                ),
                ["scripts/", "禁止"],
            )
            _assert_src_fail(
                "scripts_dir_under_non_aico",
                lambda d: (
                    (d / "extra" / "scripts").mkdir(parents=True),
                    (d / "extra" / "scripts" / "x.txt").write_text("x\n", encoding="utf-8", newline="\n"),
                ),
                ["extra/scripts", "禁止"],
            )
            _assert_src_fail(
                "forbidden_ext_top_no_duplicate_error",
                lambda d: (d / "aico-evil.py").write_text("print(1)\n", encoding="utf-8", newline="\n"),
                ["aico-evil.py", "禁止拡張子", ".py"],
                forbidden_substrings=["種別が不正です（ディレクトリではありません）"],
            )
            _assert_src_fail(
                "forbidden_ext_in_skill_and_non_aico",
                lambda d: (
                    (d / "aico-write-markdown" / "references" / "x.sh").write_text("echo 1\n", encoding="utf-8", newline="\n"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "x.ps1").write_text("Write-Host 1\n", encoding="utf-8", newline="\n"),
                ),
                ["x.sh", "x.ps1", "禁止拡張子"],
            )
            _assert_src_fail(
                "bom_in_skill_md",
                lambda d: (d / "aico-feedback.md").write_bytes(b"\xef\xbb\xbf" + (d / "aico-feedback.md").read_bytes()),
                ["aico-feedback.md", "UTF-8 BOM"],
            )
            _assert_src_fail(
                "bom_in_non_aico_top_and_subdir",
                lambda d: (
                    (d / "notes.txt").write_bytes(b"\xef\xbb\xbf# Note\n"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "readme.md").write_bytes(b"\xef\xbb\xbf# Sub\n"),
                ),
                ["notes.txt", "extra/readme.md", "UTF-8 BOM"],
            )
            _assert_src_fail(
                "non_utf8_in_skill_and_non_aico",
                lambda d: (
                    (d / "aico-feedback.md").write_bytes(b"\xff\xfeskill"),
                    (d / "notes.txt").write_bytes(b"\xff\xfetop"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "bad.bin").write_bytes(b"\xff\xfesub"),
                ),
                ["aico-feedback.md", "notes.txt", "extra/bad.bin", "UTF-8 として読み込めません"],
            )

            # Part B: Invalid existing target management/templates/optional-skills
            def _assert_target_fail(
                case_name: str,
                mutator: Any,
                expected_substrings: list[str],
                forbidden_substrings: list[str] | None = None,
                *,
                direct_upgrade: bool = False,
            ) -> None:
                with self.subTest(side="target", case=case_name):
                    repo_case = base / f"repo_bad_{case_name}"
                    shutil.copytree(base_repo, repo_case)
                    mutator(repo_case / "management" / "templates" / "optional-skills")
                    git(repo_case, "add", "-A")
                    git(repo_case, "commit", "-m", f"chore: corrupt target optional-skills ({case_name})")
                    snap_case = snapshot_tree(repo_case)

                    if direct_upgrade:
                        proc = run_cmd(
                            [sys.executable, str(src_v2_base / "installer" / "upgrade.py"), "--source", str(src_v2_base), "--json"],
                            repo_case,
                        )
                    else:
                        proc = run_script(repo_case, "update.py", "--source", str(src_v2_base), "--json")
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    payload = parse_json_output(proc)
                    joined = "\n".join(payload["errors"])
                    for sub in expected_substrings:
                        self.assertIn(sub, joined, payload)
                    for forbid in (forbidden_substrings or []):
                        self.assertNotIn(forbid, joined, payload)
                    self.assertEqual(snapshot_tree(repo_case), snap_case)

            _assert_target_fail(
                "conflict_md_and_dir",
                lambda d: (d / "aico-write-markdown.md").write_text(
                    "---\nname: aico-write-markdown\ndescription: dup\n---\n",
                    encoding="utf-8",
                    newline="\n",
                ),
                ["競合", "aico-write-markdown"],
                direct_upgrade=True,
            )
            _assert_target_fail(
                "missing_skill_md",
                lambda d: (d / "aico-write-markdown" / "SKILL.md").unlink(),
                ["SKILL.md が存在しません", "aico-write-markdown"],
            )
            _assert_target_fail(
                "scripts_dir_under_skill_and_non_aico",
                lambda d: (
                    (d / "aico-write-markdown" / "scripts").mkdir(),
                    (d / "aico-write-markdown" / "scripts" / "x.txt").write_text("x\n", encoding="utf-8", newline="\n"),
                    (d / "extra" / "scripts").mkdir(parents=True),
                    (d / "extra" / "scripts" / "y.txt").write_text("y\n", encoding="utf-8", newline="\n"),
                ),
                ["aico-write-markdown/scripts", "extra/scripts", "禁止"],
            )
            _assert_target_fail(
                "forbidden_ext_top_no_duplicate_error",
                lambda d: (
                    (d / "aico-evil.py").write_text("print(1)\n", encoding="utf-8", newline="\n"),
                    (d / "aico-write-markdown" / "references" / "x.bat").write_text("echo off\n", encoding="utf-8", newline="\n"),
                ),
                ["aico-evil.py", "x.bat", "禁止拡張子"],
                forbidden_substrings=["種別が不正です（ディレクトリではありません）"],
            )
            _assert_target_fail(
                "non_utf8_in_skill_and_non_aico",
                lambda d: (
                    (d / "aico-feedback.md").write_bytes(b"\xff\xfetarget"),
                    (d / "aico-write-markdown" / "references" / "writing-guide.md").write_bytes(b"\xff\xferef"),
                    (d / "stray.txt").write_bytes(b"\xff\xfestray"),
                    (d / "extra").mkdir(),
                    (d / "extra" / "bad.bin").write_bytes(b"\xff\xfesub"),
                ),
                ["aico-feedback.md", "writing-guide.md", "stray.txt", "extra/bad.bin", "UTF-8 として読み込めません"],
            )

            # Target BOM is tolerated (reject_bom=False) and repaired by Mirror replacement
            repo_bom = base / "repo_target_bom"
            shutil.copytree(base_repo, repo_bom)
            fb_bom = repo_bom / "management" / "templates" / "optional-skills" / "aico-feedback.md"
            fb_bom.write_bytes(b"\xef\xbb\xbf" + fb_bom.read_bytes())
            git(repo_bom, "add", "-A")
            git(repo_bom, "commit", "-m", "chore: introduce BOM into target backup template")
            p_bom_ok = run_script(repo_bom, "update.py", "--source", str(src_v2_base), "--json")
            self.assertEqual(p_bom_ok.returncode, 0, p_bom_ok.stdout + p_bom_ok.stderr)
            self.assertFalse(fb_bom.read_bytes().startswith(b"\xef\xbb\xbf"))
            self.assertEqual(run_script(repo_bom, "doctor.py", "--json").returncode, 0)

    def test_upgrade_optional_skills_symlink_guards_and_internal_consistency_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            src_v2_base = make_source_copy(base / "src_v2_clean", version="0.2.0", strip_git=True)

            base_repo = setup_installed_repo(
                base / "base_sym_proj",
                integration_branch="main",
                tools="claude,codex",
                source_dir=src_v1,
            )
            snap_clean_repo = snapshot_tree(base_repo)

            outside_file = base / "outside.md"
            outside_file.write_text("# Outside\n", encoding="utf-8", newline="\n")
            outside_dir = base / "outside_dir"
            outside_dir.mkdir()
            (outside_dir / "SKILL.md").write_text("---\nname: ext\ndescription: ext\n---\n", encoding="utf-8", newline="\n")

            # Part A: Distribution source invalid symlinks -> fail-closed
            def _assert_src_sym_fail(case_name: str, mutator: Any, expected_substrings: list[str]) -> None:
                with self.subTest(side="source_symlink", case=case_name):
                    src_case = base / f"src_sym_{case_name}"
                    shutil.copytree(src_v2_base, src_case)
                    mutator(src_case / "template" / "management" / "templates" / "optional-skills")
                    proc = run_script(base_repo, "update.py", "--source", str(src_case), "--json")
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    payload = parse_json_output(proc)
                    joined = "\n".join(payload["errors"])
                    for sub in expected_substrings:
                        self.assertIn(sub, joined, payload)
                    self.assertEqual(snapshot_tree(base_repo), snap_clean_repo)

            _assert_src_sym_fail(
                "external_file_link",
                lambda d: (
                    (d / "aico-feedback.md").unlink(),
                    create_symlink_or_skip(self, d / "aico-feedback.md", outside_file),
                ),
                ["aico-feedback.md", "許可されたルート外"],
            )
            _assert_src_sym_fail(
                "external_dir_link",
                lambda d: (
                    shutil.rmtree(d / "aico-write-markdown"),
                    create_symlink_or_skip(self, d / "aico-write-markdown", outside_dir),
                ),
                ["aico-write-markdown", "許可されたルート外"],
            )
            _assert_src_sym_fail(
                "broken_link_in_dir_and_non_aico",
                lambda d: (
                    create_symlink_or_skip(self, d / "aico-write-markdown" / "references" / "broken.md", d / "missing.md"),
                    create_symlink_or_skip(self, d / "stray_broken.md", d / "missing2.md"),
                ),
                ["broken.md", "stray_broken.md", "破損シンボリックリンク"],
            )
            _assert_src_sym_fail(
                "circular_dir_link",
                lambda d: create_symlink_or_skip(self, d / "aico-write-markdown" / "loop", Path("..")),
                ["loop", "循環参照"],
            )

            # Part B: Target existing management/templates/optional-skills invalid symlinks -> fail-closed
            def _assert_target_sym_fail(case_name: str, mutator: Any, expected_substrings: list[str]) -> None:
                with self.subTest(side="target_symlink", case=case_name):
                    repo_case = base / f"repo_sym_{case_name}"
                    shutil.copytree(base_repo, repo_case)
                    git(repo_case, "config", "core.symlinks", "true")
                    opt_dir = repo_case / "management" / "templates" / "optional-skills"
                    link_paths = mutator(opt_dir)
                    link_targets_before = {lp: os.readlink(lp) for lp in link_paths}
                    git(repo_case, "add", "-A")
                    git(repo_case, "commit", "-m", f"chore: target symlink ({case_name})")
                    snap_case = snapshot_tree(repo_case)

                    proc = run_script(repo_case, "update.py", "--source", str(src_v2_base), "--json")
                    self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                    payload = parse_json_output(proc)
                    joined = "\n".join(payload["errors"])
                    for sub in expected_substrings:
                        self.assertIn(sub, joined, payload)
                    self.assertEqual(snapshot_tree(repo_case), snap_case)
                    for lp, expected_target in link_targets_before.items():
                        self.assertTrue(lp.is_symlink(), f"Symlink unexpectedly removed: {lp}")
                        self.assertEqual(os.readlink(lp), expected_target)

            _assert_target_sym_fail(
                "external_file_link",
                lambda d: (
                    (d / "aico-feedback.md").unlink(),
                    create_symlink_or_skip(self, d / "aico-feedback.md", outside_file),
                    [d / "aico-feedback.md"],
                )[-1],
                ["aico-feedback.md", "許可されたルート外"],
            )
            _assert_target_sym_fail(
                "external_dir_link",
                lambda d: (
                    shutil.rmtree(d / "aico-write-markdown"),
                    create_symlink_or_skip(self, d / "aico-write-markdown", outside_dir),
                    [d / "aico-write-markdown"],
                )[-1],
                ["aico-write-markdown", "許可されたルート外"],
            )
            _assert_target_sym_fail(
                "broken_link",
                lambda d: (
                    create_symlink_or_skip(
                        self, d / "aico-write-markdown" / "references" / "broken.md", d / "missing.md"
                    ),
                    create_symlink_or_skip(self, d / "stray_broken.md", d / "missing2.md"),
                    [d / "aico-write-markdown" / "references" / "broken.md", d / "stray_broken.md"],
                )[-1],
                ["broken.md", "stray_broken.md", "破損シンボリックリンク"],
            )
            _assert_target_sym_fail(
                "circular_dir_link",
                lambda d: (
                    create_symlink_or_skip(self, d / "aico-write-markdown" / "loop", Path("..")),
                    [d / "aico-write-markdown" / "loop"],
                )[-1],
                ["loop", "循環参照"],
            )

            # Part C: Valid internal directory symlinks (source & target) stay consistent and non-destructive
            src_sym_ok = base / "src_v2_internal_sym"
            shutil.copytree(src_v2_base, src_sym_ok)
            shared_refs = src_sym_ok / "shared_assets" / "wm_refs"
            shared_refs.mkdir(parents=True)
            opt_src_dir = src_sym_ok / "template" / "management" / "templates" / "optional-skills"
            orig_refs = opt_src_dir / "aico-write-markdown" / "references"
            updated_guide_text = (orig_refs / "writing-guide.md").read_text(encoding="utf-8") + "\n<!-- symlink-v0.2.0 -->\n"
            (shared_refs / "writing-guide.md").write_text(updated_guide_text, encoding="utf-8", newline="\n")
            shutil.rmtree(orig_refs)
            create_symlink_or_skip(self, orig_refs, shared_refs)

            repo_ok = base / "repo_internal_sym_ok"
            shutil.copytree(base_repo, repo_ok)
            git(repo_ok, "config", "core.symlinks", "true")
            shared_target_doc = repo_ok / "shared_docs"
            shared_target_doc.mkdir()
            (shared_target_doc / "keep_me.md").write_text("# Must Not Be Deleted\n", encoding="utf-8", newline="\n")
            extra_link = repo_ok / "management" / "templates" / "optional-skills" / "extra_link"
            create_symlink_or_skip(self, extra_link, shared_target_doc)
            git(repo_ok, "add", "-A")
            git(repo_ok, "commit", "-m", "chore: valid internal symlink in target optional-skills")

            snap_ok_dry = snapshot_tree(repo_ok)
            p_dry = run_script(repo_ok, "update.py", "--source", str(src_sym_ok), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertEqual(snapshot_tree(repo_ok), snap_ok_dry)

            p_upg = run_script(repo_ok, "update.py", "--source", str(src_sym_ok), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            self.assertFalse(extra_link.exists() or extra_link.is_symlink())
            self.assertEqual((shared_target_doc / "keep_me.md").read_text(encoding="utf-8"), "# Must Not Be Deleted\n")

            tpl_guide = repo_ok / "management" / "templates" / "optional-skills" / "aico-write-markdown" / "references" / "writing-guide.md"
            self.assertIn("<!-- symlink-v0.2.0 -->", tpl_guide.read_text(encoding="utf-8"))
            for base_dir in (".agents", ".claude"):
                dep_guide = repo_ok / base_dir / "skills" / "aico-write-markdown" / "references" / "writing-guide.md"
                self.assertIn("<!-- symlink-v0.2.0 -->", dep_guide.read_text(encoding="utf-8"))
            self.assertEqual(run_script(repo_ok, "doctor.py", "--json").returncode, 0)

    def test_update_and_upgrade_json_compact_pretty_forwarding_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            src_v2 = make_source_copy(base / "src_v2", version="0.2.0", strip_git=True)
            repo = setup_installed_repo(base / "proj_json", integration_branch="main", tools="claude", source_dir=src_v1)

            # 1. update.py --check --json (compact) and --check --pretty alone (indent=2)
            p_chk_json = run_script(repo, "update.py", "--check", "--source", str(src_v2), "--json")
            self.assertEqual(p_chk_json.returncode, 0, p_chk_json.stdout + p_chk_json.stderr)
            d_chk_json = _assert_compact_json_output(self, p_chk_json)
            self.assertTrue(d_chk_json["data"]["check"])
            self.assertTrue(d_chk_json["data"]["update_available"])

            p_chk_pretty = run_script(repo, "update.py", "--check", "--source", str(src_v2), "--pretty")
            self.assertEqual(p_chk_pretty.returncode, 0, p_chk_pretty.stdout + p_chk_pretty.stderr)
            d_chk_pretty = _assert_pretty_json_output(self, p_chk_pretty)
            self.assertTrue(d_chk_pretty["data"]["check"])
            self.assertTrue(d_chk_pretty["data"]["update_available"])

            # 2. update.py --dry-run --json (compact) and --dry-run --pretty (forwarded to upgrade.py)
            snap_before = snapshot_tree(repo)
            p_upd_dry_json = run_script(repo, "update.py", "--source", str(src_v2), "--dry-run", "--json")
            self.assertEqual(p_upd_dry_json.returncode, 0, p_upd_dry_json.stdout + p_upd_dry_json.stderr)
            d_upd_dry_json = _assert_compact_json_output(self, p_upd_dry_json)
            self.assertTrue(d_upd_dry_json["data"]["dry_run"])
            self.assertEqual(d_upd_dry_json["data"]["from_version"], "0.1.0")
            self.assertEqual(d_upd_dry_json["data"]["to_version"], "0.2.0")
            self.assertEqual(snapshot_tree(repo), snap_before)

            p_upd_dry_pretty = run_script(repo, "update.py", "--source", str(src_v2), "--dry-run", "--pretty")
            self.assertEqual(p_upd_dry_pretty.returncode, 0, p_upd_dry_pretty.stdout + p_upd_dry_pretty.stderr)
            d_upd_dry_pretty = _assert_pretty_json_output(self, p_upd_dry_pretty)
            self.assertTrue(d_upd_dry_pretty["data"]["dry_run"])
            self.assertEqual(d_upd_dry_pretty["data"]["from_version"], "0.1.0")
            self.assertEqual(d_upd_dry_pretty["data"]["to_version"], "0.2.0")
            self.assertEqual(snapshot_tree(repo), snap_before)

            # 3. Direct upgrade.py --dry-run (--json / --pretty) and dirty-tree errors (--json / --pretty)
            upgrade_py = src_v2 / "installer" / "upgrade.py"
            for flag, asserter in (("--json", _assert_compact_json_output), ("--pretty", _assert_pretty_json_output)):
                with self.subTest(direct="dry_run", flag=flag):
                    p_dir_dry = run_cmd([sys.executable, str(upgrade_py), "--source", str(src_v2), "--dry-run", flag], repo)
                    self.assertEqual(p_dir_dry.returncode, 0, p_dir_dry.stdout + p_dir_dry.stderr)
                    d_dir_dry = asserter(self, p_dir_dry)
                    self.assertTrue(d_dir_dry["data"]["dry_run"])
                    self.assertEqual(snapshot_tree(repo), snap_before)

            dirty_file = repo / "dirty.txt"
            dirty_file.write_text("uncommitted\n", encoding="utf-8", newline="\n")
            try:
                for flag, asserter in (("--json", _assert_compact_json_output), ("--pretty", _assert_pretty_json_output)):
                    with self.subTest(direct="dirty_error", flag=flag):
                        p_dir_err = run_cmd([sys.executable, str(upgrade_py), "--source", str(src_v2), flag], repo)
                        self.assertEqual(p_dir_err.returncode, 1, p_dir_err.stdout + p_dir_err.stderr)
                        d_dir_err = asserter(self, p_dir_err)
                        self.assertEqual(d_dir_err["status"], "error", d_dir_err)
                        self.assertTrue(d_dir_err["errors"], d_dir_err)
            finally:
                dirty_file.unlink()

            # 4. Real execution of update.py --source <src> --pretty alone
            p_upd_pretty = run_script(repo, "update.py", "--source", str(src_v2), "--pretty")
            self.assertEqual(p_upd_pretty.returncode, 0, p_upd_pretty.stdout + p_upd_pretty.stderr)
            d_upd_pretty = _assert_pretty_json_output(self, p_upd_pretty)
            self.assertFalse(d_upd_pretty["data"]["dry_run"])
            self.assertEqual(d_upd_pretty["data"]["from_version"], "0.1.0")
            self.assertEqual(d_upd_pretty["data"]["to_version"], "0.2.0")
            manifest_after = json.loads((repo / "management" / "aico-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest_after["aico_version"], "0.2.0")

    def test_upgrade_step5_doctor_checks_fallback_remediation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.1.0", strip_git=True)
            src_v2 = make_source_copy(base / "src_v2_legacy_doc", version="0.2.0", strip_git=True)
            origin = setup_installed_repo(
                base / "proj_checks_fb", integration_branch="main", tools="claude", source_dir=src_v1
            )

            for level, key, rc, header in (
                ("WARN", "warnings", 0, "警告（2件）:"),
                ("ERROR", "errors", 1, "ERROR: ステップ5 (doctor.py) でエラーを検出しました:"),
            ):
                # Replace doctor.py in the upgrade source so Step 5 executes a legacy-format doctor stub
                # (only data.checks contains the remediation, without data.remediations)
                messages = {"旧形式メッセージ": "legacy-remediation-command --fix", "修復案内のないメッセージ": ""}
                checks = [
                    {"category": "テスト", "level": lv, "message": message, "remediation": remediation}
                    for lv, items in (("OK", {"正常項目": ""}), (level, messages))
                    for message, remediation in items.items()
                ]
                summary = {"ok": 5, "warn": 0, "error": 0, level.lower(): 2}
                payload = {
                    "status": level.lower(),
                    "id": None,
                    "path": None,
                    "changed_files": [],
                    "warnings": [],
                    "errors": [],
                    "data": {"strict": False, "summary": summary, "checks": checks},
                    key: [f"[テスト] {message}" for message in messages],
                }
                (src_v2 / "template" / "management" / "scripts" / "doctor.py").write_text(
                    "#!/usr/bin/env python3\n"
                    "import json, sys\n"
                    f"print(json.dumps({payload!r}, ensure_ascii=False))\n"
                    f"sys.exit({rc})\n",
                    encoding="utf-8",
                    newline="\n",
                )
                with self.subTest(level=level):
                    repo = base / f"proj_{key}"
                    shutil.copytree(origin, repo)
                    p_upg = run_cmd(
                        [sys.executable, str(src_v2 / "installer" / "upgrade.py"), "--source", str(src_v2)],
                        repo,
                    )
                    self.assertEqual(p_upg.returncode, rc, p_upg.stdout + p_upg.stderr)
                    lines = (p_upg.stdout + p_upg.stderr).splitlines()
                    self.assertIn(header, lines)
                    if level == "WARN":
                        self.assertIn("doctor 診断結果: OK=5, WARN=2, ERROR=0", lines)
                    shown = [line.strip() for line in lines if "メッセージ" in line]
                    self.assertEqual(
                        shown,
                        [
                            "- [テスト] 旧形式メッセージ -> legacy-remediation-command --fix",
                            "- [テスト] 修復案内のないメッセージ",
                        ],
                    )

    def _prepare_legacy_wrapper_repo(
        self,
        repo_dir: Path,
        src_v1: Path,
        *,
        with_custom_tools: bool = True,
    ) -> Path:
        repo = setup_installed_repo(repo_dir, integration_branch="main", tools="claude", source_dir=src_v1)
        tools_dir = repo / "tools"
        aico_dst = tools_dir / "aico"
        legacy_sh = tools_dir / "aico.sh"
        legacy_sh.write_bytes(aico_dst.read_bytes())
        if os.name != "nt":
            os.chmod(legacy_sh, 0o755)
        aico_dst.unlink()
        if with_custom_tools:
            (tools_dir / "my-tool.sh").write_text("#!/usr/bin/env sh\necho custom\n", encoding="utf-8", newline="\n")
            (tools_dir / "sub").mkdir()
            (tools_dir / "sub" / "helper.txt").write_text("keep-helper\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "chore: simulate legacy tools/aico.sh layout")
        return repo

    def test_upgrade_migrates_legacy_aico_sh_preserves_custom_tools_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.3.0", strip_git=True)
            src_v2 = make_source_copy(base / "src_v2", version="0.4.0", strip_git=True)

            repo = self._prepare_legacy_wrapper_repo(base / "proj_mig", src_v1, with_custom_tools=True)

            # 1. --dry-run reports tools/aico and tools/aico.sh without modifying files
            snap_before = snapshot_tree(repo)
            p_dry = run_script(repo, "update.py", "--source", str(src_v2), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            d_dry = parse_json_output(p_dry)
            self.assertIn("tools/aico", d_dry["changed_files"])
            self.assertIn("tools/aico.sh", d_dry["changed_files"])
            self.assertEqual(snapshot_tree(repo), snap_before)
            self.assertFalse((repo / "tools" / "aico").exists())
            self.assertTrue((repo / "tools" / "aico.sh").is_file())

            # 2. Actual upgrade creates tools/aico (LF + POSIX exec), keeps tools/aico.bat (CRLF),
            #    deletes tools/aico.sh, and preserves custom files
            p_upg = run_script(repo, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            d_upg = parse_json_output(p_upg)
            self.assertIn("tools/aico", d_upg["changed_files"])
            self.assertIn("tools/aico.sh", d_upg["changed_files"])

            aico_path = repo / "tools" / "aico"
            bat_path = repo / "tools" / "aico.bat"
            legacy_sh = repo / "tools" / "aico.sh"
            self.assertTrue(aico_path.is_file() and not aico_path.is_symlink())
            self.assertNotIn(b"\r", aico_path.read_bytes())
            if os.name != "nt":
                self.assertNotEqual(aico_path.stat().st_mode & 0o111, 0)
            bat_bytes = bat_path.read_bytes()
            self.assertIn(b"\r\n", bat_bytes)
            self.assertNotIn(b"\n", bat_bytes.replace(b"\r\n", b""))
            self.assertFalse(legacy_sh.exists() or legacy_sh.is_symlink())
            self.assertEqual((repo / "tools" / "my-tool.sh").read_text(encoding="utf-8"), "#!/usr/bin/env sh\necho custom\n")
            self.assertEqual((repo / "tools" / "sub" / "helper.txt").read_text(encoding="utf-8"), "keep-helper\n")

            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: upgraded to v0.4.0")

            # 3. Same-version re-run idempotency (--dry-run and real run) has zero tools/ changes
            for extra_args in (["--dry-run"], []):
                p_same = run_script(repo, "update.py", "--source", str(src_v2), *extra_args, "--json")
                self.assertEqual(p_same.returncode, 0, p_same.stdout + p_same.stderr)
                same_changed = parse_json_output(p_same)["changed_files"]
                self.assertFalse(any(p.startswith("tools/") for p in same_changed), same_changed)

            # 4. Non-symlink directory at tools/aico.sh fails closed (RC=1) without touching AGENTS.md
            repo_dir = setup_installed_repo(base / "proj_dir_aico_sh", integration_branch="main", tools="claude", source_dir=src_v1)
            (repo_dir / "tools" / "aico").unlink()
            (repo_dir / "tools" / "aico.sh").mkdir()
            (repo_dir / "tools" / "aico.sh" / "keep.txt").write_text("dir-content\n", encoding="utf-8", newline="\n")
            git(repo_dir, "add", "-A")
            git(repo_dir, "commit", "-m", "chore: tools/aico.sh is directory")
            agents_before = (repo_dir / "AGENTS.md").read_text(encoding="utf-8")
            snap_dir = snapshot_tree(repo_dir)

            p_dir_err = run_script(repo_dir, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p_dir_err.returncode, 1)
            d_dir_err = parse_json_output(p_dir_err)
            self.assertEqual(d_dir_err["status"], "error")
            self.assertEqual((repo_dir / "AGENTS.md").read_text(encoding="utf-8"), agents_before)
            self.assertEqual(snapshot_tree(repo_dir), snap_dir)

    def test_upgrade_self_deletes_running_legacy_aico_sh_wrapper(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.3.0", strip_git=True)
            src_v2 = make_source_copy(base / "src_v2", version="0.4.0", strip_git=True)
            repo = self._prepare_legacy_wrapper_repo(base / "proj_self_del", src_v1, with_custom_tools=True)
            legacy_sh = repo / "tools" / "aico.sh"

            run_env: dict[str, str] | None = None
            if os.name == "nt":
                git_bash = find_git_bash()
                if git_bash is None:
                    self.skipTest("Git Bash が検出できないため Windows 上での tools/aico.sh 自己削除検証をスキップ")
                assert git_bash is not None
                bash_dirs = [
                    str(d)
                    for d in (git_bash.parent.parent / "usr" / "bin", git_bash.parent)
                    if d.is_dir()
                ]
                cur_path = os.environ.get("PATH", "")
                run_env = {"PATH": os.pathsep.join([*bash_dirs, *([cur_path] if cur_path else [])])}
                cmd = [str(git_bash), str(legacy_sh), "update", "--source", str(src_v2), "--json"]
            else:
                cmd = ["sh", str(legacy_sh), "update", "--source", str(src_v2), "--json"]

            p_self = run_cmd(cmd, repo, env=run_env)
            self.assertEqual(p_self.returncode, 0, p_self.stdout + p_self.stderr)
            d_self = parse_json_output(p_self)
            self.assertIn("tools/aico", d_self["changed_files"])
            self.assertIn("tools/aico.sh", d_self["changed_files"])
            self.assertTrue((repo / "tools" / "aico").is_file() and not (repo / "tools" / "aico").is_symlink())
            self.assertFalse(legacy_sh.exists() or legacy_sh.is_symlink())
            self.assertTrue((repo / "tools" / "my-tool.sh").is_file())
            self.assertTrue((repo / "tools" / "sub" / "helper.txt").is_file())

    def test_upgrade_wrapper_symlink_edge_cases_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_v1 = make_source_copy(base / "src_v1", version="0.3.0", strip_git=True)
            src_v2 = make_source_copy(base / "src_v2", version="0.4.0", strip_git=True)
            new_aico_bytes = (src_v2 / "template" / "tools" / "aico").read_bytes()

            # Case 1: tools/aico.sh is a valid symlink -> only symlink removed, target preserved
            repo_valid_sh = setup_installed_repo(base / "proj_valid_sh_sym", integration_branch="main", tools="claude", source_dir=src_v1)
            git(repo_valid_sh, "config", "core.symlinks", "true")
            (repo_valid_sh / "tools" / "aico").unlink()
            target_sh = repo_valid_sh / "tools" / "my-target.sh"
            target_sh.write_text("#!/usr/bin/env sh\necho keep-target\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, repo_valid_sh / "tools" / "aico.sh", Path("my-target.sh"))
            git(repo_valid_sh, "add", "-A")
            git(repo_valid_sh, "commit", "-m", "chore: valid symlink tools/aico.sh")

            p1 = run_script(repo_valid_sh, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
            self.assertIn("tools/aico.sh", parse_json_output(p1)["changed_files"])
            self.assertFalse((repo_valid_sh / "tools" / "aico.sh").exists() or (repo_valid_sh / "tools" / "aico.sh").is_symlink())
            self.assertEqual(target_sh.read_text(encoding="utf-8"), "#!/usr/bin/env sh\necho keep-target\n")

            # Case 2: tools/aico.sh is a broken symlink -> only broken symlink removed
            repo_brk_sh = setup_installed_repo(base / "proj_brk_sh_sym", integration_branch="main", tools="claude", source_dir=src_v1)
            git(repo_brk_sh, "config", "core.symlinks", "true")
            (repo_brk_sh / "tools" / "aico").unlink()
            create_symlink_or_skip(self, repo_brk_sh / "tools" / "aico.sh", Path("missing.sh"))
            git(repo_brk_sh, "add", "-A")
            git(repo_brk_sh, "commit", "-m", "chore: broken symlink tools/aico.sh")

            p2 = run_script(repo_brk_sh, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
            self.assertIn("tools/aico.sh", parse_json_output(p2)["changed_files"])
            self.assertFalse((repo_brk_sh / "tools" / "aico.sh").exists() or (repo_brk_sh / "tools" / "aico.sh").is_symlink())

            # Case 3: tools/aico is a symlink whose target content coincidentally matches new w_text
            repo_match_sym = setup_installed_repo(base / "proj_match_sym", integration_branch="main", tools="claude", source_dir=src_v1)
            git(repo_match_sym, "config", "core.symlinks", "true")
            (repo_match_sym / "tools" / "aico").unlink()
            coincidental = repo_match_sym / "tools" / "coincidental_copy"
            coincidental.write_bytes(new_aico_bytes)
            create_symlink_or_skip(self, repo_match_sym / "tools" / "aico", Path("coincidental_copy"))
            git(repo_match_sym, "add", "-A")
            git(repo_match_sym, "commit", "-m", "chore: tools/aico symlink matching new content")

            snap_match_dry = snapshot_tree(repo_match_sym)
            p3_dry = run_script(repo_match_sym, "update.py", "--source", str(src_v2), "--dry-run", "--json")
            self.assertEqual(p3_dry.returncode, 0, p3_dry.stdout + p3_dry.stderr)
            c3_dry = parse_json_output(p3_dry)["changed_files"]
            self.assertIn("tools/aico", c3_dry)
            self.assertNotIn("tools/coincidental_copy", c3_dry)
            self.assertTrue((repo_match_sym / "tools" / "aico").is_symlink())
            self.assertEqual(snapshot_tree(repo_match_sym), snap_match_dry)

            p3 = run_script(repo_match_sym, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p3.returncode, 0, p3.stdout + p3.stderr)
            self.assertIn("tools/aico", parse_json_output(p3)["changed_files"])
            self.assertTrue((repo_match_sym / "tools" / "aico").is_file() and not (repo_match_sym / "tools" / "aico").is_symlink())
            self.assertEqual(coincidental.read_bytes(), new_aico_bytes)

            # Case 4: tools/aico -> aico.sh symlink with legacy tools/aico.sh present
            repo_chain = setup_installed_repo(base / "proj_chain_sym", integration_branch="main", tools="claude", source_dir=src_v1)
            git(repo_chain, "config", "core.symlinks", "true")
            (repo_chain / "tools" / "aico.sh").write_bytes((repo_chain / "tools" / "aico").read_bytes())
            (repo_chain / "tools" / "aico").unlink()
            create_symlink_or_skip(self, repo_chain / "tools" / "aico", Path("aico.sh"))
            git(repo_chain, "add", "-A")
            git(repo_chain, "commit", "-m", "chore: tools/aico -> aico.sh symlink")

            snap_chain_dry = snapshot_tree(repo_chain)
            p4_dry = run_script(repo_chain, "update.py", "--source", str(src_v2), "--dry-run", "--json")
            self.assertEqual(p4_dry.returncode, 0, p4_dry.stdout + p4_dry.stderr)
            c4_dry = parse_json_output(p4_dry)["changed_files"]
            self.assertIn("tools/aico", c4_dry)
            self.assertIn("tools/aico.sh", c4_dry)
            self.assertTrue((repo_chain / "tools" / "aico").is_symlink())
            self.assertTrue((repo_chain / "tools" / "aico.sh").is_file())
            self.assertEqual(snapshot_tree(repo_chain), snap_chain_dry)

            p4 = run_script(repo_chain, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p4.returncode, 0, p4.stdout + p4.stderr)
            self.assertTrue((repo_chain / "tools" / "aico").is_file() and not (repo_chain / "tools" / "aico").is_symlink())
            self.assertFalse((repo_chain / "tools" / "aico.sh").exists() or (repo_chain / "tools" / "aico.sh").is_symlink())

            # Case 5: tools/aico is a broken symlink -> replaced with real file
            repo_brk_aico = setup_installed_repo(base / "proj_brk_aico_sym", integration_branch="main", tools="claude", source_dir=src_v1)
            git(repo_brk_aico, "config", "core.symlinks", "true")
            (repo_brk_aico / "tools" / "aico").unlink()
            create_symlink_or_skip(self, repo_brk_aico / "tools" / "aico", Path("missing_aico"))
            git(repo_brk_aico, "add", "-A")
            git(repo_brk_aico, "commit", "-m", "chore: broken symlink tools/aico")

            p5_dry = run_script(repo_brk_aico, "update.py", "--source", str(src_v2), "--dry-run", "--json")
            self.assertEqual(p5_dry.returncode, 0, p5_dry.stdout + p5_dry.stderr)
            self.assertIn("tools/aico", parse_json_output(p5_dry)["changed_files"])
            self.assertTrue((repo_brk_aico / "tools" / "aico").is_symlink())

            p5 = run_script(repo_brk_aico, "update.py", "--source", str(src_v2), "--json")
            self.assertEqual(p5.returncode, 0, p5.stdout + p5.stderr)
            self.assertTrue((repo_brk_aico / "tools" / "aico").is_file() and not (repo_brk_aico / "tools" / "aico").is_symlink())

    def test_install_root_gitattributes_lifecycle_and_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_ga_inst", version="0.5.0", strip_git=True)

            # 1. --dry-run reports .gitattributes without writing; real install creates UTF-8/LF .gitattributes
            repo_new = init_git_repo(base / "proj_ga_new", default_branch="main")
            snap_new = snapshot_tree(repo_new)
            p_dry = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--dry-run", "--json"], repo_new)
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            d_dry = parse_json_output(p_dry)
            self.assertIn(".gitattributes", d_dry["changed_files"])
            self.assertEqual(d_dry["data"]["gitattributes_mode"], "created")
            self.assertEqual(snapshot_tree(repo_new), snap_new)
            self.assertFalse((repo_new / ".gitattributes").exists())

            p_inst = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--json"], repo_new)
            self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)
            d_inst = parse_json_output(p_inst)
            self.assertIn(".gitattributes", d_inst["changed_files"])
            self.assertEqual(d_inst["data"]["gitattributes_mode"], "created")
            ga_bytes = (repo_new / ".gitattributes").read_bytes()
            self.assertNotIn(b"\r", ga_bytes)
            self.assertEqual(
                ga_bytes.decode("utf-8"),
                "# AICO:BEGIN\n/tools/aico text eol=lf\n/tools/aico.bat text eol=crlf\n# AICO:END\n",
            )

            # 2. Existing .gitattributes (CRLF, no markers) preserves outer CRLF and inserts CRLF block
            repo_ext = init_git_repo(base / "proj_ga_ext", default_branch="main")
            (repo_ext / ".gitattributes").write_bytes(b"* text=auto\r\n*.png binary\r\n")
            git(repo_ext, "add", ".")
            git(repo_ext, "commit", "-m", "chore: existing gitattributes")
            p_app = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--json"], repo_ext)
            self.assertEqual(p_app.returncode, 0, p_app.stdout + p_app.stderr)
            d_app = parse_json_output(p_app)
            self.assertEqual(d_app["data"]["gitattributes_mode"], "appended")
            app_bytes = (repo_ext / ".gitattributes").read_bytes()
            self.assertEqual(
                app_bytes,
                b"* text=auto\r\n*.png binary\r\n\r\n# AICO:BEGIN\r\n/tools/aico text eol=lf\r\n/tools/aico.bat text eol=crlf\r\n# AICO:END\r\n",
            )

            # 3. Existing # AICO:BEGIN, broken marker, UTF-8 BOM, directory, missing source -> fail-closed zero writes
            bad_targets = [
                ("already_managed", b"# AICO:BEGIN\n/tools/aico text eol=lf\n# AICO:END\n"),
                ("broken_marker", b"# AICO:BEGIN\n/tools/aico text eol=lf\n"),
                ("bom_file", b"\xef\xbb\xbf* text=auto\n"),
            ]
            for name, raw_bytes in bad_targets:
                with self.subTest(case=name):
                    r_bad = init_git_repo(base / f"proj_{name}", default_branch="main")
                    (r_bad / ".gitattributes").write_bytes(raw_bytes)
                    git(r_bad, "add", ".")
                    git(r_bad, "commit", "-m", f"chore: {name}")
                    snap_bad = snapshot_tree(r_bad)
                    p_err = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--json"], r_bad)
                    self.assertEqual(p_err.returncode, 1)
                    self.assertEqual(snapshot_tree(r_bad), snap_bad)
                    self.assertFalse((r_bad / "management").exists())

            r_dir = init_git_repo(base / "proj_ga_dir", default_branch="main")
            (r_dir / ".gitattributes").mkdir()
            (r_dir / ".gitattributes" / "keep.txt").write_text("x\n", encoding="utf-8", newline="\n")
            snap_dir = snapshot_tree(r_dir)
            p_dir = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--allow-dirty", "--json"],
                r_dir,
            )
            self.assertEqual(p_dir.returncode, 1)
            self.assertEqual(snapshot_tree(r_dir), snap_dir)
            self.assertFalse((r_dir / "management").exists())

            src_miss = base / "src_ga_miss"
            shutil.copytree(src, src_miss)
            (src_miss / "template" / ".gitattributes").unlink()
            r_miss = init_git_repo(base / "proj_src_ga_miss", default_branch="main")
            snap_miss = snapshot_tree(r_miss)
            p_miss = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src_miss), "--json"], r_miss)
            self.assertEqual(p_miss.returncode, 1)
            self.assertEqual(snapshot_tree(r_miss), snap_miss)

    def test_install_root_gitattributes_symlink_guards_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src_ga_sym", version="0.5.0", strip_git=True)

            repo_sym = init_git_repo(base / "proj_ga_target_sym", default_branch="main")
            outside = base / "outside_ga"
            outside.write_text("* text=auto\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, repo_sym / ".gitattributes", outside)
            snap_sym = snapshot_tree(repo_sym)
            p_err = run_cmd(
                [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src), "--allow-dirty", "--json"],
                repo_sym,
            )
            self.assertEqual(p_err.returncode, 1)
            self.assertEqual(snapshot_tree(repo_sym), snap_sym)
            self.assertFalse((repo_sym / "management").exists())

            src_sym = base / "src_ga_tpl_sym"
            shutil.copytree(src, src_sym)
            (src_sym / "template" / ".gitattributes").unlink()
            create_symlink_or_skip(self, src_sym / "template" / ".gitattributes", outside)
            repo_clean = init_git_repo(base / "proj_ga_src_sym", default_branch="main")
            snap_clean = snapshot_tree(repo_clean)
            p_src_err = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(src_sym), "--json"], repo_clean)
            self.assertEqual(p_src_err.returncode, 1)
            self.assertEqual(snapshot_tree(repo_clean), snap_clean)

    def test_upgrade_root_gitattributes_lifecycle_and_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_new = make_source_copy(base / "src_ga_new", version="0.5.1", strip_git=True)

            # 1. Legacy install without .gitattributes -> --dry-run reports it, upgrade creates it, re-run skips
            repo_none = setup_installed_repo(
                base / "upg_ga_none", integration_branch="main", tools="claude", source_dir=src_new, commit=False
            )
            (repo_none / ".gitattributes").unlink()
            m_p = repo_none / "management" / "aico-manifest.json"
            m_d = json.loads(m_p.read_text(encoding="utf-8"))
            m_d["aico_version"] = "0.5.0"
            m_p.write_text(json.dumps(m_d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            git(repo_none, "add", "-A")
            git(repo_none, "commit", "-m", "chore: simulate v0.5.0 without .gitattributes")

            snap_none = snapshot_tree(repo_none)
            p_dry = run_script(repo_none, "update.py", "--source", str(src_new), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            self.assertIn(".gitattributes", parse_json_output(p_dry)["changed_files"])
            self.assertEqual(snapshot_tree(repo_none), snap_none)

            p_upg = run_script(repo_none, "update.py", "--source", str(src_new), "--json")
            self.assertEqual(p_upg.returncode, 0, p_upg.stdout + p_upg.stderr)
            self.assertIn(".gitattributes", parse_json_output(p_upg)["changed_files"])
            self.assertTrue((repo_none / ".gitattributes").is_file())
            git(repo_none, "add", "-A")
            git(repo_none, "commit", "-m", "chore: upgraded to 0.5.1")

            p_same = run_script(repo_none, "update.py", "--source", str(src_new), "--json")
            self.assertEqual(p_same.returncode, 0, p_same.stdout + p_same.stderr)
            self.assertEqual(parse_json_output(p_same)["changed_files"], [])

            # 2. Existing .gitattributes without markers -> preserves outside rules and appends block
            repo_ext = setup_installed_repo(
                base / "upg_ga_ext", integration_branch="main", tools="claude", source_dir=src_new, commit=False
            )
            (repo_ext / ".gitattributes").write_text("* text=auto\n*.bin binary\n", encoding="utf-8", newline="\n")
            m_p2 = repo_ext / "management" / "aico-manifest.json"
            m_d2 = json.loads(m_p2.read_text(encoding="utf-8"))
            m_d2["aico_version"] = "0.5.0"
            m_p2.write_text(json.dumps(m_d2, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            git(repo_ext, "add", "-A")
            git(repo_ext, "commit", "-m", "chore: simulate custom .gitattributes")

            p_upg2 = run_script(repo_ext, "update.py", "--source", str(src_new), "--json")
            self.assertEqual(p_upg2.returncode, 0, p_upg2.stdout + p_upg2.stderr)
            self.assertEqual(
                (repo_ext / ".gitattributes").read_text(encoding="utf-8"),
                "* text=auto\n*.bin binary\n\n# AICO:BEGIN\n/tools/aico text eol=lf\n/tools/aico.bat text eol=crlf\n# AICO:END\n",
            )

            # 3. Existing # AICO:BEGIN〜END with pre- and post-marker rules -> replaces only inside markers
            repo_mid = setup_installed_repo(
                base / "upg_ga_mid", integration_branch="main", tools="claude", source_dir=src_new, commit=False
            )
            (repo_mid / ".gitattributes").write_text(
                "*.md text eol=lf\n\n# AICO:BEGIN\n/tools/aico.sh text eol=lf\n# AICO:END\n\n*.png binary\n",
                encoding="utf-8",
                newline="\n",
            )
            m_p3 = repo_mid / "management" / "aico-manifest.json"
            m_d3 = json.loads(m_p3.read_text(encoding="utf-8"))
            m_d3["aico_version"] = "0.5.0"
            m_p3.write_text(json.dumps(m_d3, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            git(repo_mid, "add", "-A")
            git(repo_mid, "commit", "-m", "chore: simulate old managed block with surrounding custom rules")

            p_upg3 = run_script(repo_mid, "update.py", "--source", str(src_new), "--json")
            self.assertEqual(p_upg3.returncode, 0, p_upg3.stdout + p_upg3.stderr)
            self.assertEqual(
                (repo_mid / ".gitattributes").read_text(encoding="utf-8"),
                "*.md text eol=lf\n\n# AICO:BEGIN\n/tools/aico text eol=lf\n/tools/aico.bat text eol=crlf\n# AICO:END\n\n*.png binary\n",
            )

            # 3b. Pure CRLF and mixed EOL .gitattributes preserve outer EOLs on replace
            for eol_label, orig_ga, expected_ga in (
                (
                    "crlf",
                    b"*.md text eol=lf\r\n\r\n# AICO:BEGIN\r\n/tools/aico.sh text eol=lf\r\n# AICO:END\r\n\r\n*.png binary\r\n",
                    b"*.md text eol=lf\r\n\r\n# AICO:BEGIN\r\n/tools/aico text eol=lf\r\n/tools/aico.bat text eol=crlf\r\n# AICO:END\r\n\r\n*.png binary\r\n",
                ),
                (
                    "mixed_no_eof_eol",
                    b"*.md text eol=lf\r\n\n# AICO:BEGIN\r\n/tools/aico.sh text eol=lf\r\n# AICO:END\n\n*.png binary",
                    b"*.md text eol=lf\r\n\n# AICO:BEGIN\n/tools/aico text eol=lf\n/tools/aico.bat text eol=crlf\n# AICO:END\n\n*.png binary",
                ),
            ):
                with self.subTest("eol_replace", eol_label=eol_label):
                    r_eol = setup_installed_repo(
                        base / f"upg_ga_{eol_label}", integration_branch="main", tools="claude", source_dir=src_new, commit=False
                    )
                    (r_eol / ".gitattributes").write_bytes(orig_ga)
                    m_pe = r_eol / "management" / "aico-manifest.json"
                    m_de = json.loads(m_pe.read_text(encoding="utf-8"))
                    m_de["aico_version"] = "0.5.0"
                    m_pe.write_text(json.dumps(m_de, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
                    git(r_eol, "add", "-A")
                    git(r_eol, "commit", "-m", f"chore: {eol_label} .gitattributes")
                    p_eol = run_script(r_eol, "update.py", "--source", str(src_new), "--json")
                    self.assertEqual(p_eol.returncode, 0, p_eol.stdout + p_eol.stderr)
                    self.assertEqual((r_eol / ".gitattributes").read_bytes(), expected_ga)

            # 4. Fail-closed on broken markers or UTF-8 BOM without modifying AGENTS.md
            for bad_name, bad_bytes in (
                ("broken", b"# AICO:BEGIN\n/tools/aico text eol=lf\n"),
                ("bom", b"\xef\xbb\xbf# AICO:BEGIN\n/tools/aico text eol=lf\n# AICO:END\n"),
            ):
                with self.subTest(case=bad_name):
                    r_bad = setup_installed_repo(
                        base / f"upg_ga_{bad_name}", integration_branch="main", tools="claude", source_dir=src_new, commit=False
                    )
                    (r_bad / ".gitattributes").write_bytes(bad_bytes)
                    m_pb = r_bad / "management" / "aico-manifest.json"
                    m_db = json.loads(m_pb.read_text(encoding="utf-8"))
                    m_db["aico_version"] = "0.5.0"
                    m_pb.write_text(json.dumps(m_db, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
                    git(r_bad, "add", "-A")
                    git(r_bad, "commit", "-m", f"chore: {bad_name} .gitattributes")
                    snap_bad = snapshot_tree(r_bad)
                    p_bad = run_script(r_bad, "update.py", "--source", str(src_new), "--json")
                    self.assertEqual(p_bad.returncode, 1)
                    self.assertEqual(snapshot_tree(r_bad), snap_bad)

            r_upg_dir = setup_installed_repo(
                base / "upg_ga_dir", integration_branch="main", tools="claude", source_dir=src_new, commit=False
            )
            (r_upg_dir / ".gitattributes").unlink()
            (r_upg_dir / ".gitattributes").mkdir()
            (r_upg_dir / ".gitattributes" / "keep.txt").write_text("keep\n", encoding="utf-8", newline="\n")
            m_pdir = r_upg_dir / "management" / "aico-manifest.json"
            m_ddir = json.loads(m_pdir.read_text(encoding="utf-8"))
            m_ddir["aico_version"] = "0.5.0"
            m_pdir.write_text(json.dumps(m_ddir, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            git(r_upg_dir, "add", "-A")
            git(r_upg_dir, "commit", "-m", "chore: directory .gitattributes")
            snap_upg_dir = snapshot_tree(r_upg_dir)
            p_upg_dir = run_script(r_upg_dir, "update.py", "--source", str(src_new), "--json")
            self.assertEqual(p_upg_dir.returncode, 1)
            self.assertEqual(snapshot_tree(r_upg_dir), snap_upg_dir)

    def test_upgrade_root_gitattributes_symlink_guard_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_new = make_source_copy(base / "src_ga_upg_sym", version="0.5.1", strip_git=True)
            repo = setup_installed_repo(
                base / "upg_ga_sym_repo", integration_branch="main", tools="claude", source_dir=src_new, commit=False
            )
            git(repo, "config", "core.symlinks", "true")
            (repo / ".gitattributes").unlink()
            outside = base / "outside_upg_ga"
            outside.write_text("* text=auto\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, repo / ".gitattributes", outside)
            m_p = repo / "management" / "aico-manifest.json"
            m_d = json.loads(m_p.read_text(encoding="utf-8"))
            m_d["aico_version"] = "0.5.0"
            m_p.write_text(json.dumps(m_d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: .gitattributes symlink")
            agents_before = (repo / "AGENTS.md").read_text(encoding="utf-8")

            p_err = run_script(repo, "update.py", "--source", str(src_new), "--json")
            self.assertEqual(p_err.returncode, 1)
            self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), agents_before)
            self.assertTrue((repo / ".gitattributes").is_symlink())

    @staticmethod
    def _populate_worker_models(repo: Path) -> None:
        m_path = repo / "management" / "aico-manifest.json"
        m = json.loads(m_path.read_text(encoding="utf-8"))
        for t in m["tools"]:
            for lvl in ("high", "middle", "low"):
                m["worker_models"][t][lvl]["model"] = f"{t}-{lvl}"
                m["worker_models"][t][lvl]["effort"] = lvl
        m_path.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    def test_upgrade_custom_skill_copy_migration_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_051 = make_source_copy(base / "src_051", version="0.5.1", strip_git=True)
            src_060 = make_source_copy(base / "src_060", version="0.6.0", strip_git=True)
            src_070 = make_source_copy(base / "src_070", version="0.7.0", strip_git=True)

            # Case 1: tools include claude & copilot; both .claude/skills/my-skill and .github/skills/my-skill exist
            repo = setup_installed_repo(
                base / "proj_enabled",
                integration_branch="main",
                tools="claude,copilot",
                source_dir=src_051,
                commit=False,
            )
            self._populate_worker_models(repo)
            run_script(repo, "sync_agents.py")

            skill_body = "---\nname: my-skill\ndescription: custom\n---\n\n# my-skill\n"
            for root_rel in (".agents/skills/my-skill", ".claude/skills/my-skill", ".github/skills/my-skill"):
                p = repo / root_rel / "SKILL.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(skill_body, encoding="utf-8", newline="\n")
            # One-sided skills must NOT trigger warnings
            (repo / ".agents" / "skills" / "only-src").mkdir(parents=True, exist_ok=True)
            (repo / ".agents" / "skills" / "only-src" / "SKILL.md").write_text(skill_body, encoding="utf-8", newline="\n")
            (repo / ".claude" / "skills" / "only-dst").mkdir(parents=True, exist_ok=True)
            (repo / ".claude" / "skills" / "only-dst" / "SKILL.md").write_text(skill_body, encoding="utf-8", newline="\n")
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: seed custom skill copies at 0.5.1")

            # --dry-run --json: status warn, exit 0, 1 warning per skill, no disk mutation
            snap_dry = snapshot_tree(repo)
            p_dry = run_script(repo, "update.py", "--source", str(src_060), "--dry-run", "--json")
            self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
            d_dry = parse_json_output(p_dry)
            self.assertEqual(d_dry["status"], "warn")
            self.assertEqual(len(d_dry["warnings"]), 1, d_dry["warnings"])
            self.assertIn("my-skill", d_dry["warnings"][0])
            self.assertIn(".claude/skills/my-skill", d_dry["warnings"][0])
            self.assertIn(".github/skills/my-skill", d_dry["warnings"][0])
            self.assertIn("自動削除していない", d_dry["warnings"][0])
            self.assertEqual(snapshot_tree(repo), snap_dry)

            # Actual upgrade 0.5.1 -> 0.6.0 (--json): status warn, exit 0, copies NOT deleted
            p_up = run_script(repo, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_up.returncode, 0, p_up.stdout + p_up.stderr)
            d_up = parse_json_output(p_up)
            self.assertEqual(d_up["status"], "warn")
            self.assertEqual(len(d_up["warnings"]), 1, d_up["warnings"])
            self.assertIn("my-skill", d_up["warnings"][0])
            self.assertEqual((repo / ".claude" / "skills" / "my-skill" / "SKILL.md").read_text(encoding="utf-8"), skill_body)
            self.assertEqual((repo / ".github" / "skills" / "my-skill" / "SKILL.md").read_text(encoding="utf-8"), skill_body)
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: upgraded to 0.6.0")

            # Same-version re-run (0.6.0 -> 0.6.0): no migration warning
            p_same = run_script(repo, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_same.returncode, 0, p_same.stdout + p_same.stderr)
            d_same = parse_json_output(p_same)
            self.assertEqual((d_same["status"], d_same["warnings"]), ("ok", []))

            # Next-version upgrade (0.6.0 -> 0.7.0): no migration warning
            p_next = run_script(repo, "update.py", "--source", str(src_070), "--json")
            self.assertEqual(p_next.returncode, 0, p_next.stdout + p_next.stderr)
            d_next = parse_json_output(p_next)
            self.assertEqual((d_next["status"], d_next["warnings"]), ("ok", []))
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: upgraded to 0.7.0")

            # doctor --strict: no warnings about custom skill copies
            p_doc = run_script(repo, "doctor.py", "--strict", "--json")
            d_doc = parse_json_output(p_doc)
            self.assertFalse(any("my-skill" in w or "独自スキル" in w for w in d_doc["warnings"]), d_doc["warnings"])
            if shutil.which("uv") is not None:
                self.assertEqual((p_doc.returncode, d_doc["status"], d_doc["warnings"]), (0, "ok", []))

            # Case 2: tools exclude claude & copilot, yet physical copy dirs still exist -> still warned & preserved
            repo2 = setup_installed_repo(
                base / "proj_disabled",
                integration_branch="main",
                tools="codex",
                source_dir=src_051,
                commit=False,
            )
            self._populate_worker_models(repo2)
            run_script(repo2, "sync_agents.py")
            for root_rel in (".agents/skills/my-skill", ".claude/skills/my-skill", ".github/skills/my-skill"):
                p = repo2 / root_rel / "SKILL.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(skill_body, encoding="utf-8", newline="\n")
            git(repo2, "add", "-A")
            git(repo2, "commit", "-m", "chore: copies with disabled tools")

            p_up2 = run_script(repo2, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_up2.returncode, 0, p_up2.stdout + p_up2.stderr)
            d_up2 = parse_json_output(p_up2)
            self.assertEqual(d_up2["status"], "warn")
            self.assertEqual(len(d_up2["warnings"]), 1, d_up2["warnings"])
            self.assertIn(".claude/skills/my-skill", d_up2["warnings"][0])
            self.assertIn(".github/skills/my-skill", d_up2["warnings"][0])
            self.assertTrue((repo2 / ".claude" / "skills" / "my-skill" / "SKILL.md").is_file())
            self.assertTrue((repo2 / ".github" / "skills" / "my-skill" / "SKILL.md").is_file())

    def test_upgrade_custom_skill_copy_guidance_excludes_symlinks_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_051 = make_source_copy(base / "src_051", version="0.5.1", strip_git=True)
            src_060 = make_source_copy(base / "src_060", version="0.6.0", strip_git=True)

            repo = setup_installed_repo(
                base / "proj_sym",
                integration_branch="main",
                tools="claude",
                source_dir=src_051,
                commit=False,
            )
            self._populate_worker_models(repo)
            run_script(repo, "sync_agents.py")
            src_skill = repo / ".agents" / "skills" / "my-skill"
            src_skill.mkdir(parents=True)
            (src_skill / "SKILL.md").write_text("---\nname: my-skill\ndescription: d\n---\n", encoding="utf-8", newline="\n")
            create_symlink_or_skip(self, repo / ".claude" / "skills" / "my-skill", src_skill)
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: symlinked skill copy")

            p_up = run_script(repo, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_up.returncode, 0, p_up.stdout + p_up.stderr)
            d_up = parse_json_output(p_up)
            self.assertEqual((d_up["status"], d_up["warnings"]), ("ok", []))

            # Also verify symlinked .github/skills root does not trigger false positive
            repo2 = setup_installed_repo(
                base / "proj_root_sym",
                integration_branch="main",
                tools="codex",
                source_dir=src_051,
                commit=False,
            )
            self._populate_worker_models(repo2)
            run_script(repo2, "sync_agents.py")
            (repo2 / ".agents" / "skills" / "my-skill").mkdir(parents=True)
            (repo2 / ".agents" / "skills" / "my-skill" / "SKILL.md").write_text(
                "---\nname: my-skill\ndescription: d\n---\n", encoding="utf-8", newline="\n"
            )
            ext_skills = base / "ext_gh_skills"
            (ext_skills / "my-skill").mkdir(parents=True)
            (ext_skills / "my-skill" / "SKILL.md").write_text("# ext\n", encoding="utf-8", newline="\n")
            (repo2 / ".github").mkdir(parents=True, exist_ok=True)
            create_symlink_or_skip(self, repo2 / ".github" / "skills", ext_skills)
            git(repo2, "add", "-A")
            git(repo2, "commit", "-m", "chore: symlinked target skills root")

            p_up2 = run_script(repo2, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_up2.returncode, 0, p_up2.stdout + p_up2.stderr)
            d_up2 = parse_json_output(p_up2)
            self.assertEqual((d_up2["status"], d_up2["warnings"]), ("ok", []))

    def test_upgrade_custom_skill_copy_guidance_preserved_on_step4_and_step5_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_051 = make_source_copy(base / "src_051", version="0.5.1", strip_git=True)
            src_060 = make_source_copy(base / "src_060", version="0.6.0", strip_git=True)

            # Step 4 failure (sync_agents.py fails due to invalid overlay file)
            repo_s4 = setup_installed_repo(
                base / "proj_s4",
                integration_branch="main",
                tools="claude",
                source_dir=src_051,
                commit=False,
            )
            for root_rel in (".agents/skills/my-skill", ".claude/skills/my-skill"):
                p = repo_s4 / root_rel / "SKILL.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("---\nname: my-skill\ndescription: d\n---\n", encoding="utf-8", newline="\n")
            ov = repo_s4 / "management" / "custom" / "skills" / "aico-review.md"
            ov.parent.mkdir(parents=True, exist_ok=True)
            ov.write_bytes(b"\x82\xa0invalid-utf8\n")
            git(repo_s4, "add", "-A")
            git(repo_s4, "commit", "-m", "chore: setup step4 failure")

            p_s4_json = run_script(repo_s4, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_s4_json.returncode, 1)
            d_s4 = parse_json_output(p_s4_json)
            self.assertEqual(d_s4["status"], "error")
            self.assertTrue(any("ステップ4 (sync_agents.py)" in e for e in d_s4["errors"]), d_s4["errors"])
            self.assertEqual(len(d_s4["warnings"]), 1, d_s4["warnings"])
            self.assertIn("my-skill", d_s4["warnings"][0])

            # Step 4 failure (rebuild_indexes.py fails after sync_agents.py succeeds)
            repo_s4_idx = setup_installed_repo(
                base / "proj_s4_idx",
                integration_branch="main",
                tools="claude",
                source_dir=src_051,
                commit=False,
            )
            for root_rel in (".agents/skills/my-skill", ".claude/skills/my-skill"):
                p = repo_s4_idx / root_rel / "SKILL.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("---\nname: my-skill\ndescription: d\n---\n", encoding="utf-8", newline="\n")
            bad_disc = repo_s4_idx / "management" / "02.discussions" / "20261201-000000-discussion-bad.md"
            bad_disc.write_text("---\nmetadata:\n  nested: x\n---\n\n# bad\n", encoding="utf-8", newline="\n")
            git(repo_s4_idx, "add", "-A")
            git(repo_s4_idx, "commit", "-m", "chore: setup step4 rebuild_indexes failure")

            p_s4_idx_json = run_script(repo_s4_idx, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_s4_idx_json.returncode, 1)
            d_s4_idx = parse_json_output(p_s4_idx_json)
            self.assertEqual(d_s4_idx["status"], "error")
            self.assertTrue(any("ステップ4 (rebuild_indexes.py)" in e for e in d_s4_idx["errors"]), d_s4_idx["errors"])
            self.assertEqual(len(d_s4_idx["warnings"]), 1, d_s4_idx["warnings"])
            self.assertIn("my-skill", d_s4_idx["warnings"][0])

            # Step 5 failure (doctor.py fails due to forbidden management/archived/ directory)
            repo_s5 = setup_installed_repo(
                base / "proj_s5",
                integration_branch="main",
                tools="claude",
                source_dir=src_051,
                commit=False,
            )
            for root_rel in (".agents/skills/my-skill", ".claude/skills/my-skill"):
                p = repo_s5 / root_rel / "SKILL.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("---\nname: my-skill\ndescription: d\n---\n", encoding="utf-8", newline="\n")
            arch = repo_s5 / "management" / "archived"
            arch.mkdir()
            (arch / ".gitkeep").write_text("", encoding="utf-8", newline="\n")
            git(repo_s5, "add", "-A")
            git(repo_s5, "commit", "-m", "chore: setup step5 failure")

            p_s5_text = run_script(repo_s5, "update.py", "--source", str(src_060))
            self.assertEqual(p_s5_text.returncode, 1)
            combined_text = p_s5_text.stdout + p_s5_text.stderr
            self.assertIn("ステップ5 (doctor.py)", combined_text)
            self.assertIn("my-skill", combined_text)
            git(repo_s5, "reset", "--hard", "HEAD")

            p_s5_json = run_script(repo_s5, "update.py", "--source", str(src_060), "--json")
            self.assertEqual(p_s5_json.returncode, 1)
            d_s5 = parse_json_output(p_s5_json)
            self.assertEqual(d_s5["status"], "error")
            self.assertTrue(any("ステップ5 (doctor.py)" in e for e in d_s5["errors"]), d_s5["errors"])
            self.assertEqual(len(d_s5["warnings"]), 1, d_s5["warnings"])
            self.assertIn("my-skill", d_s5["warnings"][0])

    def test_upgrade_custom_skill_copy_guidance_across_051_and_pretty_output(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src_040 = make_source_copy(base / "src_040", version="0.4.0", strip_git=True)
            src_060 = make_source_copy(base / "src_060", version="0.6.0", strip_git=True)

            repo = setup_installed_repo(
                base / "proj_040_to_060",
                integration_branch="main",
                tools="claude",
                source_dir=src_040,
                commit=False,
            )
            self._populate_worker_models(repo)
            run_script(repo, "sync_agents.py")
            for root_rel in (".agents/skills/my-skill", ".claude/skills/my-skill"):
                p = repo / root_rel / "SKILL.md"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("---\nname: my-skill\ndescription: custom\n---\n\n# my-skill\n", encoding="utf-8", newline="\n")
            git(repo, "add", "-A")
            git(repo, "commit", "-m", "chore: seed custom skill copy at 0.4.0")

            # Upgrade 0.4.0 -> 0.6.0 (cur_t < (0, 5, 1) < tgt_t) with --pretty alone
            p_pretty = run_script(repo, "update.py", "--source", str(src_060), "--pretty")
            self.assertEqual(p_pretty.returncode, 0, p_pretty.stdout + p_pretty.stderr)
            d_pretty = _assert_pretty_json_output(self, p_pretty)
            self.assertEqual(d_pretty["status"], "warn")
            self.assertEqual(len(d_pretty["warnings"]), 1, d_pretty["warnings"])
            self.assertIn("my-skill", d_pretty["warnings"][0])
            self.assertIn(".claude/skills/my-skill", d_pretty["warnings"][0])


# Drives init.py with a fake TTY stdin (no pty, so it also runs on Windows).
_TTY_DRIVER = """
import io, runpy, sys

class TtyInput(io.StringIO):
    def isatty(self):
        return True

script = sys.argv[1]
sys.stdin = TtyInput(sys.stdin.read())
sys.argv = [script, *sys.argv[2:]]
runpy.run_path(script, run_name="__main__")
"""

# Runs a script with the nth writing (non-dry-run) call of one library function failing.
_FAIL_DRIVER = """
import importlib, runpy, sys
from pathlib import Path

script, owner, name, nth = sys.argv[1:5]
sys.path.insert(0, str(Path(script).parent))
module = importlib.import_module(owner)
original, writes = getattr(module, name), 0

def failing(*args, **kwargs):
    global writes
    if not kwargs.get("dry_run"):
        writes += 1
        if writes == int(nth):
            raise OSError("injected failure")
    return original(*args, **kwargs)

setattr(module, name, failing)
sys.argv = [script, *sys.argv[5:]]
runpy.run_path(script, run_name="__main__")
"""


class TestIntegrationPolicyLifecycle(unittest.TestCase):
    """integration_policy (local-update / pr-only) across install, init, update and upgrade."""

    MANIFEST = "management/aico-manifest.json"
    INDEXES = (
        "management/index.md",
        "management/02.discussions/index.md",
        "management/03.adr/index.md",
        "management/04.tickets/index.md",
        "management/05.runbooks/index.md",
    )
    PR_ONLY_NOTICE = "PR 型運用（`integration_policy: pr-only`）のため"
    INVALID_VALUES: tuple[Any, ...] = (None, "", 1, "bogus")
    DATA_KEYS = (
        "dry_run",
        "integration_branch",
        "integration_policy",
        "tools",
        "optional_skills",
        "source_repository",
        "pr_template",
        "pr_template_action",
        "synced_ref_files",
        "doctor",
    )

    # ----- helpers -----

    def _repo(self, base: Path) -> Path:
        return setup_installed_repo(base / "repo", tools="claude")

    def _init(self, repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return run_script(repo, "init.py", *args, clear_ci_env=True)

    def _init_tty(self, repo: Path, answers: list[str], *args: str) -> subprocess.CompletedProcess[str]:
        script = repo / "management" / "scripts" / "init.py"
        return run_cmd(
            [sys.executable, "-c", _TTY_DRIVER, str(script), *args],
            repo,
            stdin_text="".join(f"{a}\n" for a in answers),
            clear_ci_env=True,
        )

    def _assert_rc(self, proc: subprocess.CompletedProcess[str], rc: int = 0) -> None:
        self.assertEqual(proc.returncode, rc, proc.stdout + proc.stderr)

    def _manifest(self, repo: Path) -> dict[str, Any]:
        return json.loads((repo / self.MANIFEST).read_text(encoding="utf-8"))

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    def _set_policy(self, repo: Path, value: Any) -> None:
        data = self._manifest(repo)
        data["integration_policy"] = value
        self._write_json(repo / self.MANIFEST, data)

    def _drop_policy(self, repo: Path) -> list[str]:
        """Make a pre-integration_policy manifest and return the key order expected after filling."""
        data = self._manifest(repo)
        del data["integration_policy"]
        self._write_json(repo / self.MANIFEST, data)
        keys = list(data)
        keys.insert(keys.index("integration_branch") + 1, "integration_policy")
        return keys

    def _commit(self, repo: Path, message: str) -> None:
        git(repo, "add", "-A")
        git(repo, "commit", "--allow-empty", "-m", message)

    def _switch_to_pr_only(self, repo: Path) -> None:
        git(repo, "checkout", "-b", "chore/mgmt")
        self._assert_rc(self._init(repo, "--integration-policy", "pr-only"))
        self._commit(repo, "chore: switch to pr-only")

    def _create(self, repo: Path, script: str, slug: str, *args: str) -> tuple[str, str]:
        proc = run_script(repo, script, "--slug", slug, "--title", slug, *args, "--json")
        self._assert_rc(proc)
        payload = parse_json_output(proc)
        return payload["id"], payload["path"]

    def _refs(self, repo: Path, rel: str, key: str) -> Any:
        if str(SCRIPTS_LIB_ROOT) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_LIB_ROOT))
        from _lib.frontmatter import parse_frontmatter

        data, _ = parse_frontmatter((repo / rel).read_text(encoding="utf-8"))
        assert data is not None
        return data.get(key)

    def _set_refs(self, repo: Path, rel: str, key: str, value: Any) -> None:
        """Rewrite one frontmatter key directly, bypassing the two-way sync of the scripts."""
        if str(SCRIPTS_LIB_ROOT) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_LIB_ROOT))
        from _lib.frontmatter import dump_frontmatter, parse_frontmatter

        path = repo / rel
        data, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        assert data is not None
        data[key] = value
        path.write_text(dump_frontmatter(data, body, list(data)), encoding="utf-8", newline="\n")

    def _create_one_sided_records(self, repo: Path) -> dict[str, tuple[str, str]]:
        """Create records under pr-only (working branch), covering all 4 pairs; one is archived."""
        rec: dict[str, tuple[str, str]] = {}
        rec["disc"] = self._create(repo, "create_discussion.py", "disc")
        old_id, old_path = self._create(repo, "create_discussion.py", "old-disc")
        self._assert_rc(run_script(repo, "update_frontmatter.py", "--file", old_path, "--set", "status=done"))
        self._assert_rc(run_script(repo, "archive_record.py", "--target", old_id))
        rec["archived"] = (old_id, f"management/02.discussions/archived/{Path(old_path).name}")
        disc_id = rec["disc"][0]
        rec["adr"] = self._create(repo, "create_adr.py", "adr", "--discussion", disc_id)
        rec["parent"] = self._create(repo, "create_ticket.py", "parent", "--discussion", old_id)
        rec["child"] = self._create(
            repo,
            "create_ticket.py",
            "child",
            "--parent",
            rec["parent"][0],
            "--discussion",
            disc_id,
            "--adr",
            rec["adr"][0],
        )
        rec["adr2"] = self._create(repo, "create_adr.py", "adr2", "--ticket", rec["parent"][0])
        # Precondition: nothing was written back to the older records
        self.assertEqual(self._refs(repo, rec["parent"][1], "children"), [])
        self.assertEqual(self._refs(repo, rec["disc"][1], "tickets"), [])
        self.assertEqual(self._refs(repo, rec["archived"][1], "tickets"), [])
        return rec

    def _assert_completed(self, repo: Path, rec: dict[str, tuple[str, str]]) -> None:
        for name, key, others in (
            ("disc", "tickets", ["child"]),
            ("disc", "adrs", ["adr"]),
            ("archived", "tickets", ["parent"]),
            ("adr", "tickets", ["child"]),
            ("parent", "children", ["child"]),
            ("parent", "adrs", ["adr2"]),
        ):
            with self.subTest(record=name, key=key):
                self.assertEqual(self._refs(repo, rec[name][1], key), [rec[o][0] for o in others])

    def _assert_dynamic_indexes(self, repo: Path, rec: dict[str, tuple[str, str]]) -> None:
        for rel in self.INDEXES:
            self.assertNotIn(self.PR_ONLY_NOTICE, (repo / rel).read_text(encoding="utf-8"), rel)
        for rel, name in zip(self.INDEXES[1:4], ("disc", "adr", "child")):
            self.assertIn(rec[name][0], (repo / rel).read_text(encoding="utf-8"), rel)

    def _assert_no_doctor_errors(self, repo: Path) -> None:
        proc = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
        self._assert_rc(proc)
        self.assertEqual(parse_json_output(proc)["data"]["summary"]["error"], 0, proc.stdout)

    def _assert_indexes_are_notices(self, repo: Path) -> None:
        for rel in self.INDEXES:
            self.assertIn(self.PR_ONLY_NOTICE, (repo / rel).read_text(encoding="utf-8"), rel)

    def _next_version_source(self, base: Path) -> tuple[Path, str]:
        """The next version changes the rules and a skill as well, so that a stop after writing leaves a trace."""
        cur = json.loads((REPO_ROOT / "template" / self.MANIFEST).read_text(encoding="utf-8"))["aico_version"]
        major, minor, patch = (int(x) for x in cur.split("."))
        ver = f"{major}.{minor}.{patch + 1}"
        src = make_source_copy(base / "src_next", version=ver)
        for rel, old in (
            ("AGENTS.md", "\n<!-- AICO:END -->\n"),
            (".agents/skills/aico-review/SKILL.md", "\n## 報告形式\n"),
        ):
            path = src / "template" / rel
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count(old), 1, rel)
            path.write_text(text.replace(old, f"\n次の版で加えた文。\n{old}"), encoding="utf-8", newline="\n")
        return src, ver

    def _upgrade(self, repo: Path, src: Path, *args: str) -> subprocess.CompletedProcess[str]:
        """Run the target version's installer/upgrade.py directly (the emergency route)."""
        return run_cmd(
            [sys.executable, str(src / "installer" / "upgrade.py"), "--source", str(src), "--json", *args],
            repo,
            clear_ci_env=True,
        )

    def _update(self, repo: Path, src: Path, *args: str) -> subprocess.CompletedProcess[str]:
        return run_script(repo, "update.py", "--source", str(src), "--json", *args, clear_ci_env=True)

    def _assert_rejected(self, repo: Path, run: Any, expected: str) -> str:
        snap = snapshot_tree(repo)
        proc = run()
        self._assert_rc(proc, 1)
        output = proc.stdout + proc.stderr
        self.assertIn(expected, output)
        self.assertEqual(snapshot_tree(repo), snap)
        return output

    # ----- install.py -----

    def test_install_places_fills_and_validates_integration_policy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src = make_source_copy(base / "src", version="0.1.0")
            src_manifest = src / "template" / "management" / "aico-manifest.json"
            original = json.loads(src_manifest.read_text(encoding="utf-8"))

            def install(repo: Path) -> subprocess.CompletedProcess[str]:
                return run_cmd(
                    [sys.executable, str(src / "installer" / "install.py"), "--source", str(src)],
                    repo,
                )

            for label, dropped in (
                ("as-is", ()),
                ("no-policy", ("integration_policy",)),
                ("no-policy-no-branch", ("integration_policy", "integration_branch")),
            ):
                with self.subTest(label):
                    self._write_json(src_manifest, {k: v for k, v in original.items() if k not in dropped})
                    repo = init_git_repo(base / label)
                    self._assert_rc(install(repo))
                    placed = self._manifest(repo)
                    keys = list(placed)
                    self.assertEqual(placed["integration_policy"], "local-update")
                    if "integration_branch" in placed:
                        self.assertEqual(keys[keys.index("integration_branch") + 1], "integration_policy")
                    else:
                        self.assertEqual(keys[-1], "integration_policy")

            repo = init_git_repo(base / "invalid")
            paths = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if ".git" not in p.parts)
            snap = snapshot_tree(repo)
            for value in self.INVALID_VALUES:
                with self.subTest(value=value):
                    self._write_json(src_manifest, {**original, "integration_policy": value})
                    proc = install(repo)
                    self._assert_rc(proc, 1)
                    self.assertIn("integration_policy", proc.stdout + proc.stderr)
                    self.assertEqual(snapshot_tree(repo), snap)
                    self.assertEqual(
                        sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if ".git" not in p.parts),
                        paths,
                    )

    # ----- init.py -----

    def test_init_switch_to_pr_only_needs_working_branch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._repo(base)
            switch = ("--integration-policy", "pr-only")
            no_git = base / "no_git"
            shutil.copytree(repo, no_git, ignore=shutil.ignore_patterns(".git"))

            def rejected(target: Path, label: str, expected: str) -> None:
                for extra in ((), ("--dry-run",)):
                    with self.subTest(label, extra=extra):
                        self._assert_rejected(target, lambda: self._init(target, *switch, *extra), expected)

            rejected(repo, "integration-branch", "pr-only")
            git(repo, "checkout", "--detach")
            rejected(repo, "detached", "pr-only")
            rejected(no_git, "non-git", "Git")

            git(repo, "checkout", "-b", "chore/mgmt")
            before = snapshot_tree(repo)
            self._assert_rc(self._init(repo, *switch))
            after = snapshot_tree(repo)
            self.assertEqual(set(after), set(before))
            self.assertEqual(
                {rel for rel in after if after[rel] != before[rel]},
                {self.MANIFEST, *self.INDEXES},
            )
            self.assertEqual(self._manifest(repo)["integration_policy"], "pr-only")
            self._assert_indexes_are_notices(repo)

    def test_init_switch_back_completes_refs_on_any_branch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = self._repo(base)
            self._switch_to_pr_only(repo)
            rec = self._create_one_sided_records(repo)
            self._commit(repo, "docs: one-sided records")
            git(repo, "checkout", "develop")
            git(repo, "merge", "--ff-only", "chore/mgmt")
            working = base / "working"
            shutil.copytree(repo, working)
            git(working, "checkout", "chore/mgmt")
            expected = sorted(rec[n][1] for n in ("disc", "archived", "adr", "parent"))

            for label, target in (("integration-branch", repo), ("working-branch", working)):
                with self.subTest(label):
                    args = ("--integration-policy", "local-update", "--json")
                    snap = snapshot_tree(target)
                    dry = self._init(target, *args, "--dry-run")
                    self._assert_rc(dry)
                    self.assertEqual(parse_json_output(dry)["data"]["synced_ref_files"], expected)
                    self.assertEqual(snapshot_tree(target), snap)

                    proc = self._init(target, *args)
                    self._assert_rc(proc)
                    self.assertEqual(parse_json_output(proc)["data"]["synced_ref_files"], expected)
                    self.assertEqual(self._manifest(target)["integration_policy"], "local-update")
                    self._assert_completed(target, rec)
                    self._assert_dynamic_indexes(target, rec)
                    self._assert_no_doctor_errors(target)

    def test_init_interrupted_switch_back_resumes_on_rerun(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            origin = self._repo(base)
            self._switch_to_pr_only(origin)
            rec = self._create_one_sided_records(origin)
            self._commit(origin, "docs: one-sided records")
            args = ("--integration-policy", "local-update")

            # (failing call, which of its writes fails, policy then left in the manifest), in write order
            for i, (owner, name, nth, left) in enumerate(
                (
                    ("_lib.references", "write_text_atomic", 2, "pr-only"),
                    ("_lib.manifest", "save_manifest", 1, "pr-only"),
                    ("_lib.agents_sync", "apply_sync", 1, "local-update"),
                    ("_lib.indexes", "rebuild_indexes", 1, "local-update"),
                )
            ):
                with self.subTest(failing=name):
                    repo = base / f"case{i}"
                    shutil.copytree(origin, repo)
                    script = repo / "management" / "scripts" / "init.py"
                    failed = run_cmd(
                        [sys.executable, "-c", _FAIL_DRIVER, str(script), owner, name, str(nth), *args],
                        repo,
                        clear_ci_env=True,
                    )
                    self._assert_rc(failed, 1)
                    self.assertIn("injected failure", failed.stderr)
                    self.assertEqual(self._manifest(repo)["integration_policy"], left)

                    self._assert_rc(self._init(repo, *args))
                    self.assertEqual(self._manifest(repo)["integration_policy"], "local-update")
                    self._assert_completed(repo, rec)
                    self._assert_dynamic_indexes(repo, rec)
                    self._assert_no_doctor_errors(repo)

    def test_init_switch_back_with_ref_conflicts_changes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            self._switch_to_pr_only(repo)
            disc_id, _ = self._create(repo, "create_discussion.py", "disc")
            p1_id, _ = self._create(repo, "create_ticket.py", "parent-one")
            _, p2 = self._create(repo, "create_ticket.py", "parent-two")
            child_id, child = self._create(
                repo, "create_ticket.py", "child", "--parent", p1_id, "--discussion", disc_id
            )
            missing = "20000101-000000-discussion-missing"

            for label, rel, key, value, expected in (
                ("unknown-id", child, "discussions", [disc_id, missing], missing),
                ("two-parents", p2, "children", [child_id], child_id),
            ):
                original = (repo / rel).read_bytes()
                self._set_refs(repo, rel, key, value)
                for extra in ((), ("--dry-run",)):
                    with self.subTest(label, extra=extra):
                        self._assert_rejected(
                            repo,
                            lambda: self._init(repo, "--integration-policy", "local-update", *extra),
                            expected,
                        )
                (repo / rel).write_bytes(original)

    def test_init_sync_refs_completes_once_and_is_rejected_with_pr_only(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            disc_id, disc = self._create(repo, "create_discussion.py", "disc")
            adr_id, adr = self._create(repo, "create_adr.py", "adr", "--discussion", disc_id)
            parent_id, parent = self._create(repo, "create_ticket.py", "parent")
            child_id, _ = self._create(
                repo,
                "create_ticket.py",
                "child",
                "--parent",
                parent_id,
                "--discussion",
                disc_id,
                "--adr",
                adr_id,
            )
            lost = ((disc, "tickets"), (parent, "children"), (adr, "tickets"))
            for rel, key in lost:
                self._set_refs(repo, rel, key, [])
            expected = sorted(rel for rel, _ in lost)

            snap = snapshot_tree(repo)
            dry = self._init(repo, "--sync-refs", "--dry-run", "--json")
            self._assert_rc(dry)
            self.assertEqual(parse_json_output(dry)["data"]["synced_ref_files"], expected)
            self.assertEqual(snapshot_tree(repo), snap)

            first = self._init(repo, "--sync-refs", "--json")
            self._assert_rc(first)
            self.assertEqual(parse_json_output(first)["data"]["synced_ref_files"], expected)
            for rel, key in lost:
                self.assertEqual(self._refs(repo, rel, key), [child_id], rel)
            second = self._init(repo, "--sync-refs", "--json")
            self._assert_rc(second)
            self.assertEqual(parse_json_output(second)["data"]["synced_ref_files"], [])

            for value in ("bogus", ""):
                with self.subTest("argparse", value=value):
                    snap = snapshot_tree(repo)
                    self._assert_rc(self._init(repo, "--integration-policy", value), 2)
                    self.assertEqual(snapshot_tree(repo), snap)

            self._commit(repo, "docs: records")
            git(repo, "checkout", "-b", "chore/mgmt")
            both = ("--sync-refs", "--integration-policy", "pr-only")
            with self.subTest("switching to pr-only"):
                self._assert_rejected(repo, lambda: self._init(repo, *both), "--sync-refs")
            self._assert_rc(self._init(repo, "--integration-policy", "pr-only"))
            for args in (both, ("--sync-refs",), ("--sync-refs", "--dry-run")):
                with self.subTest("staying on pr-only", args=args):
                    self._assert_rejected(repo, lambda: self._init(repo, *args), "--sync-refs")

    def test_init_setting_flags_alone_do_not_start_wizard_on_tty(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            wizard = "初期設定ウィザード"
            control = self._init_tty(repo, [""] * 7)
            self._assert_rc(control)
            self.assertIn(wizard, control.stdout)

            for args in (("--sync-refs",), ("--integration-policy", "local-update")):
                with self.subTest(args=args):
                    proc = self._init_tty(repo, ["bogus"] * 7, *args)
                    self._assert_rc(proc)
                    self.assertNotIn(wizard, proc.stdout)

    def test_init_wizard_switches_keeps_and_repairs_policy(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            git(repo, "checkout", "-b", "chore/mgmt")

            def wizard(policy: str) -> subprocess.CompletedProcess[str]:
                # integration_branch, policy, tools, source, pr_template, worker_models?, optional_skills?
                return self._init_tty(repo, ["", policy, "", "", "", "N", "N"])

            def prompt_default(proc: subprocess.CompletedProcess[str], value: str) -> None:
                self.assertRegex(proc.stdout, rf"integration_policy: [^\n]*\) \[{value}\]: ")

            with self.subTest("to pr-only"):
                proc = wizard("pr-only")
                self._assert_rc(proc)
                prompt_default(proc, "local-update")
                self.assertEqual(self._manifest(repo)["integration_policy"], "pr-only")
                self._assert_indexes_are_notices(repo)

            with self.subTest("keep the default"):
                snap = snapshot_tree(repo)
                proc = wizard("")
                self._assert_rc(proc)
                prompt_default(proc, "pr-only")
                self.assertEqual(snapshot_tree(repo), snap)

            rec = self._create_one_sided_records(repo)
            with self.subTest("invalid answer"):
                self._assert_rejected(repo, lambda: wizard("bogus"), "integration_policy")

            with self.subTest("back to local-update"):
                self._assert_rc(wizard("local-update"))
                self.assertEqual(self._manifest(repo)["integration_policy"], "local-update")
                self._assert_completed(repo, rec)
                self._assert_dynamic_indexes(repo, rec)

            # Repairing an invalid value must not complete refs automatically
            disc = rec["disc"][1]
            self._set_refs(repo, disc, "tickets", [])
            for answer, result in (("", "local-update"), ("pr-only", "pr-only")):
                with self.subTest("repair", answer=answer):
                    self._set_policy(repo, "bogus")
                    proc = wizard(answer)
                    # doctor reports the one-sided ref under local-update, hence a non-zero exit there
                    self._assert_rc(proc, 1 if result == "local-update" else 0)
                    if result == "local-update":
                        self.assertIn("tools/aico init --sync-refs", proc.stderr)
                    prompt_default(proc, "local-update")
                    self.assertEqual(self._manifest(repo)["integration_policy"], result)
                    self.assertEqual(self._refs(repo, disc, "tickets"), [])

    def test_init_invalid_and_missing_policy_without_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            disc_id, disc = self._create(repo, "create_discussion.py", "disc")
            ticket_id, _ = self._create(repo, "create_ticket.py", "ticket", "--discussion", disc_id)

            for value in self.INVALID_VALUES:
                self._set_policy(repo, value)
                for extra in ((), ("--dry-run",)):
                    with self.subTest(value=value, extra=extra):
                        self._assert_rejected(
                            repo,
                            lambda: self._init(repo, "--tools", "claude", *extra),
                            "integration_policy",
                        )

            self._set_refs(repo, disc, "tickets", [])
            one_sided = (repo / disc).read_bytes()
            git(repo, "checkout", "-b", "chore/mgmt")
            for policy in ("local-update", "pr-only"):
                with self.subTest("repair", policy=policy):
                    self._set_policy(repo, "bogus")
                    proc = self._init(repo, "--integration-policy", policy, "--json")
                    # doctor reports the one-sided ref under local-update, hence a non-zero exit there
                    self._assert_rc(proc, 1 if policy == "local-update" else 0)
                    payload = parse_json_output(proc)
                    self.assertEqual(payload["data"]["synced_ref_files"], [])
                    if policy == "local-update":
                        self.assertIn("tools/aico init --sync-refs", "\n".join(payload["errors"]))
                    self.assertEqual(self._manifest(repo)["integration_policy"], policy)
                    self.assertEqual((repo / disc).read_bytes(), one_sided)

            with self.subTest("missing key"):
                self._set_policy(repo, "local-update")
                self._set_refs(repo, disc, "tickets", [ticket_id])
                expected_keys = self._drop_policy(repo)
                self._assert_rc(self._init(repo, "--tools", "claude"))
                filled = self._manifest(repo)
                self.assertEqual(filled["integration_policy"], "local-update")
                self.assertEqual(list(filled), expected_keys)

    def test_init_invalid_policy_error_shows_how_to_repair(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            self._set_policy(repo, "bogus")
            self._assert_rejected(repo, lambda: self._init(repo, "--tools", "claude"), "--integration-policy")

    def test_init_json_data_contract_including_doctor_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            disc_id, disc = self._create(repo, "create_discussion.py", "disc")
            self._create(repo, "create_ticket.py", "ticket", "--discussion", disc_id)

            def check(proc: subprocess.CompletedProcess[str], synced: list[str], *, dry_run: bool) -> dict[str, Any]:
                payload = parse_json_output(proc)
                data = payload["data"]
                self.assertEqual(set(self.DATA_KEYS) - set(data), set(), proc.stdout)
                self.assertEqual(data["dry_run"], dry_run)
                self.assertEqual(data["integration_policy"], "local-update")
                self.assertEqual(data["synced_ref_files"], synced)
                self.assertLessEqual(set(synced), set(payload["changed_files"]))
                self.assertEqual(len(payload["changed_files"]), len(set(payload["changed_files"])))
                return payload

            with self.subTest("nothing to sync"):
                proc = self._init(repo, "--tools", "claude", "--json")
                self._assert_rc(proc)
                check(proc, [], dry_run=False)

            self._set_refs(repo, disc, "tickets", [])
            with self.subTest("dry-run"):
                proc = self._init(repo, "--sync-refs", "--dry-run", "--json")
                self._assert_rc(proc)
                check(proc, [disc], dry_run=True)

            with self.subTest("normal"):
                proc = self._init(repo, "--sync-refs", "--json")
                self._assert_rc(proc)
                check(proc, [disc], dry_run=False)

            with self.subTest("doctor error"):
                _, broken = self._create(repo, "create_discussion.py", "broken")
                self._set_refs(repo, broken, "status", "no-such-status")
                self._set_refs(repo, disc, "tickets", [])
                proc = self._init(repo, "--sync-refs", "--json")
                self._assert_rc(proc, 1)
                payload = check(proc, [disc], dry_run=False)
                self.assertEqual(payload["status"], "error")
                self.assertGreater(payload["data"]["doctor"]["error"], 0)

    # ----- update.py / upgrade.py -----

    def test_update_pr_only_project_keeps_settings_and_guards_branches(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            repo = self._repo(base)
            self._switch_to_pr_only(repo)
            self._assert_rc(
                self._init(
                    repo,
                    "--disable-skills",
                    "aico-archive",
                    "--pr-template",
                    "docs/pr.md",
                    "--source",
                    "https://example.invalid/aico.git",
                )
            )
            data = self._manifest(repo)
            data["worker_models"]["claude"]["high"] = {"model": "model-x", "effort": "high"}
            self._write_json(repo / self.MANIFEST, data)
            self._assert_rc(run_script(repo, "sync_agents.py"))
            self._commit(repo, "chore: project settings")
            git(repo, "checkout", "develop")
            git(repo, "merge", "--ff-only", "chore/mgmt")

            def check_only(label: str) -> None:
                with self.subTest("--check", branch=label):
                    snap = snapshot_tree(repo)
                    proc = self._update(repo, src, "--check")
                    self._assert_rc(proc)
                    self.assertTrue(parse_json_output(proc)["data"]["update_available"])
                    self.assertEqual(snapshot_tree(repo), snap)

            def rejected(label: str) -> None:
                for name, run in (("update", self._update), ("upgrade", self._upgrade)):
                    for extra in ((), ("--dry-run",)):
                        with self.subTest(label, script=name, extra=extra):
                            self._assert_rejected(repo, lambda: run(repo, src, *extra), "pr-only")

            check_only("integration")
            rejected("integration-branch")
            git(repo, "checkout", "--detach")
            rejected("detached")

            git(repo, "checkout", "-b", "chore/update")
            check_only("working")
            before = self._manifest(repo)
            snap = snapshot_tree(repo)
            self._assert_rc(self._update(repo, src))
            after = self._manifest(repo)
            self.assertEqual(after, {**before, "aico_version": next_ver})
            self.assertEqual(list(after), list(before))
            updated = snapshot_tree(repo)
            for rel in self.INDEXES:
                self.assertEqual(updated[rel], snap[rel], rel)
            self._assert_indexes_are_notices(repo)

    def test_upgrade_local_update_guards_and_fills_legacy_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            repo = self._repo(base)

            def rejected(label: str) -> None:
                for extra in ((), ("--dry-run",)):
                    with self.subTest(label, script="upgrade", extra=extra):
                        self._assert_rejected(repo, lambda: self._upgrade(repo, src, *extra), "統合ブランチ")
                    with self.subTest(label, script="update", extra=extra):
                        output = self._assert_rejected(
                            repo, lambda: self._update(repo, src, *extra), "統合ブランチ 'develop' へ切り替えて"
                        )
                        # update.py does not accept this option, so it must not be offered
                        self.assertNotIn("--allow-non-integration", output)

            git(repo, "checkout", "-b", "feature/wip")
            rejected("working-branch")
            git(repo, "checkout", "--detach")
            rejected("detached")

            git(repo, "checkout", "develop")
            expected_keys = self._drop_policy(repo)
            self._commit(repo, "chore: legacy manifest")
            before = self._manifest(repo)
            self._assert_rc(self._upgrade(repo, src))
            after = self._manifest(repo)
            self.assertEqual(list(after), expected_keys)
            self.assertEqual(after, {**before, "integration_policy": "local-update", "aico_version": next_ver})

    def test_upgrade_shows_doctor_errors_in_the_same_form_as_init(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, _ = self._next_version_source(base)
            repo = self._repo(base)
            disc_id, disc = self._create(repo, "create_discussion.py", "disc")
            self._create(repo, "create_ticket.py", "ticket", "--discussion", disc_id)
            _, broken = self._create(repo, "create_discussion.py", "broken")
            self._set_refs(repo, disc, "tickets", [])
            self._set_refs(repo, broken, "status", "no-such-status")

            by_init = self._init(repo, "--tools", "claude", "--json")
            self._assert_rc(by_init, 1)
            expected = parse_json_output(by_init)["errors"]
            self.assertTrue(any(" -> tools/aico init --sync-refs" in e for e in expected), expected)

            self._commit(repo, "docs: broken records")
            by_upgrade = self._upgrade(repo, src)
            self._assert_rc(by_upgrade, 1)
            header, *shown = parse_json_output(by_upgrade)["errors"][0].split("\n- ")
            self.assertEqual(header, "ステップ5 (doctor.py) でエラーを検出しました:")
            self.assertEqual(shown, expected)

    def test_upgrade_names_the_cause_and_the_fix_of_unusable_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            repo = self._repo(base)
            agents = repo / "AGENTS.md"
            original = agents.read_bytes()
            bom = b"\xef\xbb\xbf"
            for name, raw, cause in (
                ("encoding", original + "日本語\n".encode("cp932"), "AGENTS.md: UTF-8 として読み込めません"),
                ("bom", bom + original, "AGENTS.md: UTF-8 BOM が含まれています"),
            ):
                agents.write_bytes(raw)
                self._commit(repo, f"docs: {name}")
                for extra in ((), ("--dry-run",)):
                    with self.subTest(name, extra=extra):
                        output = self._assert_rejected(repo, lambda: self._upgrade(repo, src, *extra), cause)
                        self.assertIn("UTF-8（BOM なし）・LF で保存し直すか、Git の履歴から正しい内容へ戻し", output)

            # A BOM does no harm unless it hides the marker on the first line: the file is updated as before
            agents.write_bytes(bom + "# 独自の規約\n\n".encode() + original)
            self._commit(repo, "docs: own rules before the block")
            self._assert_rc(self._upgrade(repo, src))
            self.assertEqual(self._manifest(repo)["aico_version"], next_ver)
            self.assertTrue(agents.read_bytes().startswith(bom + "# 独自の規約\n\n<!-- AICO:BEGIN -->\n".encode()))

    def test_upgrade_stops_before_writing_if_claude_md_cannot_be_replaced(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            repo = self._repo(base)
            claude = repo / "CLAUDE.md"
            original = claude.read_bytes()
            bom, rules = b"\xef\xbb\xbf", "独自の規約\n"
            enc_fix = (
                " -> UTF-8（BOM なし）で保存し直してコミットしてから "
                "tools/aico update を実行してください"
            )
            marker_fix = (
                " -> CLAUDE.md の AIco マーカーを修復するか、不要なマーカー行を削除してコミットしてから "
                "tools/aico update を実行してください"
            )
            for name, raw, cause, fix in (
                ("encoding", original + rules.encode("cp932"), "CLAUDE.md: UTF-8 として読み込めません", enc_fix),
                ("bom", bom + original, "CLAUDE.md: UTF-8 BOM が含まれています", enc_fix),
                ("broken-marker", b"<!-- AICO:BEGIN -->\n@AGENTS.md\n", "CLAUDE.md の AIco マーカーが破損しています", marker_fix),
                ("bad-auto-id", b"<!-- AICO:AUTO:BEGIN:Bad_Id -->\n<!-- AICO:AUTO:END:Bad_Id -->\n", "CLAUDE.md の AIco マーカーが破損しています", marker_fix),
            ):
                claude.write_bytes(raw)
                self._commit(repo, f"docs: {name}")
                for extra in ((), ("--dry-run",)):
                    with self.subTest(name, extra=extra):
                        output = self._assert_rejected(repo, lambda: self._upgrade(repo, src, *extra), cause)
                        self.assertIn(fix, output)

            # Without claude in tools, BOM/non-UTF-8 are protected without stopping update, while malformed markers still stop
            unused = base / "unused"
            shutil.copytree(repo, unused, symlinks=True)
            (unused / "CLAUDE.md").write_bytes(bom + original)
            self._write_json(unused / self.MANIFEST, {**self._manifest(unused), "tools": ["codex"]})
            self._commit(unused, "chore: codex only with BOM CLAUDE.md")
            self._assert_rc(self._upgrade(unused, src))
            self.assertEqual((unused / "CLAUDE.md").read_bytes(), bom + original)

            unused_non_utf8 = base / "unused_non_utf8"
            shutil.copytree(unused, unused_non_utf8, symlinks=True)
            (unused_non_utf8 / "CLAUDE.md").write_bytes(rules.encode("cp932"))
            self._write_json(unused_non_utf8 / self.MANIFEST, {**self._manifest(unused_non_utf8), "aico_version": "0.5.1"})
            self._commit(unused_non_utf8, "chore: non-utf8 CLAUDE.md with codex only")
            self._assert_rc(self._upgrade(unused_non_utf8, src))
            self.assertEqual((unused_non_utf8 / "CLAUDE.md").read_bytes(), rules.encode("cp932"))

            unused_broken = base / "unused_broken"
            shutil.copytree(unused_non_utf8, unused_broken, symlinks=True)
            (unused_broken / "CLAUDE.md").write_bytes(b"<!-- AICO:BEGIN -->\n@AGENTS.md\n")
            self._write_json(unused_broken / self.MANIFEST, {**self._manifest(unused_broken), "aico_version": "0.5.1"})
            self._commit(unused_broken, "chore: broken marker CLAUDE.md with codex only")
            self._assert_rejected(
                unused_broken,
                lambda: self._upgrade(unused_broken, src),
                "CLAUDE.md の AIco マーカーが破損しています",
            )

            # With claude enabled, custom rules, CRLF, no-newline, and legacy 1-line pass upgrade pre-validation;
            # sync_agents migrates legacy 1-line and appends markers to custom-only while preserving CRLF
            for label, raw, expected_after in (
                (
                    "own-rules-marked",
                    b"# Custom rules\r\n\r\n" + original.replace(b"\n", b"\r\n"),
                    b"# Custom rules\r\n\r\n" + original.replace(b"\n", b"\r\n"),
                ),
                (
                    "custom-no-marker-crlf",
                    b"# Custom rules\r\n",
                    b"# Custom rules\r\n\r\n" + original.replace(b"\n", b"\r\n"),
                ),
                (
                    "override-block-non-self-corrupting",
                    b"# Custom rules\n<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\n",
                    b"# Custom rules\n<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\n\n" + original,
                ),
                (
                    "override-trailing-non-self-corrupting",
                    b"<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\nbar\n",
                    b"<!-- AICO:OVERRIDE:BEGIN -->\nfoo\n<!-- AICO:OVERRIDE:END -->\nbar\n\n" + original,
                ),
                ("crlf-legacy", b"@AGENTS.md\r\n", original),
                ("no-newline-legacy", b"@AGENTS.md", original),
                ("blank-lines-legacy", b"\n@AGENTS.md\n\n", original),
            ):
                with self.subTest("allowed", label=label):
                    cand = base / f"allowed_{label}"
                    shutil.copytree(repo, cand, symlinks=True)
                    (cand / "CLAUDE.md").write_bytes(raw)
                    self._commit(cand, f"docs: {label}")
                    self._assert_rc(self._upgrade(cand, src, "--dry-run"))
                    self.assertEqual((cand / "CLAUDE.md").read_bytes(), raw)
                    self._assert_rc(self._upgrade(cand, src))
                    self.assertEqual((cand / "CLAUDE.md").read_bytes(), expected_after)
                    self._assert_no_doctor_errors(cand)

            # Bad AICO:AUTO <id> in existing core SKILL.md also stops upgrade BEFORE writing
            r_bad_skill = base / "bad_skill_auto_id"
            shutil.copytree(repo, r_bad_skill, symlinks=True)
            skill_md = r_bad_skill / ".agents" / "skills" / "aico-review" / "SKILL.md"
            skill_md.write_bytes(skill_md.read_bytes() + b"\n<!-- AICO:AUTO:BEGIN:Bad_Id -->\n<!-- AICO:AUTO:END:Bad_Id -->\n")
            self._commit(r_bad_skill, "chore: bad auto id in skill")
            before_bad_skill = snapshot_tree(r_bad_skill)
            self._assert_rejected(
                r_bad_skill,
                lambda: self._upgrade(r_bad_skill, src),
                "AICO:AUTO マーカーの <id> 書式が不正です",
            )
            self.assertEqual(snapshot_tree(r_bad_skill), before_bad_skill)

            claude.unlink()
            self._commit(repo, "docs: remove CLAUDE.md")
            self._assert_rc(self._update(repo, src))
            self.assertEqual(self._manifest(repo)["aico_version"], next_ver)
            self.assertEqual(claude.read_bytes(), original)
            self._assert_no_doctor_errors(repo)

    def test_install_context_file_eol_preservation_and_dir_guards(self) -> None:
        ga_block_crlf = b"# AICO:BEGIN\r\n/tools/aico text eol=lf\r\n/tools/aico.bat text eol=crlf\r\n# AICO:END\r\n"
        ga_block_lf = b"# AICO:BEGIN\n/tools/aico text eol=lf\n/tools/aico.bat text eol=crlf\n# AICO:END\n"
        agents_block_lf = (REPO_ROOT / "template" / "AGENTS.md").read_bytes()
        agents_block_crlf = agents_block_lf.replace(b"\n", b"\r\n")

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            # EOL preservation on install.py for AGENTS.md and .gitattributes
            eol_cases = [
                (
                    "pure_crlf",
                    b"# Agents\r\nrule=1\r\n",
                    b"# Agents\r\nrule=1\r\n\r\n" + agents_block_crlf,
                    b"* text=auto\r\n",
                    b"* text=auto\r\n\r\n" + ga_block_crlf,
                ),
                (
                    "mixed_eol",
                    b"# Agents\r\nrule=1\n",
                    b"# Agents\r\nrule=1\n\n" + agents_block_lf,
                    b"* text=auto\r\n*.png binary\n",
                    b"* text=auto\r\n*.png binary\n\n" + ga_block_lf,
                ),
                (
                    "no_trailing_eol",
                    b"# Agents\r\nrule=1",
                    b"# Agents\r\nrule=1\r\n\r\n" + agents_block_crlf,
                    b"* text=auto",
                    b"* text=auto\n\n" + ga_block_lf,
                ),
                (
                    "lone_cr",
                    b"# Agents\rrule=1",
                    b"# Agents\rrule=1\n\n" + agents_block_lf,
                    b"* text=auto\r*.png binary\r",
                    b"* text=auto\r*.png binary\r\r" + ga_block_lf,
                ),
            ]
            for label, ag_in, ag_out, ga_in, ga_out in eol_cases:
                with self.subTest(label):
                    repo = init_git_repo(base / f"inst_eol_{label}")
                    (repo / "AGENTS.md").write_bytes(ag_in)
                    (repo / ".gitattributes").write_bytes(ga_in)
                    git(repo, "add", "-A")
                    git(repo, "commit", "-m", f"docs: {label}")
                    proc = run_cmd([sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT)], repo)
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                    self.assertEqual((repo / "AGENTS.md").read_bytes(), ag_out)
                    self.assertEqual((repo / ".gitattributes").read_bytes(), ga_out)

            # Directory guards on AGENTS.md and CLAUDE.md
            for fname in ("AGENTS.md", "CLAUDE.md"):
                with self.subTest(dir_guard=fname):
                    repo = init_git_repo(base / f"dir_{fname}")
                    (repo / fname).mkdir()
                    (repo / fname / "keep.txt").write_text("k\n", encoding="utf-8", newline="\n")
                    before = snapshot_tree(repo)
                    proc = run_cmd(
                        [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT), "--allow-dirty"],
                        repo,
                    )
                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(snapshot_tree(repo), before)

    def test_install_context_file_symlink_guards_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            outside = base / "outside.md"
            outside.write_text("# outside\n", encoding="utf-8", newline="\n")
            for fname in ("AGENTS.md", "CLAUDE.md"):
                with self.subTest(fname=fname):
                    repo = init_git_repo(base / f"inst_sym_{fname}")
                    create_symlink_or_skip(self, repo / fname, outside)
                    before = snapshot_tree(repo)
                    proc = run_cmd(
                        [sys.executable, str(INSTALLER_DIR / "install.py"), "--source", str(REPO_ROOT), "--allow-dirty"],
                        repo,
                    )
                    self.assertEqual(proc.returncode, 1)
                    self.assertIn("シンボリックリンク", proc.stderr)
                    self.assertEqual(snapshot_tree(repo), before)

    def test_upgrade_tools_validation_agents_eol_and_claude_dir_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            tpl_block_lf = (src / "template" / "AGENTS.md").read_bytes()
            tpl_block_crlf = tpl_block_lf.replace(b"\n", b"\r\n")

            # 1. Invalid tools type in manifest stops before writing; missing tools key defaults to []
            for bad_tools in ("claude", 123, ["claude", 99]):
                with self.subTest(bad_tools=bad_tools):
                    r_bad = setup_installed_repo(base / f"bad_tools_{type(bad_tools).__name__}_{repr(bad_tools)}", tools="codex")
                    m = self._manifest(r_bad)
                    m["tools"] = bad_tools
                    self._write_json(r_bad / self.MANIFEST, m)
                    self._commit(r_bad, "chore: bad tools")
                    before = snapshot_tree(r_bad)
                    self._assert_rejected(r_bad, lambda: self._upgrade(r_bad, src), "導入先の tools は文字列の配列")
                    self.assertEqual(snapshot_tree(r_bad), before)

            r_notools = setup_installed_repo(base / "missing_tools_key", tools="codex")
            m_nt = self._manifest(r_notools)
            del m_nt["tools"]
            self._write_json(r_notools / self.MANIFEST, m_nt)
            # With missing tools key (treated as [] by upgrade.py pre-validation), BOM CLAUDE.md passes --dry-run
            (r_notools / "CLAUDE.md").write_bytes(b"\xef\xbb\xbf# own\n")
            self._commit(r_notools, "chore: omit tools key")
            self._assert_rc(self._upgrade(r_notools, src, "--dry-run"))

            # 2. CLAUDE.md directory guard when claude enabled -> stops before writing
            r_dir = setup_installed_repo(base / "upg_claude_dir", tools="claude")
            (r_dir / "CLAUDE.md").unlink()
            (r_dir / "CLAUDE.md").mkdir()
            (r_dir / "CLAUDE.md" / "keep.txt").write_text("k\n", encoding="utf-8", newline="\n")
            self._commit(r_dir, "chore: dir CLAUDE.md")
            before_dir = snapshot_tree(r_dir)
            self._assert_rejected(r_dir, lambda: self._upgrade(r_dir, src), "シンボリックリンクまたは通常ファイル以外")
            self.assertEqual(snapshot_tree(r_dir), before_dir)

            # 3. AGENTS.md and .gitattributes outer EOL preservation on upgrade replace (including marker-only pure CRLF)
            old_block_crlf = b"<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->\r\n"
            old_block_lf = b"<!-- AICO:BEGIN -->\nold\n<!-- AICO:END -->\n"
            old_block_no_eol = b"<!-- AICO:BEGIN -->\r\nold\r\n<!-- AICO:END -->"
            eol_cases = [
                ("pure_crlf", b"# Header\r\n\r\n" + old_block_crlf + b"\r\n# Tail\r\n", b"# Header\r\n\r\n" + tpl_block_crlf + b"\r\n# Tail\r\n"),
                ("marker_only_pure_crlf", old_block_crlf, tpl_block_crlf),
                ("marker_only_pure_crlf_no_eof_eol", old_block_no_eol, tpl_block_crlf.rstrip(b"\r\n")),
                ("mixed", b"# Header\r\n\n" + old_block_lf + b"\r\n# Tail\n", b"# Header\r\n\n" + tpl_block_lf + b"\r\n# Tail\n"),
                ("no_eof_eol", b"# Header\r\n\r\n" + old_block_no_eol, b"# Header\r\n\r\n" + tpl_block_crlf.rstrip(b"\r\n")),
                ("lone_cr", b"# Header\r\r" + old_block_lf + b"\r# Tail\r", b"# Header\r\r" + tpl_block_lf + b"\r# Tail\r"),
            ]
            for label, ag_in, ag_out in eol_cases:
                with self.subTest(agents_eol=label):
                    r_ag = setup_installed_repo(base / f"ag_eol_{label}", tools="codex")
                    (r_ag / "AGENTS.md").write_bytes(ag_in)
                    self._commit(r_ag, f"docs: agents {label}")
                    self._assert_rc(self._upgrade(r_ag, src))
                    ag_actual = (r_ag / "AGENTS.md").read_bytes()
                    self.assertEqual(ag_actual, ag_out)
                    if "pure_crlf" in label:
                        self.assertNotIn(b"\n", ag_actual.replace(b"\r\n", b""))
                        self.assertNotIn(b"\r", ag_actual.replace(b"\r\n", b""))

            ga_tpl_crlf = (src / "template" / ".gitattributes").read_bytes().replace(b"\n", b"\r\n")
            for ga_label, ga_in, ga_out in (
                ("marker_only_pure_crlf", b"# AICO:BEGIN\r\nold\r\n# AICO:END\r\n", ga_tpl_crlf),
                ("marker_only_pure_crlf_no_eof_eol", b"# AICO:BEGIN\r\nold\r\n# AICO:END", ga_tpl_crlf.rstrip(b"\r\n")),
            ):
                with self.subTest(gitattributes_eol=ga_label):
                    r_ga = setup_installed_repo(base / f"ga_eol_{ga_label}", tools="codex")
                    (r_ga / ".gitattributes").write_bytes(ga_in)
                    self._commit(r_ga, f"chore: ga {ga_label}")
                    self._assert_rc(self._upgrade(r_ga, src))
                    ga_actual = (r_ga / ".gitattributes").read_bytes()
                    self.assertEqual(ga_actual, ga_out)
                    self.assertNotIn(b"\n", ga_actual.replace(b"\r\n", b""))
                    self.assertNotIn(b"\r", ga_actual.replace(b"\r\n", b""))

    def test_upgrade_claude_md_symlink_guards_with_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, _ = self._next_version_source(base)
            outside = base / "outside_claude.md"
            outside.write_text("# outside\n", encoding="utf-8", newline="\n")

            # claude enabled -> symlink CLAUDE.md stops upgrade before writing
            r_on = setup_installed_repo(base / "sym_on", tools="claude")
            git(r_on, "config", "core.symlinks", "true")
            (r_on / "CLAUDE.md").unlink()
            create_symlink_or_skip(self, r_on / "CLAUDE.md", outside)
            self._commit(r_on, "chore: symlink CLAUDE.md")
            before_on = snapshot_tree(r_on)
            self._assert_rejected(r_on, lambda: self._upgrade(r_on, src), "シンボリックリンクまたは通常ファイル以外")
            self.assertEqual(snapshot_tree(r_on), before_on)

            # claude disabled -> symlink CLAUDE.md is protected without stopping upgrade
            r_off = setup_installed_repo(base / "sym_off", tools="codex")
            git(r_off, "config", "core.symlinks", "true")
            create_symlink_or_skip(self, r_off / "CLAUDE.md", outside)
            self._commit(r_off, "chore: symlink CLAUDE.md with codex only")
            self._assert_rc(self._upgrade(r_off, src))
            self.assertTrue((r_off / "CLAUDE.md").is_symlink())
            self.assertEqual(outside.read_text(encoding="utf-8"), "# outside\n")

    def test_broken_optional_skill_originals_are_repaired_as_guided(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            repo = self._repo(base)
            originals = repo / "management" / "templates" / "optional-skills"

            def contents() -> dict[str, str]:
                return {rel: digest for rel, (digest, _) in snapshot_tree(originals).items()}

            distributed = contents()
            fix = "Git の履歴から正しい内容へ戻すか、management/templates/optional-skills/ を削除してコミットしてから "

            (originals / "aico-archive").mkdir()
            (originals / "aico-archive" / "SKILL.md").write_bytes(b"# duplicate\n")
            (originals / "aico-feedback.md").write_bytes(b"\x93\xfa\n")
            (originals / "aico-write-markdown" / "SKILL.md").unlink()
            (originals / "stray.sh").write_bytes(b"echo\n")
            self._commit(repo, "chore: break the originals")

            doctor = run_script(repo, "doctor.py", "--json", clear_ci_env=True)
            self._assert_rc(doctor, 1)
            remediations = parse_json_output(doctor)["data"]["remediations"]
            for category in ("マニフェスト・ワーカー設定", "スキル・ワーカー同期"):
                found = {m: r for m, r in remediations.items() if m.startswith(f"[{category}]") and "optional-skills" in m}
                self.assertEqual(len(found), 4, remediations)
                for message, remediation in found.items():
                    with self.subTest(message):
                        self.assertEqual(
                            remediation,
                            f"{fix}tools/aico update を実行してください（配布元の内容で作り直します）",
                        )

            for run in (self._update, self._upgrade):
                output = self._assert_rejected(repo, lambda: run(repo, src), "オプショナルスキルの退避原本が競合しています")
                self.assertIn(fix, output)

            shutil.rmtree(originals)
            self._commit(repo, "chore: remove the originals")
            self._assert_rc(self._update(repo, src))
            self.assertEqual(self._manifest(repo)["aico_version"], next_ver)
            self.assertEqual(contents(), distributed)
            self._assert_no_doctor_errors(repo)

    def test_upgrade_rejects_invalid_policy_on_either_side(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, _ = self._next_version_source(base)
            src_manifest = src / "template" / "management" / "aico-manifest.json"
            src_original = json.loads(src_manifest.read_text(encoding="utf-8"))
            repo = self._repo(base)

            for value in self.INVALID_VALUES:
                with self.subTest("installed side", value=value):
                    self._set_policy(repo, value)
                    self._commit(repo, "chore: invalid policy")
                    self._assert_rejected(repo, lambda: self._upgrade(repo, src), "導入先の integration_policy")

            self._set_policy(repo, "local-update")
            self._commit(repo, "chore: restore policy")
            for value in self.INVALID_VALUES:
                with self.subTest("source side", value=value):
                    self._write_json(src_manifest, {**src_original, "integration_policy": value})
                    self._assert_rejected(repo, lambda: self._upgrade(repo, src), "配布元の integration_policy")

    def test_upgrade_rejects_unusable_integration_branch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            src, next_ver = self._next_version_source(base)
            repo = self._repo(base)
            missing = object()
            branches = {"develop": ("develop",), "working": ("-B", "chore/mgmt"), "detached": ("--detach",)}

            for policy, repaired_on in (("pr-only", "working"), ("local-update", "develop")):
                for value in (missing, None, 5, ["develop"], "", "  ", " develop", "develop "):
                    git(repo, "checkout", "develop")
                    manifest = {**self._manifest(repo), "integration_policy": policy, "integration_branch": value}
                    if value is missing:
                        del manifest["integration_branch"]
                    self._write_json(repo / self.MANIFEST, manifest)
                    self._commit(repo, "chore: unusable integration_branch")
                    # The branch check itself differs only by the value: try every branch with two of them
                    for name in branches if value in (missing, " develop") else ("develop",):
                        git(repo, "checkout", *branches[name])
                        with self.subTest(policy=policy, value=manifest.get("integration_branch", "(missing)"), on=name):
                            output = self._assert_rejected(
                                repo, lambda: self._upgrade(repo, src), "導入先の integration_branch"
                            )
                            self.assertIn("tools/aico init --integration-branch", output)

                with self.subTest("repair", policy=policy):
                    copy = base / f"repaired-{policy}"
                    shutil.copytree(repo, copy)
                    git(copy, "checkout", *branches[repaired_on])
                    self._assert_rc(self._init(copy, "--integration-branch", "develop"))
                    self._commit(copy, "chore: repair integration_branch")
                    self._assert_rc(self._upgrade(copy, src))
                    after = self._manifest(copy)
                    self.assertEqual(
                        (after["integration_branch"], after["integration_policy"], after["aico_version"]),
                        ("develop", policy, next_ver),
                    )


if __name__ == "__main__":
    unittest.main()
