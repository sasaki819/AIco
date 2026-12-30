#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Update record YAML frontmatter with schema, transition, 3-axis, and cross-ref validation."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from _lib.cli import AicoError, AicoUsageError, add_common_args, emit_result, run_cli, to_posix_rel
from _lib.frontmatter import read_frontmatter, rewrite_frontmatter
from _lib.fs import UnreadableFileError, read_text_utf8, write_text_atomic
from _lib.manifest import resolve_context
from _lib.naming import format_timestamp, now_local
from _lib.validation import (
    BIDIRECTIONAL_REFS,
    IMMUTABLE_KEYS,
    REFERENCE_KINDS,
    SCHEMA_KEYS,
    count_unresolved_findings,
    detect_record_kind,
    ref_ids,
    require_non_integration_in_pr_only,
    resolve_target,
    rewrite_record,
    sync_bidirectional_ref,
    validate_record_frontmatter,
    validate_transition,
)


def _parse_kv(raw: str, flag_name: str) -> tuple[str, str]:
    if "=" not in raw:
        raise AicoUsageError(f"{flag_name} は 'key=value' 形式で指定してください: {raw!r}")
    key, val = raw.split("=", 1)
    key = key.strip()
    if not key:
        raise AicoUsageError(f"{flag_name} のキーが空です: {raw!r}")
    return key, val


def _resolve_file_path(raw: str, repo_root: Path) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p.resolve()
    cwd_cand = (Path.cwd() / p).resolve()
    if cwd_cand.is_file():
        return cwd_cand
    repo_cand = (repo_root / p).resolve()
    if repo_cand.is_file():
        return repo_cand
    return cwd_cand


