"""The release checks in ``.github/scripts/check_release.py``."""

from __future__ import annotations

import importlib.util
import tarfile
import zipfile
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "check_release.py"
_spec = importlib.util.spec_from_file_location("check_release", _SCRIPT)
check_release = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_release)

CHANGELOG = "# Changelog\n\n## [Unreleased]\n\n## [0.2.0] - 2027-01-15\n\n## [0.2.0b1] - 2027-01-02\n"


def _dist(tmp_path: Path, version: str, requires: list[str], sdist_version: str | None = None) -> Path:
    """A folder with a minimal wheel and sdist of *version*."""
    dist = tmp_path / "dist"
    dist.mkdir()
    metadata = "Metadata-Version: 2.4\nName: sparsehydro-viewer\nVersion: {}\n{}".format(
        version, "".join(f"Requires-Dist: {r}\n" for r in requires))
    with zipfile.ZipFile(dist / f"sparsehydro_viewer-{version}-py3-none-any.whl", "w") as zf:
        zf.writestr(f"sparsehydro_viewer-{version}.dist-info/METADATA", metadata)
    with tarfile.open(dist / f"sparsehydro_viewer-{sdist_version or version}.tar.gz", "w:gz"):
        pass
    return dist


def test_versioned_requirements_pass(tmp_path):
    dist = _dist(tmp_path, "0.2.0", ["sparsehydro>=1.0.0b2", 'pymoo>=0.6; extra == "pymoo"'])
    assert check_release.dist_problems(dist) == ("0.2.0", [])


def test_a_git_dependency_is_refused(tmp_path):
    dist = _dist(tmp_path, "0.2.0", ["sparsehydro @ git+https://github.com/CoC-MSD/SparseHydro@dev"])
    version, problems = check_release.dist_problems(dist)
    assert version == "0.2.0" and len(problems) == 1 and "direct reference" in problems[0]


def test_wheel_and_sdist_must_agree(tmp_path):
    _, problems = check_release.dist_problems(_dist(tmp_path, "0.2.0", [], sdist_version="0.1.9"))
    assert problems and "0.1.9" in problems[0]


def test_missing_files_are_reported(tmp_path):
    (tmp_path / "empty").mkdir()
    assert check_release.dist_problems(tmp_path / "empty")[0] is None


@pytest.mark.parametrize("version, tag, prerelease", [("0.2.0", "v0.2.0", False), ("0.2.0b1", "v0.2.0b1", True)])
def test_a_good_release_passes(version, tag, prerelease):
    assert check_release.release_problems(version, tag, CHANGELOG, prerelease) == []


@pytest.mark.parametrize("version, tag, prerelease, expected", [
    ("0.2.0", "0.2.0", False, "tag"),                                    # no leading v
    ("0.1.0.dev3+g1234abc", "v0.2.0", False, "development build"),     # tag not on the commit
    ("0.3.0", "v0.3.0", False, "CHANGELOG"),                             # no changelog section
    ("0.2.0b1", "v0.2.0b1", False, "ticked"),                            # beta not marked pre-release
    ("0.2.0", "v0.2.0", True, "unticked"),                               # final marked pre-release
])
def test_release_problems(version, tag, prerelease, expected):
    problems = check_release.release_problems(version, tag, CHANGELOG, prerelease)
    assert any(expected in p for p in problems), problems
