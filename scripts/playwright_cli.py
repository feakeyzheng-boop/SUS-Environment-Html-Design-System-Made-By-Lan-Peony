#!/usr/bin/env python3
"""Run the current official Playwright CLI with a managed browser fallback."""
import shutil
import subprocess
import sys


def command(npx, args, capture=False):
    return subprocess.run(
        [npx, "--yes", "--prefer-online", "--package", "@playwright/cli@latest", "playwright-cli", *args],
        text=True, capture_output=capture,
    )


def emit(result):
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    return result.returncode


def main(args):
    npx = shutil.which("npx")
    if not npx:
        sys.stderr.write("Playwright CLI requires Node.js 20+ and npx.\n")
        return 1
    action = next((arg for arg in args if not arg.startswith("-")), "")
    if action != "open" or any(arg == "--browser" or arg.startswith("--browser=") for arg in args):
        return command(npx, args).returncode

    opened = command(npx, [*args, "--browser=chrome"], capture=True)
    message = (opened.stderr + opened.stdout).lower()
    if not opened.returncode or not any(text in message for text in (
        "is not installed", "executable doesn't exist", "distribution 'chrome' is not found",
    )):
        return emit(opened)

    # The browser goes to Playwright's cache. Use the managed Chrome for
    # Testing channel when the machine has no existing Chrome installation.
    installed = command(npx, ["install-browser", "chrome-for-testing"])
    if installed.returncode:
        return installed.returncode
    return command(npx, [*args, "--browser=chromium"]).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