def main() -> int:
    parser = argparse.ArgumentParser(description="記録の YAML frontmatter を検証付きで更新する")
    parser.add_argument("--file", required=True, help="対象 Markdown ファイルパス")
    parser.add_argument("--set", dest="sets", action="append", default=[], help="スカラー値設定 (key=value)。本文だけを直した場合の更新日時は --set updated=now で更新する")
    parser.add_argument("--set-null", dest="set_nulls", action="append", default=[], help="null 許容キーをクリア (key)")
    parser.add_argument("--add", dest="adds", action="append", default=[], help="配列キーへ重複なしで追記 (list_key=value)")
    parser.add_argument("--remove", dest="removes", action="append", default=[], help="配列キーから削除 (list_key=value)")
    parser.add_argument("--supersedes", default=None, help="置換する旧 ADR ID（ADR を accepted にする際のみ許可）")
    parser.add_argument("--force", action="store_true", help="通常遷移外の状態補正を許可（不変キー・不正3軸・未解決指摘残存は不可）")
    add_common_args(parser, dry_run=True, root=True, allow_non_integration=False)
    args = parser.parse_args()

    if not (args.sets or args.set_nulls or args.adds or args.removes or args.supersedes):
        raise AicoUsageError("--set / --set-null / --add / --remove / --supersedes のいずれかを指定してください")

    ctx = resolve_context(__file__, args.root)
    require_non_integration_in_pr_only(ctx)
    file_path = _resolve_file_path(args.file, ctx.repo_root)
    if not file_path.is_file():
        raise AicoError(f"対象ファイルが存在しません: {args.file}")

    rel_file = to_posix_rel(file_path, ctx.repo_root)
    kind = detect_record_kind(ctx.management_root, file_path)
    if kind not in SCHEMA_KEYS:
        raise AicoError(
            f"{rel_file}: frontmatter を持つ記録ではないため更新できません（対象：議事録・ADR・チケットの index.md・"
            "ノート・レビュー指摘・Runbook 手順書・Runbook 実施記録の index.md）"
        )
    try:
        old_data, _ = read_frontmatter(file_path)
    except UnreadableFileError as exc:
        raise AicoError(f"{rel_file}: {exc.reason}") from exc

    rec_id = str(old_data.get("id", ""))
    schema = SCHEMA_KEYS[kind]
    allowed_keys = set(schema["required"]) | set(schema["optional"])
    list_keys = set(schema["lists"])
    nullable_keys = set(schema["nullable"])

    new_data: dict[str, Any] = {
        k: (list(v) if isinstance(v, list) else v) for k, v in old_data.items()
    }

    # References given in the arguments: the others are only rewritten as IDs, leaving their counterparts alone
    given: set[tuple[str, str]] = set()

    def to_ids(key: str, values: list[str]) -> list[str]:
        """Replace paths, as an earlier version wrote them, with the IDs. A path of no record stays as is."""
        ids = []
        for value in values:
            if re.search(r"[/\\]|\.md$", value):
                try:
                    kinds = REFERENCE_KINDS[(kind, key)]
                    value = resolve_target(ctx, value, allowed_kinds=kinds, include_archived=True).record_id
                except UnreadableFileError:
                    raise
                except AicoError:
                    pass
            ids.append(value)
        return list(dict.fromkeys(ids))

    def resolve_ref(key: str, value: str, written: list[str]) -> str:
        """Return the ID of the record that value (an ID or a path) refers to.

        Only a new reference has to be valid: one already written there may be broken, and stays as is.
        """
        kinds = REFERENCE_KINDS[(kind, key)]
        try:
            ref_id = resolve_target(ctx, value, allowed_kinds=kinds, include_archived=True).record_id
        except AicoError:
            if value in written:
                return value
            raise
        if ref_id == rec_id and kind in kinds and ref_id not in written:
            raise AicoError(f"自身を {key} に{'追加' if key in list_keys else '指定'}できません")
        return ref_id

    # Apply --set
    for item in args.sets:
        k, v = _parse_kv(item, "--set")
        if k in IMMUTABLE_KEYS:
            raise AicoError(f"不変キー '{k}' は変更できません")
        if k not in allowed_keys:
            raise AicoError(f"記録種別 '{kind}' に未知キー '{k}' は設定できません")
        if k in list_keys:
            raise AicoError(f"配列キー '{k}' の更新には --add / --remove を使用してください")
        if (kind, k) in REFERENCE_KINDS:
            v = resolve_ref(k, v, ref_ids(new_data.get(k)))
            given.add((k, v))
        new_data[k] = v

    # Apply --set-null
    for k in args.set_nulls:
        k = k.strip()
        if k in IMMUTABLE_KEYS:
            raise AicoError(f"不変キー '{k}' は変更できません")
        if k not in allowed_keys:
            raise AicoError(f"記録種別 '{kind}' に未知キー '{k}' は設定できません")
        if k not in nullable_keys:
            raise AicoError(f"キー '{k}' は null を許容しません")
        new_data[k] = None

    # Apply --add
    for item in args.adds:
        k, v = _parse_kv(item, "--add")
        if k not in allowed_keys:
            raise AicoError(f"記録種別 '{kind}' に未知キー '{k}' は設定できません")
        if k not in list_keys:
            raise AicoError(f"キー '{k}' は配列キーではありません")
        if not v.strip():
            raise AicoError(f"配列キー '{k}' に空値は追加できません")
        cur = to_ids(k, ref_ids(new_data.get(k)))
        ref_id = resolve_ref(k, v, cur)
        given.add((k, ref_id))
        new_data[k] = list(dict.fromkeys([*cur, ref_id]))

    # Apply --remove
    for item in args.removes:
        k, v = _parse_kv(item, "--remove")
        if k not in allowed_keys:
            raise AicoError(f"記録種別 '{kind}' に未知キー '{k}' は設定できません")
        if k not in list_keys:
            raise AicoError(f"キー '{k}' は配列キーではありません")
        targets = to_ids(k, [v])
        new_data[k] = [x for x in to_ids(k, ref_ids(new_data.get(k))) if x not in targets]

    # Validate --supersedes
    old_adr = None
    if args.supersedes:
        if kind != "adr":
            raise AicoError("--supersedes は ADR ファイルに対してのみ使用できます")
        if new_data.get("status") != "accepted":
            raise AicoError("--supersedes は ADR が status: accepted のときのみ許可されます")
        old_adr = resolve_target(ctx, args.supersedes, allowed_kinds=("adr",), include_archived=True)
        if old_adr.record_id == rec_id:
            raise AicoError("自身を --supersedes の対象には指定できません")

    # Auto-bump updated timestamp when data changed
    ts = format_timestamp(now_local())
    data_changed = new_data != old_data
    if data_changed:
        new_data["updated"] = ts

    # Validate schema & transitions
    fm_errors = validate_record_frontmatter(kind, new_data, file_path)
    if fm_errors:
        raise AicoError("frontmatter 検証エラー:\n- " + "\n- ".join(fm_errors))

    tr_errors = validate_transition(kind, old_data, new_data, force=args.force)
    if tr_errors:
        raise AicoError("状態遷移検証エラー:\n- " + "\n- ".join(tr_errors))

    # Always guard: status -> done requires 0 unresolved findings
    if kind in ("ticket", "runbook_record") and new_data.get("status") == "done":
        open_f, inprog_f, _ = count_unresolved_findings(file_path.parent, is_ticket=kind == "ticket")
        unresolved = open_f + inprog_f
        if unresolved:
            ids = ", ".join(f.record_id for f in unresolved)
            raise AicoError(
                f"未解決のレビュー指摘（open / in-progress）が {len(unresolved)} 件残っているため status: done へ更新できません: {ids}"
            )

    # References to write back on the counterpart records
    bidir_ops: list[tuple[str, list[str], list[str]]] = []
    for key in ("parent", "children", "discussions", "adrs", "tickets"):
        if (kind, key) not in BIDIRECTIONAL_REFS:
            continue
        old_ids, new_ids = ref_ids(old_data.get(key)), ref_ids(new_data.get(key))
        if new_ids == old_ids:
            continue
        added = [x for x in new_ids if x not in old_ids and (key, x) in given]
        removed = [x for x in to_ids(key, old_ids) if x not in new_ids]
        if added or removed:
            bidir_ops.append((key, added, removed))

    def write_back(dry_run: bool) -> list[Path]:
        return [
            path
            for key, added, removed in bidir_ops
            for path in sync_bidirectional_ref(
                ctx,
                source_kind=kind,
                source_id=rec_id,
                key=key,
                added_ids=added,
                removed_ids=removed,
                timestamp=ts,
                dry_run=dry_run,
            )
        ]

    # Prepare every write (the dry run validates all counterparts) before executing the first one
    new_content = rewrite_frontmatter(read_text_utf8(file_path), new_data, schema["order"])
    write_back(dry_run=True)
    old_adr_content = ""
    if old_adr is not None:
        old_adr_data = {**old_adr.data, "status": "deprecated", "superseded_by": rec_id, "updated": ts}
        old_adr_content = rewrite_record(old_adr, old_adr_data)

    written: list[Path] = []
    if write_text_atomic(file_path, new_content, dry_run=args.dry_run):
        written.append(file_path)
    written.extend(write_back(dry_run=args.dry_run))
    if old_adr is not None and write_text_atomic(old_adr.path, old_adr_content, dry_run=args.dry_run):
        written.append(old_adr.path)
    changed = list(dict.fromkeys(to_posix_rel(p, ctx.repo_root) for p in written))

    if args.dry_run:
        msg = f"[DRY-RUN] 更新予定: {rel_file} (変更ファイル数: {len(changed)})"
    elif changed:
        msg = f"更新完了: {rel_file} (変更ファイル数: {len(changed)})"
    else:
        msg = f"変更なし: {rel_file}"

    ordered_keys = list(schema["order"]) + [k for k in new_data if k not in schema["order"]]
    updated_fields: dict[str, Any] = {
        k: new_data[k]
        for k in ordered_keys
        if k in new_data and (k not in old_data or old_data[k] != new_data[k])
    }

    return emit_result(
        as_json=args.as_json,
        pretty=args.pretty,
        status="ok",
        text=msg,
        record_id=rec_id,
        path=rel_file,
        changed_files=changed,
        data={"kind": kind, "dry_run": args.dry_run, "updated_fields": updated_fields},
    )


if __name__ == "__main__":
    run_cli(main)
