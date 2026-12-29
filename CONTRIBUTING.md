# Contributing

Thanks for helping improve sparsehydro-viewer.

## Branches and pull requests

- `main` holds releases and `dev` is the integration branch. Branch from `dev` as `feature/<topic>`
  or `bugfix/<topic>` and open pull requests against `dev`.
- Every pull request needs passing CI and a `CHANGELOG.md` entry under `[Unreleased]`. CI runs `ruff`,
  `pytest` on Windows and Linux (Python 3.10, 3.12, 3.13) against sparsehydro's `dev` branch, and installs
  the built wheel in a clean environment to run `--self-test`. Pull requests that change `packaging/` or
  `pyproject.toml` also build the Windows application and installer. See [RELEASING.md](RELEASING.md).
- Do not delete tests for code you did not change.

## Development setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest -m "not slow"     # fast suite
pytest                   # full suite, including real calibrations in worker processes
```

GUI tests run headless (`QT_QPA_PLATFORM=offscreen`, set in `tests/conftest.py`). Offscreen, nobody can
answer a dialog, so:

- A test that expects a message box, file dialog or input dialog stubs it with `monkeypatch`. Any other
  modal dialog is answered "cancel" at once and fails the test, naming the dialog
  (`tests/gui/conftest.py`).
- Fixtures close their main window with `helpers.close_main_window`, which stops calibrations and
  background jobs before marking the project unchanged, so closing never asks to save.
- A test stuck for 5 minutes prints every thread's stack, and the run stops after 10 (`pyproject.toml`).
- A test of a viewer feature that needs a sparsehydro change not yet on sparsehydro's `dev` calls
  `helpers.needs_sparsehydro(...)`, checking sparsehydro's own output (not the viewer's, which would hide a
  viewer bug). It skips until the change lands and fails in release tests, which use sparsehydro from PyPI.
- Garbage collection runs on the GUI thread only, in the tests as in the application
  (`services/gui_gc.py`, installed by `create_app` and by `tests/gui/conftest.py`). Background threads must
  never free Qt objects; don't turn automatic collection back on.

## Architecture rules

- **Science belongs in sparsehydro.** If you need a new metric, kernel, detection rule or file
  reader, add it to the library and call it from `core/`. `core/catalog.py`, `core/diagnostics.py`
  and `core/events.py` hold temporary adapters that are meant to shrink as the library grows.
- `core/` is Qt-free and unit-tested without a display.
- Only `core/` and `services/` import `sparsehydro`; `widgets/` and `views/` must not
  (`tests/gui/test_app.py::test_views_and_widgets_do_not_import_sparsehydro`).
- Views talk to each other only through `Session` signals.
- Long work never runs on the GUI thread: use `JobManager` (threads) or `CalibrationService`
  (processes).

## Adding a model formulation

1. Implement and register it in sparsehydro.
2. Add a `ModelEntry` in `core/catalog.py` (options, factory, predicted output key, input column
   renames). It then appears in the Model page, sliders, calibration and comparison automatically.
3. `tests/core/test_catalog.py` parametrises over every catalog entry, so the new entry is exercised
   by the existing tests.

## Adding an optimizer or objective

Add a `SolverEntry` to `core/solvers.py` or an `ObjectiveEntry` to `core/objectives.py`. The forms
are generated from their `OptionSpec`s.

## Releases

Publish a GitHub release tagged `vX.Y.Z` on `main`. The release workflow tests the package against
sparsehydro from PyPI, attaches the Windows installer, a portable zip, the wheel and the sdist to the
release, and publishes to PyPI with trusted publishing. [RELEASING.md](RELEASING.md) has the one-time
setup and the steps.
