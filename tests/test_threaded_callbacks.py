"""Regression tests: background thread callbacks must run on the main
thread (via the polling check_*() methods), never called directly from
the worker thread — Tk widgets are not thread-safe."""

import threading
import time
from unittest.mock import patch

import pytest

from utils.background_processor import BackgroundProcessor
import utils.threaded_chart_generator as tcg_mod


@pytest.mark.unit
def test_background_processor_callbacks_run_on_main_thread():
    main_thread = threading.current_thread()
    progress_calls = []
    complete_calls = []

    def work(progress_callback=None):
        for i in range(3):
            progress_callback(i, 3, label=f"step{i}")
        return "done"

    def on_progress(data):
        progress_calls.append(threading.current_thread())

    def on_complete(result):
        complete_calls.append((threading.current_thread(), result))

    bp = BackgroundProcessor()
    bp.run_in_background(work, callback_on_complete=on_complete, callback_on_progress=on_progress)

    while bp.check_results(tk_widget=None):
        time.sleep(0.02)

    assert len(progress_calls) == 3
    assert all(t is main_thread for t in progress_calls)
    assert complete_calls == [(main_thread, "done")]


@pytest.mark.unit
def test_threaded_chart_generator_callbacks_run_on_main_thread():
    main_thread = threading.current_thread()
    progress_calls = []
    complete_calls = []
    error_calls = []

    with patch.object(tcg_mod, "ChartGenerator") as MockCG:
        MockCG.return_value.income_vs_expenses_bar_chart.return_value = None

        gen = tcg_mod.ThreadedChartGenerator("fake.db")
        gen.generate_chart_async(
            "income_vs_expenses", "2026-01-01", "2026-01-31",
            on_complete=lambda: complete_calls.append(threading.current_thread()),
            on_error=lambda msg: error_calls.append(msg),
            on_progress=lambda data: progress_calls.append(threading.current_thread()),
        )

        while gen.check_generation_status(tk_widget=None):
            time.sleep(0.02)

    assert not error_calls
    assert progress_calls and all(t is main_thread for t in progress_calls)
    assert complete_calls == [main_thread]
