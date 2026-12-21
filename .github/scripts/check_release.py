"""Checks on the built distributions before a release (run by the tests and release workflows).

    python .github/scripts/check_release.py --dist dist
    python .github/scripts/check_release.py --dist dist --tag v0.1.0 --prerelease false --branch main

Always, on the files in ``--dist``:

- there is one wheel and one sdist, and they carry the same version;
- no requirement is a direct reference (``name @ git+https://...``): PyPI rejects those, so every
  dependency, sparsehydro included, must be released on PyPI first.

With ``--tag`` (a published GitHub release), also:

- the tag is ``v`` + the version (hatch-vcs takes the version from the tag, so a mismatch means the tag
  is not a plain PEP 440 version);
- ``CHANGELOG.md`` has a ``## [<version>]`` section;
- with ``--prerelease``, the release's pre-release flag matches the version (alpha, beta and rc versions
  are pre-releases, final versions are not);
- with ``--branch``, the tagged commit is on that branch (``origin/<branch>`` must be fetched).

Exits with 1 and prints a GitHub error annotation for each problem.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import zipfile
from email.parser import Parser
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parents[2]
NAME = "sparsehydro_viewer"


def dist_problems(dist: Path) -> tuple[str | None, list[str]]:
    """The version of the built files in *dist* and the problems with them."""
    wheels = sorted(dist.glob(f"{NAME}-*.whl"))
    sdists = sorted(dist.glob(f"{NAME}-*.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        return None, [f"expected one wheel and one sdist in {dist}, found {[f.name for f in wheels + sdists]}"]
    version = wheels[0].name.split("-")[1]
    problems = []
    if sdists[0].name != f"{NAME}-{version}.tar.gz":
        problems.append(f"{sdists[0].name} does not carry the wheel's version {version}")
    problems += [f"requirement {r!r} is a direct reference, which PyPI rejects: release it on PyPI and "
                 f"require it by version" for r in wheel_requirements(wheels[0]) if Requirement(r).url]
    return version, problems


def wheel_requirements(wheel: Path) -> list[str]:
    """``Requires-Dist`` entries of a wheel's metadata."""
    with zipfile.ZipFile(wheel) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".dist-info/METADATA"))
        metadata = Parser().parsestr(zf.read(name).decode("utf-8"))
    return metadata.get_all("Requires-Dist") or []


def release_problems(version: str, tag: str, changelog: str, prerelease: bool | None) -> list[str]:
    """Problems with releasing *version* under *tag*."""
    problems = []
    if tag != f"v{version}":
        problems.append(f"tag {tag!r} gives version {version!r}; tag releases as v<version> with a PEP 440 "
                        f"version, for example v0.1.0 or v0.2.0b1")
    try:
        parsed = Version(version)
    except InvalidVersion:
        return problems + [f"{version!r} is not a PEP 440 version"]
    if parsed.local or parsed.is_devrelease:
        # the checks below would only repeat the same problem
        return problems + [f"version {version} is a development build: the tag is not on the checked-out commit"]
    if f"## [{version}]" not in changelog:
        problems.append(f"CHANGELOG.md has no '## [{version}]' section: rename '## [Unreleased]' to "
                        f"'## [{version}] - <date>' before tagging")
    if prerelease is not None and parsed.is_prerelease != prerelease:
        want = "ticked" if parsed.is_prerelease else "unticked"
        problems.append(f"version {version} needs 'Set as a pre-release' {want} on the GitHub release")
    return problems


def on_branch(branch: str) -> bool:
    """Whether the checked-out commit is on ``origin/<branch>``."""
    result = subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", f"origin/{branch}"], cwd=ROOT,
                            capture_output=True, text=True)
    return result.returncode == 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dist", type=Path, required=True, help="folder with the built wheel and sdist")
    parser.add_argument("--tag", help="the release tag, for example v0.1.0")
    parser.add_argument("--prerelease", choices=["true", "false"], help="the release's pre-release flag")
    parser.add_argument("--branch", help="branch the tagged commit must be on, for example main")
    args = parser.parse_args(argv)

    version, problems = dist_problems(args.dist)
    if version is not None and args.tag is not None:
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        prerelease = None if args.prerelease is None else args.prerelease == "true"
        problems += release_problems(version, args.tag, changelog, prerelease)
        if args.branch and not on_branch(args.branch):
            problems.append(f"the tagged commit is not on {args.branch}: tag releases on {args.branch}")
    for problem in problems:
        print(f"::error::{problem}")
    if not problems:
        print(f"release checks passed for {NAME} {version}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
