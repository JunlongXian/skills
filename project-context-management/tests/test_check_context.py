"""Offline CLI regression tests. Each test owns its project and outside paths."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "check_context.py"


class SkillContractTests(unittest.TestCase):
    def test_preflight_instructions(self):
        # Static coverage only. The agent and its sandbox enforce the instructions.
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        preflight = text.split("## 写入预检", 1)[1].split("\n## ", 1)[0]
        for term in ("只读任务不写入", "大量生成内容前", "真实路径", "符号链接", "本轮授权",
                     "Workspace", "父目录", "文件状态", "未提交修改", "覆盖风险",
                     "默认不创建临时文件", "明确允许", "明确禁止", "无法确认",
                     "在授权内继续", "实际写入结果"):
            with self.subTest(term=term):
                self.assertIn(term, preflight)


class CheckContextTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "project"
        self.root.mkdir()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def cli(self, *files, code=0, root=None):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", str(SCRIPT), str(root or self.root), *files],
            cwd=self.base, capture_output=True, encoding="utf-8", timeout=10,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, output)
        if code == 0:
            self.assertIn("errors=0", output)
        return output

    def handoff(self, text):
        self.write("HANDOFF.md", text)
        return self.cli("HANDOFF.md")

    def test_template(self):
        text = (SKILL / "assets/handoff.md").read_text(encoding="utf-8")
        self.assertEqual(text.splitlines().count("## 当前任务"), 1)
        self.assertNotIn("WARN", self.handoff(text))

    def test_task_titles(self):
        for title in ("当前任务", "当前主任务", "Active Task", "ACTIVE TASK", "Current Task"):
            with self.subTest(title=title):
                self.assertNotIn("WARN", self.handoff(f"## {title}\nReview"))

    def test_numbered_titles(self):
        for title in ("1. Active Task", "2、当前主任务", "3)当前任务", "4）当前任务"):
            with self.subTest(title=title):
                self.assertNotIn("WARN", self.handoff(f"### {title}\nReview"))

    def test_checkpoint_only(self):
        out = self.handoff("## 1、当前停点\n完成第一步")
        self.assertIn("WARN HANDOFF.md: checkpoint-only", out)
        self.assertNotIn("0 recognized", out)

    def test_checkpoint_and_task(self):
        task, stop = "## 当前任务\nReview\n", "## 当前停点\nStep one\n"
        for text in (task + stop, stop + task):
            self.assertNotIn("WARN", self.handoff(text))

    def test_multiple_tasks(self):
        out = self.handoff("## 当前任务\nA\n## 当前停点\nB\n## 2) Active Task\nC")
        self.assertIn("WARN HANDOFF.md: 2 recognized task headings", out)
        self.assertEqual(out.count("WARN"), 1)

    def test_no_task_heading(self):
        self.assertIn("0 recognized task headings", self.handoff("## 快照\nReview"))

    def test_empty_at_end(self):
        self.assertIn("WARN HANDOFF.md:2 empty task section", self.handoff("# Title\n## 当前任务\n  \n"))

    def test_empty_before_next_section(self):
        for heading in ("## 验证", "# 附录", "## 当前停点", "### 当前停点"):
            with self.subTest(heading=heading):
                out = self.handoff(f"## Active Task\n\n{heading}\nDone")
                self.assertIn("WARN HANDOFF.md:1 empty task section", out)
                self.assertEqual(out.count("WARN"), 1)

    def test_empty_before_another_task(self):
        out = self.handoff("## 当前任务\n## Active Task\nReview")
        self.assertIn(":1 empty task section", out)
        self.assertIn("2 recognized task headings", out)

    def test_body_under_subheading(self):
        self.assertNotIn("WARN", self.handoff("## 当前任务\n### 范围\nReview"))

    def test_no_active_task(self):
        self.assertNotIn("WARN", self.handoff("## 当前任务\n\nNo Active Task\n"))

    def test_fenced_examples_ignored(self):
        for fence in ("~~~", "```"):
            with self.subTest(fence=fence):
                sample = f"{fence}md\n## Active Task\n[bad](missing.md)\n{fence}\n"
                self.assertIn("0 recognized task headings", self.handoff(sample))
                self.assertNotIn("WARN", self.handoff(sample + "## 当前任务\nReview"))
                self.assertIn("empty task section", self.handoff("## 当前任务\n" + sample))

    def test_non_handoff_skips_tasks(self):
        self.write("SESSION.md", "## 当前任务\n")
        self.assertNotIn("WARN", self.cli("SESSION.md"))

    def test_broken_link(self):
        self.write("README.md", "[missing](missing.md)")
        self.assertIn("ERROR README.md:1 unresolved", self.cli("README.md", code=1))

    def test_outside_file(self):
        self.write("../outside.md", "outside")
        self.assertIn("ERROR ../outside.md", self.cli("../outside.md", code=1))

    def test_absolute_and_non_markdown_paths(self):
        self.write("file.txt", "ok")
        for name in (str(self.write("inside.md", "ok")), "file.txt"):
            self.assertIn("ERROR", self.cli(name, code=1))

    def test_outside_link(self):
        self.write("../outside.md", "outside")
        self.write("README.md", "[outside](%2E%2E/outside.md)")
        self.assertIn("out-of-scope link", self.cli("README.md", code=1))

    def test_outside_symlink(self):
        target = self.write("../outside.md", "outside")
        (self.root / "alias.md").symlink_to(target)
        self.assertIn("ERROR alias.md", self.cli("alias.md", code=1))
        self.write("README.md", "[alias](alias.md)")
        self.assertIn("out-of-scope link", self.cli("README.md", code=1))

    def test_default_cli_read_only(self):
        self.write("AGENTS.md", "Rules")
        self.write("README.md", "[handoff](HANDOFF.md)")
        self.write("HANDOFF.md", "## 当前任务\nNo Active Task")

        def snapshot():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.root.iterdir()}

        before = snapshot()
        out = self.cli()
        self.assertEqual(snapshot(), before)
        for path in before:
            self.assertIn(f"{path.name}: ", out)
        self.assertIn("links=1 errors=0", out)
        self.assertNotIn("WARN", out)

    def test_explicit_cli_paths(self):
        self.write("README.md", "[index](doc/README.md)")
        self.write("doc/README.md", "Index")
        out = self.cli("README.md", "doc/README.md", "README.md")
        self.assertIn("doc/README.md:", out)
        self.assertIn("links=1 errors=0", out)

    def test_missing_file(self):
        self.assertIn("ERROR missing.md", self.cli("missing.md", code=1))

    def test_warning_and_error(self):
        self.write("HANDOFF.md", "## 当前任务\n## 验证\n[bad](missing.md)")
        out = self.cli("HANDOFF.md", code=1)
        self.assertIn("WARN", out)
        self.assertIn("errors=1", out)

    def test_invalid_root(self):
        self.assertIn("project root must be a directory", self.cli(root=self.base / "missing", code=2))


if __name__ == "__main__":
    unittest.main()
