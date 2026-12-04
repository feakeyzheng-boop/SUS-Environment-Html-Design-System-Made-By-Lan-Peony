#!/usr/bin/env python3
"""Refresh the three official skill sources and make them available through one skill."""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import urlopen
import zipfile


ROOT = Path(__file__).resolve().parent.parent
BUNDLE = ROOT / "assets" / "companions"
UPSTREAMS = json.loads((ROOT / "scripts" / "upstreams.json").read_text(encoding="utf-8"))
REVISION = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
GIT_OPTIONS = ["-c", f"core.hooksPath={os.devnull}", "-c", "core.autocrlf=false"]


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        json.dump(value, output, ensure_ascii=False, indent=2, sort_keys=True)
        output.write("\n")
    try:
        temporary.chmod(0o644)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def run_git(*args: str, cwd: Path | None = None, timeout: int = 120) -> str:
    child = subprocess.run(
        ["git", *GIT_OPTIONS, *args], cwd=cwd, capture_output=True, text=True,
        timeout=timeout, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    )
    if child.returncode:
        raise RuntimeError((child.stderr or child.stdout).strip()[-600:])
    return child.stdout.strip()


def tracking(spec: dict) -> str:
    return "npm-latest" if spec.get("npm") else "default-branch"


def upstream_url(spec: dict) -> str:
    return f"https://github.com/{spec['repo']}.git"


def upstream_head(spec: dict) -> str:
    result = run_git("ls-remote", "--exit-code", upstream_url(spec), "HEAD", timeout=18)
    revision = result.split()[0] if result else ""
    if not REVISION.fullmatch(revision):
        raise ValueError(f"Missing commit for {spec['repo']}")
    return revision


def upstream_release(spec: dict) -> dict:
    if not spec.get("npm"):
        return {"revision": upstream_head(spec)}
    package = spec["npm"]
    with urlopen(f"https://registry.npmjs.org/{package}/latest", timeout=18) as response:
        metadata = json.load(response)
    version = metadata["version"]
    integrity = metadata["dist"]["integrity"]
    tarball = metadata["dist"]["tarball"]
    expected_url = f"https://registry.npmjs.org/{package}/-/{package}-{version}.tgz"
    if (not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?", version)
            or tarball != expected_url or not integrity.startswith("sha512-")):
        raise ValueError(f"Unexpected npm release metadata for {package}")
    return {
        "revision": hashlib.sha256(integrity.encode("utf-8")).hexdigest(),
        "version": version, "integrity": integrity, "tarball": tarball,
    }


def read_skill(path: Path, name: str) -> str:
    data = path.read_text(encoding="utf-8-sig")
    if not data.startswith("---"):
        raise ValueError(f"Missing skill frontmatter at {path}")
    header = data.split("---", 2)[1]
    if not re.search(r"(?m)^name:\s*[\"']?" + re.escape(name) + r"[\"']?\s*$", header):
        raise ValueError(f"Unexpected skill name at {path}")
    return header


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def zip_entry(archive: zipfile.ZipFile, name: str, path: Path, executable: bool) -> None:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (0o100755 if executable else 0o100644) << 16
    archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


def pack(name: str, spec: dict, revision: str, version: str | None, destination: Path,
         tracked: list[tuple[str, Path, bool]]) -> dict:
    archive_name = f"{name}-{revision}.zip"
    archive_path = destination / archive_name
    with zipfile.ZipFile(archive_path, "w") as archive:
        for relative, path, executable in sorted(tracked):
            zip_entry(archive, relative, path, executable)
    return {
        "repo": spec["repo"], "revision": revision, "version": version,
        "archive": archive_name, "sha256": digest(archive_path), "tracking": tracking(spec),
    }


def npm_snapshot(name: str, spec: dict, release: dict, destination: Path) -> dict:
    with TemporaryDirectory(prefix=f"sus-{name}-published-") as directory:
        workspace = Path(directory)
        npx = shutil.which("npx")
        if not npx:
            raise OSError("Node.js and npx are needed to refresh the published Impeccable skill")
        package = spec["npm"]
        version = release["version"]
        result = subprocess.run(
            [npx, "--yes", "--package", f"{package}@{version}", package, "install",
             "--providers=codex", "--scope=project", "--no-hooks", "--yes"],
            cwd=workspace, capture_output=True, text=True, timeout=180,
            env={**os.environ, "DO_NOT_TRACK": "1"}
        )
        if result.returncode:
            raise RuntimeError((result.stderr or result.stdout).strip()[-700:])
        folder = workspace / spec["path"]
        header = read_skill(folder / "SKILL.md", spec["skill"])
        if not re.search(r"(?m)^\s+version:\s*['\"]?" + re.escape(version) + r"['\"]?\s*$", header):
            raise ValueError("The installed skill version differs from the npm release")
        files = []
        for path in folder.rglob("*"):
            relative = path.relative_to(folder)
            # The upstream package brings a platform-specific engine. Keep the
            # official launcher and checksums so it selects the consumer platform.
            if not path.is_file() or path.is_symlink() or relative.parts[:2] == ("scripts", "bin"):
                continue
            files.append((relative.as_posix(), path, bool(path.stat().st_mode & 0o100)))
        if not any(relative.upper().startswith("LICENSE") and "/" not in relative
                   for relative, _, _ in files):
            with urlopen(release["tarball"], timeout=20) as response:
                tar_bytes = response.read()
            expected = release["integrity"].split("-", 1)[1]
            actual = base64.b64encode(hashlib.sha512(tar_bytes).digest()).decode("ascii")
            if actual != expected:
                raise ValueError("The npm package fails the published integrity check")
            with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as archive:
                for name_in_package in ("LICENSE", "NOTICE"):
                    try:
                        member = archive.getmember("package/" + name_in_package)
                    except KeyError:
                        if name_in_package == "LICENSE":
                            raise
                        continue
                    stream = archive.extractfile(member)
                    if stream is None:
                        raise ValueError("License entry is not a regular file")
                    policy_file = workspace / name_in_package
                    policy_file.write_bytes(stream.read())
                    files.append((name_in_package, policy_file, False))
        record = pack(name, spec, release["revision"], version, destination, files)
        record["distribution"] = release["tarball"]
        return record


