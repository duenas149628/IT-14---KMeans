import unittest
import pandas as pd
from associations import compare, encode, fit_ranges, mine, FEATURES


class AssociationTests(unittest.TestCase):
    def test_manual_counts(self):
        flags = pd.DataFrame({"A": [1,1,1,1,0,0,0,0], "B": [1,1,1,0,1,0,0,0]}, dtype=bool)
        for _, rules, _ in compare(flags).values():
            row = rules.loc[rules.antecedents == "A"].iloc[0]
            self.assertAlmostEqual(row.support, 3/8)
            self.assertAlmostEqual(row.confidence, 3/4)
            self.assertAlmostEqual(row.lift, 1.5)

    def test_ties_and_boundaries(self):
        data = pd.DataFrame({key: [0,1,2,3,4] for key in FEATURES})
        data["assessment_completion_pct"] = 100
        flags = encode(data, fit_ranges(data))
        self.assertTrue((flags.sum(axis=1) == 6).all())
        self.assertTrue(flags.loc[1, "resource_clicks low"])
        self.assertTrue(flags.loc[3, "resource_clicks high"])

    def test_no_matches(self):
        flags = pd.DataFrame({"A": [True,False], "B": [False,True]})
        self.assertTrue(mine(flags, "Apriori", support=1)[1].empty)
        with self.assertRaises(ValueError):
            mine(flags, "Apriori", confidence=60)
