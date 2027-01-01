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
        rc, data = run_cli(self.root, "init", "auth-flow", "--title", "Auth Flow", "--ensure-gitignore")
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
        rc2, data2 = run_cli(self.root, "init", "billing", "--ensure-gitignore")
        self.assertEqual(rc2, 0)
        self.assertTrue(data2["gitignore_ignored"])
        self.assertFalse(data2["gitignore_updated"])
        gitignore_text = (self.root / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(gitignore_text.count(".specs/"), 1)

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

    def test_review_status_supports_localized_chinese_and_english_markers(self) -> None:
        # 回归测试：本地化后的中文审查状态标记必须被归档门禁准确识别
        cases = [
            ("- **状态**：待修复\n", 1, 0),
            ("- **状态**: 未修复\n", 1, 0),
            ("- **状态**：OPEN\n", 1, 0),
            ("- **状态**：已修复\n- **状态**：已跳过\n- **状态**：不修复\n", 0, 3),
            ("- **Status**: OPEN\n- **Status**: FIXED\n", 1, 1),
        ]
        for idx, (content, expected_open, expected_resolved) in enumerate(cases):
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
                    {"open": expected_open, "resolved": expected_resolved},
                )

                rc_gate, gate_data = run_cli(self.root, "gate", "archive", "--slug", slug)
                if expected_open > 0:
                    self.assertEqual(rc_gate, 1)
                    self.assertTrue(gate_data["requires_confirmation"])
                else:
                    self.assertEqual(rc_gate, 0)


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


if __name__ == "__main__":
    unittest.main()