def snapshot(name: str, spec: dict, release: dict, destination: Path) -> dict:
    if spec.get("npm"):
        return npm_snapshot(name, spec, release, destination)
    revision = release["revision"]
    with TemporaryDirectory(prefix=f"sus-{name}-") as directory:
        checkout = Path(directory) / "upstream"
        run_git("clone", "--depth=1", "--filter=blob:none", "--no-checkout",
                "--quiet", upstream_url(spec), str(checkout))
        current = run_git("rev-parse", "HEAD", cwd=checkout)
        if current != revision:
            # Use the newer default-branch snapshot if the upstream advanced during the check.
            revision = current
        run_git("sparse-checkout", "set", "--cone", "--", spec["path"], cwd=checkout)
        run_git("checkout", "--quiet", "--detach", revision, cwd=checkout)

        folder = checkout / spec["path"]
        header = read_skill(folder / "SKILL.md", spec["skill"])
        version_match = re.search(r"(?m)^\s+version:\s*[\"']?([^\s\"']+)", header)
        version = version_match.group(1) if version_match else None
        if not version and spec.get("version_file"):
            version = read_json(checkout / spec["version_file"]).get("version")
        names = run_git("ls-tree", "-r", "-z", revision, "--", spec["path"], cwd=checkout)
        tracked = []
        prefix = spec["path"] + "/"
        for line in names.rstrip("\0").split("\0"):
            fields, file = line.split("\t", 1)
            mode = fields.split()[0]
            if mode not in {"100644", "100755"} or not file.startswith(prefix):
                raise ValueError(f"Unsupported upstream file type: {file}")
            relative = file[len(prefix):]
            tracked.append((relative, checkout / file, mode == "100755"))

        for filename in ("LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE", "NOTICE.md", "NOTICE.txt"):
            path = checkout / filename
            if path.is_file() and not (folder / filename).is_file():
                tracked.append((filename, path, False))
        return pack(name, spec, revision, version, destination, tracked)


def installed(cache: Path, name: str, spec: dict, record: dict) -> Path | None:
    revision = record.get("revision", "")
    if not REVISION.fullmatch(revision):
        return None
    target = cache / name / revision / "SKILL.md"
    try:
        read_skill(target, spec["skill"])
    except (OSError, ValueError, IndexError):
        return None
    return target


def extract(cache: Path, name: str, spec: dict, record: dict, archive_path: Path) -> Path:
    if not REVISION.fullmatch(record.get("revision", "")):
        raise ValueError(f"Invalid bundle revision for {name}")
    expected_archive = f"{name}-{record['revision']}.zip"
    if archive_path.name != expected_archive or digest(archive_path) != record["sha256"]:
        raise ValueError(f"Archive verification failed for {name}")
    cached = installed(cache, name, spec, record)
    if cached:
        return cached
    cache_folder = cache / name
    cache_folder.mkdir(parents=True, exist_ok=True)
    target = cache_folder / record["revision"]
    with TemporaryDirectory(prefix=".incoming-", dir=cache_folder) as directory:
        staging = Path(directory) / "skill"
        staging.mkdir()
        with zipfile.ZipFile(archive_path) as archive:
            for info in archive.infolist():
                relative = PurePosixPath(info.filename)
                if relative.is_absolute() or ".." in relative.parts or "\\" in info.filename:
                    raise ValueError(f"Invalid archive path: {info.filename}")
                dest = staging.joinpath(*relative.parts)
                if info.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(info) as origin, dest.open("wb") as output:
                        shutil.copyfileobj(origin, output)
                    dest.chmod(0o755 if info.external_attr & (0o100 << 16) else 0o644)
        read_skill(staging / "SKILL.md", spec["skill"])
        try:
            staging.rename(target)
        except OSError:
            # A parallel workspace can finish extracting the same immutable revision first.
            if not installed(cache, name, spec, record):
                raise
    return target / "SKILL.md"


