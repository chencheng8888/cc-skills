"""Unit, integration, and repository-invariant tests for cc-skills."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CANONICAL_SCRIPT = REPO_ROOT / "skills" / "i-want" / "scripts" / "spec_state.py"
SKILL_NAMES = ("i-want", "plan-it", "do-it", "double-check", "never-again")
CRAFT_SKILL_NAMES = ("plan-it", "do-it", "double-check")
SHARED_GUIDES = (
    ("references/principles.md", 120),
    ("references/craft/frontend-ui.md", 160),
    ("references/craft/backend-api.md", 160),
    ("references/craft/library-cli.md", 160),
)


def run_cli(root: Path, *args: str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(CANONICAL_SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"CLI did not output valid JSON (rc={proc.returncode}):\n"
            f"stdout={proc.stdout!r}\nstderr={proc.stderr!r}"
        ) from exc
    return proc.returncode, payload


class TestSpecStateLifecycle(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_init_rejects_invalid_slugs(self) -> None:
        invalid_cases = [
            "../escape",
            "a/b",
            "UpperCase",
            "-leading-dash",
            "trailing-dash-",
            "archive",
            "has space",
            "x" * 65,
        ]
        for bad_slug in invalid_cases:
            with self.subTest(slug=bad_slug):
                rc, data = run_cli(self.root, "init", "--", bad_slug)
                self.assertEqual(rc, 1)
                self.assertFalse(data["ok"])

    def test_init_and_gitignore_idempotency(self) -> None:
        # 非 Git 目录下 --ensure-ignore 退回 .gitignore，且重复执行幂等
        rc, data = run_cli(self.root, "init", "auth-flow", "--title", "Auth Flow", "--ensure-ignore")
        self.assertEqual(rc, 0)
        self.assertTrue(data["ok"])
        self.assertTrue(data["gitignore_ignored"])
        self.assertTrue(data["gitignore_updated"])
        self.assertTrue((self.root / ".specs" / "auth-flow" / "meta.json").is_file())

        # 重复初始化同一 slug 必须报错，防止静默覆盖
        rc_dup, data_dup = run_cli(self.root, "init", "auth-flow")
        self.assertEqual(rc_dup, 1)
        self.assertFalse(data_dup["ok"])

        # 第二次建新任务时 .gitignore 不应重复追加 .specs/
        rc2, data2 = run_cli(self.root, "init", "billing", "--ensure-ignore")
        self.assertEqual(rc2, 0)
        self.assertTrue(data2["gitignore_ignored"])
        self.assertFalse(data2["gitignore_updated"])
        gitignore_text = (self.root / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(gitignore_text.count(".specs/"), 1)

    def test_git_repo_ensure_ignore_uses_local_exclude_without_dirtying_gitignore(self) -> None:
        # 回归测试 #1：Git 仓库中 --ensure-ignore 优先写入 .git/info/exclude，不污染团队 .gitignore
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=self.root, check=True)
        (self.root / "README.md").write_text("hello\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=self.root, check=True)

        rc, data = run_cli(self.root, "init", "local-exclude", "--ensure-ignore")
        self.assertEqual(rc, 0)
        self.assertTrue(data["gitignore_ignored"])
        self.assertTrue(data["gitignore_updated"])
        self.assertFalse((self.root / ".gitignore").exists())
        exclude_file = self.root / ".git" / "info" / "exclude"
        self.assertIn(".specs/", exclude_file.read_text(encoding="utf-8"))

        # 工作区应保持干净（.specs/ 已被本地 exclude 忽略且未改动团队 .gitignore）
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(status.stdout.strip(), "")

        # 显式传 --ensure-gitignore 在未忽略的新仓库中仍兼容写入 .gitignore
        with tempfile.TemporaryDirectory() as tmp2:
            repo2 = Path(tmp2)
            subprocess.run(["git", "init", "-q"], cwd=repo2, check=True)
            rc_gi, data_gi = run_cli(repo2, "init", "explicit-gi", "--ensure-gitignore")
            self.assertEqual(rc_gi, 0)
            self.assertTrue(data_gi["gitignore_updated"])
            self.assertIn(".specs/", (repo2 / ".gitignore").read_text(encoding="utf-8"))

    def test_git_base_commit_tracks_exact_diff_and_handles_rebase(self) -> None:
        # 回归测试 #2：meta.json 记录 base_commit，长驻分支上精准隔离本次任务提交，rebase 后优雅降级
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=self.root, check=True)
        (self.root / "app.txt").write_text("v1\n", encoding="utf-8")
        subprocess.run(["git", "add", "app.txt"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=self.root, check=True)
        base_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

        rc, _ = run_cli(self.root, "init", "feat-x", "--ensure-ignore")
        self.assertEqual(rc, 0)

        # 任务开始后产生新提交，再经过 transition in_progress 不应覆盖原 base_commit
        (self.root / "app.txt").write_text("v2\n", encoding="utf-8")
        subprocess.run(["git", "add", "app.txt"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "feat work"], cwd=self.root, check=True)

        # 合法推进至 in_progress 不应覆盖 init 时记录的原始 base_commit
        for st in ("spec_approved", "plan_draft", "plan_approved", "in_progress"):
            rc_t, _ = run_cli(self.root, "transition", st, "--slug", "feat-x")
            self.assertEqual(rc_t, 0)
        rc, data = run_cli(self.root, "gate", "review", "--slug", "feat-x")
        self.assertEqual(rc, 0)
        self.assertEqual(data["mode"], "spec_linked")
        self.assertEqual(data["task"]["base_commit"], base_sha)
        self.assertTrue(data["git"]["base_commit_valid"])
        self.assertEqual(data["git"]["committed_since_base"], 1)
        self.assertTrue(data["git"]["has_changes"])
        self.assertEqual(data["git"]["diff_command_hint"], f"git diff {base_sha}")

        # 模拟历史改写导致 base_commit 不再是 HEAD 祖先：必须标记 base_commit_valid=False 而非报错
        meta_path = self.root / ".specs" / "feat-x" / "meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["base_commit"] = "0" * 40
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        rc_bad, data_bad = run_cli(self.root, "gate", "review", "--slug", "feat-x")
        self.assertEqual(rc_bad, 0)
        self.assertFalse(data_bad["git"]["base_commit_valid"])

    def test_full_end_to_end_gate_and_archive_flow(self) -> None:
        # 1. 无活跃任务时，review 应优雅降级为 standalone，其余阶段应拦住
        rc, data = run_cli(self.root, "gate", "review")
        self.assertEqual(rc, 0)
        self.assertEqual(data["mode"], "standalone")

        rc, data = run_cli(self.root, "gate", "plan")
        self.assertEqual(rc, 1)
        self.assertEqual(data["error"], "no_active_spec")

        # 2. 初始化并验证 plan 门禁（必须写 spec.md 且状态为 spec_approved）
        rc, _ = run_cli(self.root, "init", "rate-limit")
        self.assertEqual(rc, 0)
        task_dir = self.root / ".specs" / "rate-limit"

        rc, data = run_cli(self.root, "gate", "plan")
        self.assertEqual(rc, 1)
        self.assertIn("spec.md", data["error"])

        (task_dir / "spec.md").write_text("# Spec\nRate limiter contract.\n", encoding="utf-8")
        rc, data = run_cli(self.root, "gate", "plan")
        self.assertEqual(rc, 1)
        self.assertIn("spec_draft", data["error"])

        rc, data = run_cli(self.root, "transition", "spec_approved")
        self.assertEqual(rc, 0)
        self.assertEqual(data["status"], "spec_approved")

        rc, data = run_cli(self.root, "gate", "plan")
        self.assertEqual(rc, 0)
        self.assertTrue(data["ok"])

        # 3. 写入 tasks.md 并验证 do 门禁
        rc, _ = run_cli(self.root, "transition", "plan_draft")
        self.assertEqual(rc, 0)
        (task_dir / "tasks.md").write_text(
            "## Milestone 1\n- [ ] 1.1 Core limiter\n- [x] 1.2 Wiring\n",
            encoding="utf-8",
        )
        rc, data = run_cli(self.root, "gate", "do")
        self.assertEqual(rc, 1)
        self.assertIn("plan_draft", data["error"])

        rc, _ = run_cli(self.root, "transition", "plan_approved")
        self.assertEqual(rc, 0)
        rc, data = run_cli(self.root, "gate", "do")
        self.assertEqual(rc, 0)
        self.assertEqual(data["task"]["tasks_progress"], {"completed": 1, "pending": 1, "total": 2})

        # 4. 审查模式自动切为 spec_linked，写入 OPEN 发现项时归档必须拦截
        rc, data = run_cli(self.root, "gate", "review")
        self.assertEqual(rc, 0)
        self.assertEqual(data["mode"], "spec_linked")

        (task_dir / "review.md").write_text(
            "### 1. Race condition\n- **Status**: OPEN\n",
            encoding="utf-8",
        )
        rc, data = run_cli(self.root, "gate", "archive")
        self.assertEqual(rc, 1)
        self.assertTrue(data["requires_confirmation"])
        self.assertEqual(len(data["warnings"]), 2)

        rc, data = run_cli(self.root, "archive")
        self.assertEqual(rc, 1)
        self.assertTrue(data["requires_confirmation"])

        # 5. 全部勾选且审查清零后，归档应成功移入 .specs/archive/
        (task_dir / "tasks.md").write_text(
            "## Milestone 1\n- [x] 1.1 Core limiter\n- [x] 1.2 Wiring\n",
            encoding="utf-8",
        )
        (task_dir / "review.md").write_text(
            "### 1. Race condition\n- **Status**: FIXED\n",
            encoding="utf-8",
        )
        rc, data = run_cli(self.root, "archive")
        self.assertEqual(rc, 0)
        archived_path = Path(data["archived_path"])
        self.assertTrue(archived_path.is_dir())
        self.assertFalse(task_dir.exists())
        archived_meta = json.loads((archived_path / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(archived_meta["status"], "archived")
        self.assertIn("archived_at", archived_meta)

        # 6. 同日再次归档同名任务不得覆盖已有归档，应自动追加 -2 后缀
        rc, _ = run_cli(self.root, "init", "rate-limit")
        self.assertEqual(rc, 0)
        rc, data2 = run_cli(self.root, "archive", "--force")
        self.assertEqual(rc, 0)
        archived_path2 = Path(data2["archived_path"])
        self.assertTrue(archived_path2.is_dir())
        self.assertNotEqual(archived_path, archived_path2)
        self.assertTrue(archived_path2.name.endswith("-2"))

    def test_ambiguous_active_specs_requires_explicit_slug(self) -> None:
        run_cli(self.root, "init", "feat-a")
        run_cli(self.root, "init", "feat-b")

        rc, data = run_cli(self.root, "gate", "review")
        self.assertEqual(rc, 1)
        self.assertEqual(data["error"], "ambiguous_active_specs")
        self.assertEqual(data["active_slugs"], ["feat-a", "feat-b"])

        rc, data = run_cli(self.root, "gate", "review", "--slug", "feat-a")
        self.assertEqual(rc, 0)
        self.assertEqual(data["task"]["slug"], "feat-a")

    def test_controlled_state_machine_blocks_forward_skips_and_allows_rollback(self) -> None:
        # 回归测试 #4：受控状态机禁止正向越级跳步，允许幂等自转、受控回退与显式 --force
        rc, _ = run_cli(self.root, "init", "sm-demo")
        self.assertEqual(rc, 0)

        # 禁止从 spec_draft 直接跳到 in_progress 或 ready_to_archive
        for illegal in ("plan_draft", "plan_approved", "in_progress", "reviewing", "ready_to_archive"):
            with self.subTest(illegal_from_spec_draft=illegal):
                rc_bad, data_bad = run_cli(self.root, "transition", illegal, "--slug", "sm-demo")
                self.assertEqual(rc_bad, 1)
                self.assertFalse(data_bad["ok"])
                self.assertIn("allowed_next", data_bad)

        # 合法正向流转 + 幂等自转
        for st in ("spec_draft", "spec_approved", "plan_draft", "plan_approved", "in_progress", "in_progress", "reviewing"):
            rc_ok, _ = run_cli(self.root, "transition", st, "--slug", "sm-demo")
            self.assertEqual(rc_ok, 0)

        # 合法受控回退：reviewing -> in_progress -> plan_draft -> spec_draft
        for back in ("in_progress", "plan_draft", "spec_draft"):
            rc_back, _ = run_cli(self.root, "transition", back, "--slug", "sm-demo")
            self.assertEqual(rc_back, 0)

        # 显式 --force 允许人工逃生覆盖
        rc_force, data_force = run_cli(self.root, "transition", "in_progress", "--slug", "sm-demo", "--force")
        self.assertEqual(rc_force, 0)
        self.assertTrue(data_force["forced"])

    def test_resolve_active_spec_by_unique_git_branch(self) -> None:
        # 回归测试 #6：多活跃任务并行时，当前 Git 分支唯一命中才自动锁定；同分支多个仍报歧义
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=self.root, check=True)
        (self.root / "init.txt").write_text("init\n", encoding="utf-8")
        subprocess.run(["git", "add", "init.txt"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=self.root, check=True)

        # 在分支 feat/a 上建 spec-a
        subprocess.run(["git", "checkout", "-q", "-b", "feat/a"], cwd=self.root, check=True)
        rc, _ = run_cli(self.root, "init", "spec-a", "--ensure-ignore")
        self.assertEqual(rc, 0)

        # 切到分支 feat/b 上建 spec-b
        subprocess.run(["git", "checkout", "-q", "-b", "feat/b"], cwd=self.root, check=True)
        rc, _ = run_cli(self.root, "init", "spec-b", "--ensure-ignore")
        self.assertEqual(rc, 0)

        # 当前在 feat/b：应自动唯一命中 spec-b，并标注 resolved_by=git_branch
        rc_b, data_b = run_cli(self.root, "gate", "review")
        self.assertEqual(rc_b, 0)
        self.assertEqual(data_b["task"]["slug"], "spec-b")
        self.assertEqual(data_b["resolved_by"], "git_branch")

        # 切回 feat/a：应自动唯一命中 spec-a
        subprocess.run(["git", "checkout", "-q", "feat/a"], cwd=self.root, check=True)
        rc_a, data_a = run_cli(self.root, "gate", "review")
        self.assertEqual(rc_a, 0)
        self.assertEqual(data_a["task"]["slug"], "spec-a")
        self.assertEqual(data_a["resolved_by"], "git_branch")

        # 在同一分支 feat/a 再建 spec-a2：同分支命中 2 个，必须报 ambiguous_active_specs 防止误判
        rc, _ = run_cli(self.root, "init", "spec-a2", "--ensure-ignore")
        self.assertEqual(rc, 0)
        rc_amb, data_amb = run_cli(self.root, "gate", "review")
        self.assertEqual(rc_amb, 1)
        self.assertEqual(data_amb["error"], "ambiguous_active_specs")

    def test_review_status_supports_localized_chinese_and_english_markers(self) -> None:
        # 回归测试：本地化后的中文/英文/带反引号审查状态标记必须被归档门禁准确识别
        cases = [
            ("### 1. A\n- **状态**：待修复\n", 1, 0, 0),
            ("### 1. A\n- **状态**: 未修复\n", 1, 0, 0),
            ("### 1. A\n- **状态**：`待处理`\n", 1, 0, 0),
            ("### 1. A\n- **状态**：`OPEN`\n", 1, 0, 0),
            (
                "### 1. A\n- **状态**：已修复\n### 2. B\n- **状态**：`已跳过`\n### 3. C\n- **状态**：不修复\n",
                0,
                3,
                0,
            ),
            ("### 1. A\n- **Status**: OPEN\n### 2. B\n- **Status**: FIXED\n", 1, 1, 0),
        ]
        for idx, (content, expected_open, expected_resolved, expected_unparsed) in enumerate(cases):
            slug = f"loc-review-{idx}"
            with self.subTest(slug=slug, content=content.strip()):
                rc, _ = run_cli(self.root, "init", slug)
                self.assertEqual(rc, 0)
                task_dir = self.root / ".specs" / slug
                (task_dir / "review.md").write_text(content, encoding="utf-8")

                rc, data = run_cli(self.root, "status", "--slug", slug)
                self.assertEqual(rc, 0)
                self.assertEqual(
                    data["active"][0]["review_progress"],
                    {
                        "open": expected_open,
                        "resolved": expected_resolved,
                        "headings": expected_open + expected_resolved + expected_unparsed,
                        "unparsed": expected_unparsed,
                    },
                )

                rc_gate, gate_data = run_cli(self.root, "gate", "archive", "--slug", slug)
                if expected_open > 0 or expected_unparsed > 0:
                    self.assertEqual(rc_gate, 1)
                    self.assertTrue(gate_data["requires_confirmation"])
                else:
                    self.assertEqual(rc_gate, 0)

    def test_review_fail_closed_blocks_unparsed_finding_markers(self) -> None:
        # 回归测试 #3：存在编号发现项但状态标记无法识别时，归档门禁必须 Fail-Closed 拦截而非静默放行
        rc, _ = run_cli(self.root, "init", "unparsed-review")
        self.assertEqual(rc, 0)
        task_dir = self.root / ".specs" / "unparsed-review"
        (task_dir / "review.md").write_text(
            "### 1. Real bug\n- **Status**: FIXED\n\n### 2. Unknown marker\n- **State**: PENDING\n",
            encoding="utf-8",
        )

        rc, data = run_cli(self.root, "gate", "archive", "--slug", "unparsed-review")
        self.assertEqual(rc, 1)
        self.assertTrue(data["requires_confirmation"])
        self.assertEqual(data["task"]["review_progress"]["unparsed"], 1)

        rc_arch, arch_data = run_cli(self.root, "archive", "--slug", "unparsed-review")
        self.assertEqual(rc_arch, 1)
        self.assertTrue(arch_data["requires_confirmation"])

        # 用户确认后传入 --force 仍可归档
        rc_force, _ = run_cli(self.root, "archive", "--slug", "unparsed-review", "--force")
        self.assertEqual(rc_force, 0)


class TestRepositorySkillInvariants(unittest.TestCase):
    """仓库级左移护栏：确保 5 个 skill 的副本脚本、frontmatter 和内部引用始终一致有效。"""

    def test_all_skills_share_identical_spec_state_script(self) -> None:
        canonical = CANONICAL_SCRIPT.read_bytes()
        for name in SKILL_NAMES:
            script_path = REPO_ROOT / "skills" / name / "scripts" / "spec_state.py"
            with self.subTest(skill=name):
                self.assertTrue(script_path.is_file(), f"Missing script in {name}")
                self.assertEqual(
                    script_path.read_bytes(),
                    canonical,
                    f"{script_path} drifted from canonical script",
                )

    def test_all_skills_have_valid_frontmatter_and_valid_links(self) -> None:
        link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
        for name in SKILL_NAMES:
            skill_dir = REPO_ROOT / "skills" / name
            skill_md = skill_dir / "SKILL.md"
            with self.subTest(skill=name):
                self.assertTrue(skill_md.is_file(), f"Missing SKILL.md for {name}")
                text = skill_md.read_text(encoding="utf-8")
                lines = text.splitlines()
                self.assertLessEqual(
                    len(lines),
                    180,
                    f"{name}/SKILL.md is {len(lines)} lines; keep it lean via progressive disclosure.",
                )
                self.assertTrue(text.startswith("---\n"), f"{name}/SKILL.md missing YAML frontmatter")
                frontmatter = text.split("---\n", 2)[1]
                self.assertIn(f"name: {name}", frontmatter)
                self.assertIn("description:", frontmatter)
                self.assertIn("disable-model-invocation: true", frontmatter)

                # 校验所有相对路径引用（references/、scripts/）真实存在
                for target in link_re.findall(text):
                    if target.startswith(("http://", "https://", "#")):
                        continue
                    resolved = (skill_dir / target).resolve()
                    self.assertTrue(
                        resolved.exists(),
                        f"{name}/SKILL.md links to missing target '{target}'",
                    )

    def test_all_templates_enforce_full_localization(self) -> None:
        # 回归测试：防止英文模板壳子套中文正文的中英混杂问题复发
        templates = (
            REPO_ROOT / "skills" / "i-want" / "references" / "spec-template.md",
            REPO_ROOT / "skills" / "plan-it" / "references" / "design-template.md",
            REPO_ROOT / "skills" / "plan-it" / "references" / "tasks-template.md",
            REPO_ROOT / "skills" / "double-check" / "references" / "review-template.md",
        )
        for tpl in templates:
            with self.subTest(template=str(tpl.relative_to(REPO_ROOT))):
                text = tpl.read_text(encoding="utf-8")
                self.assertIn("Translate every heading, table header, and field label", text)

    def test_shared_principles_and_craft_guides_stay_in_sync_and_lean(self) -> None:
        # 左移护栏：确保按需加载的通用原则与领域手艺卡在各 skill 间保持字节级一致且不过度膨胀
        canonical_skill = CRAFT_SKILL_NAMES[0]
        for rel_path, max_lines in SHARED_GUIDES:
            canonical_path = REPO_ROOT / "skills" / canonical_skill / rel_path
            self.assertTrue(canonical_path.is_file(), f"Missing canonical guide {canonical_path}")
            canonical_bytes = canonical_path.read_bytes()
            line_count = len(canonical_path.read_text(encoding="utf-8").splitlines())
            self.assertLessEqual(
                line_count,
                max_lines,
                f"{rel_path} is {line_count} lines (limit {max_lines}); keep guides lean.",
            )
            for skill in CRAFT_SKILL_NAMES[1:]:
                copy_path = REPO_ROOT / "skills" / skill / rel_path
                with self.subTest(guide=rel_path, skill=skill):
                    self.assertTrue(copy_path.is_file(), f"Missing guide copy {copy_path}")
                    self.assertEqual(
                        copy_path.read_bytes(),
                        canonical_bytes,
                        f"{copy_path} drifted from {canonical_path}",
                    )

    def test_sync_script_check_and_eval_scenarios_are_valid(self) -> None:
        # 校验同步脚本与 CI 文件存在且 --check 通过
        sync_script = REPO_ROOT / "scripts" / "sync_shared.py"
        ci_workflow = REPO_ROOT / ".github" / "workflows" / "ci.yml"
        self.assertTrue(sync_script.is_file())
        self.assertTrue(ci_workflow.is_file())
        proc = subprocess.run(
            [sys.executable, str(sync_script), "--check"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"sync_shared.py --check failed:\n{proc.stderr}")

        # 校验行为回归评测集格式合法且覆盖全部 5 个 skill
        evals_path = REPO_ROOT / "evals" / "evals.json"
        self.assertTrue(evals_path.is_file())
        payload = json.loads(evals_path.read_text(encoding="utf-8"))
        evals = payload.get("evals", [])
        self.assertGreaterEqual(len(evals), len(SKILL_NAMES))
        seen_ids: set[str] = set()
        covered_skills: set[str] = set()
        for item in evals:
            eval_id = item["id"]
            self.assertNotIn(eval_id, seen_ids)
            seen_ids.add(eval_id)
            self.assertIn(item["skill"], SKILL_NAMES)
            covered_skills.add(item["skill"])
            self.assertTrue(item["prompt"].strip())
            self.assertGreaterEqual(len(item["expectations"]), 2)
        self.assertEqual(covered_skills, set(SKILL_NAMES))


if __name__ == "__main__":
    unittest.main()
