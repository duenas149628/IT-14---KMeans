import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
import app


class DashboardTests(unittest.TestCase):
    def test_snapshot(self):
        frame = pd.DataFrame(np.random.default_rng(10).integers(1, 100, (80, 6)), columns=app.FEATURES)
        result = app.analyze(frame, "Apriori")
        row = {"results":result, "n_records":80, "source":"example.csv"}
        with patch("app.detail", return_value=row):
            response = app.app.test_client().get("/api/dashboard/2")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("snapshot", response.json["results"])
        np.testing.assert_allclose(response.json["results"]["correlation"], frame.corr(), atol=1e-9)
        self.assertEqual(len(response.json["results"]["distribution"]),6)
        values = np.asarray(response.json["points"])
        np.testing.assert_allclose(values[:, :6], frame)
        self.assertEqual(set(values[:, 6]), {1,2,3,4,5})

    def test_home(self):
        self.assertIn(b"Learner dashboard", app.app.test_client().get("/").data)

