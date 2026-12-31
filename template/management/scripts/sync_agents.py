#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Synchronize skills, tool-specific worker definitions, and CLAUDE.md from manifest and templates."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _lib.agents_sync import _plan_to_drifts, apply_sync, plan_sync
from _lib.cli import EXIT_ERROR, EXIT_OK, add_common_args, emit_result, run_cli
from _lib.manifest import resolve_context
from _lib.validation import require_non_integration_in_pr_only


def main() -> int:
    parser = argparse.ArgumentParser(description=".agents/skills/ 同期・スキル別オーバーレイ注入・ワーカー定義生成・CLAUDE.md 同期を実行する")
    parser.add_argument(
        "--only",
        choices=["all", "skills", "workers", "context"],
        default="all",
        help="同期対象の絞り込み（既定: all）",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="ファイルを書き換えずに同期ドリフトを検査（差分ありで終了コード 1）",
    )
    add_common_args(parser, dry_run=True, root=True, allow_non_integration=False)
    args = parser.parse_args()

    ctx = resolve_context(__file__, args.root)

    if args.check:
        plan = plan_sync(ctx, only=args.only, collect_errors=False)
        drifts = _plan_to_drifts(ctx, plan)
        warnings = plan.warnings
        notices = list(plan.notices)
        if drifts:
            text = f"同期ドリフトを {len(drifts)} 件検出しました:\n- " + "\n- ".join(drifts)
            if notices:
                text += "\n通知:\n- " + "\n- ".join(notices)
            return emit_result(
                as_json=args.as_json,
                pretty=args.pretty,
                status="error",
                text=text,
                warnings=warnings,
                errors=drifts,
                data={"only": args.only, "check": True, "drift_count": len(drifts), "notices": notices},
                exit_code=EXIT_ERROR,
            )
        text = "同期状態は最新です（ドリフトなし）"
        if notices:
            text += "\n通知:\n- " + "\n- ".join(notices)
        return emit_result(
            as_json=args.as_json,
            pretty=args.pretty,
            status="warn" if warnings else "ok",
            text=text,
            warnings=warnings,
            data={"only": args.only, "check": True, "drift_count": 0, "notices": notices},
            exit_code=EXIT_OK,
        )

    require_non_integration_in_pr_only(ctx)
    plan = plan_sync(ctx, only=args.only)
    changed, deleted, warnings = apply_sync(ctx, only=args.only, dry_run=args.dry_run, plan=plan)
    notices = list(plan.notices)
    all_changed = changed + deleted
    if args.dry_run:
        msg = f"[DRY-RUN] 同期予定: 作成/更新 {len(changed)}件, 削除 {len(deleted)}件"
    elif all_changed:
        msg = f"同期完了: 作成/更新 {len(changed)}件, 削除 {len(deleted)}件"
    else:
        msg = "同期状態はすでに最新です（変更なし）"
    if notices:
        msg += "\n通知:\n- " + "\n- ".join(notices)

    return emit_result(
        as_json=args.as_json,
        pretty=args.pretty,
        status="warn" if warnings else "ok",
        text=msg,
        changed_files=all_changed,
        warnings=warnings,
        data={
            "only": args.only,
            "dry_run": args.dry_run,
            "changed_count": len(changed),
            "deleted_count": len(deleted),
            "notices": notices,
        },
        exit_code=EXIT_OK,
    )


if __name__ == "__main__":
    run_cli(main)
