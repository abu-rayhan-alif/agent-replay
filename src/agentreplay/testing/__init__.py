"""Test utilities: fixtures, assertions, pytest plugin, regression runner."""

from __future__ import annotations

from agentreplay.testing.assertions import (
    assert_interaction_count,
    assert_interactions_match_fixture,
    assert_no_error_spans,
    assert_span_present,
    assert_status_ok,
    assert_traces_equivalent,
)
from agentreplay.testing.fixtures import (
    fixture_path,
    load_trace_fixture,
    save_trace_fixture,
    scan_fixture_for_secrets,
)
from agentreplay.testing.regression import (
    RegressionCaseResult,
    RegressionSuiteResult,
    compare_to_baseline,
    run_regression_case,
    run_regression_suite,
)

__all__ = [
    "RegressionCaseResult",
    "RegressionSuiteResult",
    "assert_interaction_count",
    "assert_interactions_match_fixture",
    "assert_no_error_spans",
    "assert_span_present",
    "assert_status_ok",
    "assert_traces_equivalent",
    "compare_to_baseline",
    "fixture_path",
    "load_trace_fixture",
    "run_regression_case",
    "run_regression_suite",
    "save_trace_fixture",
    "scan_fixture_for_secrets",
]
