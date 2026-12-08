import pandas as pd

from app.services.evaluation import evaluate
from app.services.stats_rules import flags_by_group, iqr_flags, modified_z, modified_z_flags


def series(*values):
    return pd.Series(values, dtype=float)


def test_iqr_flags_obvious_outlier():
    flags = iqr_flags(series(100, 110, 120, 130, 140, 150, 900))
    assert flags.tolist() == [False] * 6 + [True]


def test_wider_fences_flag_less():
    values = series(100, 110, 120, 130, 140, 150, 300)
    assert iqr_flags(values, k=1.5).sum() >= iqr_flags(values, k=3.0).sum()


def test_modified_z_catches_what_plain_z_cannot():
    values = series(100, 110, 120, 130, 140, 150, 900)
    plain_z = (values - values.mean()) / values.std()
    assert plain_z.abs().max() < 3
    assert modified_z_flags(values).tolist() == [False] * 6 + [True]


def test_modified_z_handles_zero_spread():
    assert modified_z(series(5, 5, 5, 5)).sum() == 0


def test_flags_by_group_skips_small_groups():
    df = pd.DataFrame({
        "vendor": ["A"] * 12 + ["B"] * 3,
        "value": [10, 11, 12, 10, 11, 12, 10, 11, 12, 10, 11, 500, 1, 2, 900],
    })
    flags = flags_by_group(df, "vendor", "value", iqr_flags, min_group_size=10)
    assert flags[11]
    assert not flags[12:].any()


def test_evaluate_counts_and_scores():
    truth = pd.Series([True, True, True, False, False, False])
    predicted = pd.Series([True, True, False, True, False, False])
    result = evaluate(truth, predicted)
    assert (result["tp"], result["fp"], result["fn"]) == (2, 1, 1)
    assert result["precision"] == 0.667 and result["recall"] == 0.667


def test_evaluate_all_quiet_detector_scores_zero():
    truth = pd.Series([True, False, False, False])
    result = evaluate(truth, pd.Series([False] * 4))
    assert result["recall"] == 0.0 and result["f1"] == 0.0