"""Check the current checkout and publish its maintenance results."""

import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
INLINE_LINK = re.compile(r"(?<!\\)\]\(\s*(?:<([^>\n]+)>|([^\s)]+))")
FENCED_CODE = re.compile(r"^\s{0,3}(`{3,}|~{3,})([^\n]*)$")


def git(*args, check=True):
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=check
    )


def check_readme_links():
    readme = ROOT / "README.md"
    if not readme.is_file():
        return False, "README.md is missing."

    tracked = set(git("ls-files", "-z").stdout.rstrip("\0").split("\0"))
    tracked_dirs = {str(parent) for path in tracked for parent in PurePosixPath(path).parents}
    targets = set()
    fence = None
    for line in readme.read_text(encoding="utf-8").splitlines():
        match = FENCED_CODE.match(line)
        if match:
            marker, suffix = match.groups()
            if fence is None:
                fence = marker
            elif marker.startswith(fence) and not suffix.strip():
                fence = None
            continue
        if fence is not None:
            continue

        for bracketed, bare in INLINE_LINK.findall(line):
            link = urlsplit(bracketed or bare)
            if not (link.scheme or link.netloc) and link.path and not link.path.startswith("/"):
                targets.add(unquote(link.path))

    broken = []
    for target in sorted(targets):
        path = (ROOT / target).resolve()
        if not path.is_relative_to(ROOT) or not path.exists():
            broken.append(target)
            continue
        if path.relative_to(ROOT).as_posix() not in tracked | tracked_dirs:
            broken.append(target)

    details = f"{len(targets) - len(broken)} of {len(targets)} relative targets exist and are tracked."
    if broken:
        details += "\nMissing or untracked targets:\n" + "\n".join(broken)
    return not broken, details


def check_git_objects():
    result = git("fsck", "--full", "--no-dangling", check=False)
    diagnostics = "\n".join(part.strip() for part in (result.stdout, result.stderr) if part.strip())
    if diagnostics:
        return result.returncode == 0, diagnostics
    if result.returncode:
        return False, f"git fsck exited with status {result.returncode}."
    return True, "git fsck found no object integrity or connectivity errors."


def main(checked_at):
    checked = datetime.fromisoformat(checked_at)
    checks = [
        ("README relative link targets", *check_readme_links()),
        ("Git object integrity", *check_git_objects()),
    ]
    run_url = None
    if os.environ.get("GITHUB_RUN_ID"):
        run_url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"

    lines = [
        "# Maintenance report",
        "",
        f"<!-- maintenance-date: {checked.date().isoformat()} -->",
        f"- Executed on `{checked_at}` (India Standard Time)",
        f"- Checked revision `{git('rev-parse', 'HEAD').stdout.strip()}`",
    ]
    if run_url:
        lines.append(f"- [GitHub Actions run]({run_url})")
    for label, passed, details in checks:
        status = "PASS" if passed else "FAIL"
        lines.extend(["", f"## {label} · {status}", ""])
        lines.extend(f"    {line}" for line in details.splitlines())
    report = "\n".join(lines) + "\n"
    (ROOT / "MAINTENANCE.md").write_text(report, encoding="utf-8")
    print(report, end="")
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as file:
            failed = any(not passed for _, passed, _ in checks)
            print(f"checks_failed={str(failed).lower()}", file=file)


if __name__ == "__main__":
    main(sys.argv[1])
