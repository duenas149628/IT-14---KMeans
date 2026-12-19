import unittest
import numpy as np
import pandas as pd
from sklearn.metrics import silhouette_score
from clustering import FEATURES, LearnerClusters
from evaluation import evaluate


class EvaluationTests(unittest.TestCase):
    def test_both_views(self):
        data = pd.DataFrame(np.random.default_rng(42).integers(1, 100, (100, 6)), columns=FEATURES)
        data.resource_clicks = data.active_learning_days * 10
        run = LearnerClusters(data)
        results = evaluate(run)
        self.assertEqual(len(results), 14)
        for row in results.itertuples():
            labels = run.models[row.view, row.k].labels_
            self.assertAlmostEqual(row.silhouette, silhouette_score(run.preprocessing.standardized, labels))
            self.assertEqual(row.smallest, np.bincount(labels).min())
            if row.k == 2:
                self.assertTrue(np.isnan(row.drop_pct))
            else:
                prev = run.models[row.view, row.k-1].inertia_
                self.assertAlmostEqual(row.drop_pct, 100*(prev-row.inertia)/prev)
