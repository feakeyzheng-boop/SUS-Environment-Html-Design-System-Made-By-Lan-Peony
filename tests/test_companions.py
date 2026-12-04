from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import companions
import playwright_cli


class CompanionTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.cache = self.root / "cache"

    def test_all_companions_work_from_the_downloaded_bundle(self):
        records = companions.read_json(companions.BUNDLE / "index.json")
        self.assertEqual(set(records), set(companions.UPSTREAMS))
        with patch.object(companions, "upstream_release", side_effect=AssertionError("network on offline install")):
            for name, spec in companions.UPSTREAMS.items():
                with self.subTest(skill=name):
                    result = companions.ensure(name, spec, self.cache, records[name], offline=True)
                    self.assertEqual(result["status"], "bundled")
                    skill = Path(result["skill"])
                    self.assertTrue(skill.is_file())
                    self.assertTrue(any(skill.parent.glob("LICENSE*")))

    def test_refresh_on_a_new_commit_and_fallback_to_last_good_copy(self):
        upstream = self.root / "upstream"
        upstream.mkdir()
        cfg = {"repo": "fixture/example", "path": "skills/example", "skill": "example"}
        companions.run_git("init", "-b", "main", cwd=upstream)
        skill = upstream / cfg["path"] / "SKILL.md"
        skill.parent.mkdir(parents=True)
        for version in ("1.0", "2.0"):
            skill.write_text(f"---\nname: example\nmetadata:\n  version: {version}\n---\n", encoding="utf-8")
            companions.run_git("add", ".", cwd=upstream)
            companions.run_git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                               "commit", "-m", version, cwd=upstream)
            with patch.object(companions, "upstream_url", return_value=upstream.as_uri()):
                latest = companions.ensure("example", cfg, self.cache, {}, offline=False)
            self.assertEqual(latest["status"], "current", latest)
            self.assertEqual(latest["version"], version)
            self.assertIn(version, Path(latest["skill"]).read_text(encoding="utf-8"))
        with patch.object(companions, "upstream_release", side_effect=OSError("network unavailable")):
            cached = companions.ensure("example", cfg, self.cache, {}, offline=False)
        self.assertEqual(cached["status"], "cached")
        self.assertEqual(cached["revision"], latest["revision"])


class PlaywrightTests(unittest.TestCase):
    def test_browser_runtime_is_prepared_on_missing_chrome(self):
        args = ["-s=fixture", "open", "about:blank"]
        missing = subprocess.CompletedProcess([], 1, "", "Chrome distribution is not found; executable doesn't exist")
        success = subprocess.CompletedProcess([], 0, "opened", "")
        with (
            patch.object(playwright_cli.shutil, "which", return_value="npx"),
            patch.object(playwright_cli, "command", side_effect=[missing, success, success]) as run,
            redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(playwright_cli.main(args), 0)
        self.assertEqual(run.call_args_list[1].args[1], ["install-browser", "chrome-for-testing"])
        self.assertIn("--browser=chromium", run.call_args_list[2].args[1])

    def test_browser_runtime_uses_the_latest_official_cli(self):
        with patch.object(playwright_cli.subprocess, "run") as run:
            playwright_cli.command("npx", ["--version"])
        self.assertEqual(
            run.call_args.args[0],
            ["npx", "--yes", "--prefer-online", "--package", "@playwright/cli@latest", "playwright-cli", "--version"],
        )
