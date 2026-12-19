"""Validate prepared OULAD enrollment data before fitting."""
import numpy as np
import pandas as pd

FEATURES = [
    "previous_attempts", "active_learning_days", "resource_clicks",
    "average_assessment_score", "assessment_completion_pct", "on_time_submission_pct",
]


def load_dataset(source):
    data = pd.read_csv(source)
    missing = [name for name in FEATURES if name not in data]
    if missing:
        raise ValueError("Add the missing columns and upload again: " + ", ".join(missing))
    # Explicit selection keeps outcomes and identifiers out of the model.
    data = data[FEATURES].apply(pd.to_numeric, errors="coerce")
    for name, values in data.items():
        invalid = ~np.isfinite(values) | (values < 0)
        if name in FEATURES[:3]:
            invalid |= values % 1 != 0
            expected = "a nonnegative whole number"
        else:
            invalid |= values > 100
            expected = "a number from 0 to 100"
        if invalid.any():
            raise ValueError(f"Enter {expected} for {name} at CSV row {invalid.idxmax() + 2}.")
    days, clicks = data.active_learning_days, data.resource_clicks
    bad = (days > clicks) | ((days == 0) & (clicks > 0))
    if bad.any():
        raise ValueError(f"Check CSV row {bad.idxmax()+2}. Each active day needs at least one click. Zero active days requires zero clicks.")
    if len(data) < 9 or len(data.drop_duplicates()) < 8:
        raise ValueError("Provide at least 9 enrollments with 8 distinct feature combinations to evaluate k=2 through 8.")
    return data
