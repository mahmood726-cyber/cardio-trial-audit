"""Regression: the fragility detector must accept the group codes AACT actually uses.

AACT labels outcome arms OG000/OG001 (baseline BG000/BG001, events EG000/EG001).
The detector only recognised the legacy P1/P2 labels, so on current snapshots
it skipped every trial and returned 0 silently (0 of 7,184 trials with results
carried P1+P2; 5,540 carried OG000+OG001 on the 2026-12-21 snapshot).
"""
import pandas as pd
import pytest

from pipeline.detectors.statistical_fragility import StatisticalFragilityDetector


def _tables(a, b, count_type="COUNT_OF_PARTICIPANTS"):
    rg = pd.DataFrame({
        "nct_id": ["NCT1"] * 2, "ctgov_group_code": [a[0], b[0]],
        "title": ["A", "B"], "description": ["", ""],
    })
    om = pd.DataFrame({
        "nct_id": ["NCT1"] * 2, "outcome_id": [1, 1],
        "ctgov_group_code": [a[0], b[0]], "param_type": [count_type] * 2,
        "param_value_num": [2.0, 20.0],
    })
    bm = pd.DataFrame({
        "nct_id": ["NCT1"] * 2, "ctgov_group_code": [a[1], b[1]],
        "title": ["Number of Participants Analyzed"] * 2,
        "param_type": ["COUNT_OF_PARTICIPANTS"] * 2,
        "param_value_num": [100.0, 100.0],
    })
    return {"result_groups": rg, "outcome_measurements": om,
            "baseline_measurements": bm, "reported_events": pd.DataFrame(
                columns=["nct_id", "ctgov_group_code", "subjects_at_risk"])}


MASTER = pd.DataFrame({"nct_id": ["NCT1"], "has_results": [True]})


@pytest.mark.parametrize("codes", [
    (("P1", "P1"), ("P2", "P2")),                 # legacy labels
    (("OG000", "BG000"), ("OG001", "BG001")),     # current AACT labels
])
def test_two_arm_trial_is_assessed_under_either_labelling(codes):
    r = StatisticalFragilityDetector().detect(MASTER, _tables(*codes))
    assert r.flaw_detected == [True], "2 vs 20 events of 100 is significant and fragile"


def test_continuous_measure_is_not_read_as_an_event_count():
    t = _tables(("OG000", "BG000"), ("OG001", "BG001"), count_type="MEAN")
    r = StatisticalFragilityDetector().detect(MASTER, t)
    assert r.flaw_detected == [False]
