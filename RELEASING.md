# Releasing sparsehydro-viewer

A release is made by publishing a GitHub release in `CoC-MSD/sparsehydro.viewer`. That runs
`.github/workflows/release.yml`, which tests and builds everything, attaches the Windows installer, a portable
zip, the wheel, the sdist and their checksums to the release, and publishes the wheel and sdist to
[PyPI](https://pypi.org/p/sparsehydro-viewer). PyPI uses *trusted publishing*: GitHub proves its identity to
PyPI directly, so there are no API tokens to create, store or rotate.

## What runs where

| Workflow | Runs on | Does |
|---|---|---|
| `tests.yml` | every push and pull request to `main` and `dev`; called by `release.yml` | `ruff`; `pytest` on Windows and Linux with Python 3.10, 3.12 and 3.13; builds the wheel and sdist, checks them, installs the wheel in a clean environment and runs `--self-test` |
| `windows-app.yml` | pull requests that change `packaging/`, `pyproject.toml` or the workflow; by hand; called by `release.yml` | PyInstaller build, the frozen build's `--self-test`, the Inno Setup installer and a portable zip |
| `docs.yml` | every push and pull request; publishes from `main` | the documentation, with screenshots taken from the running application |
| `release.yml` | a published GitHub release; by hand as a rehearsal | all of the above, then the release checks, the release files and PyPI |

Day to day, `tests.yml` and `windows-app.yml` use sparsehydro's `dev` branch, so the viewer can use library
changes before they are released. A release uses sparsehydro **from PyPI**, the versions `pyproject.toml`
allows: what `pip install sparsehydro-viewer` gives a user.

## One-time setup

Do this once, as an admin of `CoC-MSD/sparsehydro.viewer` on GitHub with a PyPI account (two-factor
authentication on).

### 1. PyPI: trust the workflow

`sparsehydro-viewer` is not on PyPI yet, so register a *pending* publisher; the first release creates the
project.

1. Sign in to <https://pypi.org> → Your account → **Publishing** → *Add a new pending publisher* → **GitHub**.
2. Enter exactly:

   | Field | Value |
   |---|---|
   | PyPI project name | `sparsehydro-viewer` |
   | Owner | `CoC-MSD` |
   | Repository name | `sparsehydro.viewer` |
   | Workflow name | `release.yml` |
   | Environment name | `pypi` |

3. After the first release, add the other maintainers under the project's **Collaborators**.

### 2. GitHub: create the `pypi` environment

Settings → **Environments** → *New environment* → `pypi`:

- **Required reviewers**: the maintainers who may approve a release. Every publish to PyPI then waits for
  one of them.
- **Deployment branches and tags**: *Selected branches and tags* → add a tag rule `v*`.

### 3. Optional: rehearse on TestPyPI

1. On <https://test.pypi.org> (a separate account): **Publishing** → *Add a new pending publisher* with the
   same values, environment `testpypi`.
2. On GitHub, create an environment `testpypi` the same way as `pypi`.
3. Settings → Secrets and variables → Actions → **Variables** → new repository variable `USE_TESTPYPI` =
   `true`.

With the variable set, every release goes to TestPyPI first and to PyPI only after that succeeds. Delete the
variable to skip TestPyPI.

### 4. Recommended: protect `main` and `dev`

Settings → **Branches** → add a rule for `main` and for `dev`: require a pull request and the status checks
*Lint*, *Python … on …* (all six), *Wheel installs and runs* and the docs *build*. Without it a push can
bypass CI.

## Cutting a release

The version comes from the tag (hatch-vcs): there is no version number to edit. Use
[PEP 440](https://peps.python.org/pep-0440/) spellings: `v0.1.0`, `v0.2.0b1`, `v0.2.0rc1`.

1. **sparsehydro first, if needed.** A release can only depend on sparsehydro versions that are on PyPI. When
   the viewer uses a library change that is only on sparsehydro's `dev`, release sparsehydro first, then raise
   the lower bound in `pyproject.toml` (for example `"sparsehydro>=1.0.0b2"`). The release workflow tests
   against PyPI, so it fails until that is done. On `dev`, a test of such a feature skips while sparsehydro's
   `dev` lacks it (`pytest -rs` names the sparsehydro change); against PyPI the same test fails instead
   (`REQUIRE_SPARSEHYDRO_FEATURES`), so a release cannot go out without it.
2. **Changelog.** In `CHANGELOG.md`, rename `## [Unreleased]` to `## [<version>] - <YYYY-MM-DD>` and add a
   fresh, empty `## [Unreleased]` above it.
3. **Merge `dev` into `main`** through a pull request, with CI green.
4. **Rehearse (optional).** Actions → **release** → *Run workflow* on `main`. It tests and builds everything
   with sparsehydro from PyPI and publishes nothing. The run's `windows-app` artifact holds the installer to
   try.
5. **Publish the GitHub release.** Releases → *Draft a new release*:
   - *Choose a tag*: type `v<version>` and create it on `main`.
   - Title `sparsehydro-viewer <version>`; paste that version's changelog section as the description.
   - Tick **Set as a pre-release** for alpha, beta and rc versions; leave it unticked for final versions.
   - *Publish release*.
6. **Approve the PyPI deployment.** When the run reaches *Publish to PyPI*, open the run and *Review
   deployments* → *Approve*.
7. **Check.** The release page lists the installer (`sparsehydro-viewer-<version>-setup.exe`), the portable zip,
   the wheel, the sdist and `SHA256SUMS.txt`, and `pip install sparsehydro-viewer==<version>` works.

## When something fails

- **Release checks** (*Wheel and sdist* job) name the problem: a tag that is not `v` + a PEP 440 version, a
  tag not on `main`, a missing changelog section, a pre-release flag that does not match the version, or a
  dependency given as a git URL (PyPI refuses those). Fix it, delete the GitHub release and its tag, and
  publish again.
- **Tests fail only in the release** and pass on `dev`: the viewer needs an unreleased sparsehydro (step 1).
  A failure that says "sparsehydro ... does not ..." names the sparsehydro change it is waiting for.
- **The PyPI step fails** after the files were attached: fix the cause and *Re-run failed jobs*. A version
  that reached PyPI can never be uploaded again, even after deletion: if a broken release reached PyPI, yank
  it there and release the next version.
- **A run hangs**: every job has a time limit, and a test stuck for five minutes prints the stack of every
  thread to the log before the run is stopped.

## Not set up

- **Code signing.** The installer and the executable are not signed, so Windows SmartScreen warns the first
  time they run ("Windows protected your PC" → *More info* → *Run anyway*). Signing needs a code-signing
  certificate or a service such as Azure Trusted Signing.
- **macOS and Linux applications.** Users on those systems install with pip.
