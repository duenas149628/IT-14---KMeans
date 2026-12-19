import unittest
import numpy as np
import pandas as pd
from clustering import LearnerClusters, FEATURES


class ClusterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pd.DataFrame(np.random.default_rng(7).integers(1, 100, (80, 6)), columns=FEATURES)
        cls.clusters = LearnerClusters(cls.data)

    def test_candidates(self):
        for view in ("PCA", "Standardized"):
            for k in range(2, 9):
                model = self.clusters.models[view, k]
                self.assertEqual(len(set(model.labels_)), k)
                self.assertEqual(len(model.labels_), len(self.data))
                self.assertGreaterEqual(model.inertia_, 0)

    def test_profiles_and_assignment(self):
        for key, model in self.clusters.models.items():
            centers = model.cluster_centers_.copy()
            labels = self.clusters.assign(self.data, *key)
            np.testing.assert_array_equal(labels, model.labels_ + 1)
            np.testing.assert_array_equal(centers, model.cluster_centers_)
            for group, row in self.clusters.profiles[key].iterrows():
                subset = self.data[labels == group]
                self.assertEqual(row.enrollments, len(subset))
                np.testing.assert_allclose(row[FEATURES], subset.mean())