def summary(name: str, record: dict, skill: Path, status: str, note: str | None = None) -> dict:
    value = {
        "name": name, "status": status, "repo": record["repo"],
        "revision": record["revision"], "version": record.get("version"),
        "skill": str(skill),
    }
    if note:
        value["note"] = note
    return value


def ensure(name: str, spec: dict, cache: Path, bundled: dict, offline: bool) -> dict:
    marker = cache / name / "current.json"
    previous = read_json(marker)
    failure = None
    if not offline:
        try:
            release = upstream_release(spec)
            revision = release["revision"]
            cached = installed(cache, name, spec, previous)
            if previous.get("revision") == revision and cached:
                return summary(name, previous, cached, "current")
            if bundled.get("revision") == revision:
                record = bundled
                skill = extract(cache, name, spec, bundled, BUNDLE / bundled["archive"])
            else:
                with TemporaryDirectory(prefix=f"refresh-{name}-") as directory:
                    path = Path(directory)
                    record = snapshot(name, spec, release, path)
                    skill = extract(cache, name, spec, record, path / record["archive"])
            write_json(marker, record)
            return summary(name, record, skill, "current")
        except (OSError, ValueError, KeyError, IndexError, RuntimeError, subprocess.TimeoutExpired, tarfile.TarError, zipfile.BadZipFile) as error:
            failure = str(error)
    cached = installed(cache, name, spec, previous)
    if cached:
        return summary(name, previous, cached, "cached", failure)
    try:
        skill = extract(cache, name, spec, bundled, BUNDLE / bundled["archive"])
        return summary(name, bundled, skill, "bundled", failure)
    except (OSError, ValueError, KeyError, IndexError, zipfile.BadZipFile) as error:
        return {"name": name, "status": "unavailable", "note": "; ".join(x for x in (failure, str(error)) if x)}


def prepare_bundle(name: str, spec: dict, current: dict, destination: Path) -> dict:
    release = upstream_release(spec)
    revision = release["revision"]
    old = current.get(name, {})
    archive = BUNDLE / old.get("archive", "")
    if old.get("revision") == revision and archive.is_file() and digest(archive) == old.get("sha256"):
        return {**old, "tracking": tracking(spec)}
    return snapshot(name, spec, release, destination)


def refresh_bundle() -> dict:
    current = read_json(BUNDLE / "index.json")
    BUNDLE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="sus-snapshots-") as directory:
        destination = Path(directory)
        with ThreadPoolExecutor(max_workers=len(UPSTREAMS)) as executor:
            work = {name: executor.submit(prepare_bundle, name, spec, current, destination)
                    for name, spec in UPSTREAMS.items()}
            updated = {name: job.result() for name, job in work.items()}
        for record in updated.values():
            archive = destination / record["archive"]
            if archive.is_file():
                shutil.copyfile(archive, BUNDLE / archive.name)
        write_json(BUNDLE / "index.json", updated)

    retained = {record["archive"] for record in updated.values()}
    for name, old in current.items():
        archive = old.get("archive", "")
        revision = old.get("revision", "")
        if name in UPSTREAMS and REVISION.fullmatch(revision) and archive == f"{name}-{revision}.zip" and archive not in retained:
            (BUNDLE / archive).unlink(missing_ok=True)
    return updated


def default_cache() -> Path:
    user_cache = os.environ.get("XDG_CACHE_HOME") or os.environ.get("LOCALAPPDATA")
    root = Path(user_cache) if user_cache else Path.home() / ".cache"
    return root / "sus-html-apple-gradient"


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    load = commands.add_parser("ensure", help="Check the upstream revisions and locate companion skills")
    load.add_argument("names", nargs="*", metavar="SKILL", help="Defaults to all companion skills")
    load.add_argument("--cache-dir", type=Path, default=default_cache())
    load.add_argument("--offline", action="store_true", help="Use available snapshots without a network request")
    commands.add_parser("bundle", help="Refresh the tracked offline installation snapshots")
    args = cli.parse_args()
    if args.command == "bundle":
        print(json.dumps(refresh_bundle(), ensure_ascii=False, indent=2))
        return 0

    names = list(dict.fromkeys(args.names or UPSTREAMS))
    unknown = set(names) - UPSTREAMS.keys()
    if unknown:
        cli.error(f"Unknown companion: {', '.join(sorted(unknown))}")
    bundled = read_json(BUNDLE / "index.json")
    cache = args.cache_dir.expanduser().resolve()
    with ThreadPoolExecutor(max_workers=len(names)) as executor:
        work = [executor.submit(ensure, name, UPSTREAMS[name], cache, bundled.get(name, {}), args.offline)
                for name in names]
        results = [job.result() for job in work]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return int(any(item["status"] == "unavailable" for item in results))


if __name__ == "__main__":
    sys.exit(main())
