"""Test helpers."""

from __future__ import annotations

import os
from typing import Any

import pytest

from sparsehydro_viewer.core.catalog import ModelSpec, ParameterState

#: Set (to anything) where every sparsehydro feature the viewer uses must be present: the release workflow sets
#: it when it tests against sparsehydro from PyPI, so a missing feature fails the release instead of skipping.
REQUIRE_FEATURES_ENV = "REQUIRE_SPARSEHYDRO_FEATURES"


def needs_sparsehydro(available: bool, feature: str, where: str) -> None:
    """Skip the calling test when the installed sparsehydro lacks *feature*; fail instead in release tests.

    For viewer features built ahead of a sparsehydro change: CI on ``dev`` stays green until that change is in
    sparsehydro, while a release cannot go out without it.

    :param available: Whether the installed sparsehydro has the feature (checked on sparsehydro's own output,
        so that a viewer bug is not mistaken for an old sparsehydro).
    :type available: bool
    :param feature: What is missing, for the message.
    :type feature: str
    :param where: The sparsehydro change that adds it, for the message.
    :type where: str
    """
    if available:
        return
    import sparsehydro

    message = f"sparsehydro {sparsehydro.__version__} does not {feature} (added by {where})"
    if os.environ.get(REQUIRE_FEATURES_ENV):
        pytest.fail(f"{message}; {REQUIRE_FEATURES_ENV} is set, so every sparsehydro feature is required",
                    pytrace=False)
    pytest.skip(message)


def spec_for(kind: str, options: dict[str, Any] | None = None,
             parameters: dict[str, ParameterState] | None = None, label: str = "") -> ModelSpec:
    """Model spec from the first project format's ``kind``/``options`` (converted to a component tree).

    ``"abstraction-uh"`` -> excess-uh (default peak-tail UH), ``"rdii"`` -> RDII with ``n_triangles``
    RTK triangles, a UH key -> that UH applied directly to rain.
    """
    spec = ModelSpec.from_dict({"kind": kind, "options": options or {}, "label": label})
    spec.parameters = dict(parameters or {})
    return spec


def close_main_window(win: Any) -> None:
    """Close a test's main window without a "Save changes?" prompt.

    Calibrations are stopped and background jobs finished before the project is marked unchanged: stopping a
    run updates the project and marks it changed again, so clearing the flag first left the window asking to
    save on close, a question nobody answers in an offscreen run.
    """
    win.ctx.calibration.shutdown()
    win.ctx.jobs.wait(20000)
    win.ctx.session.set_dirty(False)
    win.close()
    win.deleteLater()
