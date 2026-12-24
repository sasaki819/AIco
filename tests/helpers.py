"""Shared test helpers for AIco unit and E2E tests (stdlib-only)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = REPO_ROOT / "template"
INSTALLER_DIR = REPO_ROOT / "installer"
SCRIPTS_LIB_ROOT = TEMPLATE_DIR / "management" / "scripts"


def _is_ci_env_key(key: str) -> bool:
    upper = key.upper()
    return upper in {"CI", "GITLAB_CI"} or upper.startswith(("CI_", "GITHUB_"))


def run_cmd(
    args: list[str],
    cwd: Path,
    *,
    env: dict[str, str] | None = None,
    stdin_text: str | None = None,
    clear_ci_env: bool = False,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    merged_env["PYTHONUTF8"] = "1"
    merged_env["PYTHONIOENCODING"] = "utf-8"
    if clear_ci_env:
        for existing_k in [ek for ek in merged_env if _is_ci_env_key(ek)]:
            del merged_env[existing_k]
    if env is not None:
        if os.name == "nt":
            for k, v in env.items():
                for existing_k in [ek for ek in merged_env if ek.upper() == k.upper()]:
                    del merged_env[existing_k]
                merged_env[k] = v
        else:
            merged_env.update(env)
    return subprocess.run(
        args,
        cwd=str(cwd),
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=merged_env,
        check=False,
    )


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    proc = run_cmd(["git", *args], cwd)
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    return proc


def init_git_repo(repo_dir: Path, *, default_branch: str = "develop") -> Path:
    repo_dir.mkdir(parents=True, exist_ok=True)
    git(repo_dir, "init", "-b", default_branch)
    git(repo_dir, "config", "user.name", "AIco Test")
    git(repo_dir, "config", "user.email", "aico-test@example.com")
    git(repo_dir, "config", "core.autocrlf", "false")
    (repo_dir / "README.md").write_text("# Sample Repo\n", encoding="utf-8", newline="\n")
    git(repo_dir, "add", ".")
    git(repo_dir, "commit", "-m", "chore: initial commit")
    return repo_dir


def setup_installed_repo(
    repo_dir: Path,
    *,
    integration_branch: str = "develop",
    tools: str = "claude,codex,antigravity,copilot",
    management_root: str = "management",
    source_dir: Path = REPO_ROOT,
    commit: bool = True,
) -> Path:
    init_git_repo(repo_dir, default_branch=integration_branch)
    res = run_cmd(
        [
            sys.executable,
            str(source_dir / "installer" / "install.py"),
            "--source",
            str(source_dir),
            "--management-root",
            management_root,
        ],
        repo_dir,
    )
    if res.returncode != 0:
        raise AssertionError(f"install.py failed:\n{res.stdout}\n{res.stderr}")
    res2 = run_cmd(
        [
            sys.executable,
            str(repo_dir / management_root / "scripts" / "init.py"),
            "--integration-branch",
            integration_branch,
            "--tools",
            tools,
        ],
        repo_dir,
    )
    if res2.returncode != 0:
        raise AssertionError(f"init.py failed:\n{res2.stdout}\n{res2.stderr}")
    if commit:
        git(repo_dir, "add", ".")
        git(repo_dir, "commit", "-m", "chore: install and init AIco")
    return repo_dir


def run_script(
    repo_dir: Path,
    script_name: str,
    *args: str,
    management_root: str = "management",
    env: dict[str, str] | None = None,
    clear_ci_env: bool = False,
) -> subprocess.CompletedProcess[str]:
    script_path = repo_dir / management_root / "scripts" / script_name
    return run_cmd(
        [sys.executable, str(script_path), *args],
        repo_dir,
        env=env,
        clear_ci_env=clear_ci_env,
    )


def run_wrapper(
    repo_dir: Path,
    *args: str,
    env: dict[str, str] | None = None,
    stdin_text: str | None = None,
    clear_ci_env: bool = False,
) -> subprocess.CompletedProcess[str]:
    if os.name == "nt":
        wrapper = repo_dir / "tools" / "aico.bat"
        return run_cmd(
            ["cmd", "/d", "/c", "call", str(wrapper), *args],
            repo_dir,
            env=env,
            stdin_text=stdin_text,
            clear_ci_env=clear_ci_env,
        )
    wrapper = repo_dir / "tools" / "aico"
    return run_cmd(
        [str(wrapper), *args],
        repo_dir,
        env=env,
        stdin_text=stdin_text,
        clear_ci_env=clear_ci_env,
    )


def _is_excluded_windows_bash(cand: Path) -> bool:
    """Return True if cand points to WSL System32/SysWOW64/Sysnative or WindowsApps bash."""
    parts_lower = [part.lower() for part in cand.parts]
    if "windows" in parts_lower and any(d in parts_lower for d in ("system32", "syswow64", "sysnative")):
        return True
    if "windowsapps" in parts_lower:
        return True
    sys_root = os.environ.get("SystemRoot") or os.environ.get("WINDIR")
    if sys_root:
        try:
            resolved_root = Path(sys_root).resolve()
            resolved_cand = cand.resolve()
            for sub in ("System32", "SysWOW64", "Sysnative"):
                if resolved_cand.is_relative_to(resolved_root / sub):
                    return True
        except OSError:
            pass
    return False


def find_git_bash() -> Path | None:
    """Resolve Git Bash (bash.exe) on Windows without picking up WSL System32\\bash.exe."""
    if os.name != "nt":
        return None

    candidates: list[Path] = []
    git_exe = shutil.which("git")
    if git_exe:
        git_path = Path(git_exe)
        ancestors: list[Path] = []
        try:
            resolved_git = git_path.resolve()
            ancestors.extend([resolved_git.parent, *list(resolved_git.parents)[:4]])
        except OSError:
            pass
        ancestors.extend([git_path.parent, *list(git_path.parents)[:4]])

        exec_cmd = (
            ["cmd", "/d", "/c", "call", git_exe, "--exec-path"]
            if git_path.suffix.lower() in {".cmd", ".bat"}
            else [git_exe, "--exec-path"]
        )
        p_exec = run_cmd(exec_cmd, cwd=REPO_ROOT)
        if p_exec.returncode == 0 and p_exec.stdout.strip():
            exec_dir = Path(p_exec.stdout.strip())
            ancestors.extend([exec_dir, *list(exec_dir.parents)[:4]])

        for anc in ancestors:
            candidates.extend(
                [
                    anc / "usr" / "bin" / "bash.exe",
                    anc / "bin" / "bash.exe",
                    anc / "bash.exe",
                ]
            )

    for env_dir in os.environ.get("PATH", "").split(os.pathsep):
        if not env_dir:
            continue
        p_dir = Path(env_dir)
        candidates.extend(
            [
                p_dir / "bash.exe",
                p_dir.parent / "usr" / "bin" / "bash.exe",
                p_dir.parent / "bin" / "bash.exe",
            ]
        )

    for env_key in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData"):
        base_str = os.environ.get(env_key)
        if not base_str:
            continue
        base_p = Path(base_str)
        for git_root in (base_p / "Git", base_p / "Programs" / "Git"):
            candidates.extend(
                [
                    git_root / "usr" / "bin" / "bash.exe",
                    git_root / "bin" / "bash.exe",
                ]
            )

    seen: set[str] = set()
    for cand in candidates:
        norm = os.path.normcase(str(cand))
        if norm in seen:
            continue
        seen.add(norm)
        if _is_excluded_windows_bash(cand):
            continue
        try:
            if cand.is_file():
                return cand
        except OSError:
            continue
    return None


def create_symlink_or_skip(test_case: unittest.TestCase, link_path: Path, target_path: Path) -> None:
    """Create a symlink, or skip cleanly on Windows without symlink privileges (WinError 1314)."""
    try:
        link_path.symlink_to(target_path)
    except OSError as exc:
        if os.name == "nt" and getattr(exc, "winerror", None) == 1314:
            test_case.skipTest(
                "Windows 環境でシンボリックリンク作成権限が不足しています (WinError 1314)。"
                "開発者モードを有効にするか管理者権限の PowerShell で再実行してください。"
            )
        raise


def parse_json_output(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"Expected JSON stdout (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        ) from exc
    for key in ("status", "id", "path", "changed_files", "warnings", "errors", "data"):
        if key not in data:
            raise AssertionError(f"Missing common JSON schema key {key!r} in {data!r}")
    return data


def snapshot_tree(root: Path) -> dict[str, tuple[str, int]]:
    """Return {posix_rel_path: (sha256_hex, mtime_ns)} ignoring .git and __pycache__."""
    snap: dict[str, tuple[str, int]] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if ".git" in rel.parts or "__pycache__" in rel.parts or p.suffix == ".pyc":
            continue
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        snap[rel.as_posix()] = (digest, p.stat().st_mtime_ns)
    return snap


def make_source_copy(dst_dir: Path, *, version: str, schema_version: int = 1, strip_git: bool = True) -> Path:
    """Create a standalone copy of template/ and installer/ with customized version."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        TEMPLATE_DIR,
        dst_dir / "template",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    shutil.copytree(
        INSTALLER_DIR,
        dst_dir / "installer",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    m_path = dst_dir / "template" / "management" / "aico-manifest.json"
    m_data = json.loads(m_path.read_text(encoding="utf-8"))
    m_data["aico_version"] = version
    m_data["schema_version"] = schema_version
    m_path.write_text(json.dumps(m_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    for py_name in ("install.py", "upgrade.py"):
        py_p = dst_dir / "installer" / py_name
        txt = py_p.read_text(encoding="utf-8")
        txt, replaced = re.subn(
            r'^AICO_VERSION\s*=\s*"[^"]+"',
            f'AICO_VERSION = "{version}"',
            txt,
            count=1,
            flags=re.MULTILINE,
        )
        if replaced != 1:
            raise AssertionError(f"AICO_VERSION assignment not found in {py_p}")
        py_p.write_text(txt, encoding="utf-8", newline="\n")

    if not strip_git:
        git(dst_dir, "init", "-b", "main")
        git(dst_dir, "config", "user.name", "AIco Release")
        git(dst_dir, "config", "user.email", "release@example.com")
        git(dst_dir, "add", ".")
        git(dst_dir, "commit", "-m", f"release: v{version}")
        git(dst_dir, "tag", f"v{version}")
    return dst_dir
