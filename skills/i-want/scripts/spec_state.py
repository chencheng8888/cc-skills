#!/usr/bin/env python3
"""Minimal zero-dependency state & gate manager for cc-skills (.specs/ protocol).

Each skill bundles an identical copy of this script so it works standalone when
installed via `npx skills add` without relying on shared parent directories.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SPECS_DIR_NAME = ".specs"
ARCHIVE_DIR_NAME = "archive"
META_FILE_NAME = "meta.json"
ROADMAP_FILE_NAME = "roadmap.md"

VALID_STATUSES = (
    "spec_draft",
    "spec_approved",
    "plan_draft",
    "plan_approved",
    "in_progress",
    "reviewing",
    "ready_to_archive",
)

# 受控状态机邻接表：禁止正向越级跳过人工审批，允许幂等自转与受控回退返工
ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "spec_draft": ("spec_draft", "spec_approved"),
    "spec_approved": ("spec_approved", "spec_draft", "plan_draft"),
    "plan_draft": ("plan_draft", "spec_draft", "plan_approved"),
    "plan_approved": ("plan_approved", "spec_draft", "plan_draft", "in_progress"),
    "in_progress": ("in_progress", "spec_draft", "plan_draft", "reviewing"),
    "reviewing": ("reviewing", "spec_draft", "plan_draft", "in_progress", "ready_to_archive"),
    "ready_to_archive": ("ready_to_archive", "spec_draft", "plan_draft", "in_progress", "reviewing"),
}

SLUG_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
TASK_CHECKED_RE = re.compile(r"^\s*[-*]\s+\[[xX]\]\s+", re.MULTILINE)
TASK_UNCHECKED_RE = re.compile(r"^\s*[-*]\s+\[\s\]\s+", re.MULTILINE)
# 发现项三级标题（如 ### 1. Title），用于与已解析的状态标记做 Fail-Closed 交叉校验
REVIEW_FINDING_HEADING_RE = re.compile(r"^\s*###\s+\d+\.\s+", re.MULTILINE)
# 审查发现项的状态标记，同时兼容中英文标签、全/半角冒号与反引号包裹，供 double-check 回写与归档门禁解析
REVIEW_OPEN_RE = re.compile(
    r"^\s*[-*]\s+\*\*(?:Status|状态)\*\*\s*[:：]\s*`?(?:OPEN\b|待修复|未修复|待处理)`?",
    re.MULTILINE | re.IGNORECASE,
)
REVIEW_RESOLVED_RE = re.compile(
    r"^\s*[-*]\s+\*\*(?:Status|状态)\*\*\s*[:：]\s*`?(?:(?:FIXED|SKIPPED|WONTFIX)\b|已修复|已跳过|不修复|忽略)`?",
    re.MULTILINE | re.IGNORECASE,
)


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def find_repo_root(explicit_root: str | None) -> Path:
    if explicit_root:
        return Path(explicit_root).expanduser().resolve()
    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if (candidate / ".git").exists():
            return candidate
    return cwd


def specs_dir(root: Path) -> Path:
    return root / SPECS_DIR_NAME


def validate_slug(slug: str) -> str:
    # 拒绝路径穿越与非法目录名，确保所有读写严格落在 .specs/ 下
    if not SLUG_PATTERN.match(slug) or slug == ARCHIVE_DIR_NAME:
        raise ValueError(
            f"Invalid slug '{slug}': use lowercase letters, digits, and hyphens "
            f"(1-64 chars, cannot be '{ARCHIVE_DIR_NAME}')."
        )
    return slug


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp_path, path)


def read_meta(task_dir: Path) -> dict[str, Any]:
    meta_path = task_dir / META_FILE_NAME
    if not meta_path.is_file():
        raise FileNotFoundError(f"Missing {META_FILE_NAME} in {task_dir}")
    return json.loads(meta_path.read_text(encoding="utf-8"))


def git_exclude_path(root: Path) -> Path | None:
    if not (root / ".git").exists():
        return None
    # 使用 --git-path 兼容普通仓库与 git worktree，避免写脏团队共用的 .gitignore
    res = subprocess.run(
        ["git", "rev-parse", "--git-path", "info/exclude"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0 or not res.stdout.strip():
        return None
    return (root / res.stdout.strip()).resolve()


def _file_ignores_specs(path: Path | None) -> bool:
    if not path or not path.is_file():
        return False
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line in {".specs", ".specs/", "/.specs", "/.specs/"}:
            return True
    return False


def is_specs_ignored(root: Path) -> bool:
    if _file_ignores_specs(root / ".gitignore"):
        return True
    if _file_ignores_specs(git_exclude_path(root)):
        return True
    if (root / ".git").exists():
        res = subprocess.run(
            ["git", "check-ignore", "-q", SPECS_DIR_NAME],
            cwd=root,
            capture_output=True,
            check=False,
        )
        if res.returncode == 0:
            return True
    return False


def _append_specs_ignore(target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    entry = "# Local SDD workflow artifacts (cc-skills)\n.specs/\n"
    if target.is_file():
        existing = target.read_text(encoding="utf-8")
        prefix = "" if (not existing or existing.endswith("\n")) else "\n"
        sep = "\n" if existing.strip() else ""
        target.write_text(existing + prefix + sep + entry, encoding="utf-8")
    else:
        target.write_text(entry, encoding="utf-8")


def ensure_ignore(root: Path, *, use_gitignore: bool = False) -> tuple[bool, str | None]:
    if is_specs_ignored(root):
        return False, "already_ignored"
    # Git 仓库默认优先写入本机独享的 .git/info/exclude，不污染团队 .gitignore；非 Git 目录退回 .gitignore
    exclude = None if use_gitignore else git_exclude_path(root)
    target = exclude if exclude is not None else (root / ".gitignore")
    _append_specs_ignore(target)
    return True, str(target)


def inspect_task(task_dir: Path) -> dict[str, Any]:
    meta = read_meta(task_dir)
    spec_path = task_dir / "spec.md"
    design_path = task_dir / "design.md"
    tasks_path = task_dir / "tasks.md"
    review_path = task_dir / "review.md"

    def non_empty(path: Path) -> bool:
        return path.is_file() and bool(path.read_text(encoding="utf-8").strip())

    completed_tasks = 0
    pending_tasks = 0
    if tasks_path.is_file():
        tasks_text = tasks_path.read_text(encoding="utf-8")
        completed_tasks = len(TASK_CHECKED_RE.findall(tasks_text))
        pending_tasks = len(TASK_UNCHECKED_RE.findall(tasks_text))

    open_findings = 0
    resolved_findings = 0
    finding_headings = 0
    if review_path.is_file():
        review_text = review_path.read_text(encoding="utf-8")
        open_findings = len(REVIEW_OPEN_RE.findall(review_text))
        resolved_findings = len(REVIEW_RESOLVED_RE.findall(review_text))
        finding_headings = len(REVIEW_FINDING_HEADING_RE.findall(review_text))
    unparsed_findings = max(0, finding_headings - (open_findings + resolved_findings))

    return {
        "slug": meta.get("slug", task_dir.name),
        "title": meta.get("title", task_dir.name),
        "status": meta.get("status", "unknown"),
        "dir": str(task_dir),
        "branch": meta.get("branch"),
        "base_commit": meta.get("base_commit"),
        "created_at": meta.get("created_at"),
        "updated_at": meta.get("updated_at"),
        "files": {
            "spec": non_empty(spec_path),
            "design": non_empty(design_path),
            "tasks": non_empty(tasks_path),
            "review": non_empty(review_path),
        },
        "tasks_progress": {
            "completed": completed_tasks,
            "pending": pending_tasks,
            "total": completed_tasks + pending_tasks,
        },
        "review_progress": {
            "open": open_findings,
            "resolved": resolved_findings,
            "headings": finding_headings,
            "unparsed": unparsed_findings,
        },
    }


def list_active_task_dirs(root: Path) -> list[Path]:
    base = specs_dir(root)
    if not base.is_dir():
        return []
    dirs: list[Path] = []
    for child in sorted(base.iterdir()):
        if not child.is_dir() or child.name == ARCHIVE_DIR_NAME:
            continue
        if (child / META_FILE_NAME).is_file():
            dirs.append(child)
    return dirs


def resolve_task_dir(
    root: Path, slug: str | None
) -> tuple[Path | None, str | None, list[str], str]:
    if slug:
        validate_slug(slug)
        candidate = specs_dir(root) / slug
        if not (candidate / META_FILE_NAME).is_file():
            return None, f"Active spec '{slug}' not found under {specs_dir(root)}.", [], "none"
        return candidate, None, [slug], "explicit_slug"

    active = list_active_task_dirs(root)
    slugs = [d.name for d in active]
    if len(active) == 0:
        return None, "no_active_spec", [], "none"
    if len(active) == 1:
        return active[0], None, slugs, "single_active"

    # 多活跃任务并行时，仅当当前 Git 分支恰好唯一命中 1 个任务才自动锁定，避免同分支多任务误判
    current_branch, _ = git_head_info(root)
    if current_branch and current_branch != "HEAD":
        branch_matches: list[Path] = []
        for task_dir in active:
            try:
                if read_meta(task_dir).get("branch") == current_branch:
                    branch_matches.append(task_dir)
            except (OSError, json.JSONDecodeError):
                continue
        if len(branch_matches) == 1:
            return branch_matches[0], None, slugs, "git_branch"

    return None, "ambiguous_active_specs", slugs, "none"


def git_head_info(root: Path) -> tuple[str | None, str | None]:
    if not (root / ".git").exists():
        return None, None
    branch = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    return (
        branch.stdout.strip() if branch.returncode == 0 else None,
        head.stdout.strip() if head.returncode == 0 else None,
    )


def git_change_summary(root: Path, base_commit: str | None = None) -> dict[str, Any]:
    if not (root / ".git").exists():
        return {"is_git_repo": False}
    branch, head_commit = git_head_info(root)
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    dirty_files = [line for line in status.stdout.splitlines() if line.strip()]
    uncommitted_count = len(dirty_files)

    # 用 merge-base --is-ancestor 校验 base_commit 仍在线性历史上，避免 rebase 改写历史后误算 diff
    base_commit_valid = False
    committed_since_base: int | None = None
    diff_command_hint: str | None = None
    if base_commit and head_commit:
        anc = subprocess.run(
            ["git", "merge-base", "--is-ancestor", base_commit, "HEAD"],
            cwd=root,
            capture_output=True,
            check=False,
        )
        if anc.returncode == 0:
            base_commit_valid = True
            cnt = subprocess.run(
                ["git", "rev-list", "--count", f"{base_commit}..HEAD"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )
            if cnt.returncode == 0 and cnt.stdout.strip().isdigit():
                committed_since_base = int(cnt.stdout.strip())
            diff_command_hint = f"git diff {base_commit}"

    has_changes = (uncommitted_count > 0) or bool(committed_since_base and committed_since_base > 0)
    return {
        "is_git_repo": True,
        "branch": branch,
        "head_commit": head_commit,
        "base_commit": base_commit,
        "base_commit_valid": base_commit_valid,
        "committed_since_base": committed_since_base,
        "uncommitted_count": uncommitted_count,
        "has_changes": has_changes,
        "diff_command_hint": diff_command_hint,
    }


def emit(payload: dict[str, Any], exit_code: int = 0) -> int:
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return exit_code


def cmd_init(args: argparse.Namespace, root: Path) -> int:
    try:
        slug = validate_slug(args.slug)
    except ValueError as exc:
        return emit({"ok": False, "error": str(exc)}, 1)

    task_dir = specs_dir(root) / slug
    if task_dir.exists():
        return emit(
            {"ok": False, "error": f"Spec directory already exists: {task_dir}"},
            1,
        )

    task_dir.mkdir(parents=True, exist_ok=False)
    ts = now_iso()
    branch, head_commit = git_head_info(root)
    meta = {
        "schema_version": 1,
        "slug": slug,
        "title": args.title or slug,
        "status": "spec_draft",
        "branch": branch,
        "base_commit": head_commit,
        "created_at": ts,
        "updated_at": ts,
        "artifacts": {
            "spec": "spec.md",
            "design": "design.md",
            "tasks": "tasks.md",
            "review": "review.md",
        },
    }
    write_json_atomic(task_dir / META_FILE_NAME, meta)

    gitignore_updated = False
    ignore_target: str | None = None
    if args.ensure_gitignore:
        gitignore_updated, ignore_target = ensure_ignore(root, use_gitignore=True)
    elif args.ensure_ignore:
        gitignore_updated, ignore_target = ensure_ignore(root, use_gitignore=False)
    ignored = is_specs_ignored(root)

    return emit(
        {
            "ok": True,
            "slug": slug,
            "dir": str(task_dir),
            "spec_path": str(task_dir / "spec.md"),
            "status": "spec_draft",
            "branch": branch,
            "base_commit": head_commit,
            "gitignore_ignored": ignored,
            "gitignore_updated": gitignore_updated,
            "ignore_target": ignore_target,
        },
        0,
    )


def cmd_status(args: argparse.Namespace, root: Path) -> int:
    roadmap = specs_dir(root) / ROADMAP_FILE_NAME
    if args.slug:
        try:
            task_dir, err, _, _ = resolve_task_dir(root, args.slug)
        except ValueError as exc:
            return emit({"ok": False, "error": str(exc)}, 1)
        if not task_dir:
            return emit({"ok": False, "error": err}, 1)
        return emit(
            {
                "ok": True,
                "root": str(root),
                "gitignore_ignored": is_specs_ignored(root),
                "has_roadmap": roadmap.is_file(),
                "active": [inspect_task(task_dir)],
            },
            0,
        )

    active = [inspect_task(d) for d in list_active_task_dirs(root)]
    return emit(
        {
            "ok": True,
            "root": str(root),
            "gitignore_ignored": is_specs_ignored(root),
            "has_roadmap": roadmap.is_file(),
            "active_count": len(active),
            "active": active,
        },
        0,
    )


def cmd_transition(args: argparse.Namespace, root: Path) -> int:
    if args.status not in VALID_STATUSES:
        return emit(
            {
                "ok": False,
                "error": f"Invalid status '{args.status}'. Allowed: {', '.join(VALID_STATUSES)}",
            },
            1,
        )
    try:
        task_dir, err, slugs, resolved_by = resolve_task_dir(root, args.slug)
    except ValueError as exc:
        return emit({"ok": False, "error": str(exc)}, 1)

    if not task_dir:
        return emit({"ok": False, "error": err, "active_slugs": slugs}, 1)

    meta = read_meta(task_dir)
    prev_status = meta.get("status")
    allowed_next = ALLOWED_TRANSITIONS.get(str(prev_status), ())
    if not args.force and prev_status in ALLOWED_TRANSITIONS and args.status not in allowed_next:
        return emit(
            {
                "ok": False,
                "slug": meta.get("slug", task_dir.name),
                "error": (
                    f"Invalid transition '{prev_status}' -> '{args.status}'. "
                    f"Allowed next statuses: {', '.join(allowed_next)}. "
                    "Pass --force only if explicitly instructed by the user."
                ),
                "previous_status": prev_status,
                "requested_status": args.status,
                "allowed_next": list(allowed_next),
            },
            1,
        )

    meta["status"] = args.status
    # 若初始化时仓库尚无 commit，进入实现阶段时补录 base_commit，已存在则绝不覆盖以保住初始基线
    if args.status == "in_progress":
        branch, head_commit = git_head_info(root)
        if not meta.get("base_commit") and head_commit:
            meta["base_commit"] = head_commit
        if not meta.get("branch") and branch:
            meta["branch"] = branch
    meta["updated_at"] = now_iso()
    write_json_atomic(task_dir / META_FILE_NAME, meta)
    return emit(
        {
            "ok": True,
            "slug": meta["slug"],
            "previous_status": prev_status,
            "status": args.status,
            "resolved_by": resolved_by,
            "forced": bool(args.force),
        },
        0,
    )


def cmd_gate(args: argparse.Namespace, root: Path) -> int:
    stage = args.stage
    try:
        task_dir, err, slugs, resolved_by = resolve_task_dir(root, args.slug)
    except ValueError as exc:
        return emit({"ok": False, "error": str(exc)}, 1)

    # double-check 支持无 .specs/ 时的独立工程轴降级审查，不强行卡死
    if stage == "review" and err == "no_active_spec":
        return emit(
            {
                "ok": True,
                "stage": "review",
                "mode": "standalone",
                "message": "No active .specs/ task found; run engineering & lean axis only.",
                "git": git_change_summary(root),
            },
            0,
        )

    if not task_dir:
        return emit(
            {
                "ok": False,
                "stage": stage,
                "error": err,
                "active_slugs": slugs,
                "message": (
                    "Multiple active specs found; ask the user which slug to target and pass --slug."
                    if err == "ambiguous_active_specs"
                    else f"Gate '{stage}' failed: {err}"
                ),
            },
            1,
        )

    info = inspect_task(task_dir)
    status = info["status"]
    files = info["files"]

    if stage == "plan":
        if not files["spec"]:
            return emit(
                {"ok": False, "stage": stage, "error": "spec.md is missing or empty.", "task": info},
                1,
            )
        if status == "spec_draft":
            return emit(
                {
                    "ok": False,
                    "stage": stage,
                    "error": "Spec is still in 'spec_draft'. Get user approval and transition to 'spec_approved' first.",
                    "task": info,
                },
                1,
            )
        return emit({"ok": True, "stage": stage, "resolved_by": resolved_by, "task": info}, 0)

    if stage == "do":
        missing = [name for name in ("spec", "tasks") if not files[name]]
        if missing:
            return emit(
                {
                    "ok": False,
                    "stage": stage,
                    "error": f"Missing required files before implementation: {', '.join(missing)}.",
                    "task": info,
                },
                1,
            )
        if status in {"spec_draft", "spec_approved", "plan_draft"}:
            return emit(
                {
                    "ok": False,
                    "stage": stage,
                    "error": f"Task status is '{status}'. Approve the plan and transition to 'plan_approved' first.",
                    "task": info,
                },
                1,
            )
        return emit({"ok": True, "stage": stage, "resolved_by": resolved_by, "task": info}, 0)

    if stage == "review":
        return emit(
            {
                "ok": True,
                "stage": "review",
                "mode": "spec_linked",
                "resolved_by": resolved_by,
                "task": info,
                "git": git_change_summary(root, base_commit=info.get("base_commit")),
            },
            0,
        )

    if stage == "archive":
        pending = info["tasks_progress"]["pending"]
        open_findings = info["review_progress"]["open"]
        unparsed_findings = info["review_progress"]["unparsed"]
        warnings: list[str] = []
        if pending > 0:
            warnings.append(f"{pending} task(s) in tasks.md are still unchecked.")
        if open_findings > 0:
            warnings.append(f"{open_findings} finding(s) in review.md are still OPEN.")
        if unparsed_findings > 0:
            warnings.append(
                f"{unparsed_findings} finding(s) in review.md are missing a recognized status marker."
            )
        if warnings:
            return emit(
                {
                    "ok": False,
                    "stage": stage,
                    "requires_confirmation": True,
                    "warnings": warnings,
                    "resolved_by": resolved_by,
                    "task": info,
                },
                1,
            )
        return emit({"ok": True, "stage": stage, "resolved_by": resolved_by, "task": info}, 0)

    return emit({"ok": False, "error": f"Unknown gate stage '{stage}'."}, 1)


def cmd_archive(args: argparse.Namespace, root: Path) -> int:
    try:
        task_dir, err, slugs, resolved_by = resolve_task_dir(root, args.slug)
    except ValueError as exc:
        return emit({"ok": False, "error": str(exc)}, 1)

    if not task_dir:
        return emit({"ok": False, "error": err, "active_slugs": slugs}, 1)

    info = inspect_task(task_dir)
    pending = info["tasks_progress"]["pending"]
    open_findings = info["review_progress"]["open"]
    unparsed_findings = info["review_progress"]["unparsed"]
    if not args.force and (pending > 0 or open_findings > 0 or unparsed_findings > 0):
        return emit(
            {
                "ok": False,
                "requires_confirmation": True,
                "error": (
                    f"Cannot archive with {pending} unchecked task(s), "
                    f"{open_findings} OPEN review finding(s), and "
                    f"{unparsed_findings} unparsed review finding(s). "
                    "Confirm with user and pass --force if intentional."
                ),
                "task": info,
            },
            1,
        )

    archive_root = specs_dir(root) / ARCHIVE_DIR_NAME
    archive_root.mkdir(parents=True, exist_ok=True)
    date_prefix = dt.datetime.now().strftime("%Y%m%d")
    base_name = f"{date_prefix}-{info['slug']}"
    dest = archive_root / base_name
    # 同日重复归档同名任务时追加序号，绝不覆盖或删除历史归档
    suffix = 2
    while dest.exists():
        dest = archive_root / f"{base_name}-{suffix}"
        suffix += 1

    meta = read_meta(task_dir)
    ts = now_iso()
    meta["status"] = "archived"
    meta["updated_at"] = ts
    meta["archived_at"] = ts
    write_json_atomic(task_dir / META_FILE_NAME, meta)
    shutil.move(str(task_dir), str(dest))

    return emit(
        {
            "ok": True,
            "slug": info["slug"],
            "status": "archived",
            "archived_path": str(dest),
            "resolved_by": resolved_by,
            "forced": bool(args.force),
        },
        0,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="cc-skills .specs/ state & gate manager")
    parser.add_argument("--root", help="Repository root directory (defaults to git root or cwd)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize a new .specs/<slug>/ workspace")
    p_init.add_argument("slug", help="Lowercase kebab-case task identifier")
    p_init.add_argument("--title", help="Human-readable task title")
    p_init.add_argument(
        "--ensure-ignore",
        action="store_true",
        help="Ignore .specs/ locally via .git/info/exclude (or .gitignore if not a git repo)",
    )
    p_init.add_argument(
        "--ensure-gitignore",
        action="store_true",
        help="Explicitly add .specs/ to root .gitignore if not already ignored",
    )

    p_status = sub.add_parser("status", help="Inspect active .specs/ tasks and progress")
    p_status.add_argument("--slug", help="Inspect a specific task slug")

    p_trans = sub.add_parser("transition", help="Update meta.json workflow status")
    p_trans.add_argument("status", help=f"Target status ({', '.join(VALID_STATUSES)})")
    p_trans.add_argument("--slug", help="Target task slug (auto-resolved if only one active or unique git branch match)")
    p_trans.add_argument(
        "--force",
        action="store_true",
        help="Override state-machine transition checks (only when explicitly requested by user)",
    )

    p_gate = sub.add_parser("gate", help="Verify prerequisites for a workflow stage")
    p_gate.add_argument("stage", choices=("plan", "do", "review", "archive"))
    p_gate.add_argument("--slug", help="Target task slug (auto-resolved if only one active)")

    p_arch = sub.add_parser("archive", help="Safely move a completed spec into .specs/archive/")
    p_arch.add_argument("--slug", help="Target task slug (auto-resolved if only one active)")
    p_arch.add_argument(
        "--force",
        action="store_true",
        help="Archive even if unchecked tasks or OPEN review findings remain",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = find_repo_root(args.root)

    if args.command == "init":
        return cmd_init(args, root)
    if args.command == "status":
        return cmd_status(args, root)
    if args.command == "transition":
        return cmd_transition(args, root)
    if args.command == "gate":
        return cmd_gate(args, root)
    if args.command == "archive":
        return cmd_archive(args, root)
    return emit({"ok": False, "error": f"Unknown command: {args.command}"}, 1)


if __name__ == "__main__":
    sys.exit(main())
