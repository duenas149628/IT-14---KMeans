"""Mine short, readable patterns in original enrollment indicators."""
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules
from dataset import FEATURES, load_dataset

MINERS = {"Apriori": apriori, "FP-Growth": fpgrowth}


def fit_ranges(data):
    return data[FEATURES[1:]].quantile([.25, .75]).T.set_axis(["lower", "upper"], axis=1)


def encode(data, ranges):
    flags = {"first attempt": data.previous_attempts.eq(0),
             "repeat attempt": data.previous_attempts.gt(0)}
    for name in FEATURES[1:]:
        lo, hi = ranges.loc[name, ["lower", "upper"]]
        values = data[name]
        if lo == hi:
            low, high = values < lo, values > hi
        else:
            low, high = values <= lo, values >= hi
        flags[name + " low"] = low
        flags[name + " middle"] = ~(low | high)
        flags[name + " high"] = high
    return pd.DataFrame(flags)


def mine(flags, algorithm, support=.05, confidence=.60, lift=1.1):
    if not (0 < support <= 1 and 0 <= confidence <= 1 and lift >= 0):
        raise ValueError("Support must be in (0,1], confidence in [0,1], and lift nonnegative.")
    start = perf_counter()
    items = MINERS[algorithm](flags, min_support=support, use_colnames=True, max_len=3)
    elapsed = perf_counter() - start
    columns = ["antecedents", "consequents", "support", "confidence", "lift"]
    if not items.itemsets.map(len).ge(2).any():
        return items, pd.DataFrame(columns=columns), elapsed
    rules = association_rules(items, num_itemsets=len(flags), metric="confidence",
                              min_threshold=confidence, return_metrics=["support", "confidence", "lift"])
    rules = rules.loc[(rules.lift >= lift) & (rules.consequents.map(len) == 1), columns].copy()
    for key in columns[:2]:
        rules[key] = rules[key].map(lambda s: " & ".join(sorted(s)))
    return items, rules.sort_values(["lift", "antecedents", "consequents"],
                                    ascending=[False, True, True]).reset_index(drop=True), elapsed


def compare(flags):
    results = {name: mine(flags, name) for name in MINERS}
    a, b = results.values()
    if dict(zip(a[0].itemsets, a[0].support)) != dict(zip(b[0].itemsets, b[0].support)):
        raise ValueError("Frequent patterns disagree")
    pd.testing.assert_frame_equal(a[1], b[1])
    return results


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    data = load_dataset(folder.parent / "Dataset" / "IT14_OULAD.csv")
    ranges = fit_ranges(data)
    flags = encode(data, ranges)
    results = compare(flags)
    print(ranges)
    for name, (items, rules, seconds) in results.items():
        print(name, len(items), len(rules), seconds)
    print(rules[~rules.antecedents.str.contains("&")].head(12).to_string(index=False))
    ranges.to_csv(folder / "association_ranges.csv")
    rules.to_csv(folder / "association_rules.csv", index=False)
