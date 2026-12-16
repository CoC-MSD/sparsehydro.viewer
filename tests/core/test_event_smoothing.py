"""Dynamic maximum smoothing window for the events overview curve."""

from types import SimpleNamespace

import pandas as pd
import pytest

from sparsehydro_viewer.core.events import (
    SAVGOL_WIN_MAX,
    WIN_MAX_CEILING,
    dynamic_win_max,
    event_options,
)


def _event(hours: float) -> SimpleNamespace:
    start = pd.Timestamp("2024-01-01")
    return SimpleNamespace(start_datetime=start, end_datetime=start + pd.Timedelta(hours=hours))


STEP = 5 / 60  # 5-minute data


def test_no_events_keeps_default():
    assert dynamic_win_max([], STEP) == SAVGOL_WIN_MAX


def test_short_storms_never_shrink_below_default():
    assert dynamic_win_max([_event(6)], STEP) == SAVGOL_WIN_MAX


def test_scales_with_longest_event():
    # 54 h / 4.5 = 12 h = 144 samples of 5 min (the LC-CL-056 target in Hydrology-Viewer)
    assert dynamic_win_max([_event(10), _event(54)], STEP) == 144


def test_ratio_controls_window():
    assert dynamic_win_max([_event(54)], STEP, ratio=9.0) == 72


def test_ceiling():
    assert dynamic_win_max([_event(10_000)], STEP) == WIN_MAX_CEILING


@pytest.mark.parametrize("dt, ratio", [(0.0, 4.5), (-1.0, 4.5), (STEP, 0.0)])
def test_degenerate_inputs_fall_back(dt, ratio):
    assert dynamic_win_max([_event(54)], dt, ratio) == SAVGOL_WIN_MAX


def test_options_exposed():
    names = {o.name: o for o in event_options()}
    assert names["dynamic_smoothing"].default is True
    assert names["smoothing_storm_ratio"].default == 4.5
