import unittest
import numpy as np
import pandas as pd
from preprocessing import LearnerPCA, FEATURES


class PreprocessingTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(np.random.default_rng(4).integers(1, 100, (100, 6)), columns=FEATURES)
        self.data["resource_clicks"] = self.data["active_learning_days"] * 30
        self.model = LearnerPCA().fit(self.data)

    def test_scale(self):
        x = self.model.standardized
        np.testing.assert_allclose(x.mean(axis=0), 0, atol=1e-12)
        np.testing.assert_allclose(x.std(axis=0), 1)

    def test_minimum_components(self):
        m = self.model
        self.assertEqual(m.scores.shape, (100, 5))
        self.assertLess(m.variance.share.iloc[:m.retained-1].sum(), .90)
        self.assertGreaterEqual(m.variance.share.iloc[:m.retained].sum(), .90)

    def test_single_record(self):
        m = self.model
        np.testing.assert_allclose(m.transform(self.data.iloc[:1]), m.scores[:1], atol=1e-12)

    def test_loadings(self):
        m = self.model
        expected = np.corrcoef(m.standardized.T, m.scores[:, 0])[:-1, -1]
        np.testing.assert_allclose(m.loadings.PC1, expected)
